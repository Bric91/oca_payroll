import {_t} from "@web/core/l10n/translation";
import {registry} from "@web/core/registry";
import {useService} from "@web/core/utils/hooks";
import {standardActionServiceProps} from "@web/webclient/actions/action_service";
import {Component, onWillStart, useState} from "@odoo/owl";
import {PayrollDashboardChart} from "./payroll_dashboard_chart";
import {PayrollDashboardNotes} from "./payroll_dashboard_notes";

/** Bacheca paghe (azione client ``payroll_dashboard``): avvisi, batch, grafici e note. */
export class PayrollDashboard extends Component {
    static template = "payroll.PayrollDashboard";
    static components = {PayrollDashboardChart, PayrollDashboardNotes};
    static props = {...standardActionServiceProps};

    setup() {
        this.orm = useService("orm");
        this.actionService = useService("action");
        this.state = useState({data: {}});
        onWillStart(() => this.loadData());
    }

    async loadData() {
        this.state.data = await this.orm.call(
            "hr.payroll.dashboard",
            "get_dashboard_data",
            []
        );
    }

    get employerCostTitle() {
        return _t("Employer Cost");
    }

    get employeesTitle() {
        return _t("Employee Trend");
    }

    openWarning(warning) {
        this.actionService.doAction(warning.action);
    }

    openBatch(batch) {
        this.actionService.doAction({
            type: "ir.actions.act_window",
            res_model: "hr.payslip.run",
            res_id: batch.id,
            views: [[false, "form"]],
        });
    }

    openAllBatches() {
        this.actionService.doAction("payroll.hr_payslip_run_action");
    }

    batchBadgeClass(batch) {
        return batch.state === "close" ? "text-bg-success" : "text-bg-info";
    }
}

registry.category("actions").add("payroll_dashboard", PayrollDashboard);
