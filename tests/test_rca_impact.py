import sys
from pathlib import Path

import numpy as np
import pytest


ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(
    0,
    str(ROOT / "analysis" / "rca")
)

from estimate_incident_impact import (
    build_incident_summary
)

from profile_anomaly import (
    load_weekly_metrics
)

from investigate_segments import (
    load_segment_data
)


@pytest.fixture(scope="module")
def impact():

    return build_incident_summary(
        load_weekly_metrics(),
        load_segment_data()
    )


@pytest.fixture(scope="module")
def summary(impact):
    return impact[0]


@pytest.fixture(scope="module")
def scenarios(impact):
    return impact[1]


@pytest.fixture(scope="module")
def daily(impact):
    return impact[2]


def test_suspect_segment(summary):

    assert summary["suspect_segment"] == {
        "platform": "android",
        "app_version": "7.4.0",
        "payment_method": "upi"
    }


def test_attempts(summary):
    assert summary["segment_attempts"] == 940


def test_failures(summary):

    assert summary[
        "segment_payment_failures"
    ] == 606


def test_benchmark_rate(summary):

    assert summary[
        "benchmark_failure_rate_pct"
    ] == pytest.approx(
        100 * 21 / 1468
    )


def test_expected_failures(summary):

    assert summary[
        "expected_failures"
    ] == pytest.approx(
        940 * 21 / 1468
    )


def test_excess_failures(summary):

    assert summary[
        "benchmark_excess_failures"
    ] == pytest.approx(
        606 - 940 * 21 / 1468
    )


def test_observed_gmv_decline(summary):

    assert summary[
        "observed_gmv_decline_inr"
    ] == 396176


def test_failure_share(summary):

    assert summary[
        "failure_share_pct"
    ] == pytest.approx(
        100 * 606 / 648
    )


def test_scenario_population(scenarios):

    assert len(scenarios) == 9

    assert scenarios[
        "aov_assumption"
    ].nunique() == 3


def test_recovery_rate_population(scenarios):

    assert set(
        scenarios["recovery_rate_pct"]
    ) == {50, 75, 100}


def test_aov_positive(scenarios):

    assert (
        scenarios["assumed_aov_inr"] > 0
    ).all()


def test_recovered_order_formula(
    summary,
    scenarios
):

    expected = (
        summary["benchmark_excess_failures"]
        * scenarios["recovery_rate_pct"]
        / 100
    )

    assert np.allclose(
        scenarios["estimated_recovered_orders"],
        expected
    )


def test_recovered_gmv_formula(scenarios):

    expected = (
        scenarios["estimated_recovered_orders"]
        * scenarios["assumed_aov_inr"]
    )

    assert np.allclose(
        scenarios["estimated_recovered_gmv_inr"],
        expected
    )


def test_scenario_gmv_formula(scenarios):

    assert np.allclose(
        scenarios["scenario_week21_gmv_inr"],
        1498844
        + scenarios["estimated_recovered_gmv_inr"]
    )


def test_daily_attempt_reconciliation(daily):

    assert daily["total_orders"].sum() == 940


def test_daily_failure_reconciliation(daily):

    assert daily[
        "payment_failed_orders"
    ].sum() == 606


def test_daily_excess_reconciliation(
    daily,
    summary
):

    assert daily[
        "benchmark_excess_failures"
    ].sum() == pytest.approx(
        summary["benchmark_excess_failures"]
    )


def test_incident_window(summary):

    window = summary["incident_window"]

    assert window["first_observed_date"] == (
        "2026-08-24"
    )

    assert window["last_observed_date"] == (
        "2026-08-29"
    )

    assert window[
        "days_with_segment_orders"
    ] == 6


def test_restaurant_impact(summary):

    impact = summary["restaurant_impact"]

    assert impact[
        "restaurants_with_payment_failures"
    ] == 117

    assert impact[
        "cuisines_with_payment_failures"
    ] == 8


def test_technical_causation_not_claimed(summary):

    assert summary[
        "technical_cause_verified"
    ] is False


def test_limitations_documented(summary):

    assert len(summary["limitations"]) >= 5
