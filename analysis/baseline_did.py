from pathlib import Path

import pandas as pd

from prepare_causal_panel import (
    prepare_panel,
    validate_panel
)


ROOT = Path(__file__).resolve().parents[1]

OUTPUT_DIR = ROOT / "outputs"


def estimate_did(panel, outcome):

    group_means = panel.groupby(
        ["early_group", "post_period"]
    )[outcome].mean()

    treated_pre = float(
        group_means.loc[(1, 0)]
    )

    treated_post = float(
        group_means.loc[(1, 1)]
    )

    control_pre = float(
        group_means.loc[(0, 0)]
    )

    control_post = float(
        group_means.loc[(0, 1)]
    )

    treated_change = (
        treated_post - treated_pre
    )

    control_change = (
        control_post - control_pre
    )

    did_effect = (
        treated_change - control_change
    )

    treated_city_days = int(
        panel["did"].sum()
    )

    counterfactual_daily = (
        treated_pre + control_change
    )

    observed_total = (
        treated_post * treated_city_days
    )

    counterfactual_total = (
        counterfactual_daily
        * treated_city_days
    )

    incremental_total = (
        did_effect * treated_city_days
    )

    uplift_pct = (

        100.0 * incremental_total
        / counterfactual_total

        if counterfactual_total != 0

        else None

    )

    return {

        "outcome": outcome,

        "treated_pre_mean": treated_pre,

        "treated_post_mean": treated_post,

        "control_pre_mean": control_pre,

        "control_post_mean": control_post,

        "treated_change": treated_change,

        "control_change": control_change,

        "did_effect_per_city_day": did_effect,

        "treated_city_days": treated_city_days,

        "counterfactual_daily":
            counterfactual_daily,

        "observed_total": observed_total,

        "counterfactual_total":
            counterfactual_total,

        "incremental_total":
            incremental_total,

        "uplift_pct": uplift_pct

    }


def calculate_roas_comparison(
    panel,
    gmv_result
):

    treated = panel[
        panel["did"] == 1
    ]

    spend = float(
        treated["eligible_spend_inr"].sum()
    )

    attributed_gmv = float(
        treated["attributed_gmv_inr"].sum()
    )

    attributed_orders = float(
        treated["attributed_orders"].sum()
    )

    incremental_gmv = gmv_result[
        "incremental_total"
    ]

    conventional_roas = (

        attributed_gmv / spend

        if spend > 0

        else None

    )

    incremental_roas = (

        incremental_gmv / spend

        if spend > 0

        else None

    )

    return {

        "method": "unadjusted_did",

        "treated_cities":
            treated["city"].nunique(),

        "treated_city_days": len(treated),

        "period_start":
            treated["date_key"].min().date(),

        "period_end":
            treated["date_key"].max().date(),

        "eligible_spend_inr": spend,

        "attributed_orders":
            attributed_orders,

        "attributed_gmv_inr":
            attributed_gmv,

        "incremental_gmv_inr":
            incremental_gmv,

        "conventional_roas":
            conventional_roas,

        "incremental_roas":
            incremental_roas

    }


def main():

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    panel = prepare_panel()

    validate_panel(panel)

    orders_result = estimate_did(
        panel,
        "delivered_orders"
    )

    gmv_result = estimate_did(
        panel,
        "gmv_inr"
    )

    results = pd.DataFrame([
        orders_result,
        gmv_result
    ])

    print("BASELINE DIFFERENCE-IN-DIFFERENCES")

    print("=" * 70)

    for result in [
        orders_result,
        gmv_result
    ]:

        print(
            f"\nOUTCOME: "
            f"{result['outcome']}"
        )

        print("-" * 70)

        for key, value in result.items():

            if isinstance(value, float):

                print(f"{key}: {value:,.4f}")

            else:

                print(f"{key}: {value}")

    comparison = calculate_roas_comparison(
        panel,
        gmv_result
    )

    print("\nROAS COMPARISON")

    print("=" * 70)

    for key, value in comparison.items():

        if isinstance(value, float):

            print(f"{key}: {value:,.4f}")

        else:

            print(f"{key}: {value}")

    results.to_csv(

        OUTPUT_DIR / "baseline_did.csv",

        index=False

    )

    pd.DataFrame([comparison]).to_csv(

        OUTPUT_DIR / "baseline_roas.csv",

        index=False

    )

    print(
        "\nBaseline DiD estimation "
        "completed successfully."
    )

    print(
        "These are unadjusted estimates "
        "without confidence intervals."
    )


if __name__ == "__main__":

    main()
