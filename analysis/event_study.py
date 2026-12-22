from pathlib import Path

import numpy as np
import pandas as pd

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import statsmodels.formula.api as smf

from prepare_causal_panel import (
    prepare_panel,
    validate_panel
)


ROOT = Path(__file__).resolve().parents[1]

OUTPUT_DIR = ROOT / "outputs"

REFERENCE_WEEK = -1


def event_column(event_week):

    if event_week < 0:

        return f"event_m{abs(event_week)}"

    return f"event_p{event_week}"


def estimate_event_study(panel, outcome):

    data = panel.copy()

    event_weeks = sorted(
        data["event_week"].unique()
    )

    columns = []

    for week in event_weeks:

        if week == REFERENCE_WEEK:

            continue

        column = event_column(week)

        data[column] = (

            (data["event_week"] == week)

            &

            (data["early_group"] == 1)

        ).astype(int)

        columns.append(column)

    formula = (

        f"{outcome} ~ "

        "C(city) + C(date_key) "

        "+ rain_mm + festival + "

        + " + ".join(columns)

    )

    model = smf.ols(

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

    confidence_intervals = model.conf_int()

    results = []

    for week in event_weeks:

        if week == REFERENCE_WEEK:

            results.append({

                "outcome": outcome,

                "event_week": week,

                "dataset_week": week + 9,

                "effect": 0.0,

                "ci_lower": 0.0,

                "ci_upper": 0.0,

                "p_value": np.nan,

                "is_reference": True

            })

            continue

        column = event_column(week)

        results.append({

            "outcome": outcome,

            "event_week": week,

            "dataset_week": week + 9,

            "effect":
                model.params[column],

            "ci_lower":
                confidence_intervals.loc[
                    column
                ].iloc[0],

            "ci_upper":
                confidence_intervals.loc[
                    column
                ].iloc[1],

            "p_value":
                model.pvalues[column],

            "is_reference": False

        })

    return pd.DataFrame(results)


def plot_event_study(results):

    fig, axes = plt.subplots(
        2, 1, figsize=(11, 9)
    )

    outcomes = [

        (
            "delivered_orders",
            "Delivered orders per city-day"
        ),

        (
            "gmv_inr",
            "GMV per city-day (INR)"
        )

    ]

    for ax, (outcome, label) in zip(
        axes, outcomes
    ):

        data = results[
            results["outcome"] == outcome
        ]

        errors = np.vstack([

            data["effect"] - data["ci_lower"],

            data["ci_upper"] - data["effect"]

        ])

        ax.errorbar(

            data["event_week"],

            data["effect"],

            yerr=errors,

            fmt="o-",

            color="#0D9488",

            capsize=4,

            linewidth=1.5

        )

        ax.axhline(
            0,
            color="gray",
            linestyle="--"
        )

        ax.axvline(
            -0.5,
            color="#DC2626",
            linestyle="--",
            label="Boost launch"
        )

        ax.axvspan(
            -8.5,
            -0.5,
            color="gray",
            alpha=0.07
        )

        ax.set_xticks(range(-8, 8))

        ax.set_ylabel(label)

        ax.set_xlabel(
            "Weeks relative to early launch"
        )

        ax.grid(alpha=0.2)

        ax.legend()

    fig.suptitle(

        "Boost Event Study: Dynamic Treatment Effects",

        fontsize=15,

        fontweight="bold"

    )

    fig.tight_layout()

    path = OUTPUT_DIR / "event_study.png"

    fig.savefig(

        path,

        dpi=150,

        bbox_inches="tight"

    )

    plt.close(fig)

    return path


def main():

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    panel = prepare_panel()

    validate_panel(panel)

    results = pd.concat([

        estimate_event_study(
            panel,
            "delivered_orders"
        ),

        estimate_event_study(
            panel,
            "gmv_inr"
        )

    ], ignore_index=True)

    print("EVENT STUDY RESULTS")

    print("=" * 80)

    print(
        results.round(4).to_string(
            index=False
        )
    )

    results.to_csv(

        OUTPUT_DIR / "event_study.csv",

        index=False

    )

    chart = plot_event_study(results)

    print(f"\nChart saved to: {chart}")

    print(
        "Reference period: Week 8."
    )

    print(
        "Intervals are pointwise, not simultaneous."
    )

    print(
        "Interpret individual weekly significance "
        "with caution."
    )


if __name__ == "__main__":

    main()
