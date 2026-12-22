import sys
from pathlib import Path

import numpy as np
import pytest


ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(

    0,

    str(ROOT / "analysis" / "rca")

)

from profile_anomaly import load_weekly_metrics

from decompose_gmv import (

    calculate_gmv,

    shapley_decomposition,

    decompose_weekly_gmv,

    reconcile_delivered_orders

)


@pytest.fixture(scope="module")
def weekly():

    return load_weekly_metrics()


@pytest.fixture(scope="module")
def level_1(weekly):

    return decompose_weekly_gmv(
        weekly,
        level=1
    )


@pytest.fixture(scope="module")
def level_2(weekly):

    return decompose_weekly_gmv(
        weekly,
        level=2
    )


@pytest.fixture(scope="module")
def orders(weekly):

    return reconcile_delivered_orders(
        weekly
    )


def test_gmv_product():

    assert calculate_gmv({

        "traffic": 100,

        "conversion": 0.2,

        "aov": 500

    }) == 10000


def test_shapley_no_change():

    before = {"a": 10, "b": 20}

    result = shapley_decomposition(
        before,
        before
    )

    assert result == {
        "a": 0,
        "b": 0
    }


def test_shapley_single_factor():

    result = shapley_decomposition(

        {"a": 10, "b": 20},

        {"a": 15, "b": 20}

    )

    assert result["a"] == pytest.approx(100)

    assert result["b"] == pytest.approx(0)


def test_shapley_interaction():

    result = shapley_decomposition(

        {"a": 2, "b": 3},

        {"a": 4, "b": 5}

    )

    assert result["a"] == pytest.approx(8)

    assert result["b"] == pytest.approx(6)

    assert sum(result.values()) == pytest.approx(14)


def test_shapley_order_invariance():

    first = shapley_decomposition(

        {"a": 2, "b": 3},

        {"a": 4, "b": 5}

    )

    second = shapley_decomposition(

        {"b": 3, "a": 2},

        {"b": 5, "a": 4}

    )

    assert first == pytest.approx(second)


def test_shapley_mismatched_factors():

    with pytest.raises(ValueError):

        shapley_decomposition(

            {"a": 10},

            {"b": 20}

        )


def test_shapley_invalid_values():

    with pytest.raises(ValueError):

        shapley_decomposition(

            {"a": 10},

            {"a": np.nan}

        )


def test_level_1_factor_count(level_1):

    assert len(level_1) == 3


def test_level_2_factor_count(level_2):

    assert len(level_2) == 4


def test_level_1_reconciliation(level_1):

    assert level_1[
        "contribution_inr"
    ].sum() == pytest.approx(

        -396176,

        abs=0.01

    )


def test_level_2_reconciliation(level_2):

    assert level_2[
        "contribution_inr"
    ].sum() == pytest.approx(

        -396176,

        abs=0.01

    )


def test_level_1_percentage_reconciliation(
    level_1
):

    assert level_1[
        "share_of_net_change_pct"
    ].sum() == pytest.approx(100)


def test_level_2_percentage_reconciliation(
    level_2
):

    assert level_2[
        "share_of_net_change_pct"
    ].sum() == pytest.approx(100)


def test_order_reconciliation(orders):

    assert orders[
        "delivered_order_contribution"
    ].sum() == -640


def test_payment_failure_contribution(orders):

    result = orders.set_index("factor")

    assert result.loc[

        "payment_failures",

        "delivered_order_contribution"

    ] == -595


def test_order_attempt_contribution(orders):

    result = orders.set_index("factor")

    assert result.loc[

        "order_attempts",

        "delivered_order_contribution"

    ] == -38


def test_cancellation_contribution(orders):

    result = orders.set_index("factor")

    assert result.loc[

        "cancellations",

        "delivered_order_contribution"

    ] == -7


def test_order_percentage_reconciliation(
    orders
):

    assert orders[
        "share_of_net_change_pct"
    ].sum() == pytest.approx(100)
