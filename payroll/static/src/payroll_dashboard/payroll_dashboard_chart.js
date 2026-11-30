import {loadBundle} from "@web/core/assets";
import {cookie} from "@web/core/browser/cookie";
import {getColor, getCustomColor} from "@web/core/colors/colors";
import {_t} from "@web/core/l10n/translation";
import {formatFloat} from "@web/views/fields/formatters";
import {
    Component,
    onWillStart,
    onWillUnmount,
    useEffect,
    useRef,
    useState,
} from "@odoo/owl";

/**
 * Grafico a barre della bacheca con l'interruttore Annualmente / Mensile.
 * ``data`` = ``{monthly: {labels, datasets}, yearly: {labels, datasets}}``.
 */
export class PayrollDashboardChart extends Component {
    static template = "payroll.PayrollDashboardChart";
    static props = {
        title: String,
        data: Object,
        stacked: {type: Boolean, optional: true},
        currency: {type: Object, optional: true},
    };

    setup() {
        this.state = useState({period: "monthly"});
        this.canvasRef = useRef("canvas");
        this.chart = null;
        onWillStart(() => loadBundle("web.chartjs_lib"));
        useEffect(
            () => this.renderChart(),
            () => [this.props.data, this.state.period]
        );
        onWillUnmount(() => this.chart?.destroy());
    }

    get periodData() {
        return this.props.data[this.state.period];
    }

    get isEmpty() {
        return !this.periodData.datasets.some((ds) => ds.data.some((value) => value));
    }

    togglePeriod() {
        this.state.period = this.state.period === "monthly" ? "yearly" : "monthly";
    }

    formatValue(value) {
        const amount = formatFloat(value, {digits: [false, 0]});
        const currency = this.props.currency;
        if (!currency) {
            return amount;
        }
        return currency.position === "before"
            ? `${currency.symbol}\u00a0${amount}`
            : `${amount}\u00a0${currency.symbol}`;
    }

    renderChart() {
        this.chart?.destroy();
        const colorScheme = cookie.get("color_scheme");
        const {labels, datasets} = this.periodData;
        const empty = this.isEmpty;
        const noDataColor = getCustomColor(colorScheme, "#e7e7e7", "#3C3E4B");
        const chartDatasets = empty
            ? [
                  {
                      label: _t("Sample data"),
                      data: labels.map(() => 1),
                      backgroundColor: noDataColor,
                  },
              ]
            : datasets.map((ds, index) => ({
                  label: ds.label,
                  data: ds.data,
                  backgroundColor: getColor(index, colorScheme, datasets.length),
                  borderRadius: 2,
              }));
        const gridColor = getCustomColor(
            colorScheme,
            "rgba(0,0,0,.1)",
            "rgba(255,255,255,.15)"
        );
        const labelColor = getCustomColor(colorScheme, "#111827", "#E4E4E4");
        this.chart = new Chart(this.canvasRef.el, {
            type: "bar",
            data: {labels, datasets: chartDatasets},
            options: {
                maintainAspectRatio: false,
                animation: false,
                scales: {
                    x: {
                        stacked: this.props.stacked,
                        grid: {display: false},
                        ticks: {color: labelColor},
                    },
                    y: {
                        stacked: this.props.stacked,
                        display: !empty,
                        beginAtZero: true,
                        grid: {color: gridColor},
                        ticks: {
                            color: labelColor,
                            precision: 0,
                            callback: (value) => this.formatValue(value),
                        },
                    },
                },
                plugins: {
                    legend: {
                        display: !empty && datasets.length > 1,
                        position: "bottom",
                        labels: {color: labelColor, boxWidth: 12},
                    },
                    tooltip: {
                        enabled: !empty,
                        callbacks: {
                            label: (ctx) =>
                                `${ctx.dataset.label}: ${this.formatValue(ctx.parsed.y)}`,
                        },
                    },
                },
            },
        });
    }
}
