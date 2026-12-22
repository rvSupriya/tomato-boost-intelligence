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

    select_top_segment,

    filter_segment,

    compare_segment_across_cities,

    calculate_daily_segment_pattern

)


@pytest.fixture(scope="module")
def data():

    return load_segment_data()


@pytest.fixture(scope="module")
def results(data):

    return investigate_kolkata(data)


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


def test_city_population(data):

    assert data["city"].nunique() == 9


def test_week_population(data):

    assert set(data["dataset_week"]) == (

        set(range(18, 24))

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

            0, 100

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


def test_suspect_dimensions(suspect):

    assert set(suspect) == set(DIMENSIONS)


def test_suspect_volume(results, suspect):

    selected = filter_segment(

        results["combined"],

        suspect

    )

    assert len(selected) == 1

    assert bool(

        selected["adequate_volume"].iloc[0]

    )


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
