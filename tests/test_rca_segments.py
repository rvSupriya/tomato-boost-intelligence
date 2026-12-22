import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest


ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(
    0,
    str(ROOT / "analysis" / "rca")
)

from investigate_segments import (
    DIMENSIONS,
    load_segment_data,
    compare_segments,
    investigate_kolkata,
    apply_hierarchical_baseline,
    select_top_segment,
    filter_segment,
    compare_segment_across_cities,
    calculate_daily_segment_pattern
)


# =========================================================
# FIXTURES
# =========================================================

@pytest.fixture(scope="module")
def data():
    return load_segment_data()


@pytest.fixture(scope="module")
def results(data):
    return investigate_kolkata(data)


@pytest.fixture(scope="module")
def ranked(results):
    return apply_hierarchical_baseline(
        results["combined"]
    )


@pytest.fixture(scope="module")
def suspect(results):
    return select_top_segment(
        results["combined"]
    )


@pytest.fixture(scope="module")
def cities(data, suspect):
    return compare_segment_across_cities(
        data,
        suspect
    )


@pytest.fixture(scope="module")
def daily(data, suspect):
    return calculate_daily_segment_pattern(
        data,
        suspect
    )


# =========================================================
# DATA QUALITY TESTS
# =========================================================

def test_city_population(data):
    assert data["city"].nunique() == 9


def test_week_population(data):
    assert set(data["dataset_week"]) == set(
        range(18, 24)
    )


def test_segment_grain(data):
    assert not data.duplicated(
        ["city", "date_key"] + DIMENSIONS
    ).any()


def test_order_status_reconciliation(data):
    assert (
        data["delivered_orders"]
        + data["cancelled_orders"]
        + data["payment_failed_orders"]
        == data["total_orders"]
    ).all()


# =========================================================
# SEGMENT RECONCILIATION TESTS
# =========================================================

@pytest.mark.parametrize(
    "segment_type",
    [
        "platform",
        "app_version",
        "payment_method",
        "combined"
    ]
)
def test_failure_count_reconciliation(
    results,
    segment_type
):
    result = results[segment_type]

    assert result[
        "payment_failed_orders_w20"
    ].sum() == 53

    assert result[
        "payment_failed_orders_w21"
    ].sum() == 648

    assert result[
        "failure_count_change"
    ].sum() == 595


@pytest.mark.parametrize(
    "segment_type",
    [
        "platform",
        "app_version",
        "payment_method",
        "combined"
    ]
)
def test_gmv_reconciliation(
    results,
    segment_type
):
    result = results[segment_type]

    assert result[
        "gmv_inr_w20"
    ].sum() == 1895020

    assert result[
        "gmv_inr_w21"
    ].sum() == 1498844

    assert result[
        "gmv_change_inr"
    ].sum() == -396176


def test_combined_order_reconciliation(results):
    combined = results["combined"]

    assert combined[
        "total_orders_w20"
    ].sum() == 3523

    assert combined[
        "total_orders_w21"
    ].sum() == 3485


def test_failure_rates_valid(results):
    combined = results["combined"]

    for column in [
        "failure_rate_w20_pct",
        "failure_rate_w21_pct"
    ]:
        assert combined[column].dropna().between(
            0,
            100
        ).all()


def test_excess_failure_formula(results):
    combined = results["combined"]

    valid = combined.loc[
        combined["has_baseline"]
    ]

    expected = (
        valid["payment_failed_orders_w21"]
        - valid["total_orders_w21"]
        * valid["failure_rate_w20_pct"]
        / 100
    )

    assert np.allclose(
        valid["excess_failures"],
        expected
    )


def test_failure_share_reconciliation(results):
    assert results["combined"][
        "share_of_net_failure_increase_pct"
    ].sum() == pytest.approx(100)


# =========================================================
# SUSPECT SELECTION TESTS
# =========================================================

def test_suspect_dimensions(suspect):
    assert set(suspect) == set(DIMENSIONS)


def test_suspect_volume(ranked, suspect):
    selected = filter_segment(
        ranked,
        suspect
    )

    assert len(selected) == 1

    assert bool(
        selected["screening_eligible"].iloc[0]
    )


# =========================================================
# CROSS-CITY VALIDATION TESTS
# =========================================================

def test_cross_city_contains_kolkata(cities):
    assert "Kolkata" in cities["city"].values


def test_cross_city_reconciliation(
    cities,
    results,
    suspect
):
    selected = filter_segment(
        results["combined"],
        suspect
    ).iloc[0]

    kolkata = cities.loc[
        cities["city"] == "Kolkata"
    ].iloc[0]

    assert kolkata[
        "payment_failed_orders_w21"
    ] == selected[
        "payment_failed_orders_w21"
    ]


# =========================================================
# DAILY INCIDENT VALIDATION
# =========================================================

def test_daily_segment_reconciliation(daily):
    week_21 = daily.loc[
        daily["dataset_week"] == 21
    ]

    assert week_21[
        "total_orders"
    ].sum() == 3485

    assert week_21[
        "payment_failed_orders"
    ].sum() == 648

    assert week_21[
        "delivered_orders"
    ].sum() == 2704

    assert week_21[
        "gmv_inr"
    ].sum() == 1498844


# =========================================================
# EDGE CASE AND FORMULA TESTS
# =========================================================

def test_invalid_dimension(data):
    with pytest.raises(ValueError):
        compare_segments(
            data,
            ["customer_id"]
        )


def test_new_segment_is_preserved():
    data = pd.DataFrame({
        "dataset_week": [20, 21],
        "platform": ["old", "new"],
        "total_orders": [100, 100],
        "delivered_orders": [95, 80],
        "cancelled_orders": [0, 0],
        "payment_failed_orders": [5, 20],
        "gmv_inr": [50000, 40000]
    })

    result = compare_segments(
        data,
        ["platform"]
    ).set_index("platform")

    assert len(result) == 2

    assert not bool(
        result.loc["new", "has_baseline"]
    )

    assert np.isnan(
        result.loc["new", "excess_failures"]
    )


def test_excess_failures_known_example():
    data = pd.DataFrame({
        "dataset_week": [20, 21],
        "platform": ["test", "test"],
        "total_orders": [100, 200],
        "delivered_orders": [95, 160],
        "cancelled_orders": [0, 0],
        "payment_failed_orders": [5, 40],
        "gmv_inr": [50000, 80000]
    })

    result = compare_segments(
        data,
        ["platform"]
    ).iloc[0]

    assert result[
        "expected_failures_w21"
    ] == pytest.approx(10)

    assert result[
        "excess_failures"
    ] == pytest.approx(30)


# =========================================================
# HIERARCHICAL BASELINE REGRESSION TESTS
# =========================================================

def test_new_release_baseline(ranked):
    selected = ranked.loc[
        (ranked["platform"] == "android")
        &
        (ranked["app_version"] == "7.4.0")
        &
        (ranked["payment_method"] == "upi")
    ].iloc[0]

    assert selected["benchmark_source"] == (
        "platform_payment_fallback"
    )

    assert selected[
        "benchmark_rate_pct"
    ] == pytest.approx(
        100 * 21 / 1468
    )


def test_new_release_expected_failures(ranked):
    selected = ranked.iloc[0]

    assert selected[
        "benchmark_expected_failures"
    ] == pytest.approx(
        940 * 21 / 1468
    )


def test_new_release_excess_failures(ranked):
    selected = ranked.iloc[0]

    assert selected[
        "benchmark_excess_failures"
    ] == pytest.approx(
        606 - 940 * 21 / 1468
    )


def test_correct_suspect_identification(suspect):
    assert suspect == {
        "platform": "android",
        "app_version": "7.4.0",
        "payment_method": "upi"
    }


def test_suspect_failure_concentration(
    results,
    suspect
):
    selected = filter_segment(
        results["combined"],
        suspect
    ).iloc[0]

    assert selected[
        "payment_failed_orders_w21"
    ] == 606

    assert selected[
        "total_orders_w21"
    ] == 940


def test_exact_baseline_preserved(ranked):
    exact = ranked.loc[
        ranked["benchmark_source"] == "exact_segment"
    ]

    assert not exact.empty

    assert np.allclose(
        exact["benchmark_rate_pct"],
        exact["failure_rate_w20_pct"]
    )
