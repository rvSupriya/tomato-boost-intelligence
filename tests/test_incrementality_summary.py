import sys
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(
    0,
    str(ROOT / "analysis")
)

from incrementality_summary import build_summary


@pytest.fixture(scope="module")
def summary():

    return build_summary()


def test_primary_specification(summary):

    assert summary["specification"] == "M3"


def test_experiment_population(summary):

    assert summary["observations"] == 1008
    assert summary["treated_city_days"] == 224
    assert summary["city_clusters"] == 9


def test_bootstrap_population(summary):

    assert summary["bootstrap_draws"] == 512


@pytest.mark.parametrize(
    "outcome",
    ["delivered_orders", "gmv_inr"]
)
def test_outcome_reconciliation(summary, outcome):

    row = summary["outcomes"][outcome]

    assert (
        row["observed_total"]
        - row["counterfactual_total"]
    ) == pytest.approx(
        row["incremental_total"]
    )


@pytest.mark.parametrize(
    "outcome",
    ["delivered_orders", "gmv_inr"]
)
def test_significance_consistency(summary, outcome):

    row = summary["outcomes"][outcome]

    expected = (
        row["conventional_p_value"] < 0.05
        and row["wild_bootstrap_p_value"] < 0.05
    )

    assert row[
        "significant_at_5_pct_both_methods"
    ] == expected


def test_incremental_roas(summary):

    ads = summary["advertising"]

    gmv = summary["outcomes"]["gmv_inr"]

    assert ads["incremental_roas"] == pytest.approx(

        gmv["incremental_total"]
        / ads["eligible_spend_inr"]

    )


def test_conventional_roas(summary):

    ads = summary["advertising"]

    assert ads["conventional_roas"] == pytest.approx(

        ads["attributed_gmv_inr"]
        / ads["eligible_spend_inr"]

    )


def test_roas_confidence_interval(summary):

    ads = summary["advertising"]

    assert (

        ads["iroas_ci_lower"]
        <= ads["incremental_roas"]
        <= ads["iroas_ci_upper"]

    )


def test_required_limitations(summary):

    assert len(summary["limitations"]) >= 8

def test_causal_evidence_status(summary):

    assert summary["causal_evidence_status"] == (
        "provisional_assumption_dependent"
    )


def test_robustness_coverage(summary):

    robustness = summary["robustness"]

    assert robustness["leave_one_out_models"] == 18

    assert len(
        robustness["joint_pretrend"]
    ) == 2


def test_trend_adjusted_roas(summary):

    robustness = summary["robustness"]

    expected = (

        robustness[
            "trend_adjusted_incremental_gmv"
        ]

        / summary["advertising"][
            "eligible_spend_inr"
        ]

    )

    assert robustness[
        "trend_adjusted_incremental_roas"
    ] == pytest.approx(expected)