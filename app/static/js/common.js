async function fetchJSON(url) {

    const response = await fetch(url, {
        headers: {
            "Accept": "application/json"
        }
    });

    if (!response.ok) {

        let message = `Request failed (${response.status})`;

        try {
            const error = await response.json();

            if (typeof error.detail === "string") {
                message = error.detail;
            }
        } catch (_) {
            // Keep the default error message.
        }

        throw new Error(message);
    }

    return response.json();
}


function formatNumber(value, digits = 0) {

    if (value === null || value === undefined) {
        return "N/A";
    }

    return new Intl.NumberFormat("en-IN", {
        minimumFractionDigits: digits,
        maximumFractionDigits: digits
    }).format(value);
}


function formatCurrency(value, digits = 0) {

    if (value === null || value === undefined) {
        return "N/A";
    }

    return new Intl.NumberFormat("en-IN", {
        style: "currency",
        currency: "INR",
        minimumFractionDigits: digits,
        maximumFractionDigits: digits
    }).format(value);
}


function formatPercent(value, digits = 2) {

    if (value === null || value === undefined) {
        return "N/A";
    }

    return `${formatNumber(value, digits)}%`;
}


function formatROAS(value) {

    if (value === null || value === undefined) {
        return "N/A";
    }

    return `${formatNumber(value, 2)}x`;
}


async function updateSystemStatus() {

    const element = document.getElementById("system-status");

    if (!element) {
        return;
    }

    const dot = document.createElement("span");

    dot.className = "status-dot";

    let message;

    try {

        const health = await fetchJSON("/health");

        if (health.status !== "healthy") {
            throw new Error("Unhealthy system");
        }

        dot.classList.add("healthy");

        message = "System operational";

    } catch (error) {

        dot.classList.add("unhealthy");

        message = "System unavailable";
    }

    element.replaceChildren(
        dot,
        document.createTextNode(message)
    );
}


document.addEventListener("DOMContentLoaded", () => {

    const button = document.getElementById("menu-button");

    const sidebar = document.getElementById("sidebar");

    if (button && sidebar) {

        button.addEventListener("click", () => {

            const opened = sidebar.classList.toggle("open");

            button.setAttribute(
                "aria-expanded",
                String(opened)
            );
        });

        document.addEventListener("click", (event) => {

            if (
                !sidebar.contains(event.target)
                && !button.contains(event.target)
            ) {
                sidebar.classList.remove("open");

                button.setAttribute(
                    "aria-expanded",
                    "false"
                );
            }
        });
    }

    updateSystemStatus();
});