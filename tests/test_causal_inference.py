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

from event_study import estimate_event_study

from wild_cluster_bootstrap import (
    wild_cluster_test
)


OUTCOMES = [
    "delivered_orders",
    "gmv_inr"
]


@pytest.fixture(scope="module")
def panel():

    return prepare_panel()


@pytest.fixture(scope="module")
def events(panel):

    return {

        outcome: estimate_event_study(
            panel,
            outcome
        )

        for outcome in OUTCOMES

    }


@pytest.fixture(scope="module")
def bootstrap(panel):

    return {

        outcome: wild_cluster_test(
            panel,
            outcome
        )

        for outcome in OUTCOMES

    }


@pytest.mark.parametrize(
    "outcome",
    OUTCOMES
)
def test_event_coverage(events, outcome):

    result = events[outcome]

    assert len(result) == 16

    assert set(
        result["event_week"]
    ) == set(range(-8, 8))


@pytest.mark.parametrize(
    "outcome",
    OUTCOMES
)
def test_reference_week(events, outcome):

    reference = events[outcome].loc[
        events[outcome]["is_reference"]
    ]

    assert len(reference) == 1

    assert reference.iloc[0][
        "event_week"
    ] == -1

    assert reference.iloc[0][
        "effect"
    ] == 0


@pytest.mark.parametrize(
    "outcome",
    OUTCOMES
)
def test_event_intervals(events, outcome):

    result = events[outcome]

    assert np.isfinite(
        result["effect"]
    ).all()

    assert (

        result["ci_lower"]

        <= result["effect"]

    ).all()

    assert (

        result["effect"]

        <= result["ci_upper"]

    ).all()


@pytest.mark.parametrize(
    "outcome",
    OUTCOMES
)
def test_bootstrap_draws(bootstrap, outcome):

    result = bootstrap[outcome]

    assert result["city_clusters"] == 9

    assert result["bootstrap_draws"] == 512


@pytest.mark.parametrize(
    "outcome",
    OUTCOMES
)
def test_bootstrap_p_value(bootstrap, outcome):

    result = bootstrap[outcome]

    assert (

        0 <= result["wild_bootstrap_p_value"] <= 1

    )

    assert result[
        "wild_bootstrap_p_value"
    ] == pytest.approx(

        result["extreme_draws"]

        / result["bootstrap_draws"]

    )


@pytest.mark.parametrize(
    "outcome",
    OUTCOMES
)
def test_bootstrap_model_reconciliation(
    bootstrap,
    outcome
):

    expected = {

        "delivered_orders": 9.8018,

        "gmv_inr": 4899.0210

    }

    assert bootstrap[outcome][
        "effect_per_city_day"
    ] == pytest.approx(

        expected[outcome],

        abs=0.001

    )
