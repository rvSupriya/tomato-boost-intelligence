from pathlib import Path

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


def calculate_weekly_trends(panel):

    weekly = panel.groupby(
        ["dataset_week", "launch_group"]
    ).agg(

        avg_daily_orders=(
            "delivered_orders", "mean"
        ),

        avg_daily_gmv_inr=(
            "gmv_inr", "mean"
        ),

        avg_daily_sessions=(
            "sessions", "mean"
        )

    ).reset_index()

    return weekly


def test_pre_trends(panel, outcome):

    pre = panel[
        panel["post_period"] == 0
    ].copy()

    pre["time_index"] = (
        pre["date_key"]
        - pre["date_key"].min()
    ).dt.days

    pre["differential_trend"] = (
        pre["early_group"]
        * pre["time_index"]
    )

    formula = (
        f"{outcome} ~ "
        "C(city) + C(date_key) "
        "+ differential_trend "
        "+ rain_mm + festival"
    )

    model = smf.ols(
        formula,
        data=pre
    ).fit(

        cov_type="cluster",

        cov_kwds={
            "groups": pre["city"]
        },

        use_t=True
    )

    coefficient = model.params[
        "differential_trend"
    ]

    p_value = model.pvalues[
        "differential_trend"
    ]

    confidence_interval = model.conf_int().loc[
        "differential_trend"
    ]

    return {

        "outcome": outcome,

        "observations": len(pre),

        "cities": pre["city"].nunique(),

        "daily_differential_trend":
            coefficient,

        "weekly_differential_trend":
            coefficient * 7,

        "standard_error":
            model.bse["differential_trend"],

        "ci_lower":
            confidence_interval.iloc[0],

        "ci_upper":
            confidence_interval.iloc[1],

        "p_value": p_value

    }


def plot_weekly_trends(weekly):

    fig, axes = plt.subplots(
        2,
        1,
        figsize=(11, 9)
    )

    outcomes = [

        (
            "avg_daily_orders",
            "Average daily delivered orders"
        ),

        (
            "avg_daily_gmv_inr",
            "Average daily GMV (INR)"
        )

    ]

    colors = {
        "early": "#0D9488",
        "late": "#64748B"
    }

    for ax, (column, label) in zip(
        axes, outcomes
    ):

        for group in ["early", "late"]:

            data = weekly[
                weekly["launch_group"] == group
            ]

            ax.plot(

                data["dataset_week"],

                data[column],

                marker="o",

                linewidth=2,

                color=colors[group],

                label=f"{group.title()} cities"

            )

        ax.axvline(

            x=8.5,

            color="#DC2626",

            linestyle="--",

            label="Early Boost launch"

        )

        ax.axvspan(
            0.5,
            8.5,
            alpha=0.06,
            color="gray"
        )

        ax.set_ylabel(label)

        ax.set_xlabel("Dataset week")

        ax.set_xticks(range(1, 17))

        ax.grid(alpha=0.2)

        ax.legend()

    fig.suptitle(

        "Boost Rollout: Treatment and Control Trends",

        fontsize=15,

        fontweight="bold"

    )

    fig.tight_layout()

    path = OUTPUT_DIR / "parallel_trends.png"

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

    weekly = calculate_weekly_trends(panel)

    print("WEEKLY GROUP TRENDS")

    print("=" * 70)

    print(
        weekly.round(4).to_string(
            index=False
        )
    )

    results = []

    for outcome in [
        "delivered_orders",
        "gmv_inr"
    ]:

        results.append(
            test_pre_trends(panel, outcome)
        )

    results = pd.DataFrame(results)

    print("\nPRE-TREATMENT TREND TESTS")

    print("=" * 70)

    print(
        results.round(6).to_string(
            index=False
        )
    )

    print("\nINTERPRETATION")

    print("=" * 70)

    for _, row in results.iterrows():

        outcome = row["outcome"]

        p_value = row["p_value"]

        if p_value < 0.05:

            print(
                f"{outcome}: Evidence of "
                "differential pre-treatment trends."
            )

        else:

            print(
                f"{outcome}: No statistically "
                "significant linear differential "
                "pre-trend detected."
            )

    print(
        "\nCaution: Failure to reject a pre-trend "
        "does not prove parallel trends."
    )

    print(
        "Cluster inference is uncertain "
        "with only nine cities."
    )

    weekly.to_csv(

        OUTPUT_DIR / "weekly_causal_trends.csv",

        index=False

    )

    results.to_csv(

        OUTPUT_DIR / "pretrend_tests.csv",

        index=False

    )

    chart_path = plot_weekly_trends(weekly)

    print(f"\nChart saved to: {chart_path}")


if __name__ == "__main__":

    main()
