from pathlib import Path
import json

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
OUTPUT_DIR = ROOT / "outputs"


def build_summary():

    models = pd.read_csv(
        OUTPUT_DIR / "fixed_effects_did.csv"
    )

    roas = pd.read_csv(
        OUTPUT_DIR / "adjusted_roas.csv"
    )

    bootstrap = pd.read_csv(
        OUTPUT_DIR / "wild_bootstrap.csv"
    )

    events = pd.read_csv(
        OUTPUT_DIR / "event_study.csv"
    )

    pretrends = pd.read_csv(
        OUTPUT_DIR / "pretrend_tests.csv"
    )

    primary = models[
        models["specification"] == "M3"
    ].set_index("outcome")

    boot = bootstrap.set_index("outcome")

    pre = pretrends.set_index("outcome")

    primary_roas = roas.loc[
        roas["specification"] == "M3"
    ].iloc[0]

    summary = {

        "method": "Difference-in-Differences",

        "specification": "M3",

        "estimand": (
            "City-level effect of Boost availability"
        ),

        "period_start": "2026-06-01",

        "period_end": "2026-07-26",

        "treated_cities": [
            "Bengaluru",
            "Chennai",
            "Hyderabad",
            "Pune"
        ],

        "control_cities": [
            "Ahmedabad",
            "Delhi",
            "Jaipur",
            "Kolkata",
            "Mumbai"
        ],

        "observations": 1008,

        "treated_city_days": 224,

        "city_clusters": 9,

        "bootstrap_draws": 512,

        "outcomes": {}

    }

    for outcome in [
        "delivered_orders",
        "gmv_inr"
    ]:

        row = primary.loc[outcome]

        bootstrap_p = float(
            boot.loc[
                outcome,
                "wild_bootstrap_p_value"
            ]
        )

        conventional_p = float(
            row["p_value"]
        )

        post_events = events.loc[
            (events["outcome"] == outcome)
            &
            (events["event_week"] >= 0)
        ]

        summary["outcomes"][outcome] = {

            "effect_per_city_day": float(
                row["effect_per_city_day"]
            ),

            "observed_total": float(
                row["observed_total"]
            ),

            "counterfactual_total": float(
                row["counterfactual_total"]
            ),

            "incremental_total": float(
                row["incremental_total"]
            ),

            "uplift_pct": float(
                row["uplift_pct"]
            ),

            "ci_lower": float(
                row["incremental_ci_lower"]
            ),

            "ci_upper": float(
                row["incremental_ci_upper"]
            ),

            "conventional_p_value":
                conventional_p,

            "wild_bootstrap_p_value":
                bootstrap_p,

            "pretrend_p_value": float(
                pre.loc[outcome, "p_value"]
            ),

            "significant_at_5_pct_both_methods":
                conventional_p < 0.05
                and bootstrap_p < 0.05,

            "positive_post_launch_weeks": int(
                (post_events["effect"] > 0).sum()
            )

        }

    conventional = float(
        primary_roas["conventional_roas"]
    )

    incremental = float(
        primary_roas["incremental_roas"]
    )

    summary["advertising"] = {

        "eligible_spend_inr": float(
            primary_roas["eligible_spend_inr"]
        ),

        "attributed_gmv_inr": float(
            primary_roas["attributed_gmv_inr"]
        ),

        "conventional_roas": conventional,

        "incremental_roas": incremental,

        "iroas_ci_lower": float(
            primary_roas["iroas_ci_lower"]
        ),

        "iroas_ci_upper": float(
            primary_roas["iroas_ci_upper"]
        ),

        "incremental_to_attributed_gmv_pct":
            100 * incremental / conventional,

        "attribution_to_incrementality_ratio":
            conventional / incremental
            if incremental > 0 else None

    }

    summary["limitations"] = [

        "Non-randomized city rollout",

        "Only nine city clusters",

        "Parallel trends cannot be proven",

        "Confidence intervals use conventional "
        "city-clustered standard errors",

        "Wild bootstrap p-values are approximate",

        "GMV is not platform revenue or profit",

        "Click-date attribution may cross the "
        "causal period boundary",

        "Estimates apply only to the primary "
        "rollout comparison period"

    ]
    loo = pd.read_csv(
        OUTPUT_DIR / "robustness_leave_one_out.csv"
    )

    placebo = pd.read_csv(
        OUTPUT_DIR / "robustness_placebo.csv"
    ).set_index("outcome")

    trends = pd.read_csv(
        OUTPUT_DIR / "robustness_trend.csv"
    )

    boundary = pd.read_csv(
        OUTPUT_DIR / "robustness_boundary.csv"
    ).iloc[0]

    joint = pd.read_csv(
        OUTPUT_DIR / "robustness_joint_pretrend.csv"
    ).set_index("outcome")

    trend_adjusted = trends.loc[
        trends["specification"]
        == "M3_with_group_trend"
    ].set_index("outcome")

    summary["causal_evidence_status"] = (
        "provisional_assumption_dependent"
    )

    summary["robustness"] = {

        "leave_one_out_all_positive": bool(
            (loo["effect"] > 0).all()
        ),

        "leave_one_out_models": len(loo),

        "placebo_orders_p_value": float(
            placebo.loc[
                "delivered_orders", "p_value"
            ]
        ),

        "placebo_gmv_p_value": float(
            placebo.loc["gmv_inr", "p_value"]
        ),

        "trend_adjusted_incremental_orders": float(
            trend_adjusted.loc[
                "delivered_orders",
                "incremental_total"
            ]
        ),

        "trend_adjusted_incremental_gmv": float(
            trend_adjusted.loc[
                "gmv_inr",
                "incremental_total"
            ]
        ),

        "trend_adjusted_incremental_roas": float(
            trend_adjusted.loc[
                "gmv_inr",
                "incremental_total"
            ]
            / summary["advertising"][
                "eligible_spend_inr"
            ]
        ),

        "trend_adjusted_orders_p_value": float(
            trend_adjusted.loc[
                "delivered_orders", "p_value"
            ]
        ),

        "trend_adjusted_gmv_p_value": float(
            trend_adjusted.loc[
                "gmv_inr", "p_value"
            ]
        ),

        "boundary_gmv_pct": float(
            boundary["boundary_gmv_pct"]
        ),

        "period_aligned_conventional_roas": float(
            boundary["period_aligned_roas"]
        ),

        "joint_pretrend": {}

    }

    for outcome in [
        "delivered_orders",
        "gmv_inr"
    ]:

        row = joint.loc[outcome]

        summary["robustness"][
            "joint_pretrend"
        ][outcome] = {

            "status": row["status"],

            "p_value": (
                float(row["p_value"])
                if pd.notna(row["p_value"])
                else None
            )

        }

    summary["limitations"].extend([

        "Joint pre-trend diagnostics raise "
        "material identification concerns",

        "Estimates are sensitive to "
        "differential growth adjustment"

    ])

    summary["interpretation"] = (
        "Positive but assumption-dependent "
        "incrementality estimates. "
        "Causal identification remains uncertain."
    )

    return summary


def main():

    summary = build_summary()

    path = (
        OUTPUT_DIR
        / "incrementality_summary.json"
    )

    with path.open(
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            summary,
            file,
            indent=4,
            allow_nan=False
        )

    print(
        json.dumps(
            summary,
            indent=4,
            allow_nan=False
        )
    )

    print(f"\nSummary saved to: {path}")


if __name__ == "__main__":

    main()