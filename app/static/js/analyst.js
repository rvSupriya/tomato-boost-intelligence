document.addEventListener("DOMContentLoaded", () => {

    const form = document.getElementById("ai-form");
    const input = document.getElementById("ai-question");
    const submit = document.getElementById("ai-submit");
    const conversation = document.getElementById("ai-conversation");
    const welcome = document.getElementById("ai-welcome");
    const clear = document.getElementById("ai-clear");
    const counter = document.getElementById("ai-character-count");

    const suggestions = document.querySelectorAll(".ai-suggestion");

    let busy = false;

    function element(tag, className, content) {

        const node = document.createElement(tag);

        if (className) {
            node.className = className;
        }

        if (content !== undefined) {
            node.textContent = content;
        }

        return node;
    }

    function humanize(column) {

        return column
            .replace(/_/g, " ")
            .replace(/\bgmv\b/gi, "GMV")
            .replace(/\broas\b/gi, "ROAS")
            .replace(/\bctr\b/gi, "CTR")
            .replace(/\binr\b/gi, "INR")
            .replace(/^./, char => char.toUpperCase());
    }

    function formatValue(value, column = "") {

        if (value === null || value === undefined) {
            return "Not available";
        }

        if (typeof value === "boolean") {
            return value ? "Yes" : "No";
        }

        if (typeof value !== "number") {
            return String(value);
        }

        const formatted = new Intl.NumberFormat("en-IN", {
            maximumFractionDigits: 2
        }).format(value);

        const name = column.toLowerCase();

        if (name.includes("roas")) {
            return formatted + "x";
        }

        if (
            name.endsWith("_pct") ||
            name.includes("percentage") ||
            name === "ctr"
        ) {
            return formatted + "%";
        }

        if (
            name.endsWith("_inr") ||
            name.includes("gmv") ||
            name.includes("spend") ||
            name === "aov"
        ) {
            return "₹" + formatted;
        }

        return formatted;
    }

    function setBusy(value) {

        busy = value;

        submit.disabled = value;
        clear.disabled = value;
        input.disabled = value;

        suggestions.forEach(button => {
            button.disabled = value;
        });

        submit.textContent = value
            ? "Analyzing..."
            : "Ask Analyst";
    }

    function scrollToLatest(node) {

        node.scrollIntoView({
            behavior: "smooth",
            block: "nearest"
        });
    }

    function addUserMessage(question) {

        const wrapper = element("div", "ai-user-message");

        wrapper.append(
            element("div", "ai-message-label", "You"),
            element("div", "ai-user-bubble", question)
        );

        conversation.append(wrapper);

        scrollToLatest(wrapper);
    }

    function createAssistantMessage() {

        const wrapper = element("article", "ai-assistant-message");

        const heading = element("div", "ai-assistant-heading");

        heading.append(
            element("span", "ai-avatar", "AI"),
            element("strong", "", "Tomato AI Analyst")
        );

        const body = element("div", "ai-answer-body");

        wrapper.append(heading, body);

        conversation.append(wrapper);

        return { wrapper, body };
    }

    function createDisclosure(title) {

        const details = element("details", "ai-disclosure");

        details.append(
            element("summary", "", title)
        );

        return details;
    }

    function renderTable(data, container) {

        if (!data.rows.length || !data.columns.length) {
            return;
        }

        const details = createDisclosure(
            `Result table · ${data.row_count} rows`
        );

        const scroll = element("div", "ai-table-scroll");
        const table = element("table", "ai-result-table");

        const thead = document.createElement("thead");
        const header = document.createElement("tr");

        data.columns.forEach(column => {

            header.append(
                element("th", "", humanize(column))
            );
        });

        thead.append(header);

        const tbody = document.createElement("tbody");

        data.rows.forEach(row => {

            const tr = document.createElement("tr");

            data.columns.forEach(column => {

                tr.append(
                    element(
                        "td",
                        "",
                        formatValue(row[column], column)
                    )
                );
            });

            tbody.append(tr);
        });

        table.append(thead, tbody);
        scroll.append(table);
        details.append(scroll);
        container.append(details);
    }

    function renderSQL(sql, container) {

        if (!sql) {
            return;
        }

        const details = createDisclosure("View executed SQL");

        const code = element("pre", "ai-sql-code", sql);

        const copy = element(
            "button",
            "ai-secondary-button",
            "Copy SQL"
        );

        copy.type = "button";

        copy.addEventListener("click", async () => {

            try {

                await navigator.clipboard.writeText(sql);

                copy.textContent = "Copied";

            } catch {

                copy.textContent = "Select SQL to copy";
            }
        });

        details.append(code, copy);
        container.append(details);
    }

    function renderChart(data, container) {

        if (
            !window.Plotly ||
            data.rows.length < 2 ||
            !["bar", "line", "pie"].includes(data.chart_type)
        ) {
            return;
        }

        const numericColumns = data.columns.filter(column => {

            const values = data.rows
                .map(row => row[column])
                .filter(value => value !== null);

            return values.length > 0 && values.every(
                value => typeof value === "number" &&
                         Number.isFinite(value)
            );
        });

        const dimension = data.columns.find(
            column => !numericColumns.includes(column)
        ) || data.columns[0];

        const metrics = numericColumns.filter(
            column => column !== dimension
        );

        if (!metrics.length) {
            return;
        }

        const chart = element("div", "ai-chart");

        container.append(chart);

        const rows = [...data.rows];

        if (data.chart_type === "line") {

            rows.sort((a, b) => {

                const x = a[dimension];
                const y = b[dimension];

                if (
                    typeof x === "number" &&
                    typeof y === "number"
                ) {
                    return x - y;
                }

                return String(x).localeCompare(String(y));
            });
        }

        const labels = rows.map(row => row[dimension]);

        // Display one metric per chart to avoid mixing units.
        const metric = metrics[0];

        const values = rows.map(row => row[metric]);

        let traces;

        const colors = [
            "#e65b60",
            "#334155",
            "#0d9488",
            "#d97706",
            "#6366f1",
            "#94a3b8"
        ];

        if (data.chart_type === "pie") {

            if (
                values.some(value =>
                    value === null || value < 0
                ) ||
                !values.some(value => value > 0)
            ) {

                chart.remove();

                return;
            }

            traces = [{
                type: "pie",
                labels: labels,
                values: values,
                hole: 0.4,
                marker: { colors: colors },
                textinfo: "label+percent"
            }];

        } else {

            traces = [{
                x: labels,
                y: values,
                name: humanize(metric),

                type: data.chart_type === "line"
                    ? "scatter"
                    : "bar",

                mode: data.chart_type === "line"
                    ? "lines+markers"
                    : undefined,

                marker: { color: "#e65b60" },

                line: {
                    color: "#e65b60",
                    width: 3
                }
            }];
        }

        const layout = {

            title: {
                text: humanize(metric),
                font: { size: 16 }
            },

            height: 340,

            paper_bgcolor: "transparent",
            plot_bgcolor: "transparent",

            font: {
                family: "Arial, sans-serif",
                color: "#475569"
            },

            margin: {
                t: 50,
                b: 85,
                l: 75,
                r: 25
            },

            xaxis: {
                automargin: true,
                tickangle: -25
            },

            yaxis: {
                automargin: true,
                gridcolor: "#e2e8f0"
            },

            showlegend: data.chart_type === "pie"
        };

        Plotly.newPlot(
            chart,
            traces,
            layout,
            {
                responsive: true,
                displaylogo: false
            }
        ).catch(() => {
            chart.remove();
        });
    }

    function renderAnswer(data, container) {

        container.replaceChildren();

        const intentLabels = {
            sql: "SQL analysis",
            approved_query: "Validated query",
            causal: "Causal analysis",
            rca: "Root cause analysis",
            clarification: "Clarification needed",
            refusal: "Request restricted",
            unsupported: "Unavailable analysis"
        };

        container.append(
            element(
                "span",
                "ai-intent-label",
                intentLabels[data.intent] || "Analysis"
            )
        );

        if (data.value !== null && data.value !== undefined) {

            const metric = data.columns.length === 1
                ? data.columns[0]
                : "";

            container.append(
                element(
                    "div",
                    "ai-headline-value",
                    formatValue(data.value, metric)
                )
            );
        }

        container.append(
            element("p", "ai-answer-text", data.answer)
        );

        renderChart(data, container);
        renderTable(data, container);
        renderSQL(data.sql, container);

        if (data.intent === "causal") {

            container.append(
                element(
                    "div",
                    "ai-analysis-note",
                    "Source: validated incrementality study. " +
                    "Estimates are assumption-dependent."
                )
            );
        }

        if (data.intent === "rca") {

            container.append(
                element(
                    "div",
                    "ai-analysis-note",
                    "Source: validated Kolkata Week-21 investigation. " +
                    "Technical causation has not been independently verified."
                )
            );
        }
    }

    async function askQuestion(question) {

        question = question.trim();

        if (!question || busy || question.length > 1500) {
            return;
        }

        welcome.hidden = true;

        input.value = "";
        counter.textContent = "0 / 1500";

        setBusy(true);

        addUserMessage(question);

        const message = createAssistantMessage();

        message.body.append(
            element(
                "div",
                "ai-loading",
                "Interpreting your question and analyzing data..."
            )
        );

        const controller = new AbortController();

        const timeout = setTimeout(
            () => controller.abort(),
            90000
        );

        try {

            const response = await fetch("/api/ask/details", {

                method: "POST",

                headers: {
                    "Content-Type": "application/json"
                },

                body: JSON.stringify({
                    question: question
                }),

                signal: controller.signal
            });

            const data = await response.json();

            if (!response.ok) {

                throw new Error(
                    typeof data.detail === "string"
                        ? data.detail
                        : "Unable to process the question."
                );
            }

            if (
                typeof data.answer !== "string" ||
                !Array.isArray(data.rows) ||
                !Array.isArray(data.columns)
            ) {
                throw new Error("Invalid analytical response.");
            }

            renderAnswer(data, message.body);

        } catch (error) {

            message.body.replaceChildren();

            const text = error.name === "AbortError"
                ? "The request timed out. Please try again."
                : error.message;

            message.body.append(
                element("div", "ai-error", text)
            );

        } finally {

            clearTimeout(timeout);

            setBusy(false);

            scrollToLatest(message.wrapper);
        }
    }

    form.addEventListener("submit", event => {

        event.preventDefault();

        askQuestion(input.value);
    });

    suggestions.forEach(button => {

        button.addEventListener("click", () => {

            askQuestion(button.dataset.question);
        });
    });

    input.addEventListener("input", () => {

        counter.textContent =
            `${input.value.length} / 1500`;
    });

    input.addEventListener("keydown", event => {

        if (event.key === "Enter" && !event.shiftKey) {

            event.preventDefault();

            form.requestSubmit();
        }
    });

    clear.addEventListener("click", () => {

        if (busy) {
            return;
        }

        conversation.querySelectorAll(".ai-chart").forEach(chart => {

            if (window.Plotly) {
                Plotly.purge(chart);
            }
        });

        conversation.replaceChildren();

        welcome.hidden = false;

        input.value = "";

        counter.textContent = "0 / 1500";

        input.focus();
    });

});
