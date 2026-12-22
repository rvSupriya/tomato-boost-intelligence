import sys
from pathlib import Path

import numpy as np
import pytest


ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(
    0,
    str(ROOT / "analysis" / "rca")
)

from alternative_explanations import (
    analyze_weather,
    analyze_weather_correlation,
    analyze_demand_and_ads,
    analyze_restaurants,
    summarize_restaurant_concentration,
    analyze_payment_controls
)

from profile_anomaly import (
    load_weekly_metrics,
    load_daily_metrics
)

from investigate_segments import (
    load_segment_data,
    investigate_kolkata,
    select_top_segment
)


@pytest.fixture(scope="module")
def weekly():
    return load_weekly_metrics()


@pytest.fixture(scope="module")
def daily():
    return load_daily_metrics()


@pytest.fixture(scope="module")
def segment_data():
    return load_segment_data()


@pytest.fixture(scope="module")
def suspect(segment_data):

    results = investigate_kolkata(
        segment_data
    )

    return select_top_segment(
        results["combined"]
    )


@pytest.fixture(scope="module")
def weather(weekly):
    return analyze_weather(weekly)


@pytest.fixture(scope="module")
def correlations(daily):
    return analyze_weather_correlation(daily)


@pytest.fixture(scope="module")
def demand_ads(weekly):

    return analyze_demand_and_ads(
        weekly
    ).set_index("metric")


@pytest.fixture(scope="module")
def restaurants(suspect):
    return analyze_restaurants(suspect)


@pytest.fixture(scope="module")
def concentration(restaurants):

    return summarize_restaurant_concentration(
        restaurants
    )


@pytest.fixture(scope="module")
def controls(segment_data, suspect):

    return analyze_payment_controls(
        segment_data,
        suspect
    ).set_index("comparison_group")


def test_weather_city_population(weather):

    assert len(weather) == 9

    assert weather["city"].nunique() == 9


def test_kolkata_rain_increase(weather):

    target = weather.loc[
        weather["city"] == "Kolkata"
    ].iloc[0]

    assert target["rain_w20_mm"] == pytest.approx(
        12.9714,
        abs=0.001
    )

    assert target["rain_w21_mm"] == pytest.approx(
        34.3857,
        abs=0.001
    )


def test_weather_correlation_population(correlations):

    assert len(correlations) == 12


def test_correlation_bounds(correlations):

    for column in [
        "pearson_correlation",
        "spearman_correlation"
    ]:

        assert correlations[column].dropna().between(
            -1.000001,
            1.000001
        ).all()


def test_correlation_observations(correlations):

    expected = {
        "all_six_weeks": 42,

        "excluding_anomaly_week": 35,

        "anomaly_week_only": 7
    }

    for period, count in expected.items():

        subset = correlations.loc[
            correlations["period"] == period
        ]

        assert (
            subset["observations"] == count
        ).all()


def test_sessions_reconciliation(demand_ads):

    assert demand_ads.loc[
        "sessions",
        "absolute_change"
    ] == -282


def test_order_attempt_reconciliation(demand_ads):

    assert demand_ads.loc[
        "total_orders",
        "absolute_change"
    ] == -38


def test_delivered_order_reconciliation(demand_ads):

    assert demand_ads.loc[
        "delivered_orders",
        "absolute_change"
    ] == -640


def test_attempt_rate_improved(demand_ads):

    assert demand_ads.loc[
        "order_attempt_pct",
        "absolute_change"
    ] > 0


def test_ctr_valid(demand_ads):

    for week in ["week_20", "week_21"]:

        assert 0 <= demand_ads.loc[
            "ctr_pct",
            week
        ] <= 100


def test_restaurant_order_reconciliation(restaurants):

    assert restaurants[
        "total_orders"
    ].sum() == 940


def test_restaurant_failure_reconciliation(restaurants):

    assert restaurants[
        "payment_failed_orders"
    ].sum() == 606


def test_restaurant_grain(restaurants):

    assert restaurants[
        "restaurant_id"
    ].is_unique


def test_restaurant_failure_share(restaurants):

    assert restaurants[
        "failure_share_pct"
    ].sum() == pytest.approx(100)


def test_restaurant_cumulative_share(restaurants):

    values = restaurants[
        "cumulative_failure_share_pct"
    ]

    assert values.is_monotonic_increasing

    assert values.iloc[-1] == pytest.approx(100)


def test_restaurant_concentration_bounds(concentration):

    assert (
        0
        <= concentration["top_10_failure_share_pct"]
        <= 100
    )


def test_affected_restaurant_count(concentration):

    assert (
        0
        < concentration["restaurants_with_payment_failures"]
        <= concentration["restaurants_with_segment_orders"]
        <= 120
    )


def test_control_group_population(controls):

    assert len(controls) == 5


def test_suspect_control_reconciliation(controls):

    target = controls.loc["suspect_segment"]

    assert target["total_orders"] == 940

    assert target["payment_failed_orders"] == 606

    assert target["failure_rate_pct"] == pytest.approx(
        100 * 606 / 940
    )


def test_other_version_comparison(controls):

    target = controls.loc[
        "same_platform_payment_other_versions"
    ]

    assert target["total_orders"] == 583

    assert target["payment_failed_orders"] == 9


def test_other_payment_comparison(controls):

    target = controls.loc[
        "same_version_other_payment_methods"
    ]

    assert target["total_orders"] == 434

    assert target["payment_failed_orders"] == 12


def test_control_failure_rates_valid(controls):

    assert controls[
        "failure_rate_pct"
    ].dropna().between(0, 100).all()