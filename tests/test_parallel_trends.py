import sys
from pathlib import Path

import numpy as np
import pytest


ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(
    0,
    str(ROOT / "analysis")
)

from prepare_causal_panel import prepare_panel

from parallel_trends import (
    calculate_weekly_trends,
    test_pre_trends as run_pretrend_test
)


@pytest.fixture(scope="module")
def panel():

    return prepare_panel()


def test_weekly_trend_grain(panel):

    weekly = calculate_weekly_trends(panel)

    assert len(weekly) == 32

    assert not weekly.duplicated(
        ["dataset_week", "launch_group"]
    ).any()


def test_weekly_coverage(panel):

    weekly = calculate_weekly_trends(panel)

    assert weekly["dataset_week"].nunique() == 16

    assert weekly["launch_group"].nunique() == 2


@pytest.mark.parametrize(
    "outcome",
    ["delivered_orders", "gmv_inr"]
)
def test_pretrend_population(panel, outcome):

    result = run_pretrend_test(
        panel,
        outcome
    )

    assert result["observations"] == 504

    assert result["cities"] == 9


@pytest.mark.parametrize(
    "outcome",
    ["delivered_orders", "gmv_inr"]
)
def test_pretrend_statistics(panel, outcome):

    result = run_pretrend_test(
        panel,
        outcome
    )

    assert np.isfinite(
        result["daily_differential_trend"]
    )

    assert 0 <= result["p_value"] <= 1

    assert (

        result["ci_lower"]

        <= result["daily_differential_trend"]

        <= result["ci_upper"]

    )
