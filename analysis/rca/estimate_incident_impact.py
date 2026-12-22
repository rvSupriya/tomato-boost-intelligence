from pathlib import Path
import sys
import json

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[2]
OUTPUT_DIR = ROOT / "outputs"

sys.path.insert(0, str(ROOT / "scripts"))

from profile_anomaly import (
    TARGET_CITY,
    BASELINE_WEEK,
    ANOMALY_WEEK,
    load_weekly_metrics
)

from investigate_segments import (
    load_segment_data,
    investigate_kolkata,
    apply_hierarchical_baseline,
    select_top_segment,
    filter_segment,
    calculate_daily_segment_pattern
)

from alternative_explanations import (
    analyze_payment_controls,
    analyze_restaurants,
    summarize_restaurant_concentration
)


def estimate_impact(weekly, segment_data):

    results = investigate_kolkata(segment_data)

    ranked = apply_hierarchical_baseline(
        results["combined"]
    )

    suspect = select_top_segment(ranked)

    selected = filter_segment(
        ranked,
        suspect
    ).iloc[0]

    target = weekly.loc[
        weekly["city"] == TARGET_CITY
    ].set_index("dataset_week")

    before = target.loc[BASELINE_WEEK]
    after = target.loc[ANOMALY_WEEK]

    attempts = float(
        selected["total_orders_w21"]
    )

    failures = float(
        selected["payment_failed_orders_w21"]
    )

    benchmark_rate = float(
        selected["benchmark_rate_pct"]
    )

    expected_failures = (
        attempts * benchmark_rate / 100
    )

    excess_failures = max(
        0.0,
        failures - expected_failures
    )

    suspect_aov = (
        selected["gmv_inr_w21"]
        / selected["delivered_orders_w21"]
    )

    other_gmv = (
        after["gmv_inr"]
        - selected["gmv_inr_w21"]
    )

    other_delivered = (
        after["delivered_orders"]
        - selected["delivered_orders_w21"]
    )

    unaffected_aov = (
        other_gmv / other_delivered
    )

    baseline_aov = float(
        before["aov_inr"]
    )

    observed_gmv_decline = (
        before["gmv_inr"]
        - after["gmv_inr"]
    )

    aov_assumptions = {
        "affected_segment_aov":
            float(suspect_aov),

        "unaffected_segments_aov":
            float(unaffected_aov),

        "baseline_city_aov":
            baseline_aov
    }

    scenarios = []

    for name, aov in aov_assumptions.items():

        for recovery_rate in [0.50, 0.75, 1.00]:

            recovered_orders = (
                excess_failures
                * recovery_rate
            )

            recovered_gmv = (
                recovered_orders
                * aov
            )

            scenarios.append({

                "aov_assumption": name,

                "assumed_aov_inr": aov,

                "recovery_rate_pct":
                    recovery_rate * 100,

                "estimated_recovered_orders":
                    recovered_orders,

                "estimated_recovered_gmv_inr":
                    recovered_gmv,

                "scenario_week21_gmv_inr":
                    float(
                        after["gmv_inr"]
                        + recovered_gmv
                    ),

                "share_of_observed_decline_pct": (
                    100
                    * recovered_gmv
                    / observed_gmv_decline
                    if observed_gmv_decline > 0
                    else np.nan
                )
            })

    scenarios = pd.DataFrame(scenarios)

    summary = {

        "city": TARGET_CITY,

        "baseline_week": BASELINE_WEEK,

        "anomaly_week": ANOMALY_WEEK,

        "suspect_segment": suspect,

        "segment_attempts": int(attempts),

        "segment_payment_failures": int(failures),

        "observed_failure_rate_pct":
            float(100 * failures / attempts),

        "benchmark_source":
            selected["benchmark_source"],

        "benchmark_failure_rate_pct":
            benchmark_rate,

        "expected_failures":
            float(expected_failures),

        "benchmark_excess_failures":
            float(excess_failures),

        "observed_gmv_decline_inr":
            float(observed_gmv_decline),

        "failure_share_pct":
            float(
                100 * failures
                / after["payment_failed_orders"]
            ),

        "aov_assumptions_inr":
            aov_assumptions
    }

    return summary, scenarios


def estimate_daily_impact(segment_data, summary):

    daily = calculate_daily_segment_pattern(
        segment_data,
        summary["suspect_segment"]
    )

    daily = daily.loc[
        (daily["segment"] == "suspect_segment")
        &
        (daily["dataset_week"] == ANOMALY_WEEK)
    ].copy()

    benchmark_rate = (
        summary["benchmark_failure_rate_pct"]
        / 100
    )

    daily["expected_failures"] = (
        daily["total_orders"]
        * benchmark_rate
    )

    daily["benchmark_excess_failures"] = (
        daily["payment_failed_orders"]
        - daily["expected_failures"]
    )

    baseline_aov = summary[
        "aov_assumptions_inr"
    ]["baseline_city_aov"]

    daily["potential_gmv_impact_inr"] = (
        daily["benchmark_excess_failures"]
        * baseline_aov
    )

    return daily


def summarize_incident_window(daily):

    active = daily.loc[
        daily["total_orders"] > 0
    ]

    if active.empty:
        raise ValueError(
            "No incident segment orders found"
        )

    return {

        "first_observed_date":
            active["date_key"].min().strftime(
                "%Y-%m-%d"
            ),

        "last_observed_date":
            active["date_key"].max().strftime(
                "%Y-%m-%d"
            ),

        "days_with_segment_orders":
            int(len(active)),

        "minimum_daily_failure_rate_pct":
            float(
                active["payment_failure_pct"].min()
            ),

        "maximum_daily_failure_rate_pct":
            float(
                active["payment_failure_pct"].max()
            )
    }


def build_incident_summary(weekly, segment_data):

    summary, scenarios = estimate_impact(
        weekly,
        segment_data
    )

    daily = estimate_daily_impact(
        segment_data,
        summary
    )

    summary["incident_window"] = (
        summarize_incident_window(daily)
    )

    restaurants = analyze_restaurants(
        summary["suspect_segment"]
    )

    summary["restaurant_impact"] = (
        summarize_restaurant_concentration(
            restaurants
        )
    )

    controls = analyze_payment_controls(
        segment_data,
        summary["suspect_segment"]
    )

    summary["comparison_groups"] = (
        controls.to_dict(orient="records")
    )

    central = scenarios.loc[
        (
            scenarios["aov_assumption"]
            == "baseline_city_aov"
        )
        &
        (scenarios["recovery_rate_pct"] == 100)
    ].iloc[0]

    summary["full_recovery_benchmark_scenario"] = {

        "estimated_recovered_orders":
            float(
                central["estimated_recovered_orders"]
            ),

        "estimated_recovered_gmv_inr":
            float(
                central["estimated_recovered_gmv_inr"]
            ),

        "share_of_observed_decline_pct":
            float(
                central[
                    "share_of_observed_decline_pct"
                ]
            )
    }

    summary["evidence_status"] = (
        "strong_observational_evidence"
    )

    summary["likely_root_cause"] = (
        "Payment failure anomaly concentrated in "
        "Android app version 7.4.0 with UPI "
        "in Kolkata."
    )

    summary["technical_cause_verified"] = False

    summary["limitations"] = [

        "Historical benchmarks are descriptive "
        "and not randomized counterfactuals.",

        "Excess payment failures may not all "
        "convert into successful deliveries.",

        "Recovered GMV depends on assumed AOV "
        "and recovery rates.",

        "GMV is not profit or net revenue.",

        "Technical logs and release records "
        "are unavailable.",

        "The affected version disappearing "
        "does not prove that a patch fixed it.",

        "Weather may still contribute to "
        "the observed GMV decline."
    ]

    return summary, scenarios, daily


def main():

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    weekly = load_weekly_metrics()

    segment_data = load_segment_data()

    summary, scenarios, daily = (
        build_incident_summary(
            weekly,
            segment_data
        )
    )

    print("\nINCIDENT IMPACT SUMMARY")
    print("=" * 80)

    print(
        json.dumps(
            summary,
            indent=4,
            allow_nan=False
        )
    )

    print("\nGMV RECOVERY SCENARIOS")
    print("=" * 80)

    print(
        scenarios.round(4).to_string(
            index=False
        )
    )

    print("\nDAILY INCIDENT IMPACT")
    print("=" * 80)

    columns = [
        "date_key",
        "total_orders",
        "payment_failed_orders",
        "expected_failures",
        "benchmark_excess_failures",
        "potential_gmv_impact_inr"
    ]

    print(
        daily[columns]
        .round(4)
        .to_string(index=False)
    )

    scenarios.to_csv(
        OUTPUT_DIR / "rca_impact_scenarios.csv",
        index=False
    )

    daily.to_csv(
        OUTPUT_DIR / "rca_daily_impact.csv",
        index=False
    )

    with open(
        OUTPUT_DIR / "rca_incident_summary.json",
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            summary,
            file,
            indent=4,
            allow_nan=False
        )


if __name__ == "__main__":
    main()
