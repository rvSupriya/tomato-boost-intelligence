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

from robustness_checks import (
    leave_one_city_out,
    placebo_launch,
    differential_trend_check,
    attribution_boundary_check,
    joint_pretrend_check
)


@pytest.fixture(scope="module")
def panel():

    return prepare_panel()


@pytest.fixture(scope="module")
def loo(panel):

    return leave_one_city_out(panel)


@pytest.fixture(scope="module")
def placebo(panel):

    return placebo_launch(panel)


@pytest.fixture(scope="module")
def trends(panel):

    return differential_trend_check(panel)


@pytest.fixture(scope="module")
def boundary():

    return attribution_boundary_check().iloc[0]


@pytest.fixture(scope="module")
def joint(panel):

    return joint_pretrend_check(panel)


def test_loo_model_count(loo):

    assert len(loo) == 18


def test_loo_city_coverage(loo):

    assert loo["excluded_city"].nunique() == 9

    assert loo["remaining_cities"].eq(8).all()


def test_loo_population(loo):

    assert loo["observations"].eq(896).all()


def test_loo_finite_effects(loo):

    assert np.isfinite(loo["effect"]).all()


def test_loo_direction_consistency(loo):

    expected = (

        np.sign(loo["effect"])

        == np.sign(loo["primary_effect"])

    )

    assert (
        loo["same_direction"] == expected
    ).all()


def test_placebo_model_count(placebo):

    assert len(placebo) == 2


def test_placebo_population(placebo):

    assert placebo["observations"].eq(504).all()

    assert placebo[
        "placebo_treated_city_days"
    ].eq(112).all()


def test_placebo_p_values(placebo):

    assert placebo[
        "p_value"
    ].between(0, 1).all()


def test_trend_model_count(trends):

    assert len(trends) == 4


def test_trend_primary_reconciliation(trends):

    primary = trends.loc[

        trends["specification"] == "primary_M3"

    ].set_index("outcome")

    assert primary.loc[
        "delivered_orders",
        "effect"
    ] == pytest.approx(9.801791, abs=0.001)

    assert primary.loc[
        "gmv_inr",
        "effect"
    ] == pytest.approx(4899.021001, abs=0.001)


def test_boundary_spend(boundary):

    assert boundary[
        "eligible_spend_inr"
    ] == pytest.approx(1904663.64)


def test_boundary_attributed_gmv(boundary):

    assert boundary[
        "attributed_gmv_inr"
    ] == pytest.approx(5692062)


def test_boundary_reconciliation(boundary):

    assert (

        boundary["aligned_gmv_inr"]

        + boundary["boundary_gmv_inr"]

    ) == pytest.approx(
        boundary["attributed_gmv_inr"]
    )


def test_boundary_roas(boundary):

    assert boundary[
        "period_aligned_roas"
    ] <= boundary["click_cohort_roas"]


def test_joint_model_count(joint):

    assert len(joint) == 2


def test_joint_restrictions(joint):

    assert joint["restrictions"].eq(7).all()


def test_joint_p_values(joint):

    estimated = joint.loc[
        joint["status"] == "estimated"
    ]

    assert estimated[
        "p_value"
    ].between(0, 1).all()

    unavailable = joint.loc[
        joint["status"] == "rank_deficient"
    ]

    assert unavailable["p_value"].isna().all()
