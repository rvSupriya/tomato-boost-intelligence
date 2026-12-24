const ADS_COLORS = {
    primary: "#dc4148",
    secondary: "#64748b",
    blue: "#2563eb",
    warning: "#d97706",
    grid: "#e2e8f0"
};

let filterOptions = null;


function adsElement(id) {
    return document.getElementById(id);
}


function compactINR(value) {

    if (value === null || value === undefined) {
        return "N/A";
    }

    if (Math.abs(value) >= 10000000) {
        return `₹${formatNumber(value / 10000000, 2)} Cr`;
    }

    if (Math.abs(value) >= 100000) {
        return `₹${formatNumber(value / 100000, 2)} L`;
    }

    return formatCurrency(value);
}


function setDashboardStatus(id, message, error = false) {

    const element = adsElement(id);

    element.textContent = message;

    element.classList.toggle("error", error);
}


function renderKPIs(containerId, items) {

    const container = adsElement(containerId);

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


function populateSelect(id, values, defaultLabel) {

    const select = adsElement(id);

    select.replaceChildren();

    select.add(new Option(defaultLabel, ""));

    values.forEach(value => {
        select.add(new Option(value, value));
    });
}


async function initializeFilters() {

    filterOptions = await fetchJSON(
        "/api/filters/options"
    );

    populateSelect(
        "city",
        filterOptions.cities,
        "All cities"
    );

    populateSelect(
        "cuisine",
        filterOptions.cuisines,
        "All cuisines"
    );

    populateSelect(
        "objective",
        filterOptions.objectives,
        "All objectives"
    );

    ["start-date", "end-date"].forEach(id => {

        adsElement(id).min = filterOptions.min_date;

        adsElement(id).max = filterOptions.max_date;
    });

    resetFilterValues();
}


function resetFilterValues() {

    adsElement("start-date").value = filterOptions.min_date;

    adsElement("end-date").value = filterOptions.max_date;

    ["city", "cuisine", "objective"].forEach(id => {
        adsElement(id).value = "";
    });
}


function getFilterParams() {

    const params = new URLSearchParams();

    params.set(
        "start_date",
        adsElement("start-date").value
    );

    params.set(
        "end_date",
        adsElement("end-date").value
    );

    ["city", "cuisine", "objective"].forEach(id => {

        const value = adsElement(id).value;

        if (value) {
            params.set(id, value);
        }
    });

    return params;
}


function renderOverview(result) {

    const m = result.metrics;

    const f = result.filters;

    renderKPIs("ads-kpis", [

        {
            label: "Total GMV",
            value: compactINR(m.total_gmv_inr),
            detail: "Delivered order value"
        },

        {
            label: "Eligible ad spend",
            value: compactINR(m.eligible_spend_inr),
            detail: `${formatNumber(m.spending_advertisers)} spending advertisers`
        },

        {
            label: "Attributed GMV",
            value: compactINR(m.attributed_gmv_inr),
            detail: "24-hour last-click attribution"
        },

        {
            label: "Conventional ROAS",
            value: formatROAS(m.conventional_roas),
            detail: "Attributed GMV / eligible spend"
        },

        {
            label: "Delivered orders",
            value: formatNumber(m.delivered_orders),
            detail: "All matching restaurants"
        },

        {
            label: "Attributed orders",
            value: formatNumber(m.attributed_orders),
            detail: "Matched delivered orders"
        },

        {
            label: "Click-through rate",
            value: formatPercent(m.ctr_pct),
            detail: `${formatNumber(m.eligible_impressions)} impressions`
        },

        {
            label: "Click conversion",
            value: formatPercent(m.click_conversion_pct),
            detail: `${formatNumber(m.converted_clicks)} converted clicks`
        }
    ]);

    adsElement("selected-scope").textContent = [
        f.city || "All cities",
        f.cuisine || "All cuisines",
        f.objective || "All objectives",
        `${f.start_date} to ${f.end_date}`
    ].join(" · ");
}


function chartLayout(extra = {}) {

    return {
        autosize: true,
        height: 340,
        margin: {
            l: 65,
            r: 20,
            t: 25,
            b: 55
        },
        paper_bgcolor: "#ffffff",
        plot_bgcolor: "#ffffff",
        font: {
            family: "Segoe UI, Arial, sans-serif",
            size: 12,
            color: "#475569"
        },
        legend: {
            orientation: "h",
            y: 1.15
        },
        ...extra
    };
}


async function drawChart(id, traces, layout = {}) {

    if (typeof Plotly === "undefined") {

        adsElement(id).textContent =
            "Chart library unavailable. Check internet connectivity.";

        return;
    }

    await Plotly.react(
        id,
        traces,
        chartLayout(layout),
        {
            responsive: true,
            displaylogo: false,
            displayModeBar: false
        }
    );
}


async function renderDailyCharts(rows) {

    const dates = rows.map(row => row.group);

    await drawChart("daily-value-chart", [

        {
            x: dates,
            y: rows.map(row => row.attributed_gmv_inr),
            name: "Attributed GMV",
            type: "scatter",
            mode: "lines",
            line: {
                color: ADS_COLORS.primary,
                width: 2
            },
            hovertemplate: "%{x}<br>GMV: ₹%{y:,.0f}<extra></extra>"
        },

        {
            x: dates,
            y: rows.map(row => row.eligible_spend_inr),
            name: "Ad spend",
            type: "scatter",
            mode: "lines",
            line: {
                color: ADS_COLORS.secondary,
                width: 2
            },
            hovertemplate: "%{x}<br>Spend: ₹%{y:,.0f}<extra></extra>"
        }

    ], {
        yaxis: {
            title: "INR",
            gridcolor: ADS_COLORS.grid
        },
        xaxis: {
            type: "date"
        },
        hovermode: "x unified"
    });

    await drawChart("daily-roas-chart", [

        {
            x: dates,
            y: rows.map(row => row.conventional_roas),
            name: "Conventional ROAS",
            type: "scatter",
            mode: "lines",
            connectgaps: false,
            line: {
                color: ADS_COLORS.blue,
                width: 2
            },
            hovertemplate: "%{x}<br>ROAS: %{y:.2f}x<extra></extra>"
        }

    ], {
        yaxis: {
            title: "ROAS (x)",
            gridcolor: ADS_COLORS.grid
        },
        xaxis: {
            type: "date"
        }
    });
}


async function renderSegmentChart(
    id,
    rows,
    metric,
    suffix,
    color
) {

    const sorted = rows
        .filter(row => row[metric] !== null)
        .slice()
        .sort((a, b) => a[metric] - b[metric]);

    await drawChart(id, [

        {
            x: sorted.map(row => row[metric]),
            y: sorted.map(row => row.group),
            type: "bar",
            orientation: "h",
            marker: {
                color: color
            },
            hovertemplate:
                "%{y}<br>%{x:.2f}" + suffix + "<extra></extra>"
        }

    ], {
        height: Math.max(340, sorted.length * 32 + 70),
        margin: {
            l: 110,
            r: 25,
            t: 15,
            b: 45
        },
        xaxis: {
            ticksuffix: suffix,
            gridcolor: ADS_COLORS.grid,
            rangemode: "tozero"
        },
        yaxis: {
            automargin: true
        }
    });
}


function renderCityTable(rows) {

    const body = adsElement("city-table");

    body.replaceChildren();

    const sorted = rows.slice().sort(
        (a, b) => b.eligible_spend_inr - a.eligible_spend_inr
    );

    sorted.forEach(row => {

        const tr = document.createElement("tr");

        const values = [
            row.group,
            formatCurrency(row.eligible_spend_inr),
            formatCurrency(row.attributed_gmv_inr),
            formatNumber(row.attributed_orders),
            formatPercent(row.ctr_pct),
            formatROAS(row.conventional_roas)
        ];

        values.forEach(value => {

            const td = document.createElement("td");

            td.textContent = value;

            tr.appendChild(td);
        });

        body.appendChild(tr);
    });
}


async function loadAdsDashboard() {

    const applyButton = adsElement("apply-filters");
    const resetButton = adsElement("reset-filters");

    applyButton.disabled = true;
    resetButton.disabled = true;

    setDashboardStatus(
        "ads-status",
        "Loading selected advertising data..."
    );

    try {

        const params = getFilterParams();

        if (
            params.get("start_date")
            > params.get("end_date")
        ) {
            throw new Error(
                "Start date cannot be after end date."
            );
        }

        const breakdownURL = group => {

            const query = new URLSearchParams(params);

            query.set("group_by", group);

            return `/api/ads/breakdown?${query}`;
        };

        const [
            overview,
            daily,
            cities,
            cuisines
        ] = await Promise.all([

            fetchJSON(`/api/ads/overview?${params}`),

            fetchJSON(breakdownURL("date")),

            fetchJSON(breakdownURL("city")),

            fetchJSON(breakdownURL("cuisine"))
        ]);

        renderOverview(overview);

        renderCityTable(cities.data);

        await renderDailyCharts(daily.data);

        await renderSegmentChart(
            "city-roas-chart",
            cities.data,
            "conventional_roas",
            "x",
            ADS_COLORS.primary
        );

        await renderSegmentChart(
            "cuisine-chart",
            cuisines.data,
            "click_conversion_pct",
            "%",
            ADS_COLORS.blue
        );

        setDashboardStatus(
            "ads-status",
            "Showing results for the applied filters."
        );

    } catch (error) {

        setDashboardStatus(
            "ads-status",
            error.message + " Previous results may still be displayed.",
            true
        );

    } finally {

        applyButton.disabled = false;
        resetButton.disabled = false;
    }
}


function renderEvidence(items) {

    const container = adsElement("causal-evidence");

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


async function loadIncrementality() {

    try {

        const response = await fetchJSON(
            "/api/ads/incrementality"
        );

        const s = response.results;

        const advertising = s.advertising;

        const orders = s.outcomes.delivered_orders;

        const gmv = s.outcomes.gmv_inr;

        const robustness = s.robustness;

        renderKPIs("causal-kpis", [

            {
                label: "Estimated incremental orders",
                value: formatNumber(orders.incremental_total),
                detail: "Provisional city-level estimate"
            },

            {
                label: "Estimated incremental GMV",
                value: compactINR(gmv.incremental_total),
                detail: "Model M3"
            },

            {
                label: "Study-period attributed ROAS",
                value: formatROAS(advertising.conventional_roas),
                detail: "Same treated cities and click period"
            },

            {
                label: "Estimated incremental ROAS",
                value: formatROAS(advertising.incremental_roas),
                detail: "Assumption-dependent estimate"
            }
        ]);

        await drawChart("incrementality-chart", [

            {
                x: [
                    "Attributed",
                    "Incremental M3",
                    "Trend-adjusted"
                ],

                y: [
                    advertising.conventional_roas,
                    advertising.incremental_roas,
                    robustness.trend_adjusted_incremental_roas
                ],

                type: "bar",

                marker: {
                    color: [
                        ADS_COLORS.secondary,
                        ADS_COLORS.primary,
                        ADS_COLORS.warning
                    ]
                },

                error_y: {
                    type: "data",
                    symmetric: false,

                    array: [
                        0,
                        advertising.iroas_ci_upper
                        - advertising.incremental_roas,
                        0
                    ],

                    arrayminus: [
                        0,
                        advertising.incremental_roas
                        - advertising.iroas_ci_lower,
                        0
                    ],

                    visible: true
                },

                hovertemplate: "%{x}<br>%{y:.2f}x<extra></extra>"
            }

        ], {
            yaxis: {
                title: "ROAS (x)",
                gridcolor: ADS_COLORS.grid
            },
            xaxis: {
                automargin: true
            }
        });

        renderEvidence([

            [
                "Study period",
                `${s.period_start} to ${s.period_end}`
            ],

            [
                "Treated cities",
                s.treated_cities.join(", ")
            ],

            [
                "Incremental ROAS 95% CI",
                `${formatROAS(advertising.iroas_ci_lower)} to ${formatROAS(advertising.iroas_ci_upper)}`
            ],

            [
                "GMV wild-bootstrap p-value",
                formatNumber(gmv.wild_bootstrap_p_value, 4)
            ],

            [
                "Joint pre-trend test",
                "Rejected for orders and GMV"
            ],

            [
                "Trend-adjusted incremental GMV",
                compactINR(
                    robustness.trend_adjusted_incremental_gmv
                )
            ],

            [
                "Evidence status",
                "Provisional; assumption-dependent"
            ]
        ]);

        setDashboardStatus(
            "causal-status",
            "Fixed study results. Error bar shows the M3 95% confidence interval only."
        );

    } catch (error) {

        setDashboardStatus(
            "causal-status",
            error.message,
            true
        );
    }
}


document.addEventListener("DOMContentLoaded", async () => {

    try {

        await initializeFilters();

        adsElement("ads-filters").addEventListener(
            "submit",
            event => {

                event.preventDefault();

                loadAdsDashboard();
            }
        );

        adsElement("reset-filters").addEventListener(
            "click",
            () => {

                resetFilterValues();

                loadAdsDashboard();
            }
        );

        await Promise.all([
            loadAdsDashboard(),
            loadIncrementality()
        ]);

    } catch (error) {

        setDashboardStatus(
            "ads-status",
            error.message,
            true
        );
    }
});