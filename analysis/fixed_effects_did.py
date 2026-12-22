from pathlib import Path

import pandas as pd
import statsmodels.formula.api as smf

from prepare_causal_panel import (
    prepare_panel,
    validate_panel
)

from baseline_did import estimate_did


ROOT = Path(__file__).resolve().parents[1]

OUTPUT_DIR = ROOT / "outputs"


SPECIFICATIONS = {

    "M1": "C(city) + C(date_key)",

    "M2": "C(city) + C(date_key) + rain_mm",

    "M3": (
        "C(city) + C(date_key) "
        "+ rain_mm + festival"
    )

}


def fit_did_model(
    panel,
    outcome,
    specification="M3"
):

    controls = SPECIFICATIONS[
        specification
    ]

    formula = (
        f"{outcome} ~ did + {controls}"
    )

    model = smf.ols(
        formula=formula,
        data=panel,
        missing="raise"
    ).fit(

        cov_type="cluster",

        cov_kwds={
            "groups": panel["city"],
            "use_correction": True,
            "df_correction": True
        },

        use_t=True

    )

    return model


def summarize_model(
    panel,
    model,
    outcome,
    specification
):

    coefficient = float(
        model.params["did"]
    )

    standard_error = float(
        model.bse["did"]
    )

    p_value = float(
        model.pvalues["did"]
    )

    confidence_interval = (
        model.conf_int().loc["did"]
    )

    ci_lower = float(
        confidence_interval.iloc[0]
    )

    ci_upper = float(
        confidence_interval.iloc[1]
    )

    treated = panel[
        panel["did"] == 1
    ].copy()

    treated_city_days = len(treated)

    observed_total = float(
        treated[outcome].sum()
    )

    incremental_total = (
        coefficient * treated_city_days
    )

    counterfactual_total = (
        observed_total - incremental_total
    )

    uplift_pct = (

        100.0 * incremental_total
        / counterfactual_total

        if counterfactual_total != 0

        else None

    )

    return {

        "outcome": outcome,

        "specification": specification,

        "observations": int(model.nobs),

        "city_clusters":
            panel["city"].nunique(),

        "treated_city_days":
            treated_city_days,

        "effect_per_city_day":
            coefficient,

        "standard_error":
            standard_error,

        "ci_lower_per_city_day":
            ci_lower,

        "ci_upper_per_city_day":
            ci_upper,

        "p_value": p_value,

        "observed_total":
            observed_total,

        "counterfactual_total":
            counterfactual_total,

        "incremental_total":
            incremental_total,

        "incremental_ci_lower":
            ci_lower * treated_city_days,

        "incremental_ci_upper":
            ci_upper * treated_city_days,

        "uplift_pct": uplift_pct,

        "r_squared":
            float(model.rsquared),

        "adjusted_r_squared":
            float(model.rsquared_adj)

    }


def estimate_all_models(panel):

    results = []

    for outcome in [
        "delivered_orders",
        "gmv_inr"
    ]:

        for specification in SPECIFICATIONS:

            model = fit_did_model(

                panel,
                outcome,
                specification

            )

            result = summarize_model(

                panel,
                model,
                outcome,
                specification

            )

            results.append(result)

    return pd.DataFrame(results)


def calculate_adjusted_roas(
    panel,
    results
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

    if spend <= 0:

        raise ValueError(
            "Treatment spend must be positive."
        )

    gmv_models = results[
        results["outcome"] == "gmv_inr"
    ]

    comparisons = []

    for _, row in gmv_models.iterrows():

        comparisons.append({

            "specification":
                row["specification"],

            "eligible_spend_inr":
                spend,

            "attributed_gmv_inr":
                attributed_gmv,

            "incremental_gmv_inr":
                row["incremental_total"],

            "conventional_roas":
                attributed_gmv / spend,

            "incremental_roas":
                row["incremental_total"] / spend,

            "iroas_ci_lower":
                row["incremental_ci_lower"] / spend,

            "iroas_ci_upper":
                row["incremental_ci_upper"] / spend,

            "p_value":
                row["p_value"]

        })

    return pd.DataFrame(comparisons)


def main():

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    panel = prepare_panel()

    validate_panel(panel)

    results = estimate_all_models(panel)

    print("FIXED-EFFECTS DID RESULTS")

    print("=" * 80)

    columns = [

        "outcome",

        "specification",

        "effect_per_city_day",

        "standard_error",

        "ci_lower_per_city_day",

        "ci_upper_per_city_day",

        "p_value",

        "incremental_total",

        "uplift_pct"

    ]

    print(
        results[columns].round(4).to_string(
            index=False
        )
    )

    print("\nBASELINE RECONCILIATION")

    print("=" * 80)

    for outcome in [
        "delivered_orders",
        "gmv_inr"
    ]:

        baseline = estimate_did(
            panel,
            outcome
        )

        m1 = results.loc[

            (results["outcome"] == outcome)

            &

            (results["specification"] == "M1"),

            "effect_per_city_day"

        ].iloc[0]

        difference = (

            m1

            - baseline["did_effect_per_city_day"]

        )

        print(
            f"{outcome}: "
            f"Difference = {difference:.8f}"
        )

    roas = calculate_adjusted_roas(
        panel,
        results
    )

    print("\nADJUSTED ROAS COMPARISON")

    print("=" * 80)

    print(
        roas.round(4).to_string(
            index=False
        )
    )

    primary = results[
        results["specification"] == "M3"
    ]

    print("\nPRIMARY MODEL: M3")

    print("=" * 80)

    for _, row in primary.iterrows():

        print(
            f"\nOutcome: {row['outcome']}"
        )

        print(
            f"Incremental total: "
            f"{row['incremental_total']:,.2f}"
        )

        print(
            "95% confidence interval: "
            f"[{row['incremental_ci_lower']:,.2f}, "
            f"{row['incremental_ci_upper']:,.2f}]"
        )

        print(
            f"p-value: {row['p_value']:.6f}"
        )

    results.to_csv(

        OUTPUT_DIR / "fixed_effects_did.csv",

        index=False

    )

    roas.to_csv(

        OUTPUT_DIR / "adjusted_roas.csv",

        index=False

    )

    print(
        "\nFixed-effects estimation completed."
    )

    print(
        "Caution: Conventional cluster-robust "
        "inference may be unreliable with "
        "only nine city clusters."
    )


if __name__ == "__main__":

    main()
