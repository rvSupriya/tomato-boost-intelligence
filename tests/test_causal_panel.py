import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(
    0,
    str(ROOT / "analysis")
)

from prepare_causal_panel import (
    prepare_panel,
    validate_panel
)

@pytest.fixture(scope="module")
def panel():

    return prepare_panel()

def test_panel_validation(panel):

    validate_panel(panel)

def test_balanced_city_panel(panel):

    assert panel.groupby(
        "city"
    ).size().eq(112).all()

def test_experiment_groups(panel):

    groups = panel.groupby(
        "early_group"
    )["city"].nunique().to_dict()

    assert groups == {
        0: 5,
        1: 4
    }

def test_treatment_population(panel):

    assert panel["did"].sum() == 224

def test_control_remains_untreated(panel):

    controls = panel[
        panel["early_group"] == 0
    ]

    assert controls["treated"].sum() == 0

def test_pre_period_untreated(panel):

    pre = panel[
        panel["post_period"] == 0
    ]

    assert pre["treated"].sum() == 0

def test_no_negative_outcomes(panel):

    columns = [
        "delivered_orders",
        "gmv_inr",
        "sessions",
        "eligible_spend_inr"
    ]

    assert (
        panel[columns] >= 0
    ).all().all()

def test_four_experiment_cells(panel):

    counts = panel.groupby(
        ["early_group", "post_period"]
    ).size().to_dict()

    assert counts == {
        (0, 0): 280,
        (0, 1): 280,
        (1, 0): 224,
        (1, 1): 224
    }