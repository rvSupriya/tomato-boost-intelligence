from pathlib import Path
import sys

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf


ROOT = Path(__file__).resolve().parents[1]
OUTPUT_DIR = ROOT / "outputs"

sys.path.insert(0, str(ROOT / "scripts"))

from db import get_connection

from prepare_causal_panel import (
    prepare_panel,
    validate_panel
)

from fixed_effects_did import fit_did_model

from event_study import event_column


OUTCOMES = [
    "delivered_orders",
    "gmv_inr"
]


def fit_clustered_model(data, formula):

    return smf.ols(
        formula,
        data=data,
        missing="raise"
    ).fit(
        cov_type="cluster",
        cov_kwds={
            "groups": data["city"],
            "use_correction": True,
            "df_correction": True
        },
        use_t=True
    )


def summarize_effect(model, term):

    ci = model.conf_int().loc[term]

    return {
        "effect": float(model.params[term]),
        "standard_error": float(model.bse[term]),
        "ci_lower": float(ci.iloc[0]),
        "ci_upper": float(ci.iloc[1]),
        "p_value": float(model.pvalues[term])
    }


# CHECK 1: Leave one city out

def leave_one_city_out(panel):

    results = []

    for outcome in OUTCOMES:

        primary = fit_did_model(
            panel,
            outcome,
            "M3"
        )

        primary_effect = float(
            primary.params["did"]
        )

        for city in sorted(panel["city"].unique()):

            subset = panel.loc[
                panel["city"] != city
            ].copy()

            model = fit_did_model(
                subset,
                outcome,
                "M3"
            )

            result = summarize_effect(
                model,
                "did"
            )

            result.update({

                "outcome": outcome,

                "excluded_city": city,

                "remaining_cities":
                    subset["city"].nunique(),

                "observations": len(subset),

                "primary_effect":
                    primary_effect,

                "change_pct":
                    100 * (
                        result["effect"]
                        - primary_effect
                    ) / abs(primary_effect)
                    if primary_effect != 0
                    else None,

                "same_direction":
                    np.sign(result["effect"])
                    == np.sign(primary_effect)

            })

            results.append(result)

    return pd.DataFrame(results)


# CHECK 2: Fake launch before actual launch

def placebo_launch(panel):

    data = panel.loc[
        panel["post_period"] == 0
    ].copy()

    placebo_date = pd.Timestamp(
        "2026-05-04"
    )

    data["placebo_post"] = (
        data["date_key"] >= placebo_date
    ).astype(int)

    data["placebo_did"] = (
        data["early_group"]
        * data["placebo_post"]
    )

    results = []

    for outcome in OUTCOMES:

        formula = (
            f"{outcome} ~ placebo_did "
            "+ C(city) + C(date_key) "
            "+ rain_mm + festival"
        )

        model = fit_clustered_model(
            data,
            formula
        )

        result = summarize_effect(
            model,
            "placebo_did"
        )

        result.update({

            "outcome": outcome,

            "placebo_date":
                placebo_date.date().isoformat(),

            "observations": len(data),

            "placebo_treated_city_days":
                int(data["placebo_did"].sum()),

            "significant_at_5_pct":
                result["p_value"] < 0.05

        })

        results.append(result)

    return pd.DataFrame(results)


# CHECK 3: Differential growth trends

def differential_trend_check(panel):

    data = panel.copy()

    data["time_index"] = (
        data["date_key"]
        - data["date_key"].min()
    ).dt.days

    data["early_trend"] = (
        data["early_group"]
        * data["time_index"]
    )

    results = []

    for outcome in OUTCOMES:

        primary = fit_did_model(
            data,
            outcome,
            "M3"
        )

        formula = (
            f"{outcome} ~ did "
            "+ C(city) + C(date_key) "
            "+ rain_mm + festival "
            "+ early_trend"
        )

        adjusted = fit_clustered_model(
            data,
            formula
        )

        for name, model in [

            ("primary_M3", primary),

            ("M3_with_group_trend", adjusted)

        ]:

            result = summarize_effect(
                model,
                "did"
            )

            result.update({

                "outcome": outcome,

                "specification": name,

                "incremental_total":
                    result["effect"]
                    * int(data["did"].sum())

            })

            results.append(result)

    return pd.DataFrame(results)


# CHECK 4: Attribution boundary sensitivity

def attribution_boundary_check():

    con = get_connection(read_only=True)

    try:

        result = con.execute("""
            WITH spend AS (

                SELECT
                    SUM(eligible_spend_inr)
                        AS eligible_spend_inr

                FROM analytics.mart_city_daily

                WHERE LOWER(launch_group) = 'early'

                AND date_key BETWEEN
                    DATE '2026-06-01'
                    AND DATE '2026-07-26'

            ),

            attribution AS (

                SELECT

                    COUNT(*) AS attributed_orders,

                    SUM(attributed_gmv_inr)
                        AS attributed_gmv_inr,

                    SUM(
                        CASE
                            WHEN order_date
                                <= DATE '2026-07-26'
                            THEN attributed_gmv_inr
                            ELSE 0
                        END
                    ) AS aligned_gmv_inr,

                    SUM(
                        CASE
                            WHEN order_date
                                > DATE '2026-07-26'
                            THEN attributed_gmv_inr
                            ELSE 0
                        END
                    ) AS boundary_gmv_inr,

                    SUM(
                        CASE
                            WHEN order_date
                                > DATE '2026-07-26'
                            THEN 1
                            ELSE 0
                        END
                    ) AS boundary_orders

                FROM analytics.fact_attribution

                WHERE city IN (
                    'Bengaluru',
                    'Chennai',
                    'Hyderabad',
                    'Pune'
                )

                AND click_date BETWEEN
                    DATE '2026-06-01'
                    AND DATE '2026-07-26'

            )

            SELECT

                spend.*,

                attribution.*,

                attributed_gmv_inr
                    / NULLIF(eligible_spend_inr, 0)
                    AS click_cohort_roas,

                aligned_gmv_inr
                    / NULLIF(eligible_spend_inr, 0)
                    AS period_aligned_roas,

                100.0 * boundary_gmv_inr
                    / NULLIF(attributed_gmv_inr, 0)
                    AS boundary_gmv_pct

            FROM spend
            CROSS JOIN attribution

        """).df()

    finally:

        con.close()

    return result


# CHECK 5: Joint pre-trend diagnostic

def joint_pretrend_check(panel):

    data = panel.copy()

    event_columns = []
    pre_columns = []

    for week in sorted(
        data["event_week"].unique()
    ):

        if week == -1:

            continue

        column = event_column(week)

        data[column] = (

            (data["event_week"] == week)

            &

            (data["early_group"] == 1)

        ).astype(int)

        event_columns.append(column)

        if week < -1:

            pre_columns.append(column)

    results = []

    for outcome in OUTCOMES:

        formula = (

            f"{outcome} ~ "

            "C(city) + C(date_key) "

            "+ rain_mm + festival + "

            + " + ".join(event_columns)

        )

        model = fit_clustered_model(
            data,
            formula
        )

        covariance = model.cov_params().loc[
            pre_columns,
            pre_columns
        ].to_numpy()

        rank = np.linalg.matrix_rank(
            covariance
        )

        restrictions = len(pre_columns)

        result = {

            "outcome": outcome,

            "restrictions": restrictions,

            "covariance_rank": int(rank),

            "city_clusters":
                data["city"].nunique(),

            "f_statistic": None,

            "p_value": None,

            "status": "rank_deficient"

        }

        if rank == restrictions:

            hypothesis = ", ".join(

                f"{column} = 0"

                for column in pre_columns

            )

            test = model.f_test(hypothesis)

            result.update({

                "f_statistic": float(
                    np.asarray(
                        test.fvalue
                    ).item()
                ),

                "p_value": float(
                    np.asarray(
                        test.pvalue
                    ).item()
                ),

                "status": "estimated"

            })

        results.append(result)

    return pd.DataFrame(results)


def main():

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    panel = prepare_panel()

    validate_panel(panel)

    checks = [

        (
            "LEAVE-ONE-CITY-OUT",
            "robustness_leave_one_out.csv",
            leave_one_city_out
        ),

        (
            "PLACEBO LAUNCH",
            "robustness_placebo.csv",
            placebo_launch
        ),

        (
            "DIFFERENTIAL TREND ADJUSTMENT",
            "robustness_trend.csv",
            differential_trend_check
        ),

        (
            "ATTRIBUTION BOUNDARY",
            "robustness_boundary.csv",
            lambda _: attribution_boundary_check()
        ),

        (
            "JOINT PRE-TREND TEST",
            "robustness_joint_pretrend.csv",
            joint_pretrend_check
        )

    ]

    for title, filename, function in checks:

        print(f"\n{title}")
        print("=" * 80)

        result = function(panel)

        print(
            result.round(4).to_string(
                index=False
            )
        )

        result.to_csv(
            OUTPUT_DIR / filename,
            index=False
        )

    print(
        "\nAll robustness checks completed."
    )

    print(
        "Sensitivity checks are diagnostic, "
        "not independent proof of causality."
    )


if __name__ == "__main__":

    main()
