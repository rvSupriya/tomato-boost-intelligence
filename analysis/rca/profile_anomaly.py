from pathlib import Path
import sys

import numpy as np
import pandas as pd

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt


ROOT = Path(__file__).resolve().parents[2]

OUTPUT_DIR = ROOT / "outputs"

sys.path.insert(0, str(ROOT / "scripts"))

from db import get_connection


TARGET_CITY = "Kolkata"

BASELINE_WEEK = 20

ANOMALY_WEEK = 21


def load_weekly_metrics():

    con = get_connection(read_only=True)

    try:

        data = con.execute("""
            SELECT

                city,

                dataset_week,

                MIN(date_key) AS week_start,

                MAX(date_key) AS week_end,

                COUNT(*) AS city_days,

                SUM(sessions) AS sessions,

                SUM(total_orders) AS total_orders,

                SUM(delivered_orders)
                    AS delivered_orders,

                SUM(cancelled_orders)
                    AS cancelled_orders,

                SUM(payment_failed_orders)
                    AS payment_failed_orders,

                SUM(gmv_inr) AS gmv_inr,

                SUM(eligible_spend_inr)
                    AS eligible_spend_inr,

                SUM(eligible_clicks)
                    AS eligible_clicks,

                SUM(eligible_impressions)
                    AS eligible_impressions,

                SUM(attributed_gmv_inr)
                    AS attributed_gmv_inr,

                AVG(rain_mm) AS avg_rain_mm,

                SUM(
                    CASE
                        WHEN is_festival THEN 1
                        ELSE 0
                    END
                ) AS festival_days

            FROM analytics.mart_city_daily

            GROUP BY city, dataset_week

            ORDER BY city, dataset_week

        """).df()

    finally:

        con.close()

    return calculate_rates(data)


def safe_divide(numerator, denominator):

    return numerator / denominator.replace(
        0, np.nan
    )


def calculate_rates(data):

    data = data.copy()

    data["aov_inr"] = safe_divide(

        data["gmv_inr"],

        data["delivered_orders"]

    )

    data["session_conversion_pct"] = (

        100 * safe_divide(

            data["delivered_orders"],

            data["sessions"]

        )

    )

    data["order_attempt_pct"] = (

        100 * safe_divide(

            data["total_orders"],

            data["sessions"]

        )

    )

    data["order_success_pct"] = (

        100 * safe_divide(

            data["delivered_orders"],

            data["total_orders"]

        )

    )

    data["payment_failure_pct"] = (

        100 * safe_divide(

            data["payment_failed_orders"],

            data["total_orders"]

        )

    )

    data["cancellation_pct"] = (

        100 * safe_divide(

            data["cancelled_orders"],

            data["total_orders"]

        )

    )

    data["conventional_roas"] = safe_divide(

        data["attributed_gmv_inr"],

        data["eligible_spend_inr"]

    )

    return data


def calculate_city_comparison(weekly):

    baseline = weekly.loc[

        weekly["dataset_week"] == BASELINE_WEEK

    ].set_index("city")

    anomaly = weekly.loc[

        weekly["dataset_week"] == ANOMALY_WEEK

    ].set_index("city")

    comparison = pd.DataFrame({

        "baseline_gmv_inr":
            baseline["gmv_inr"],

        "anomaly_gmv_inr":
            anomaly["gmv_inr"]

    })

    comparison["gmv_change_inr"] = (

        comparison["anomaly_gmv_inr"]

        - comparison["baseline_gmv_inr"]

    )

    comparison["gmv_change_pct"] = (

        100 * safe_divide(

            comparison["gmv_change_inr"],

            comparison["baseline_gmv_inr"]

        )

    )

    return comparison.reset_index().sort_values(

        "gmv_change_pct"

    )


def calculate_metric_comparison(weekly):

    target = weekly.loc[

        weekly["city"] == TARGET_CITY

    ].set_index("dataset_week")

    baseline = target.loc[BASELINE_WEEK]

    anomaly = target.loc[ANOMALY_WEEK]

    metrics = [

        "gmv_inr",

        "sessions",

        "total_orders",

        "delivered_orders",

        "cancelled_orders",

        "payment_failed_orders",

        "aov_inr",

        "session_conversion_pct",

        "order_attempt_pct",

        "order_success_pct",

        "payment_failure_pct",

        "cancellation_pct",

        "eligible_spend_inr",

        "eligible_clicks",

        "eligible_impressions",

        "attributed_gmv_inr",

        "conventional_roas",

        "avg_rain_mm",

        "festival_days"

    ]

    results = []

    for metric in metrics:

        before = float(baseline[metric])

        after = float(anomaly[metric])

        change = after - before

        relative_change = (

            100 * change / before

            if before != 0

            else np.nan

        )

        results.append({

            "metric": metric,

            "week_20": before,

            "week_21": after,

            "absolute_change": change,

            "relative_change_pct":
                relative_change,

            "absolute_change_unit": (

                "percentage_points"

                if metric.endswith("_pct")

                else "native_unit"

            )

        })

    return pd.DataFrame(results)


def load_daily_metrics():

    con = get_connection(read_only=True)

    try:

        data = con.execute("""
            SELECT

                city,

                date_key,

                dataset_week,

                sessions,

                total_orders,

                delivered_orders,

                cancelled_orders,

                payment_failed_orders,

                gmv_inr,

                eligible_spend_inr,

                attributed_gmv_inr,

                rain_mm,

                is_festival,

                festival_name

            FROM analytics.mart_city_daily

            WHERE city = 'Kolkata'

            AND dataset_week BETWEEN 18 AND 23

            ORDER BY date_key

        """).df()

    finally:

        con.close()

    data["date_key"] = pd.to_datetime(
    data["date_key"].astype(str),
    format="%Y-%m-%d"
    ).astype("datetime64[ns]")

    data = calculate_rates(data)

    data["gmv_previous_week"] = (

        data["gmv_inr"].shift(7)

    )

    data["gmv_wow_pct"] = (

        100 * safe_divide(

            data["gmv_inr"]
            - data["gmv_previous_week"],

            data["gmv_previous_week"]

        )

    )

    return data


def calculate_national_comparison(weekly):

    national = weekly.groupby(

        "dataset_week"

    )["gmv_inr"].sum()

    kolkata = weekly.loc[

        weekly["city"] == TARGET_CITY

    ].set_index("dataset_week")["gmv_inr"]

    national_change = float(

        national.loc[ANOMALY_WEEK]

        - national.loc[BASELINE_WEEK]

    )

    kolkata_change = float(

        kolkata.loc[ANOMALY_WEEK]

        - kolkata.loc[BASELINE_WEEK]

    )

    return {

        "national_week_20_gmv":
            float(national.loc[BASELINE_WEEK]),

        "national_week_21_gmv":
            float(national.loc[ANOMALY_WEEK]),

        "national_gmv_change":
            national_change,

        "kolkata_gmv_change":
            kolkata_change,

        "other_cities_gmv_change":

            national_change - kolkata_change

    }


def plot_anomaly(weekly, daily):

    target = weekly.loc[

        weekly["city"] == TARGET_CITY

    ]

    fig, axes = plt.subplots(

        2, 1,

        figsize=(12, 9)

    )

    # Weekly GMV trend

    axes[0].plot(

        target["dataset_week"],

        target["gmv_inr"] / 100000,

        marker="o",

        color="#0F766E",

        linewidth=2

    )

    axes[0].axvspan(

        20.5, 21.5,

        color="#DC2626",

        alpha=0.12,

        label="Anomaly week"

    )

    axes[0].set_title(
        "Kolkata Weekly GMV"
    )

    axes[0].set_ylabel("GMV (INR lakh)")

    axes[0].set_xlabel("Dataset week")

    axes[0].set_xticks(range(1, 27))

    axes[0].legend()

    axes[0].grid(alpha=0.2)

    # Daily GMV trend

    axes[1].plot(

        daily["date_key"],

        daily["gmv_inr"] / 1000,

        marker="o",

        color="#0F766E",

        linewidth=1.5

    )

    axes[1].axvspan(

        pd.Timestamp("2026-08-24"),

        pd.Timestamp("2026-08-31"),

        color="#DC2626",

        alpha=0.12,

        label="Week 21"

    )

    axes[1].set_title(
        "Daily GMV Around the Anomaly"
    )

    axes[1].set_ylabel("GMV (INR thousand)")

    axes[1].legend()

    axes[1].grid(alpha=0.2)

    fig.autofmt_xdate()

    fig.tight_layout()

    path = OUTPUT_DIR / "rca_anomaly_profile.png"

    fig.savefig(

        path,

        dpi=150,

        bbox_inches="tight"

    )

    plt.close(fig)

    return path


def main():

    OUTPUT_DIR.mkdir(

        parents=True,

        exist_ok=True

    )

    weekly = load_weekly_metrics()

    daily = load_daily_metrics()

    city_comparison = calculate_city_comparison(
        weekly
    )

    metric_comparison = (
        calculate_metric_comparison(weekly)
    )

    national = calculate_national_comparison(
        weekly
    )

    print("\nWEEKLY PANEL")

    print("=" * 80)

    print("Rows:", len(weekly))

    print("Cities:", weekly["city"].nunique())

    print(
        "Weeks:",
        weekly["dataset_week"].nunique()
    )

    print("\nCITY GMV COMPARISON")

    print("=" * 80)

    print(

        city_comparison.round(4).to_string(
            index=False
        )

    )

    print("\nKOLKATA METRIC COMPARISON")

    print("=" * 80)

    print(

        metric_comparison.round(4).to_string(
            index=False
        )

    )

    print("\nWEEK 21 DAILY BREAKDOWN")

    print("=" * 80)

    columns = [

        "date_key",

        "sessions",

        "total_orders",

        "delivered_orders",

        "payment_failed_orders",

        "gmv_inr",

        "gmv_wow_pct",

        "session_conversion_pct",

        "payment_failure_pct"

    ]

    print(

        daily.loc[

            daily["dataset_week"] == ANOMALY_WEEK,

            columns

        ].round(4).to_string(index=False)

    )

    print("\nNATIONAL CONTEXT")

    print("=" * 80)

    for key, value in national.items():

        print(f"{key}: {value:,.2f}")

    weekly.to_csv(

        OUTPUT_DIR / "rca_weekly_metrics.csv",

        index=False

    )

    daily.to_csv(

        OUTPUT_DIR / "rca_daily_metrics.csv",

        index=False

    )

    city_comparison.to_csv(

        OUTPUT_DIR / "rca_city_comparison.csv",

        index=False

    )

    metric_comparison.to_csv(

        OUTPUT_DIR / "rca_metric_comparison.csv",

        index=False

    )

    chart = plot_anomaly(weekly, daily)

    print(f"\nChart saved to: {chart}")


if __name__ == "__main__":

    main()
