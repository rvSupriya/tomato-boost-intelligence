const RESTAURANT_COLORS = {
    primary: "#dc4148",
    secondary: "#64748b",
    blue: "#2563eb",
    green: "#16a34a",
    warning: "#d97706",
    grid: "#e2e8f0"
};

const DEFAULT_RESTAURANT = "RCHE093";

let restaurantOptions = null;
let restaurantDates = null;


function restaurantElement(id) {

    return document.getElementById(id);
}


function restaurantStatus(message, error = false) {

    const element = restaurantElement(
        "restaurant-status"
    );

    element.textContent = message;

    element.classList.toggle("error", error);
}


function restaurantCompactINR(value) {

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


function renderRestaurantKPIs(containerId, items) {

    const container = restaurantElement(containerId);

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


async function initializeRestaurantFilters() {

    const [options, dates] = await Promise.all([

        fetchJSON("/api/restaurants/options"),

        fetchJSON("/api/filters/options")
    ]);

    restaurantOptions = options.data;

    restaurantDates = dates;

    const select = restaurantElement("restaurant-id");

    select.replaceChildren();

    const cityGroups = new Map();

    restaurantOptions.forEach(restaurant => {

        if (!cityGroups.has(restaurant.city)) {

            const group = document.createElement("optgroup");

            group.label = restaurant.city;

            cityGroups.set(restaurant.city, group);

            select.appendChild(group);
        }

        const label =
            `${restaurant.restaurant_name} (${restaurant.restaurant_id})`;

        cityGroups.get(restaurant.city).appendChild(
            new Option(label, restaurant.restaurant_id)
        );
    });

    ["start-date", "end-date"].forEach(id => {

        restaurantElement(id).min = dates.min_date;

        restaurantElement(id).max = dates.max_date;
    });

    resetRestaurantFilters();
}


function resetRestaurantFilters() {

    const exists = restaurantOptions.some(
        item => item.restaurant_id === DEFAULT_RESTAURANT
    );

    restaurantElement("restaurant-id").value = exists
        ? DEFAULT_RESTAURANT
        : restaurantOptions[0]?.restaurant_id || "";

    restaurantElement("start-date").value =
        restaurantDates.min_date;

    restaurantElement("end-date").value =
        restaurantDates.max_date;
}


function renderRestaurantProfile(result) {

    const r = result.restaurant;

    restaurantElement("restaurant-name").textContent =
        r.restaurant_name;

    restaurantElement("restaurant-profile").textContent = [
        r.restaurant_id,
        r.city,
        r.cuisine,
        `Rating: ${formatNumber(r.rating, 1)}`
    ].join(" · ");

    const container = restaurantElement(
        "restaurant-activity"
    );

    container.replaceChildren();

    const details = [
        `Average item price: ${formatCurrency(r.avg_item_price_inr)}`,
        `Onboarded: ${r.onboarded_date}`,
        `Onboarded days: ${result.activity.onboarded_days}`,
        `Advertising days: ${result.activity.advertising_days}`
    ];

    details.forEach(value => {

        const tag = document.createElement("span");

        tag.className = "profile-tag";

        tag.textContent = value;

        container.appendChild(tag);
    });

    restaurantElement("restaurant-period").textContent =
        `${result.period.start_date} to ${result.period.end_date}`;
}


function renderRestaurantOverview(result) {

    const s = result.sales;

    const a = result.advertising;

    renderRestaurantProfile(result);

    renderRestaurantKPIs("restaurant-kpis", [

        {
            label: "Total GMV",
            value: restaurantCompactINR(s.gmv_inr),
            detail: "Delivered order value"
        },

        {
            label: "Eligible ad spend",
            value: restaurantCompactINR(a.eligible_spend_inr),
            detail: "Eligible advertising activity"
        },

        {
            label: "Delivered orders",
            value: formatNumber(s.delivered_orders),
            detail: `${formatNumber(s.total_orders)} total attempts`
        },

        {
            label: "Conventional ROAS",
            value: formatROAS(a.conventional_roas),
            detail: "Attributed GMV / eligible spend"
        },

        {
            label: "Attributed GMV",
            value: restaurantCompactINR(a.attributed_gmv_inr),
            detail: `${formatNumber(a.attributed_orders)} attributed orders`
        },

        {
            label: "Average order value",
            value: formatCurrency(s.aov_inr, 2),
            detail: "GMV / delivered orders"
        },

        {
            label: "Order success",
            value: formatPercent(s.order_success_pct),
            detail: "Delivered orders / total attempts"
        },

        {
            label: "Click conversion",
            value: formatPercent(a.click_conversion_pct),
            detail: `${formatNumber(a.converted_clicks)} converted clicks`
        }
    ]);
}


async function drawRestaurantChart(
    id,
    traces,
    extraLayout = {}
) {

    if (typeof Plotly === "undefined") {

        restaurantElement(id).textContent =
            "Chart library unavailable. Check internet connectivity.";

        return;
    }

    await Plotly.react(

        id,

        traces,

        {
            autosize: true,
            height: 340,

            margin: {
                l: 65,
                r: 25,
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

            ...extraLayout
        },

        {
            responsive: true,
            displaylogo: false,
            displayModeBar: false
        }
    );
}


async function renderRestaurantTrends(rows) {

    const dates = rows.map(row => row.date);

    await drawRestaurantChart("restaurant-gmv-chart", [

        {
            x: dates,

            y: rows.map(row => row.sales.gmv_inr),

            type: "scatter",
            mode: "lines",
            name: "Restaurant GMV",

            line: {
                color: RESTAURANT_COLORS.primary,
                width: 2
            },

            hovertemplate:
                "%{x}<br>GMV: ₹%{y:,.0f}<extra></extra>"
        }

    ], {

        xaxis: {
            type: "date"
        },

        yaxis: {
            title: "INR",
            gridcolor: RESTAURANT_COLORS.grid
        }
    });


    await drawRestaurantChart("restaurant-ads-chart", [

        {
            x: dates,

            y: rows.map(
                row => row.advertising.attributed_gmv_inr
            ),

            type: "scatter",
            mode: "lines",
            name: "Attributed GMV",

            line: {
                color: RESTAURANT_COLORS.primary,
                width: 2
            }
        },

        {
            x: dates,

            y: rows.map(
                row => row.advertising.eligible_spend_inr
            ),

            type: "scatter",
            mode: "lines",
            name: "Eligible ad spend",

            line: {
                color: RESTAURANT_COLORS.secondary,
                width: 2
            }
        }

    ], {

        xaxis: {
            type: "date"
        },

        yaxis: {
            title: "INR",
            gridcolor: RESTAURANT_COLORS.grid
        },

        hovermode: "x unified"
    });
}


async function renderOrderOutcomes(sales) {

    if (sales.total_orders === 0) {

        restaurantElement(
            "order-outcomes-chart"
        ).textContent = "No orders in the selected period.";

        return;
    }

    await drawRestaurantChart("order-outcomes-chart", [

        {
            type: "pie",

            hole: 0.62,

            labels: [
                "Delivered",
                "Cancelled",
                "Payment failed"
            ],

            values: [
                sales.delivered_orders,
                sales.cancelled_orders,
                sales.payment_failed_orders
            ],

            marker: {
                colors: [
                    RESTAURANT_COLORS.green,
                    RESTAURANT_COLORS.warning,
                    RESTAURANT_COLORS.primary
                ]
            },

            textinfo: "percent",

            hovertemplate:
                "%{label}<br>%{value:,} orders<br>%{percent}<extra></extra>"
        }

    ], {

        margin: {
            l: 20,
            r: 20,
            t: 25,
            b: 40
        },

        legend: {
            orientation: "h",
            y: -0.1
        },

        annotations: [
            {
                text: `${formatNumber(sales.total_orders)}<br>Orders`,
                showarrow: false,
                font: {
                    size: 16
                }
            }
        ]
    });
}


async function renderAdvertisingFunnel(advertising) {

    if (advertising.eligible_impressions === 0
        && advertising.eligible_clicks === 0) {

        restaurantElement(
            "restaurant-funnel-chart"
        ).textContent =
            "No eligible advertising activity in this period.";

        return;
    }

    await drawRestaurantChart("restaurant-funnel-chart", [

        {
            type: "bar",
            orientation: "h",

            y: [
                "Impressions",
                "Clicks",
                "Converted clicks"
            ],

            x: [
                advertising.eligible_impressions,
                advertising.eligible_clicks,
                advertising.converted_clicks
            ],

            marker: {
                color: [
                    "#fca5a5",
                    "#ef4444",
                    "#b91c1c"
                ]
            },

            text: [
                formatNumber(advertising.eligible_impressions),
                formatNumber(advertising.eligible_clicks),
                formatNumber(advertising.converted_clicks)
            ],

            textposition: "auto",

            hovertemplate:
                "%{y}<br>%{x:,}<extra></extra>"
        }

    ], {

        margin: {
            l: 120,
            r: 30,
            t: 25,
            b: 50
        },

        xaxis: {
            rangemode: "tozero",
            gridcolor: RESTAURANT_COLORS.grid
        },

        yaxis: {
            autorange: "reversed",
            automargin: true
        }
    });
}


async function renderPeerComparison(peers, overview) {

    const p = peers.peer_metrics;

    const c = peers.comparison;

    restaurantElement("peer-description").textContent =
        `${peers.peer_count} other onboarded restaurants in ` +
        `${peers.peer_definition.city}, ` +
        `${peers.peer_definition.cuisine}.`;

    renderRestaurantKPIs("peer-kpis", [

        {
            label: "Comparable restaurants",
            value: formatNumber(peers.peer_count),
            detail: "Excludes selected restaurant"
        },

        {
            label: "Your daily GMV",
            value: formatCurrency(c.restaurant_daily_gmv_inr, 2),
            detail: "GMV per onboarded day"
        },

        {
            label: "Peer daily GMV",
            value: formatCurrency(c.peer_daily_gmv_inr, 2),
            detail: "Average restaurant-level daily GMV"
        },

        {
            label: "Daily GMV difference",
            value: formatPercent(c.daily_gmv_difference_pct),
            detail: "Relative to peer average"
        }
    ]);

    await drawRestaurantChart("peer-gmv-chart", [

        {
            type: "bar",

            x: [
                "Your restaurant",
                "Peer average"
            ],

            y: [
                c.restaurant_daily_gmv_inr,
                c.peer_daily_gmv_inr
            ],

            marker: {
                color: [
                    RESTAURANT_COLORS.primary,
                    RESTAURANT_COLORS.secondary
                ]
            },

            text: [
                formatCurrency(c.restaurant_daily_gmv_inr),
                formatCurrency(c.peer_daily_gmv_inr)
            ],

            textposition: "auto",

            hovertemplate:
                "%{x}<br>₹%{y:,.2f}<extra></extra>"
        }

    ], {

        yaxis: {
            title: "Daily GMV (INR)",
            rangemode: "tozero",
            gridcolor: RESTAURANT_COLORS.grid
        }
    });

    await drawRestaurantChart("peer-roas-chart", [

        {
            type: "bar",

            x: [
                "Your restaurant",
                "Advertising peers"
            ],

            y: [
                overview.advertising.conventional_roas,
                p.pooled_conventional_roas
            ],

            marker: {
                color: [
                    RESTAURANT_COLORS.primary,
                    RESTAURANT_COLORS.secondary
                ]
            },

            text: [
                formatROAS(
                    overview.advertising.conventional_roas
                ),
                formatROAS(p.pooled_conventional_roas)
            ],

            textposition: "auto",

            hovertemplate:
                "%{x}<br>%{y:.2f}x<extra></extra>"
        }

    ], {

        yaxis: {
            title: "Conventional ROAS (x)",
            rangemode: "tozero",
            gridcolor: RESTAURANT_COLORS.grid
        }
    });
}


function clearRestaurantCharts() {

    [
        "restaurant-gmv-chart",
        "restaurant-ads-chart",
        "order-outcomes-chart",
        "restaurant-funnel-chart",
        "peer-gmv-chart",
        "peer-roas-chart"
    ].forEach(id => {

        const element = restaurantElement(id);

        if (typeof Plotly !== "undefined") {
            Plotly.purge(element);
        }

        element.replaceChildren();
    });
}


async function loadRestaurantDashboard() {

    const apply = restaurantElement("apply-filters");

    const reset = restaurantElement("reset-filters");

    apply.disabled = true;

    reset.disabled = true;

    restaurantStatus("Loading restaurant performance...");

    try {

        const restaurantId =
            restaurantElement("restaurant-id").value;

        const start =
            restaurantElement("start-date").value;

        const end =
            restaurantElement("end-date").value;

        if (!restaurantId || !start || !end) {

            throw new Error(
                "Select a restaurant and valid dates."
            );
        }

        if (start > end) {

            throw new Error(
                "Start date cannot be after end date."
            );
        }

        const params = new URLSearchParams({
            start_date: start,
            end_date: end
        });

        const base =
            `/api/restaurants/${encodeURIComponent(restaurantId)}`;

        const [overview, trends, peers] = await Promise.all([

            fetchJSON(`${base}/overview?${params}`),

            fetchJSON(`${base}/trends?${params}`),

            fetchJSON(`${base}/peers?${params}`)
        ]);

        clearRestaurantCharts();

        renderRestaurantOverview(overview);

        await renderRestaurantTrends(trends.data);

        await renderOrderOutcomes(overview.sales);

        await renderAdvertisingFunnel(overview.advertising);

        await renderPeerComparison(peers, overview);

        restaurantStatus(
            "Showing results for the selected restaurant and dates."
        );

    } catch (error) {

        restaurantStatus(
            error.message + " Previous results may still be displayed.",
            true
        );

    } finally {

        apply.disabled = false;

        reset.disabled = false;
    }
}


document.addEventListener("DOMContentLoaded", async () => {

    try {

        await initializeRestaurantFilters();

        restaurantElement(
            "restaurant-filters"
        ).addEventListener("submit", event => {

            event.preventDefault();

            loadRestaurantDashboard();
        });

        restaurantElement(
            "reset-filters"
        ).addEventListener("click", () => {

            resetRestaurantFilters();

            loadRestaurantDashboard();
        });

        await loadRestaurantDashboard();

    } catch (error) {

        restaurantStatus(error.message, true);
    }
});