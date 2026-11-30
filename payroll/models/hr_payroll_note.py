# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import fields, models


class HrPayrollNote(models.Model):
    """Nota della bacheca paghe: una scheda per nota, condivisa nell'azienda."""

    _name = "hr.payroll.note"
    _description = "Payroll Dashboard Note"
    _order = "sequence, id"

    name = fields.Char(required=True, default=lambda self: self.env._("Note"))
    note = fields.Html(sanitize_style=True)
    sequence = fields.Integer(default=10)
    company_id = fields.Many2one(
        "res.company", required=True, default=lambda self: self.env.company
    )
