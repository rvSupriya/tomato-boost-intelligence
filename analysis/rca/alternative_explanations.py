from pathlib import Path
import sys

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[2]
OUTPUT_DIR = ROOT / "outputs"

sys.path.insert(0, str(ROOT / "scripts"))

from db import get_connection

from profile_anomaly import (
    TARGET_CITY,
    BASELINE_WEEK,
    ANOMALY_WEEK,
    load_weekly_metrics,
    load_daily_metrics
)

from investigate_segments import (
    load_segment_data,
    investigate_kolkata,
    select_top_segment,
    filter_segment
)


def analyze_weather(weekly):

    before = weekly.loc[
        weekly["dataset_week"] == BASELINE_WEEK
    ].set_index("city")

    after = weekly.loc[
        weekly["dataset_week"] == ANOMALY_WEEK
    ].set_index("city")

    result = pd.DataFrame(index=before.index)

    result["rain_w20_mm"] = before["avg_rain_mm"]
    result["rain_w21_mm"] = after["avg_rain_mm"]

    result["rain_change_mm"] = (
        result["rain_w21_mm"]
        - result["rain_w20_mm"]
    )

    result["failure_rate_w20_pct"] = (
        before["payment_failure_pct"]
    )

    result["failure_rate_w21_pct"] = (
        after["payment_failure_pct"]
    )

    result["failure_rate_change_pp"] = (
        result["failure_rate_w21_pct"]
        - result["failure_rate_w20_pct"]
    )

    result["sessions_change_pct"] = (
        100
        * (after["sessions"] - before["sessions"])
        / before["sessions"].replace(0, np.nan)
    )

    result["gmv_change_pct"] = (
        100
        * (after["gmv_inr"] - before["gmv_inr"])
        / before["gmv_inr"].replace(0, np.nan)
    )

    return result.reset_index().sort_values(
        "rain_change_mm",
        ascending=False
    )


def analyze_weather_correlation(daily):

    periods = {
        "all_six_weeks": daily,

        "excluding_anomaly_week": daily.loc[
            daily["dataset_week"] != ANOMALY_WEEK
        ],

        "anomaly_week_only": daily.loc[
            daily["dataset_week"] == ANOMALY_WEEK
        ]
    }

    results = []

    for period, subset in periods.items():

        for metric in [
            "payment_failure_pct",
            "order_attempt_pct",
            "sessions",
            "gmv_inr"
        ]:

            results.append({
                "period": period,

                "metric": metric,

                "observations": len(
                    subset[["rain_mm", metric]].dropna()
                ),

                "pearson_correlation": subset[
                    "rain_mm"
                ].corr(subset[metric]),

                "spearman_correlation": subset[
                    "rain_mm"
                ].corr(
                    subset[metric],
                    method="spearman"
                )
            })

    return pd.DataFrame(results)


def analyze_demand_and_ads(weekly):

    target = weekly.loc[
        weekly["city"] == TARGET_CITY
    ].set_index("dataset_week")

    before = target.loc[BASELINE_WEEK]
    after = target.loc[ANOMALY_WEEK]

    metrics = [
        "sessions",
        "total_orders",
        "order_attempt_pct",
        "delivered_orders",
        "order_success_pct",
        "payment_failure_pct",
        "cancellation_pct",
        "eligible_spend_inr",
        "eligible_clicks",
        "eligible_impressions",
        "attributed_gmv_inr",
        "conventional_roas",
        "festival_days"
    ]

    results = []

    for metric in metrics:

        baseline = float(before[metric])
        anomaly = float(after[metric])

        results.append({
            "metric": metric,

            "week_20": baseline,

            "week_21": anomaly,

            "absolute_change": anomaly - baseline,

            "relative_change_pct": (
                100 * (anomaly - baseline) / baseline
                if baseline != 0
                else np.nan
            ),

            "absolute_change_unit": (
                "percentage_points"
                if metric.endswith("_pct")
                else "native_unit"
            )
        })

    ctr_before = (
        100 * before["eligible_clicks"]
        / before["eligible_impressions"]
        if before["eligible_impressions"] > 0
        else np.nan
    )

    ctr_after = (
        100 * after["eligible_clicks"]
        / after["eligible_impressions"]
        if after["eligible_impressions"] > 0
        else np.nan
    )

    results.append({
        "metric": "ctr_pct",

        "week_20": ctr_before,

        "week_21": ctr_after,

        "absolute_change": ctr_after - ctr_before,

        "relative_change_pct": (
            100 * (ctr_after - ctr_before) / ctr_before
            if ctr_before > 0
            else np.nan
        ),

        "absolute_change_unit": "percentage_points"
    })

    return pd.DataFrame(results)


def analyze_restaurants(segment):

    con = get_connection(read_only=True)

    try:

        result = con.execute("""
            SELECT

                o.restaurant_id,

                r.restaurant_name,

                r.cuisine,

                SUM(o.order_count)
                    AS total_orders,

                SUM(o.payment_failed_order_count)
                    AS payment_failed_orders,

                SUM(o.delivered_order_count)
                    AS delivered_orders,

                SUM(o.delivered_gmv_inr)
                    AS gmv_inr

            FROM analytics.fact_orders o

            JOIN analytics.dim_date d
                ON o.date_key = d.date_key

            JOIN analytics.dim_restaurant r
                ON o.restaurant_id = r.restaurant_id

            WHERE o.city = ?

                AND d.dataset_week = ?

                AND o.platform = ?

                AND o.app_version = ?

                AND o.payment_method = ?

            GROUP BY 1, 2, 3

            ORDER BY payment_failed_orders DESC,
                     o.restaurant_id

        """, [
            TARGET_CITY,
            ANOMALY_WEEK,
            segment["platform"],
            segment["app_version"],
            segment["payment_method"]
        ]).df()

    finally:

        con.close()

    result["failure_rate_pct"] = (
        100
        * result["payment_failed_orders"]
        / result["total_orders"].replace(0, np.nan)
    )

    total_failures = result[
        "payment_failed_orders"
    ].sum()

    result["failure_share_pct"] = (
        100
        * result["payment_failed_orders"]
        / total_failures
        if total_failures > 0
        else np.nan
    )

    result["cumulative_failure_share_pct"] = (
        result["failure_share_pct"].cumsum()
    )

    return result


def summarize_restaurant_concentration(restaurants):

    total_failures = restaurants[
        "payment_failed_orders"
    ].sum()

    affected = restaurants.loc[
        restaurants["payment_failed_orders"] > 0
    ]

    top_10_failures = restaurants.head(10)[
        "payment_failed_orders"
    ].sum()

    return {

        "restaurants_with_segment_orders":
            len(restaurants),

        "restaurants_with_payment_failures":
            len(affected),

        "total_payment_failures":
            int(total_failures),

        "top_10_restaurant_failures":
            int(top_10_failures),

        "top_10_failure_share_pct": (
            100 * top_10_failures / total_failures
            if total_failures > 0
            else np.nan
        ),

        "cuisines_with_payment_failures":
            affected["cuisine"].nunique()
    }


def analyze_payment_controls(data, segment):

    target = data.loc[
        (data["city"] == TARGET_CITY)
        &
        (data["dataset_week"] == ANOMALY_WEEK)
    ]

    selected = filter_segment(
        target,
        segment
    )

    other_versions = target.loc[
        (target["platform"] == segment["platform"])
        &
        (target["app_version"] != segment["app_version"])
        &
        (target["payment_method"] == segment["payment_method"])
    ]

    other_methods = target.loc[
        (target["platform"] == segment["platform"])
        &
        (target["app_version"] == segment["app_version"])
        &
        (target["payment_method"] != segment["payment_method"])
    ]

    other_platforms = target.loc[
        (target["platform"] != segment["platform"])
        &
        (target["payment_method"] == segment["payment_method"])
    ]

    other_cities = data.loc[
        (data["city"] != TARGET_CITY)
        &
        (data["dataset_week"] == ANOMALY_WEEK)
        &
        (data["platform"] == segment["platform"])
        &
        (data["payment_method"] == segment["payment_method"])
    ]

    groups = {
        "suspect_segment": selected,

        "same_platform_payment_other_versions":
            other_versions,

        "same_version_other_payment_methods":
            other_methods,

        "same_payment_other_platforms":
            other_platforms,

        "same_platform_payment_other_cities":
            other_cities
    }

    results = []

    for label, subset in groups.items():

        attempts = subset["total_orders"].sum()

        failures = subset[
            "payment_failed_orders"
        ].sum()

        results.append({
            "comparison_group": label,

            "total_orders": int(attempts),

            "payment_failed_orders": int(failures),

            "failure_rate_pct": (
                100 * failures / attempts
                if attempts > 0
                else np.nan
            )
        })

    return pd.DataFrame(results)


def main():

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    weekly = load_weekly_metrics()
    daily = load_daily_metrics()

    segment_data = load_segment_data()

    segments = investigate_kolkata(
        segment_data
    )

    suspect = select_top_segment(
        segments["combined"]
    )

    weather = analyze_weather(weekly)

    correlations = analyze_weather_correlation(
        daily
    )

    demand_ads = analyze_demand_and_ads(
        weekly
    )

    restaurants = analyze_restaurants(
        suspect
    )

    concentration = (
        summarize_restaurant_concentration(
            restaurants
        )
    )

    controls = analyze_payment_controls(
        segment_data,
        suspect
    )

    outputs = {
        "weather_comparison": weather,

        "weather_correlation": correlations,

        "demand_advertising": demand_ads,

        "restaurant_concentration": restaurants,

        "restaurant_summary": pd.DataFrame([
            concentration
        ]),

        "payment_controls": controls
    }

    print("\nSUSPECT SEGMENT")
    print("=" * 80)
    print(suspect)

    for name, result in outputs.items():

        print(f"\n{name.upper()}")
        print("=" * 80)

        display = (
            result.head(15)
            if name == "restaurant_concentration"
            else result
        )

        print(
            display.round(4).to_string(
                index=False
            )
        )

        result.to_csv(
            OUTPUT_DIR / f"rca_{name}.csv",
            index=False
        )

    print(
        "\nAll comparisons are observational."
    )

    print(
        "Technical causation requires incident logs, "
        "release records or controlled experiments."
    )


if __name__ == "__main__":
    main()