# Part of Odoo. See LICENSE file for full copyright and licensing details.

from collections import defaultdict
from datetime import timedelta

from dateutil.relativedelta import relativedelta

from odoo import _, api, fields, models
from odoo.tools.misc import format_date

# categorie del grafico dei costi se nessuna è segnata come costo del datore
DEFAULT_COST_CATEGORY_CODES = ("NET", "DED", "COMP")
CHART_PERIODS = 3


class HrPayrollDashboard(models.AbstractModel):
    """Dati della bacheca paghe (azione client ``payroll_dashboard``).

    Ogni sezione ha un metodo ``_get_dashboard_<sezione>``: i moduli che estendono
    la bacheca aggiungono avvisi ereditando ``_get_dashboard_warnings`` e accodando
    elementi con la stessa forma.
    """

    _name = "hr.payroll.dashboard"
    _description = "Payroll Dashboard"

    @api.model
    def get_dashboard_data(self, sections=None):
        sections = sections or [
            "warnings",
            "batches",
            "notes",
            "employer_cost",
            "employees",
        ]
        return {
            section: getattr(self, f"_get_dashboard_{section}")()
            for section in sections
        }

    # ------------------------------------------------------------------ avvisi

    @api.model
    def _warning(self, name, model, domain, action_name=None, sequence=10):
        """Avviso: conteggio e azione che apre i record. ``None`` se non ce ne sono."""
        count = self.env[model].search_count(domain)
        if not count:
            return None
        return {
            "name": name,
            "count": count,
            "sequence": sequence,
            "action": {
                "type": "ir.actions.act_window",
                "name": action_name or name,
                "res_model": model,
                "domain": domain,
                "views": [[False, "list"], [False, "form"]],
                "context": {"create": False},
            },
        }

    @api.model
    def _get_dashboard_warnings(self):
        # aziende selezionate nel menu: la madre con le filiali, non solo quella attiva
        companies = self.env.companies
        today = fields.Date.context_today(self)
        employees = self.env["hr.employee"].search(
            [("company_id", "in", companies.ids)]
        )
        if not employees:
            return []
        warnings = [
            self._warning(
                _("Employees without bank account number"),
                "hr.employee",
                [("id", "in", employees.ids), ("bank_account_id", "=", False)],
                sequence=10,
            ),
        ]

        in_contract = employees._get_contracts(today, today)
        warnings.append(
            self._warning(
                _("Employees without a running contract"),
                "hr.employee",
                [("id", "in", list(set(employees.ids) - set(in_contract)))],
                sequence=20,
            )
        )
        current_versions = self.env["hr.version"].concat(*in_contract.values())
        warnings.append(
            self._warning(
                _("Running contracts without salary structure"),
                "hr.version",
                [
                    (
                        "id",
                        "in",
                        current_versions.filtered(lambda v: not v.struct_id).ids,
                    )
                ],
                sequence=30,
            )
        )
        warnings.append(
            self._warning(
                _("Contracts ending in the next 30 days"),
                "hr.version",
                [
                    ("id", "in", current_versions.ids),
                    ("contract_date_end", ">=", today),
                    ("contract_date_end", "<=", today + timedelta(days=30)),
                ],
                sequence=40,
            )
        )

        # dipendenti con contratto nel mese scorso e nessun cedolino che lo copra
        last_month_start = today + relativedelta(months=-1, day=1)
        last_month_end = today + relativedelta(day=1, days=-1)
        last_month_contracts = employees._get_contracts(
            last_month_start, last_month_end
        )
        with_slip = (
            self.env["hr.payslip"]
            .search(
                [
                    ("employee_id", "in", list(last_month_contracts)),
                    ("state", "!=", "cancel"),
                    ("credit_note", "=", False),
                    ("date_from", "<=", last_month_end),
                    ("date_to", ">=", last_month_start),
                ]
            )
            .employee_id
        )
        warnings.append(
            self._warning(
                _(
                    "Employees without payslip for %s",
                    format_date(self.env, last_month_start, date_format="MMMM y"),
                ),
                "hr.employee",
                [("id", "in", list(set(last_month_contracts) - set(with_slip.ids)))],
                sequence=50,
            )
        )

        company_slips = [("company_id", "in", [*companies.ids, False])]
        warnings.append(
            self._warning(
                _("Draft payslips"),
                "hr.payslip",
                [*company_slips, ("state", "=", "draft")],
                sequence=60,
            )
        )
        warnings.append(
            self._warning(
                _("Payslips to confirm"),
                "hr.payslip",
                [*company_slips, ("state", "=", "verify")],
                sequence=70,
            )
        )
        return sorted(filter(None, warnings), key=lambda w: w["sequence"])

    # ------------------------------------------------------------------ batch

    @api.model
    def _get_dashboard_batches(self, limit=5):
        state_labels = dict(
            self.env["hr.payslip.run"]._fields["state"]._description_selection(self.env)
        )
        runs = self.env["hr.payslip.run"].search(
            [("company_id", "in", self.env.companies.ids)], limit=limit
        )
        return [
            {
                "id": run.id,
                "name": run.name,
                "date_start": format_date(self.env, run.date_start),
                "date_end": format_date(self.env, run.date_end),
                "state": run.state,
                "state_label": state_labels.get(run.state, run.state),
                "slip_count": run.slip_count,
                # con più aziende selezionate si mostra di quale è il batch
                "company": run.company_id.name if len(self.env.companies) > 1 else "",
            }
            for run in runs
        ]

    # ------------------------------------------------------------------ note

    @api.model
    def _get_dashboard_notes(self):
        notes = self.env["hr.payroll.note"].search(
            [("company_id", "in", self.env.companies.ids)]
        )
        return [
            {"id": note.id, "name": note.name, "note": note.note or ""}
            for note in notes
        ]

    # ------------------------------------------------------------------ grafici

    @api.model
    def _chart_periods(self, period):
        """Ultimi ``CHART_PERIODS`` mesi (o anni) fino a quello in corso.

        :return: ``[(label, date_from, date_to)]``
        """
        today = fields.Date.context_today(self)
        periods = []
        for offset in range(CHART_PERIODS - 1, -1, -1):
            if period == "yearly":
                date_from = today + relativedelta(years=-offset, month=1, day=1)
                date_to = date_from + relativedelta(years=1, days=-1)
                label = str(date_from.year)
            else:
                date_from = today + relativedelta(months=-offset, day=1)
                date_to = date_from + relativedelta(months=1, days=-1)
                label = format_date(self.env, date_from, date_format="MMMM y")
            periods.append((label, date_from, date_to))
        return periods

    @api.model
    def _get_dashboard_cost_categories(self):
        Category = self.env["hr.salary.rule.category"]
        return Category.search(
            [("dashboard_employer_cost", "=", True)]
        ) or Category.search([("code", "in", DEFAULT_COST_CATEGORY_CODES)])

    @api.model
    def _get_dashboard_employer_cost(self):
        categories = self._get_dashboard_cost_categories()
        currency = self.env.company.currency_id
        result = {
            "currency": {"symbol": currency.symbol, "position": currency.position}
        }
        for period in ("monthly", "yearly"):
            periods = self._chart_periods(period)
            totals = defaultdict(lambda: defaultdict(float))
            if categories:
                for credit_note in (False, True):
                    groups = self.env["hr.payslip.line"]._read_group(
                        [
                            ("category_id", "in", categories.ids),
                            ("slip_id.state", "=", "done"),
                            ("slip_id.credit_note", "=", credit_note),
                            (
                                "slip_id.company_id",
                                "in",
                                [*self.env.companies.ids, False],
                            ),
                            ("date_from", ">=", periods[0][1]),
                            ("date_from", "<=", periods[-1][2]),
                        ],
                        ["category_id", "date_from:month"],
                        ["total:sum"],
                    )
                    for category, month, total in groups:
                        month = fields.Date.to_date(month)
                        for label, date_from, date_to in periods:
                            if date_from <= month <= date_to:
                                # i rimborsi hanno righe con il segno del cedolino
                                totals[category.id][label] += (
                                    -total if credit_note else total
                                )
            labels = [label for label, __, __ in periods]
            result[period] = {
                "labels": labels,
                # solo le categorie con importi nel periodo
                "datasets": [
                    {"label": category.name, "data": data}
                    for category in categories
                    if any(
                        data := [
                            currency.round(abs(totals[category.id][label]))
                            for label in labels
                        ]
                    )
                ],
            }
        return result

    @api.model
    def _get_dashboard_employees(self):
        employees = self.env["hr.employee"].search(
            [("company_id", "in", self.env.companies.ids)]
        )
        # _get_contracts su un recordset vuoto dà i contratti di tutti i dipendenti
        count = (
            (lambda d_from, d_to: len(employees._get_contracts(d_from, d_to)))
            if employees
            else (lambda *a: 0)
        )
        result = {}
        for period in ("monthly", "yearly"):
            periods = self._chart_periods(period)
            result[period] = {
                "labels": [label for label, __, __ in periods],
                "datasets": [
                    {
                        "label": _("Employees"),
                        "data": [
                            count(date_from, date_to)
                            for __, date_from, date_to in periods
                        ],
                    }
                ],
            }
        return result
