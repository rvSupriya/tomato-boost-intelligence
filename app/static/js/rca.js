const RCA_COLORS = {
    red: "#dc4148",
    green: "#16a34a",
    blue: "#2563eb",
    gray: "#64748b",
    grid: "#e2e8f0"
};


function rcaElement(id) {

    return document.getElementById(id);
}


function rcaNumber(value) {

    if (
        value === null ||
        value === undefined ||
        String(value).trim() === ""
    ) {
        return null;
    }

    const number = Number(value);

    return Number.isFinite(number) ? number : null;
}


function rcaMoney(value) {

    const number = rcaNumber(value);

    if (number === null) {
        return "N/A";
    }

    if (Math.abs(number) >= 100000) {

        return `₹${formatNumber(number / 100000, 2)} L`;
    }

    return formatCurrency(number);
}


function rcaStatus(message, error = false) {

    const element = rcaElement("rca-status");

    element.textContent = message;

    element.classList.toggle("error", error);
}


function renderRcaKPIs(id, items) {

    const container = rcaElement(id);

    container.replaceChildren();

    items.forEach(item => {

        const card = document.createElement("article");

        card.className = "kpi-card";

        const label = document.createElement("span");

        label.className = "kpi-label";

        label.textContent = item.label;

        const value = document.createElement("strong");

        value.className = "kpi-value";

        value.textContent = item.value;

        const detail = document.createElement("span");

        detail.className = "kpi-detail";

        detail.textContent = item.detail || "";

        card.append(label, value, detail);

        container.appendChild(card);
    });
}


async function drawRcaChart(
    id,
    traces,
    extraLayout = {}
) {

    if (typeof Plotly === "undefined") {

        rcaElement(id).textContent =
            "Chart library unavailable.";

        return;
    }

    await Plotly.react(

        id,

        traces,

        {
            autosize: true,

            height: 360,

            margin: {
                l: 75,
                r: 30,
                t: 30,
                b: 65
            },

            paper_bgcolor: "#ffffff",

            plot_bgcolor: "#ffffff",

            font: {
                family: "Segoe UI, Arial, sans-serif",
                size: 12,
                color: "#475569"
            },

            ...extraLayout
        },

        {
            responsive: true,
            displaylogo: false,
            displayModeBar: false
        }
    );
}


function renderIncidentKPIs(incident, daily) {

    const baseline = daily.filter(
        row => Number(row.dataset_week)
            === Number(incident.baseline_week)
    );

    const anomaly = daily.filter(
        row => Number(row.dataset_week)
            === Number(incident.anomaly_week)
    );

    const baselineGMV = baseline.reduce(
        (sum, row) => sum + Number(row.gmv_inr),
        0
    );

    const baselineFailures = baseline.reduce(
        (sum, row) =>
            sum + Number(row.payment_failed_orders),
        0
    );

    const anomalyFailures = anomaly.reduce(
        (sum, row) =>
            sum + Number(row.payment_failed_orders),
        0
    );

    const decline =
        incident.observed_gmv_decline_inr;

    const changePct = baselineGMV > 0
        ? -100 * decline / baselineGMV
        : null;

    renderRcaKPIs("rca-kpis", [

        {
            label: "Weekly GMV decline",
            value: rcaMoney(decline),
            detail: "Week 21 versus Week 20"
        },

        {
            label: "GMV change",
            value: formatPercent(changePct),
            detail: "Week-over-week change"
        },

        {
            label: "Additional payment failures",
            value: formatNumber(
                anomalyFailures - baselineFailures
            ),
            detail: "Across all Kolkata orders"
        },

        {
            label: "Estimated excess segment failures",
            value: formatNumber(
                incident.benchmark_excess_failures
            ),
            detail: "Relative to historical benchmark"
        }
    ]);
}


function incidentHighlight() {

    return [

        {
            type: "rect",

            xref: "x",

            yref: "paper",

            x0: "2026-08-24",

            x1: "2026-08-31",

            y0: 0,

            y1: 1,

            fillcolor: "#fee2e2",

            opacity: 0.45,

            line: {
                width: 0
            },

            layer: "below"
        }
    ];
}


async function renderAnomalyCharts(rows) {

    const sorted = rows.slice().sort(
        (a, b) => a.date_key.localeCompare(b.date_key)
    );

    const dates = sorted.map(
        row => row.date_key.slice(0, 10)
    );

    await drawRcaChart("rca-gmv-chart", [

        {
            x: dates,

            y: sorted.map(
                row => rcaNumber(row.gmv_inr)
            ),

            type: "scatter",

            mode: "lines+markers",

            name: "Daily GMV",

            line: {
                color: RCA_COLORS.blue,
                width: 2
            },

            hovertemplate:
                "%{x}<br>GMV: ₹%{y:,.0f}<extra></extra>"
        }

    ], {

        shapes: incidentHighlight(),

        xaxis: {
            type: "date"
        },

        yaxis: {
            title: "GMV (INR)",
            gridcolor: RCA_COLORS.grid
        }
    });

    await drawRcaChart("rca-failure-chart", [

        {
            x: dates,

            y: sorted.map(
                row => rcaNumber(row.payment_failure_pct)
            ),

            type: "scatter",

            mode: "lines+markers",

            name: "Payment failure rate",

            line: {
                color: RCA_COLORS.red,
                width: 2
            },

            hovertemplate:
                "%{x}<br>Failure rate: %{y:.2f}%<extra></extra>"
        }

    ], {

        shapes: incidentHighlight(),

        xaxis: {
            type: "date"
        },

        yaxis: {
            title: "Payment failure rate (%)",
            gridcolor: RCA_COLORS.grid,
            rangemode: "tozero"
        }
    });
}


async function renderDecomposition(rows) {

    const labels = {

        traffic: "Traffic",

        order_attempt_rate: "Order attempt rate",

        order_success_rate: "Order success rate",

        aov: "Average order value"
    };

    const contributions = rows.map(
        row => Number(row.contribution_inr)
    );

    await drawRcaChart("rca-waterfall-chart", [

        {
            type: "waterfall",

            orientation: "v",

            measure: [
                ...rows.map(() => "relative"),
                "total"
            ],

            x: [
                ...rows.map(
                    row => labels[row.factor] || row.factor
                ),
                "Net GMV change"
            ],

            y: [
                ...contributions,
                0
            ],

            decreasing: {
                marker: {
                    color: RCA_COLORS.red
                }
            },

            increasing: {
                marker: {
                    color: RCA_COLORS.green
                }
            },

            totals: {
                marker: {
                    color: RCA_COLORS.gray
                }
            },

            connector: {
                line: {
                    color: RCA_COLORS.gray
                }
            },

            hovertemplate:
                "%{x}<br>₹%{y:,.0f}<extra></extra>"
        }

    ], {

        yaxis: {
            title: "GMV contribution (INR)",
            gridcolor: RCA_COLORS.grid
        },

        xaxis: {
            automargin: true
        }
    });
}


function renderRcaEvidence(items) {

    const container = rcaElement("rca-evidence");

    container.replaceChildren();

    items.forEach(item => {

        const row = document.createElement("div");

        row.className = "evidence-row";

        const label = document.createElement("span");

        label.textContent = item[0];

        const value = document.createElement("strong");

        value.textContent = item[1];

        row.append(label, value);

        container.appendChild(row);
    });
}


async function renderSuspectSegment(incident) {

    const segment = incident.suspect_segment;

    rcaElement("rca-segment-name").textContent =
        Object.values(segment).join(" · ");

    renderRcaKPIs("rca-segment-kpis", [

        {
            label: "Order attempts",
            value: formatNumber(
                incident.segment_attempts
            )
        },

        {
            label: "Payment failures",
            value: formatNumber(
                incident.segment_payment_failures
            )
        },

        {
            label: "Observed failure rate",
            value: formatPercent(
                incident.observed_failure_rate_pct
            )
        },

        {
            label: "Historical benchmark",
            value: formatPercent(
                incident.benchmark_failure_rate_pct
            )
        }
    ]);

    await drawRcaChart("rca-benchmark-chart", [

        {
            type: "bar",

            x: [
                "Observed",
                "Historical benchmark"
            ],

            y: [
                incident.observed_failure_rate_pct,
                incident.benchmark_failure_rate_pct
            ],

            marker: {
                color: [
                    RCA_COLORS.red,
                    RCA_COLORS.gray
                ]
            },

            text: [
                formatPercent(
                    incident.observed_failure_rate_pct
                ),
                formatPercent(
                    incident.benchmark_failure_rate_pct
                )
            ],

            textposition: "auto",

            hovertemplate:
                "%{x}<br>%{y:.2f}%<extra></extra>"
        }

    ], {

        yaxis: {
            title: "Payment failure rate (%)",
            rangemode: "tozero",
            gridcolor: RCA_COLORS.grid
        }
    });

    renderRcaEvidence([

        [
            "Share of Kolkata payment failures",
            formatPercent(incident.failure_share_pct)
        ],

        [
            "Expected failures",
            formatNumber(
                incident.expected_failures,
                2
            )
        ],

        [
            "Estimated excess failures",
            formatNumber(
                incident.benchmark_excess_failures,
                2
            )
        ],

        [
            "Benchmark source",
            incident.benchmark_source
                .replace(/_/g, " ")
        ],

        [
            "Technical cause verified",
            incident.technical_cause_verified
                ? "Yes"
                : "No"
        ],

        [
            "Evidence status",
            "Strong observational evidence"
        ]
    ]);
}


function renderControlsTable(rows) {

    const container = rcaElement(
        "rca-controls-table"
    );

    container.replaceChildren();

    if (!rows.length) {

        container.textContent =
            "No comparison records available.";

        return;
    }

    const columns = Object.keys(rows[0]);

    const table = document.createElement("table");

    table.className = "data-table";

    const head = document.createElement("thead");

    const header = document.createElement("tr");

    columns.forEach(column => {

        const th = document.createElement("th");

        th.textContent = column.replace(/_/g, " ");

        header.appendChild(th);
    });

    head.appendChild(header);

    const body = document.createElement("tbody");

    rows.forEach(row => {

        const tr = document.createElement("tr");

        columns.forEach(column => {

            const td = document.createElement("td");

            const value = row[column];

            const number = rcaNumber(value);

            td.textContent = number !== null
                ? formatNumber(number, 2)
                : value || "N/A";

            tr.appendChild(td);
        });

        body.appendChild(tr);
    });

    table.append(head, body);

    container.appendChild(table);
}


async function renderFinancialImpact(incident) {

    const scenario =
        incident.full_recovery_benchmark_scenario;

    const fullRecoveryGMV =
        scenario.estimated_recovered_gmv_inr;

    renderRcaKPIs("rca-impact-kpis", [

        {
            label: "Observed GMV decline",
            value: rcaMoney(
                incident.observed_gmv_decline_inr
            )
        },

        {
            label: "Potential recovered orders",
            value: formatNumber(
                scenario.estimated_recovered_orders
            ),
            detail: "Full recovery scenario"
        },

        {
            label: "Potential recovered GMV",
            value: rcaMoney(fullRecoveryGMV),
            detail: "Full recovery, benchmark AOV"
        },

        {
            label: "Share of observed decline",
            value: formatPercent(
                scenario.share_of_observed_decline_pct
            ),
            detail: "Scenario-based estimate"
        }
    ]);

    const recoveryRates = [0.5, 0.75, 1];

    const values = recoveryRates.map(
        rate => rate * fullRecoveryGMV
    );

    await drawRcaChart("rca-impact-chart", [

        {
            type: "bar",

            x: [
                "50% recovery",
                "75% recovery",
                "100% recovery"
            ],

            y: values,

            marker: {
                color: [
                    "#94a3b8",
                    "#64748b",
                    "#2563eb"
                ]
            },

            text: values.map(
                value => rcaMoney(value)
            ),

            textposition: "auto",

            hovertemplate:
                "%{x}<br>Potential GMV: ₹%{y:,.0f}<extra></extra>"
        }

    ], {

        yaxis: {
            title: "Potential recovered GMV (INR)",
            rangemode: "tozero",
            gridcolor: RCA_COLORS.grid
        }
    });
}


function renderLimitations(incident) {

    const container = rcaElement("rca-limitations");

    container.replaceChildren();

    const limitations = Array.isArray(
        incident.limitations
    )
        ? incident.limitations
        : [incident.limitations];

    limitations.filter(Boolean).forEach(item => {

        const paragraph = document.createElement("p");

        paragraph.textContent = item;

        container.appendChild(paragraph);
    });
}


async function loadRcaDashboard() {

    try {

        const data = await fetchJSON(
            "/api/rca/incident"
        );

        const incident = data.incident;

        renderIncidentKPIs(
            incident,
            data.daily_metrics
        );

        await renderAnomalyCharts(
            data.daily_metrics
        );

        await renderDecomposition(
            data.decomposition
        );

        await renderSuspectSegment(
            incident
        );

        renderControlsTable(
            data.payment_controls
        );

        await renderFinancialImpact(
            incident
        );

        renderLimitations(
            incident
        );

        rcaStatus(
            "Investigation results loaded successfully."
        );

    } catch (error) {

        rcaStatus(error.message, true);
    }
}


document.addEventListener(
    "DOMContentLoaded",
    loadRcaDashboard
);