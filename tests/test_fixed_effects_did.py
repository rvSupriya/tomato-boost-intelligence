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

from baseline_did import estimate_did

from fixed_effects_did import (
    estimate_all_models,
    calculate_adjusted_roas
)


@pytest.fixture(scope="module")
def panel():

    return prepare_panel()


@pytest.fixture(scope="module")
def results(panel):

    return estimate_all_models(panel)


def test_model_count(results):

    assert len(results) == 6


def test_model_population(results):

    assert results[
        "observations"
    ].eq(1008).all()

    assert results[
        "city_clusters"
    ].eq(9).all()


@pytest.mark.parametrize(
    "outcome",
    ["delivered_orders", "gmv_inr"]
)
def test_m1_matches_baseline(
    panel,
    results,
    outcome
):

    baseline = estimate_did(
        panel,
        outcome
    )

    m1 = results.loc[

        (results["outcome"] == outcome)

        &

        (results["specification"] == "M1")

    ].iloc[0]

    assert m1[
        "effect_per_city_day"
    ] == pytest.approx(

        baseline["did_effect_per_city_day"],

        abs=0.00001

    )


def test_finite_coefficients(results):

    assert np.isfinite(

        results["effect_per_city_day"]

    ).all()


def test_standard_errors(results):

    assert np.isfinite(
        results["standard_error"]
    ).all()

    assert (
        results["standard_error"] > 0
    ).all()


def test_p_values(results):

    assert results[
        "p_value"
    ].between(0, 1).all()


def test_confidence_intervals(results):

    assert (

        results["ci_lower_per_city_day"]

        <= results["effect_per_city_day"]

    ).all()

    assert (

        results["effect_per_city_day"]

        <= results["ci_upper_per_city_day"]

    ).all()


def test_incremental_total(results):

    expected = (

        results["effect_per_city_day"]

        * results["treated_city_days"]

    )

    assert np.allclose(

        results["incremental_total"],

        expected

    )


def test_counterfactual_reconciliation(results):

    expected = (

        results["observed_total"]

        - results["counterfactual_total"]

    )

    assert np.allclose(

        results["incremental_total"],

        expected

    )


def test_roas_model_count(panel, results):

    roas = calculate_adjusted_roas(
        panel,
        results
    )

    assert len(roas) == 3


def test_roas_calculation(panel, results):

    roas = calculate_adjusted_roas(
        panel,
        results
    )

    expected = (

        roas["incremental_gmv_inr"]

        / roas["eligible_spend_inr"]

    )

    assert np.allclose(

        roas["incremental_roas"],

        expected

    )


def test_roas_confidence_intervals(
    panel,
    results
):

    roas = calculate_adjusted_roas(
        panel,
        results
    )

    assert (

        roas["iroas_ci_lower"]

        <= roas["incremental_roas"]

    ).all()

    assert (

        roas["incremental_roas"]

        <= roas["iroas_ci_upper"]

    ).all()


def test_conventional_roas_constant(
    panel,
    results
):

    roas = calculate_adjusted_roas(
        panel,
        results
    )

    assert np.allclose(

        roas["conventional_roas"],

        5692062 / 1904663.64

    )
