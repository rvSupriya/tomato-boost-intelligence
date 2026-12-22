import sys
from pathlib import Path

import pandas as pd
import pytest


ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(
    0,
    str(ROOT / "analysis")
)

from prepare_causal_panel import prepare_panel

from baseline_did import (
    estimate_did,
    calculate_roas_comparison
)


@pytest.fixture(scope="module")
def panel():

    return prepare_panel()


@pytest.mark.parametrize(
    "treated_post,expected_effect",
    [
        (130, 20),
        (110, 0),
        (100, -10)
    ]
)
def test_synthetic_did(
    treated_post,
    expected_effect
):

    synthetic = pd.DataFrame({

        "early_group": [1, 1, 0, 0],

        "post_period": [0, 1, 0, 1],

        "did": [0, 1, 0, 0],

        "outcome": [
            100,
            treated_post,
            80,
            90
        ]

    })

    result = estimate_did(
        synthetic,
        "outcome"
    )

    assert result[
        "did_effect_per_city_day"
    ] == pytest.approx(expected_effect)


@pytest.mark.parametrize(
    "outcome",
    ["delivered_orders", "gmv_inr"]
)
def test_counterfactual_reconciliation(
    panel,
    outcome
):

    result = estimate_did(
        panel,
        outcome
    )

    assert (

        result["observed_total"]
        - result["counterfactual_total"]

    ) == pytest.approx(
        result["incremental_total"]
    )


def test_incremental_orders(panel):

    result = estimate_did(
        panel,
        "delivered_orders"
    )

    assert result[
        "incremental_total"
    ] == pytest.approx(1891.4)


def test_incremental_gmv(panel):

    result = estimate_did(
        panel,
        "gmv_inr"
    )

    assert result[
        "incremental_total"
    ] == pytest.approx(922347.8)


def test_treated_city_days(panel):

    result = estimate_did(
        panel,
        "delivered_orders"
    )

    assert result[
        "treated_city_days"
    ] == 224


def test_roas_comparison(panel):

    gmv_result = estimate_did(
        panel,
        "gmv_inr"
    )

    comparison = calculate_roas_comparison(
        panel,
        gmv_result
    )

    assert comparison[
        "eligible_spend_inr"
    ] == pytest.approx(1904663.64)

    assert comparison[
        "attributed_gmv_inr"
    ] == pytest.approx(5692062)

    assert comparison[
        "conventional_roas"
    ] == pytest.approx(
        5692062 / 1904663.64
    )

    assert comparison[
        "incremental_roas"
    ] == pytest.approx(
        922347.8 / 1904663.64
    )


def test_observed_treated_orders(panel):

    result = estimate_did(
        panel,
        "delivered_orders"
    )

    assert result[
        "observed_total"
    ] == pytest.approx(106084)


def test_observed_treated_gmv(panel):

    result = estimate_did(
        panel,
        "gmv_inr"
    )

    assert result[
        "observed_total"
    ] == pytest.approx(60976139)
