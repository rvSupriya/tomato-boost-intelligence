import json

from app.config import OUTPUT_DIR

from app.services.answer_builder import (
    format_indian_number
)


APPROVED_ANALYSIS_FILES = {
    "causal": "incrementality_summary.json",
    "rca": "rca_incident_summary.json"
}


class AnalyticalIntelligenceError(RuntimeError):
    pass


def load_analysis(intent):

    if intent not in APPROVED_ANALYSIS_FILES:

        raise AnalyticalIntelligenceError(
            "Unsupported analysis type."
        )

    filename = APPROVED_ANALYSIS_FILES[intent]

    path = OUTPUT_DIR / filename

    try:

        with path.open(
            "r", encoding="utf-8"
        ) as file:

            result = json.load(file)

    except (OSError, ValueError):

        raise AnalyticalIntelligenceError(
            "Validated analysis results are unavailable."
        ) from None

    if not isinstance(result, dict) or not result:

        raise AnalyticalIntelligenceError(
            "Invalid analytical results."
        )

    return result


def money(value):

    return "₹" + format_indian_number(
        round(value)
    )


def make_response(answer, value=None):

    return {
        "answer": answer,
        "value": value,
        "sql": ""
    }


def answer_causal_question(question):

    data = load_analysis("causal")

    try:

        orders = data["outcomes"][
            "delivered_orders"
        ]

        gmv = data["outcomes"]["gmv_inr"]

        ads = data["advertising"]

        robustness = data["robustness"]

        incremental_orders = orders[
            "incremental_total"
        ]

        incremental_gmv = gmv[
            "incremental_total"
        ]

        conventional_roas = ads[
            "conventional_roas"
        ]

        incremental_roas = ads[
            "incremental_roas"
        ]

        trend_roas = robustness[
            "trend_adjusted_incremental_roas"
        ]

        lower = ads["iroas_ci_lower"]

        upper = ads["iroas_ci_upper"]

        period_start = data["period_start"]

        period_end = data["period_end"]

    except (KeyError, TypeError):

        raise AnalyticalIntelligenceError(
            "Incomplete causal analysis results."
        ) from None

    scope = (
        f"The estimate covers the early-launch cities "
        f"from {period_start} to {period_end}, "
        f"using the late-launch cities as controls. "
        f"It measures the city-level effect of Boost "
        f"availability, not the effect of an individual "
        f"restaurant purchasing advertising."
    )

    caveat = (
        "The findings are provisional and "
        "assumption-dependent. Joint pre-trend tests "
        "reject the parallel-trends restriction, "
        "and differential-trend adjustment materially "
        "reduces the estimated effect. "
        "A reliable causal effect has not been established."
    )

    normalized = question.lower()

    # Avoid presenting full-study estimates as
    # restaurant-specific or city-specific results.

    cities = (
        "bengaluru", "bangalore", "chennai",
        "hyderabad", "pune", "ahmedabad",
        "delhi", "jaipur", "kolkata", "mumbai"
    )

    if (
        any(city in normalized for city in cities)
        or "restaurant" in normalized
        or "cuisine" in normalized
        or "campaign" in normalized
    ):

        return make_response(
            "A separate causal estimate for the "
            "requested segment is not available. "
            + scope + " " + caveat
        )

    if "cannibali" in normalized:

        answer = (
            f"Conventional ROAS was "
            f"{conventional_roas:.2f}x, compared "
            f"with an estimated incremental ROAS "
            f"of {incremental_roas:.2f}x. "
            "This suggests a substantial gap between "
            "attributed and estimated incremental GMV. "
            "However, the gap cannot be interpreted "
            "as a proven cannibalization percentage. "
            + scope + " " + caveat
        )

        return make_response(answer)

    if "roas" in normalized:

        answer = (
            f"Estimated incremental ROAS was "
            f"{incremental_roas:.2f}x "
            f"(95% confidence interval: "
            f"{lower:.2f}x to {upper:.2f}x), "
            f"compared with conventional ROAS of "
            f"{conventional_roas:.2f}x. "
            f"The differential-trend-adjusted estimate "
            f"was {trend_roas:.2f}x. "
            + scope + " " + caveat
        )

        return make_response(
            answer, incremental_roas
        )

    if (
        "orders" in normalized
        and "gmv" not in normalized
    ):

        answer = (
            f"The primary model estimates approximately "
            f"{format_indian_number(round(incremental_orders))} "
            f"incremental delivered orders. "
            f"The differential-trend-adjusted estimate "
            f"is approximately "
            f"{format_indian_number(round(robustness['trend_adjusted_incremental_orders']))} "
            f"orders. "
            + scope + " " + caveat
        )

        return make_response(
            answer, incremental_orders
        )

    if "gmv" in normalized:

        answer = (
            f"The primary model estimates "
            f"{money(incremental_gmv)} in incremental GMV. "
            f"The differential-trend-adjusted estimate "
            f"is {money(robustness['trend_adjusted_incremental_gmv'])}. "
            + scope + " " + caveat
        )

        return make_response(
            answer, incremental_gmv
        )

    answer = (
        "Boost shows positive but uncertain "
        "incrementality estimates. "
        f"The primary Difference-in-Differences model "
        f"estimates approximately "
        f"{format_indian_number(round(incremental_orders))} "
        f"additional delivered orders and "
        f"{money(incremental_gmv)} in additional GMV. "
        f"Estimated incremental ROAS is "
        f"{incremental_roas:.2f}x, compared with "
        f"conventional ROAS of "
        f"{conventional_roas:.2f}x. "
        f"Trend-adjusted incremental ROAS falls to "
        f"{trend_roas:.2f}x. "
        + scope + " " + caveat
    )

    return make_response(answer)


def answer_rca_question(question):

    data = load_analysis("rca")

    try:

        city = data["city"]

        decline = data[
            "observed_gmv_decline_inr"
        ]

        segment = data["suspect_segment"]

        attempts = data["segment_attempts"]

        failures = data[
            "segment_payment_failures"
        ]

        observed_rate = data[
            "observed_failure_rate_pct"
        ]

        benchmark_rate = data[
            "benchmark_failure_rate_pct"
        ]

        failure_share = data[
            "failure_share_pct"
        ]

        excess_failures = data[
            "benchmark_excess_failures"
        ]

        recovery = data[
            "full_recovery_benchmark_scenario"
        ]

        recovered_gmv = recovery[
            "estimated_recovered_gmv_inr"
        ]

        recovered_share = recovery[
            "share_of_observed_decline_pct"
        ]

        platform = segment["platform"].capitalize()

        version = segment["app_version"]

        payment = segment["payment_method"].upper()

    except (KeyError, TypeError):

        raise AnalyticalIntelligenceError(
            "Incomplete root cause analysis results."
        ) from None

    scope = (
        f"This investigation covers {city}, "
        "Week 21 (24-30 August 2026)."
    )

    caveat = (
        "The evidence strongly supports a "
        "segment-specific payment failure incident. "
        "However, the underlying technical defect "
        "has not been independently verified. "
        "Recovery estimates are counterfactual "
        "scenarios, not guaranteed recovered revenue."
    )

    normalized = question.lower()

    other_cities = (
        "bengaluru", "bangalore", "chennai",
        "hyderabad", "pune", "ahmedabad",
        "delhi", "jaipur", "mumbai"
    )

    if any(
        name in normalized
        for name in other_cities
    ):

        return make_response(
            "A dedicated root cause investigation "
            "for that city is not available. "
            + scope
        )

    if any(
        word in normalized
        for word in (
            "recover", "impact", "lost gmv",
            "revenue loss", "prevent"
        )
    ):

        answer = (
            f"The observed GMV decline was "
            f"{money(decline)}. "
            f"Under the full-recovery benchmark "
            f"scenario, approximately "
            f"{money(recovered_gmv)} could have "
            f"been recovered, equivalent to "
            f"{recovered_share:.2f}% of the "
            f"observed decline. "
            f"The affected segment recorded approximately "
            f"{excess_failures:.0f} excess payment failures. "
            + scope + " " + caveat
        )

        return make_response(
            answer, recovered_gmv
        )

    if "failure rate" in normalized:

        answer = (
            f"The affected segment "
            f"({platform}, version {version}, "
            f"{payment}) recorded "
            f"{failures} payment failures across "
            f"{attempts} order attempts. "
            f"Its payment failure rate was "
            f"{observed_rate:.2f}%, compared with "
            f"a benchmark of {benchmark_rate:.2f}%. "
            + scope + " " + caveat
        )

        return make_response(
            answer, observed_rate
        )

    answer = (
        f"{city}'s Week-21 GMV declined by "
        f"{money(decline)}. "
        f"The strongest identified explanation "
        f"is a payment failure incident affecting "
        f"{platform} app version {version} "
        f"with {payment} payments. "
        f"This segment recorded {failures} failures "
        f"across {attempts} attempts, a failure rate "
        f"of {observed_rate:.2f}% versus a "
        f"{benchmark_rate:.2f}% benchmark. "
        f"It accounted for {failure_share:.2f}% "
        f"of Kolkata's Week-21 payment failures. "
        f"The full-recovery benchmark scenario "
        f"estimates {money(recovered_gmv)} "
        f"in potentially recoverable GMV. "
        + scope + " " + caveat
    )

    return make_response(answer)


def answer_analytical_question(intent, question):

    if intent == "causal":

        return answer_causal_question(question)

    if intent == "rca":

        return answer_rca_question(question)

    raise AnalyticalIntelligenceError(
        "Unsupported analytical intent."
    )
