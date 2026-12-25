/* General incident monitor. All business calculations live in the API. */
const incidentState = { data: null, page: 0, pageSize: 12, detailRequest: 0 };
const el = id => document.getElementById(id);
const severityLabel = { high: "High", watch: "Watch", clear: "No alert", not_comparable: "Not comparable", not_evaluated: "Not evaluated" };
const factorLabel = { traffic: "Traffic", order_attempt_rate: "Order-attempt rate", order_success_rate: "Order-success rate", aov: "Average order value" };
const asNumber = value => value === null || value === undefined || value === "" || !Number.isFinite(Number(value)) ? null : Number(value);
const money = value => {
    const n = asNumber(value);
    return n === null ? "N/A" : Math.abs(n) >= 100000 ? "₹" + formatNumber(n / 100000, 2) + " L" : formatCurrency(n);
};
function signed(value, unit = "%") {
    if (asNumber(value) === null) return "N/A";
    return (value > 0 ? "+" : "") + formatNumber(value, 2) + unit;
}
function node(tag, text, className) {
    const result = document.createElement(tag);
    if (text !== undefined) result.textContent = String(text);
    if (className) result.className = className;
    return result;
}
function status(id, message, error = false) {
    el(id).textContent = message;
    el(id).classList.toggle("error", error);
}
function badge(value) {
    return node("span", severityLabel[value] || value, "incident-badge " + value);
}
function options(select, items, allLabel) {
    const previous = select.value;
    select.replaceChildren();
    if (allLabel) {
        const option = node("option", allLabel);
        option.value = "";
        select.appendChild(option);
    }
    items.forEach(item => {
        const option = node("option", item.label);
        option.value = item.value;
        select.appendChild(option);
    });
    if ([...select.options].some(option => option.value === previous)) select.value = previous;
}
function kpis(id, items) {
    el(id).replaceChildren(...items.map(item => {
        const card = node("article", undefined, "kpi-card");
        card.append(node("span", item[0], "kpi-label"), node("strong", item[1], "kpi-value"));
        if (item[2]) card.append(node("span", item[2], "kpi-detail"));
        return card;
    }));
}
function table(id, columns, records, empty = "No matching records.") {
    const container = el(id);
    container.replaceChildren();
    if (!records.length) {
        container.append(node("p", empty, "small-note"));
        return;
    }
    const result = node("table", undefined, "data-table");
    const head = node("thead"), header = node("tr");
    columns.forEach(column => {
        const th = node("th", column.label, column.text ? "incident-text" : "");
        th.scope = "col";
        header.append(th);
    });
    head.append(header);
    const body = node("tbody");
    records.forEach(record => {
        const tr = node("tr");
        columns.forEach(column => {
            const td = node("td", undefined, column.text ? "incident-text" : "");
            const value = column.render(record);
            if (value instanceof Node) td.append(value);
            else td.textContent = value === null || value === undefined ? "N/A" : String(value);
            tr.append(td);
        });
        body.append(tr);
    });
    result.append(head, body);
    container.append(result);
}
function column(label, render, text = false) { return { label, render, text }; }
function weekLabel(row) { return "W" + row.dataset_week + " · " + row.week_start_date; }

function renderFilters(data) {
    const cities = [...new Set(data.coverage.map(row => row.city))].sort().map(city => ({ value: city, label: city }));
    const weeks = [...new Map(data.coverage.map(row => [row.week_start_date, row])).values()]
        .sort((a, b) => a.week_start_date.localeCompare(b.week_start_date))
        .map(row => ({ value: row.week_start_date, label: weekLabel(row) }));
    options(el("rca-filter-city"), cities, "All cities");
    options(el("rca-filter-week"), weeks, "All weeks");
    options(el("rca-filter-metric"), data.rules.map(rule => ({ value: rule.key, label: rule.label })), "All signals");
    options(el("rca-investigate-city"), cities);
    updateInvestigationWeeks();
    el("rca-known-case").hidden = !data.coverage.some(row => row.validated_case);
}
function updateInvestigationWeeks() {
    const city = el("rca-investigate-city").value;
    const weeks = incidentState.data.coverage.filter(row => row.city === city)
        .sort((a, b) => b.week_start_date.localeCompare(a.week_start_date));
    options(el("rca-investigate-week"), weeks.map(row => ({
        value: row.week_start_date, label: weekLabel(row) + " · " + severityLabel[row.status]
    })));
}
function renderAlerts() {
    const { data, pageSize } = incidentState;
    const city = el("rca-filter-city").value, week = el("rca-filter-week").value;
    const severity = el("rca-filter-severity").value, metric = el("rca-filter-metric").value;
    const matches = data.incidents.filter(row =>
        (!city || row.city === city) && (!week || row.week_start_date === week) &&
        (!severity || row.status === severity) && (!metric || row.signals.some(signal => signal.key === metric))
    );
    const lastPage = Math.max(0, Math.ceil(matches.length / pageSize) - 1);
    incidentState.page = Math.min(incidentState.page, lastPage);
    const start = incidentState.page * pageSize;
    table("rca-alert-table", [
        column("City / week", row => row.city + " · " + weekLabel(row), true),
        column("Severity", row => badge(row.status)),
        column("GMV change", row => signed(row.gmv_change_pct)),
        column("Triggered signals", row => {
            const stack = node("div", undefined, "incident-signal-list");
            row.signals.forEach(signal => stack.append(node("span",
                signal.label + ": " + signed(signal.change, signal.unit === "pp" ? " pp" : "%")
                + " (" + severityLabel[signal.severity] + ")"
            )));
            return stack;
        }, true),
        column("Action", row => {
            const button = node("button", "Investigate", "button button-outline");
            button.type = "button";
            button.addEventListener("click", () => selectInvestigation(row, true));
            return button;
        })
    ], matches.slice(start, start + pageSize), "No alerts match these filters. Select any city and week below to inspect its metrics.");
    el("rca-alert-count").textContent = matches.length
        ? (start + 1) + "–" + Math.min(start + pageSize, matches.length) + " of " + matches.length + " incidents"
        : "0 matching incidents";
    el("rca-prev").disabled = incidentState.page === 0;
    el("rca-next").disabled = incidentState.page >= lastPage;
}
function renderRules(rules) {
    table("rca-rules", [
        column("Metric", row => row.label, true),
        column("Direction", row => row.direction === "down" ? "Decline" : "Increase", true),
        column("Watch", row => row.watch + (row.unit === "pp" ? " pp" : "%")),
        column("High", row => row.high + (row.unit === "pp" ? " pp" : "%"))
    ], rules);
}

async function loadRcaDashboard() {
    status("rca-status", "Scanning available city-weeks...");
    if (!el("rca-monitor").hidden) el("rca-refresh").disabled = true;
    try {
        const response = await fetchJSON("/api/rca/monitor");
        incidentState.data = response;
        incidentState.page = 0;
        const summary = response.summary;
        kpis("rca-kpis", [
            ["City-weeks available", formatNumber(summary.city_weeks), summary.cities + " cities"],
            ["Comparable city-weeks", formatNumber(summary.comparable_city_weeks), "Complete prior and current weeks with eligible checks"],
            ["High severity", formatNumber(summary.high), "At least one high threshold breach"],
            ["Watch", formatNumber(summary.watch), "Watch breaches only"]
        ]);
        el("rca-data-period").textContent = "Snapshot: " + (summary.available_from || "N/A") + " to " +
            (summary.available_through || "N/A") + ". " + formatNumber(summary.city_weeks - summary.comparable_city_weeks) +
            " city-weeks are not comparable. No live feed is connected.";
        renderFilters(response);
        renderRules(response.rules);
        renderAlerts();
        el("rca-monitor").hidden = false;
        status("rca-status", "");
        // Open the most significant detected incident, or the first available week.
        const first = response.incidents[0] || response.coverage[0];
        if (first) await selectInvestigation(first, false);
        else {
            el("rca-detail").hidden = true;
            status("rca-detail-status", "No city-week data is available in this snapshot.");
        }
    } catch (error) {
        status("rca-status", "Unable to load monitor: " + error.message, true);
    } finally {
        el("rca-refresh").disabled = false;
    }
}
async function selectInvestigation(row, scroll) {
    el("rca-investigate-city").value = row.city;
    updateInvestigationWeeks();
    el("rca-investigate-week").value = row.week_start_date;
    if (scroll) el("rca-investigation").scrollIntoView({ behavior: "smooth", block: "start" });
    await investigate();
}
async function investigate() {
    const requestId = ++incidentState.detailRequest;
    const city = el("rca-investigate-city").value, week = el("rca-investigate-week").value;
    if (!city || !week) return;
    el("rca-detail").hidden = true;
    el("rca-validated-case").hidden = true;
    status("rca-detail-status", "Loading " + city + " · " + week + "...");
    try {
        const query = new URLSearchParams({ city, week_start: week });
        const data = await fetchJSON("/api/rca/investigate?" + query.toString());
        if (requestId !== incidentState.detailRequest) return;
        renderDetail(data);
        status("rca-detail-status", "");
        el("rca-detail").hidden = false;
        drawDetailCharts(data);
        if (data.validated_case) await renderValidatedCase(requestId);
    } catch (error) {
        if (requestId === incidentState.detailRequest) status("rca-detail-status", "Investigation unavailable: " + error.message, true);
    }
}
function metricValue(key, value) {
    if (asNumber(value) === null) return "N/A";
    if (key.endsWith("_inr")) return formatCurrency(value);
    if (key.endsWith("_pct")) return formatPercent(value);
    if (key === "conventional_roas") return formatROAS(value);
    return formatNumber(value);
}
function renderDetail(data) {
    const cur = data.current, base = data.baseline, assessment = data.assessment;
    el("rca-detail-title").textContent = cur.city + " · Week " + cur.dataset_week;
    el("rca-detail-period").textContent = cur.week_start_date + " to " + cur.week_end_date +
        (base ? " · baseline: " + base.week_start_date + " to " + base.week_end_date : " · no complete prior-week comparison");
    el("rca-detail-severity").className = "incident-badge " + assessment.status;
    el("rca-detail-severity").textContent = severityLabel[assessment.status];
    const checks = assessment.checks;
    const gmv = checks.find(check => check.key === "gmv_inr");
    const failure = checks.find(check => check.key === "payment_failure_pct");
    const conv = checks.find(check => check.key === "session_conversion_pct");
    kpis("rca-detail-kpis", [
        ["GMV", money(cur.gmv_inr), base ? signed(gmv && gmv.change) + " vs prior week" : "Observed value"],
        ["GMV change", base ? money(cur.gmv_inr - base.gmv_inr) : "N/A", "Current minus baseline"],
        ["Payment failure rate", formatPercent(cur.payment_failure_pct), failure ? signed(failure.change, " pp") + " vs prior week" : "Observed rate"],
        ["Session conversion", formatPercent(cur.session_conversion_pct), conv ? signed(conv.change, " pp") + " vs prior week" : "Delivered orders / sessions"]
    ]);
    const ref = data.historical_reference;
    el("rca-baseline-context").textContent = ref.weeks ? "Historical context: median GMV across " + ref.weeks +
        " preceding consecutive complete week(s) = " + money(ref.gmv_inr) + ". Alerts compare the immediately previous week only."
        : "No consecutive complete prior weeks are available for historical context.";
    const rows = [
        ["gmv_inr", "GMV"], ["sessions", "Traffic (sessions)"], ["total_orders", "Order attempts"],
        ["delivered_orders", "Delivered orders"], ["payment_failed_orders", "Payment failures"], ["cancelled_orders", "Cancellations"],
        ["session_conversion_pct", "Session conversion"], ["order_attempt_pct", "Order-attempt rate"],
        ["order_success_pct", "Order-success rate"], ["payment_failure_pct", "Payment failure rate"], ["cancellation_pct", "Cancellation rate"],
        ["aov_inr", "Average order value"], ["eligible_spend_inr", "Eligible ad spend"],
        ["attributed_gmv_inr", "Attributed GMV"], ["eligible_clicks", "Eligible clicks"], ["ctr_pct", "CTR"], ["click_conversion_pct", "Click conversion"],
        ["conventional_roas", "Conventional ROAS"]
    ].map(([key, label]) => ({ key, label, check: checks.find(check => check.key === key) }));
    table("rca-metrics-table", [
        column("Metric", row => row.label, true),
        column("Previous week", row => base ? metricValue(row.key, base[row.key]) : "N/A"),
        column("Selected week", row => metricValue(row.key, cur[row.key])),
        column("Change", row => {
            if (!base || base[row.key] === null || cur[row.key] === null || base[row.key] === undefined || cur[row.key] === undefined) return "N/A";
            if (row.key.endsWith("_pct")) return signed(cur[row.key] - base[row.key], " pp");
            return base[row.key] > 0 ? signed((cur[row.key] - base[row.key]) / base[row.key] * 100) : "N/A";
        }),
        column("Alert", row => row.check ? badge(row.check.severity) : "—")
    ], rows);
    el("rca-weather-context").textContent = "Weather / festival context: observed average rain " + formatNumber(cur.avg_rain_mm, 2) +
        " mm; " + cur.festival_days + " festival day(s)" +
        (base ? "; prior week " + formatNumber(base.avg_rain_mm, 2) + " mm and " + base.festival_days + " festival day(s)." : ".") +
        " These are descriptive comparisons.";
    table("rca-daily-table", [
        column("Date", row => row.date_key, true), column("GMV", row => formatCurrency(row.gmv_inr)),
        column("Sessions", row => formatNumber(row.sessions)), column("Attempts", row => formatNumber(row.total_orders)),
        column("Delivered", row => formatNumber(row.delivered_orders)), column("Payment failures", row => formatNumber(row.payment_failed_orders)),
        column("Failure rate", row => formatPercent(row.payment_failure_pct)), column("Rain (mm)", row => formatNumber(row.rain_mm, 2)),
        column("Festival", row => row.is_festival ? "Yes" : "No")
    ], data.daily);
    table("rca-decomposition-table", [
        column("Factor", row => factorLabel[row.factor] || row.factor, true),
        column("GMV contribution", row => formatCurrency(row.contribution_inr, 2))
    ], data.decomposition ? [
        ...data.decomposition.factors,
        { factor: "Net GMV change", contribution_inr: data.decomposition.net_change_inr }
    ] : [], "No decomposition is possible without two complete weeks and positive denominators.");
    table("rca-segment-table", [
        column("Platform / version", row => row.platform + " · " + row.app_version, true),
        column("Attempts", row => formatNumber(row.attempts)),
        column("Delivered", row => formatNumber(row.delivered)),
        column("GMV", row => money(row.gmv_inr)),
        column("Failures", row => formatNumber(row.payment_failures)),
        column("Failure share", row => formatPercent(row.failure_share_pct)),
        column("Prior rate", row => formatPercent(row.baseline_failure_pct)),
        column("Current rate", row => formatPercent(row.failure_pct)),
        column("Rate change", row => signed(row.change_pp, " pp")),
        column("Comparison", row => ({ comparable: "Comparable", no_baseline: "No prior attempts", low_volume: "Low volume" }[row.comparison_status]), true)
    ], data.segments);
    table("rca-city-table", [
        column("City", row => row.city + (row.city === cur.city ? " (selected)" : ""), true),
        column("GMV change", row => formatCurrency(row.gmv_change_inr)),
        column("GMV change %", row => signed(row.gmv_change_pct)),
        column("Payment failure rate", row => formatPercent(row.failure_pct))
    ], data.city_comparison, "No comparable city-weeks are available.");
    const tasks = data.suggested_checks.length ? data.suggested_checks :
        [assessment.status === "not_comparable" ? "Confirm the available dates and minimum data coverage before interpreting changes." : "No alert rule was breached. Continue monitoring; thresholds may not capture every issue."];
    el("rca-recommendations").replaceChildren(...tasks.map(task => node("li", task)));
}

/* Every chart has a table or numeric counterpart, including when the CDN fails. */
function drawChart(id, traces, layout = {}, emptyMessage = "") {
    const target = el(id);
    if (typeof Plotly === "undefined" || !traces.length) {
        if (typeof Plotly !== "undefined") Plotly.purge(target);
        target.classList.add("incident-no-chart");
        target.textContent = emptyMessage || "Chart unavailable. See the accompanying table.";
        return;
    }
    target.classList.remove("incident-no-chart");
    const result = Plotly.react(target, traces, {
        autosize: true, height: 315,
        margin: { l: 72, r: 16, t: 18, b: 52 },
        paper_bgcolor: "#fff", plot_bgcolor: "#fff",
        font: { family: "Segoe UI, Arial, sans-serif", size: 12, color: "#475569" },
        ...layout
    }, { responsive: true, displayModeBar: false });
    if (result && result.catch) result.catch(() => {
        target.textContent = "Chart unavailable. See the accompanying table.";
        target.classList.add("incident-no-chart");
    });
}
function drawDetailCharts(data) {
    const dates = data.daily.map(row => row.date_key);
    const highlight = [{
        type: "rect", xref: "x", yref: "paper", x0: data.current.week_start_date,
        x1: data.current.week_end_date, y0: 0, y1: 1, fillcolor: "#fee2e2", opacity: .45,
        line: { width: 0 }, layer: "below"
    }];
    drawChart("rca-gmv-chart", [{
        type: "scatter", mode: "lines+markers", x: dates, y: data.daily.map(row => row.gmv_inr),
        line: { color: "#2563eb" }, hovertemplate: "%{x}<br>₹%{y:,.0f}<extra></extra>"
    }], { shapes: highlight, xaxis: { type: "date" }, yaxis: { title: "GMV (INR)", gridcolor: "#e2e8f0" } });
    drawChart("rca-failure-chart", [{
        type: "scatter", mode: "lines+markers", x: dates, y: data.daily.map(row => row.payment_failure_pct),
        line: { color: "#dc4148" }, hovertemplate: "%{x}<br>%{y:.2f}%<extra></extra>"
    }], { shapes: highlight, xaxis: { type: "date" }, yaxis: { title: "Failure rate (%)", rangemode: "tozero", gridcolor: "#e2e8f0" } });
    const decomp = data.decomposition;
    drawChart("rca-waterfall-chart", decomp ? [{
        type: "waterfall", measure: [...decomp.factors.map(() => "relative"), "total"],
        x: [...decomp.factors.map(row => factorLabel[row.factor]), "Net change"],
        y: [...decomp.factors.map(row => row.contribution_inr), 0],
        increasing: { marker: { color: "#16825d" } }, decreasing: { marker: { color: "#dc4148" } },
        totals: { marker: { color: "#64748b" } },
        hovertemplate: "%{x}<br>₹%{y:,.0f}<extra></extra>"
    }] : [], { yaxis: { title: "Contribution (INR)", gridcolor: "#e2e8f0" }, xaxis: { automargin: true } },
    "Decomposition unavailable for this comparison.");
}

async function renderValidatedCase(requestId) {
    el("rca-validated-case").hidden = false;
    el("rca-case-body").hidden = true;
    status("rca-case-status", "Loading archived evidence...");
    try {
        const result = await fetchJSON("/api/rca/incident");
        if (requestId !== incidentState.detailRequest) return;
        const incident = result.incident;
        if (incident.city !== "Kolkata" || Number(incident.anomaly_week) !== 21) throw new Error("Archived evidence identity mismatch.");
        el("rca-segment-name").textContent = Object.values(incident.suspect_segment).join(" · ");
        kpis("rca-segment-kpis", [
            ["Segment attempts", formatNumber(incident.segment_attempts)],
            ["Payment failures", formatNumber(incident.segment_payment_failures)],
            ["Observed failure rate", formatPercent(incident.observed_failure_rate_pct)],
            ["Historical benchmark", formatPercent(incident.benchmark_failure_rate_pct)]
        ]);
        const evidence = el("rca-evidence");
        evidence.replaceChildren(node("strong", incident.likely_root_cause),
            node("p", "The segment accounts for " + formatPercent(incident.failure_share_pct) +
                " of Kolkata's payment failures. Strong observational evidence; technical cause not confirmed."));
        table("rca-controls-table", [
            column("Comparison group", row => String(row.comparison_group).replace(/_/g, " "), true),
            column("Attempts", row => formatNumber(asNumber(row.total_orders))),
            column("Failures", row => formatNumber(asNumber(row.payment_failed_orders))),
            column("Failure rate", row => formatPercent(asNumber(row.failure_rate_pct)))
        ], result.payment_controls);
        const recovery = incident.full_recovery_benchmark_scenario;
        kpis("rca-impact-kpis", [
            ["Observed GMV decline", money(incident.observed_gmv_decline_inr)],
            ["Excess failures (estimate)", formatNumber(incident.benchmark_excess_failures)],
            ["Full recovery GMV", money(recovery.estimated_recovered_gmv_inr), "Scenario, not causal loss"],
            ["Share of decline", formatPercent(recovery.share_of_observed_decline_pct)]
        ]);
        table("rca-scenarios-table", [
            column("AOV assumption", row => String(row.aov_assumption).replace(/_/g, " "), true),
            column("Recovery rate", row => formatPercent(asNumber(row.recovery_rate_pct))),
            column("Estimated recovery", row => formatCurrency(asNumber(row.estimated_recovered_gmv_inr)))
        ], result.impact_scenarios);
        el("rca-limitations").replaceChildren(...incident.limitations.map(item => node("li", item)));
        el("rca-case-body").hidden = false;
        drawChart("rca-impact-chart", [{
            type: "bar", x: ["50% recovery", "75% recovery", "100% recovery"],
            y: [0.5, .75, 1].map(rate => rate * recovery.estimated_recovered_gmv_inr),
            marker: { color: "#64748b" },
            hovertemplate: "%{x}<br>₹%{y:,.0f}<extra></extra>"
        }], { yaxis: { title: "Potential GMV (INR)", rangemode: "tozero" } });
        status("rca-case-status", "");
    } catch (error) {
        if (requestId === incidentState.detailRequest) status("rca-case-status", "Archived case unavailable: " + error.message, true);
    }
}

document.addEventListener("DOMContentLoaded", () => {
    ["rca-filter-city", "rca-filter-week", "rca-filter-severity", "rca-filter-metric"].forEach(id =>
        el(id).addEventListener("change", () => { incidentState.page = 0; renderAlerts(); })
    );
    el("rca-prev").addEventListener("click", () => { incidentState.page--; renderAlerts(); });
    el("rca-next").addEventListener("click", () => { incidentState.page++; renderAlerts(); });
    el("rca-investigate-city").addEventListener("change", updateInvestigationWeeks);
    el("rca-investigate-form").addEventListener("submit", event => { event.preventDefault(); investigate(); });
    el("rca-known-case").addEventListener("click", () => {
        const known = incidentState.data.coverage.find(row => row.validated_case);
        if (known) selectInvestigation(known, true);
    });
    el("rca-refresh").addEventListener("click", loadRcaDashboard);
    loadRcaDashboard();
});
