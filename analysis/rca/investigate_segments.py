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

from profile_anomaly import (
    TARGET_CITY,
    BASELINE_WEEK,
    ANOMALY_WEEK
)


DIMENSIONS = [
    "platform",
    "app_version",
    "payment_method"
]

SEGMENT_TYPES = {
    "platform": ["platform"],
    "app_version": ["app_version"],
    "payment_method": ["payment_method"],
    "combined": DIMENSIONS
}

MIN_ORDERS = 30


def load_segment_data():
    con = get_connection(read_only=True)

    try:
        data = con.execute("""
            SELECT
                o.city,
                CAST(o.date_key AS VARCHAR) AS date_key,
                d.dataset_week,

                COALESCE(
                    CAST(o.platform AS VARCHAR),
                    'Unknown'
                ) AS platform,

                COALESCE(
                    CAST(o.app_version AS VARCHAR),
                    'Unknown'
                ) AS app_version,

                COALESCE(
                    CAST(o.payment_method AS VARCHAR),
                    'Unknown'
                ) AS payment_method,

                SUM(o.order_count)
                    AS total_orders,

                SUM(o.delivered_order_count)
                    AS delivered_orders,

                SUM(o.cancelled_order_count)
                    AS cancelled_orders,

                SUM(o.payment_failed_order_count)
                    AS payment_failed_orders,

                SUM(o.delivered_gmv_inr)
                    AS gmv_inr

            FROM analytics.fact_orders o

            JOIN analytics.dim_date d
                ON o.date_key = d.date_key

            WHERE d.dataset_week BETWEEN 18 AND 23

            GROUP BY 1, 2, 3, 4, 5, 6

            ORDER BY 1, 2, 4, 5, 6
        """).df()

    finally:
        con.close()

    data["date_key"] = pd.to_datetime(
        data["date_key"],
        format="%Y-%m-%d"
    ).astype("datetime64[ns]")

    return data


def safe_divide(numerator, denominator):
    return numerator / denominator.replace(0, np.nan)


def compare_segments(data, dimensions):

    if not dimensions or any(
        dimension not in DIMENSIONS + ["city"]
        for dimension in dimensions
    ):
        raise ValueError("Invalid segment dimensions")

    metrics = [
        "total_orders",
        "delivered_orders",
        "cancelled_orders",
        "payment_failed_orders",
        "gmv_inr"
    ]

    before = data.loc[
        data["dataset_week"] == BASELINE_WEEK
    ].groupby(dimensions)[metrics].sum()

    after = data.loc[
        data["dataset_week"] == ANOMALY_WEEK
    ].groupby(dimensions)[metrics].sum()

    result = before.join(
        after,
        how="outer",
        lsuffix="_w20",
        rsuffix="_w21"
    ).fillna(0).reset_index()

    result["failure_rate_w20_pct"] = (
        100 * safe_divide(
            result["payment_failed_orders_w20"],
            result["total_orders_w20"]
        )
    )

    result["failure_rate_w21_pct"] = (
        100 * safe_divide(
            result["payment_failed_orders_w21"],
            result["total_orders_w21"]
        )
    )

    result["failure_rate_change_pp"] = (
        result["failure_rate_w21_pct"]
        - result["failure_rate_w20_pct"]
    )

    result["failure_count_change"] = (
        result["payment_failed_orders_w21"]
        - result["payment_failed_orders_w20"]
    )

    result["expected_failures_w21"] = (
        result["total_orders_w21"]
        * result["failure_rate_w20_pct"]
        / 100
    )

    result["excess_failures"] = (
        result["payment_failed_orders_w21"]
        - result["expected_failures_w21"]
    )

    result["gmv_change_inr"] = (
        result["gmv_inr_w21"]
        - result["gmv_inr_w20"]
    )

    result["delivered_order_change"] = (
        result["delivered_orders_w21"]
        - result["delivered_orders_w20"]
    )

    result["has_baseline"] = (
        result["total_orders_w20"] > 0
    )

    result["adequate_volume"] = (
        (result["total_orders_w20"] >= MIN_ORDERS)
        &
        (result["total_orders_w21"] >= MIN_ORDERS)
    )

    net_change = result["failure_count_change"].sum()

    result["share_of_net_failure_increase_pct"] = (
        100 * result["failure_count_change"] / net_change
        if net_change != 0
        else np.nan
    )

    return result.sort_values(
        "excess_failures",
        ascending=False,
        na_position="last"
    ).reset_index(drop=True)


def investigate_kolkata(data):

    target = data.loc[
        data["city"] == TARGET_CITY
    ]

    results = {}

    for name, dimensions in SEGMENT_TYPES.items():
        results[name] = compare_segments(
            target,
            dimensions
        )

    return results


def apply_hierarchical_baseline(combined):
    """
    Use the exact segment's historical failure rate
    when sufficient baseline orders are available.

    Otherwise, use the historical failure rate for
    the same platform and payment method across
    app versions.

    Missing benchmarks remain undefined.
    """

    result = combined.copy()

    result["benchmark_rate_pct"] = np.nan
    result["benchmark_source"] = "unavailable"

    for index, row in result.iterrows():

        if row["total_orders_w20"] >= MIN_ORDERS:

            result.loc[index, "benchmark_rate_pct"] = (
                row["failure_rate_w20_pct"]
            )

            result.loc[index, "benchmark_source"] = (
                "exact_segment"
            )

        else:

            peers = result.loc[
                (result["platform"] == row["platform"])
                &
                (
                    result["payment_method"]
                    == row["payment_method"]
                )
            ]

            attempts = peers["total_orders_w20"].sum()

            failures = peers[
                "payment_failed_orders_w20"
            ].sum()

            if attempts >= MIN_ORDERS:

                result.loc[index, "benchmark_rate_pct"] = (
                    100 * failures / attempts
                )

                result.loc[index, "benchmark_source"] = (
                    "platform_payment_fallback"
                )

    result["benchmark_expected_failures"] = (
        result["total_orders_w21"]
        * result["benchmark_rate_pct"]
        / 100
    )

    result["benchmark_excess_failures"] = (
        result["payment_failed_orders_w21"]
        - result["benchmark_expected_failures"]
    )

    result["screening_eligible"] = (
        (result["total_orders_w21"] >= MIN_ORDERS)
        &
        result["benchmark_rate_pct"].notna()
    )

    return result.sort_values(
        "benchmark_excess_failures",
        ascending=False,
        na_position="last"
    ).reset_index(drop=True)


def select_top_segment(combined):

    ranked = apply_hierarchical_baseline(combined)

    candidates = ranked.loc[
        ranked["screening_eligible"]
        &
        (ranked["benchmark_excess_failures"] > 0)
    ]

    if candidates.empty:
        raise ValueError(
            "No eligible suspect segment found"
        )

    top = candidates.iloc[0]

    return {
        dimension: top[dimension]
        for dimension in DIMENSIONS
    }


def filter_segment(data, segment):

    mask = pd.Series(
        True,
        index=data.index
    )

    for dimension, value in segment.items():

        if dimension not in DIMENSIONS:
            raise ValueError("Invalid segment filter")

        mask &= data[dimension].eq(value)

    return data.loc[mask].copy()


def compare_segment_across_cities(data, segment):

    filtered = filter_segment(
        data,
        segment
    )

    result = compare_segments(
        filtered,
        ["city"]
    )

    # New versions may not have Week 20 history.
    # Compare their Week 21 failure rates directly.

    return result.sort_values(
        "failure_rate_w21_pct",
        ascending=False,
        na_position="last"
    ).reset_index(drop=True)


def calculate_daily_segment_pattern(data, segment):

    target = data.loc[
        data["city"] == TARGET_CITY
    ]

    selected = filter_segment(
        target,
        segment
    )

    metrics = [
        "total_orders",
        "payment_failed_orders",
        "delivered_orders",
        "gmv_inr"
    ]

    daily_all = target.groupby(
        ["date_key", "dataset_week"]
    )[metrics].sum()

    daily_selected = selected.groupby(
        ["date_key", "dataset_week"]
    )[metrics].sum()

    # Preserve dates before the new version appeared.
    # Zero attempts produce an undefined failure rate.

    daily_selected = daily_selected.reindex(
        daily_all.index,
        fill_value=0
    )

    daily_other = daily_all.subtract(
        daily_selected,
        fill_value=0
    )

    results = []

    for label, daily in [
        ("suspect_segment", daily_selected),
        ("other_segments", daily_other)
    ]:

        daily = daily.reset_index()

        daily["segment"] = label

        daily["payment_failure_pct"] = (
            100 * safe_divide(
                daily["payment_failed_orders"],
                daily["total_orders"]
            )
        )

        results.append(daily)

    return pd.concat(
        results,
        ignore_index=True
    ).sort_values(
        ["date_key", "segment"]
    ).reset_index(drop=True)


def plot_segment_findings(combined, daily, segment):

    fig, axes = plt.subplots(
        2,
        1,
        figsize=(12, 10)
    )

    combined = apply_hierarchical_baseline(combined)

    top = combined.loc[
        combined["screening_eligible"]
        &
        (combined["benchmark_excess_failures"] > 0)
    ].head(10).copy()

    top["label"] = (
        top["platform"].astype(str)
        + " | "
        + top["app_version"].astype(str)
        + " | "
        + top["payment_method"].astype(str)
    )

    top = top.iloc[::-1]

    axes[0].barh(
        top["label"],
        top["benchmark_excess_failures"],
        color="#DC2626"
    )

    axes[0].set_title(
        "Leading Segments by Benchmark-Adjusted "
        "Excess Payment Failures"
    )

    axes[0].set_xlabel(
        "Failures above historical benchmark expectation"
    )

    for index, value in enumerate(
        top["benchmark_excess_failures"]
    ):
        axes[0].text(
            value,
            index,
            f" {value:.1f}",
            va="center"
        )

    axes[0].margins(x=0.15)
    axes[0].grid(axis="x", alpha=0.2)
    axes[0].set_axisbelow(True)

    for label, color in [
        ("suspect_segment", "#DC2626"),
        ("other_segments", "#0F766E")
    ]:

        subset = daily.loc[
            daily["segment"] == label
        ]

        axes[1].plot(
            subset["date_key"],
            subset["payment_failure_pct"],
            marker="o",
            markersize=3,
            color=color,
            label=label.replace("_", " ")
        )

    axes[1].axvspan(
        pd.Timestamp("2026-08-24"),
        pd.Timestamp("2026-08-31"),
        color="#DC2626",
        alpha=0.08,
        label="Week 21"
    )

    segment_label = " | ".join(
        str(segment[d])
        for d in DIMENSIONS
    )

    axes[1].set_title(
        "Daily Payment Failure Rate: "
        + segment_label
    )

    axes[1].set_ylabel("Failure rate (%)")
    axes[1].set_ylim(0, 105)
    axes[1].legend()
    axes[1].grid(alpha=0.2)

    fig.autofmt_xdate()
    fig.tight_layout()

    path = OUTPUT_DIR / "rca_segment_findings.png"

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

    data = load_segment_data()

    results = investigate_kolkata(data)

    results["combined"] = apply_hierarchical_baseline(
        results["combined"]
    )

    print("\nSEGMENT DATA")
    print("=" * 80)

    print("Rows:", len(data))
    print("Cities:", data["city"].nunique())
    print("Platforms:", data["platform"].unique())
    print("App versions:", data["app_version"].unique())
    print("Payment methods:", data["payment_method"].unique())

    for name, result in results.items():

        print(f"\n{name.upper()} ANALYSIS")
        print("=" * 80)

        columns = SEGMENT_TYPES[name] + [
            "total_orders_w20",
            "total_orders_w21",
            "payment_failed_orders_w20",
            "payment_failed_orders_w21",
            "failure_rate_w20_pct",
            "failure_rate_w21_pct",
            "failure_rate_change_pp",
            "failure_count_change",
            "excess_failures",
            "gmv_change_inr",
            "adequate_volume"
        ]

        print(
            result[columns]
            .head(20)
            .round(4)
            .to_string(index=False)
        )

        result.to_csv(
            OUTPUT_DIR / f"rca_segment_{name}.csv",
            index=False
        )

    print("\nBENCHMARK-ADJUSTED SEGMENT RANKING")
    print("=" * 80)

    columns = DIMENSIONS + [
        "total_orders_w21",
        "payment_failed_orders_w21",
        "failure_rate_w21_pct",
        "benchmark_source",
        "benchmark_rate_pct",
        "benchmark_expected_failures",
        "benchmark_excess_failures",
        "screening_eligible"
    ]

    print(
        results["combined"][columns]
        .head(20)
        .round(4)
        .to_string(index=False)
    )

    segment = select_top_segment(
        results["combined"]
    )

    print("\nLEADING SUSPECT SEGMENT")
    print("=" * 80)

    for key, value in segment.items():
        print(f"{key}: {value}")

    selected = filter_segment(
        results["combined"],
        segment
    ).iloc[0]

    print("\nSUSPECT SEGMENT IMPACT")
    print("=" * 80)

    total_failures = results["combined"][
        "payment_failed_orders_w21"
    ].sum()

    total_attempts = results["combined"][
        "total_orders_w21"
    ].sum()

    failure_share = (
        100 * selected["payment_failed_orders_w21"]
        / total_failures
        if total_failures > 0
        else np.nan
    )

    attempt_share = (
        100 * selected["total_orders_w21"]
        / total_attempts
        if total_attempts > 0
        else np.nan
    )

    print(
        "Week 21 attempts:",
        int(selected["total_orders_w21"])
    )

    print(
        "Week 21 payment failures:",
        int(selected["payment_failed_orders_w21"])
    )

    print(
        "Observed failure rate (%):",
        round(selected["failure_rate_w21_pct"], 4)
    )

    print(
        "Benchmark source:",
        selected["benchmark_source"]
    )

    print(
        "Benchmark failure rate (%):",
        round(selected["benchmark_rate_pct"], 4)
    )

    print(
        "Expected failures:",
        round(selected["benchmark_expected_failures"], 4)
    )

    print(
        "Benchmark-adjusted excess failures:",
        round(selected["benchmark_excess_failures"], 4)
    )

    print(
        "Share of Kolkata Week 21 failures (%):",
        round(failure_share, 4)
    )

    print(
        "Share of Kolkata Week 21 attempts (%):",
        round(attempt_share, 4)
    )

    cities = compare_segment_across_cities(
        data,
        segment
    )

    print("\nSAME SEGMENT ACROSS CITIES")
    print("=" * 80)

    columns = [
        "city",
        "total_orders_w20",
        "total_orders_w21",
        "payment_failed_orders_w20",
        "payment_failed_orders_w21",
        "failure_rate_w20_pct",
        "failure_rate_w21_pct",
        "failure_rate_change_pp",
        "excess_failures"
    ]

    print(
        cities[columns]
        .round(4)
        .to_string(index=False)
    )

    daily = calculate_daily_segment_pattern(
        data,
        segment
    )

    print("\nWEEK 21 DAILY SEGMENT PATTERN")
    print("=" * 80)

    columns = [
        "date_key",
        "segment",
        "total_orders",
        "payment_failed_orders",
        "payment_failure_pct"
    ]

    print(
        daily.loc[
            daily["dataset_week"] == ANOMALY_WEEK,
            columns
        ].round(4).to_string(index=False)
    )

    cities.to_csv(
        OUTPUT_DIR / "rca_segment_cross_city.csv",
        index=False
    )

    daily.to_csv(
        OUTPUT_DIR / "rca_segment_daily.csv",
        index=False
    )

    chart = plot_segment_findings(
        results["combined"],
        daily,
        segment
    )

    print(f"\nChart saved to: {chart}")

    print(
        "\nLeading segment is an investigative "
        "candidate, not a verified technical cause."
    )

    print(
        "Fallback benchmarks are descriptive "
        "historical comparisons, not causal estimates."
    )


if __name__ == "__main__":
    main()
