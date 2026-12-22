import sys
from pathlib import Path

import numpy as np
import pytest


ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(

    0,

    str(ROOT / "analysis" / "rca")

)

from profile_anomaly import (

    load_weekly_metrics,

    load_daily_metrics,

    calculate_city_comparison,

    calculate_metric_comparison,

    calculate_national_comparison

)


@pytest.fixture(scope="module")
def weekly():

    return load_weekly_metrics()


@pytest.fixture(scope="module")
def daily():

    return load_daily_metrics()


@pytest.fixture(scope="module")
def cities(weekly):

    return calculate_city_comparison(weekly)


@pytest.fixture(scope="module")
def metrics(weekly):

    return calculate_metric_comparison(

        weekly

    ).set_index("metric")


def test_weekly_population(weekly):

    assert len(weekly) == 234

    assert weekly["city"].nunique() == 9

    assert weekly["dataset_week"].nunique() == 26


def test_weekly_grain(weekly):

    assert not weekly.duplicated(

        ["city", "dataset_week"]

    ).any()


def test_complete_weeks(weekly):

    assert weekly["city_days"].eq(7).all()


def test_total_gmv(weekly):

    assert weekly["gmv_inr"].sum() == (
        440228493
    )


def test_total_sessions(weekly):

    assert weekly["sessions"].sum() == (
        4520144
    )


def test_order_status_reconciliation(weekly):

    assert (

        weekly["delivered_orders"]

        + weekly["cancelled_orders"]

        + weekly["payment_failed_orders"]

        == weekly["total_orders"]

    ).all()


def test_gmv_identity(weekly):

    reconstructed = (

        weekly["sessions"]

        * weekly["session_conversion_pct"]

        / 100

        * weekly["aov_inr"]

    )

    assert np.allclose(

        reconstructed,

        weekly["gmv_inr"]

    )


def test_conversion_identity(weekly):

    reconstructed = (

        weekly["order_attempt_pct"]

        * weekly["order_success_pct"]

        / 100

    )

    assert np.allclose(

        reconstructed,

        weekly["session_conversion_pct"]

    )


def test_city_comparison_population(cities):

    assert len(cities) == 9


def test_kolkata_baseline_gmv(metrics):

    assert metrics.loc[

        "gmv_inr", "week_20"

    ] == 1895020


def test_kolkata_anomaly_gmv(metrics):

    assert metrics.loc[

        "gmv_inr", "week_21"

    ] == 1498844


def test_kolkata_gmv_decline(metrics):

    assert metrics.loc[

        "gmv_inr", "absolute_change"

    ] == -396176


def test_kolkata_gmv_decline_pct(metrics):

    assert metrics.loc[

        "gmv_inr", "relative_change_pct"

    ] == pytest.approx(

        -20.9062,

        abs=0.001

    )


def test_daily_population(daily):

    assert len(daily) == 42

    assert daily["date_key"].nunique() == 42


def test_daily_date_continuity(daily):

    gaps = daily["date_key"].diff().dropna()

    assert gaps.dt.days.eq(1).all()


def test_daily_weekly_reconciliation(daily):

    week_21 = daily.loc[

        daily["dataset_week"] == 21

    ]

    assert len(week_21) == 7

    assert week_21["gmv_inr"].sum() == 1498844


def test_national_gmv_change(weekly):

    result = calculate_national_comparison(

        weekly

    )

    assert result["national_gmv_change"] == (
        114736
    )


def test_other_cities_gmv_change(weekly):

    result = calculate_national_comparison(

        weekly

    )

    assert result["other_cities_gmv_change"] == (
        510912
    )
