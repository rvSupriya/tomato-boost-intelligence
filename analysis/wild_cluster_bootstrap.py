from pathlib import Path
from itertools import product

import numpy as np
import pandas as pd

from prepare_causal_panel import (
    prepare_panel,
    validate_panel
)

from fixed_effects_did import fit_did_model


ROOT = Path(__file__).resolve().parents[1]

OUTPUT_DIR = ROOT / "outputs"


def wild_cluster_test(panel, outcome):

    model = fit_did_model(
        panel,
        outcome,
        "M3"
    )

    X = np.asarray(
        model.model.exog,
        dtype=float
    )

    y = np.asarray(
        model.model.endog,
        dtype=float
    )

    names = model.model.exog_names

    treatment_index = names.index("did")

    cities = panel["city"].to_numpy()

    unique_cities, cluster_index = np.unique(

        cities,

        return_inverse=True

    )

    n = len(y)

    k = X.shape[1]

    G = len(unique_cities)

    # Restricted model under H0: beta = 0.

    X_restricted = np.delete(

        X,

        treatment_index,

        axis=1

    )

    restricted_beta = np.linalg.lstsq(

        X_restricted,

        y,

        rcond=None

    )[0]

    restricted_fitted = (

        X_restricted @ restricted_beta

    )

    restricted_residuals = (

        y - restricted_fitted

    )

    # Reusable OLS projection matrix.

    X_pinv = np.linalg.pinv(X)

    treatment_weights = X_pinv[
        treatment_index, :
    ]

    correction = (

        G / (G - 1)

        * (n - 1) / (n - k)

    )

    def calculate_t(y_star):

        beta = X_pinv @ y_star

        residuals = y_star - X @ beta

        scores = np.bincount(

            cluster_index,

            weights=(
                treatment_weights
                * residuals
            ),

            minlength=G

        )

        variance = (

            correction

            * np.sum(scores ** 2)

        )

        se = np.sqrt(variance)

        if se <= 0:

            return np.nan

        return (

            beta[treatment_index] / se

        )

    observed_t = calculate_t(y)

    if not np.isfinite(observed_t):

        raise ValueError(
            "Invalid observed t-statistic."
        )

    if not np.isclose(

        observed_t,

        model.tvalues["did"],

        rtol=1e-5,

        atol=1e-7

    ):

        raise ValueError(
            "Bootstrap t-statistic does not "
            "reconcile with the original model."
        )

    bootstrap_t = []

    for signs in product(

        [-1.0, 1.0],

        repeat=G

    ):

        signs = np.asarray(signs)

        observation_weights = signs[
            cluster_index
        ]

        y_star = (

            restricted_fitted

            +

            restricted_residuals

            * observation_weights

        )

        t_star = calculate_t(y_star)

        if np.isfinite(t_star):

            bootstrap_t.append(t_star)

    bootstrap_t = np.asarray(
        bootstrap_t
    )

    if len(bootstrap_t) != 2 ** G:

        raise ValueError(
            "Some bootstrap statistics are invalid."
        )

    extreme = np.sum(

        np.abs(bootstrap_t)

        >= abs(observed_t) - 1e-10

    )

    bootstrap_p = (

        extreme / len(bootstrap_t)

    )

    return {

        "outcome": outcome,

        "specification": "M3",

        "city_clusters": G,

        "bootstrap_draws":
            len(bootstrap_t),

        "effect_per_city_day":
            model.params["did"],

        "observed_t":
            observed_t,

        "conventional_p_value":
            model.pvalues["did"],

        "wild_bootstrap_p_value":
            bootstrap_p,

        "extreme_draws":
            int(extreme)

    }


def main():

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    panel = prepare_panel()

    validate_panel(panel)

    results = []

    for outcome in [

        "delivered_orders",

        "gmv_inr"

    ]:

        print(
            f"Running bootstrap for {outcome}..."
        )

        results.append(

            wild_cluster_test(
                panel,
                outcome
            )

        )

    results = pd.DataFrame(results)

    print("\nWILD CLUSTER BOOTSTRAP")

    print("=" * 80)

    print(

        results.round(6).to_string(
            index=False
        )

    )

    results.to_csv(

        OUTPUT_DIR / "wild_bootstrap.csv",

        index=False

    )

    print(
        "\nAll Rademacher sign combinations "
        "evaluated."
    )

    print(
        "Bootstrap inference remains approximate "
        "with few non-randomly assigned clusters."
    )


if __name__ == "__main__":

    main()
