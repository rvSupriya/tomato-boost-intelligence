from pathlib import Path
from itertools import permutations
from math import factorial, prod

import numpy as np
import pandas as pd

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt

from profile_anomaly import (
    load_weekly_metrics,
    TARGET_CITY,
    BASELINE_WEEK,
    ANOMALY_WEEK
)


ROOT = Path(__file__).resolve().parents[2]

OUTPUT_DIR = ROOT / "outputs"


def calculate_gmv(factors):

    return prod(factors.values())


def shapley_decomposition(before, after):

    if set(before) != set(after):

        raise ValueError(
            "Factor names must match"
        )

    if not before:

        raise ValueError(
            "At least one factor is required"
        )

    for value in list(before.values()) + list(
        after.values()
    ):

        if not np.isfinite(value) or value < 0:

            raise ValueError(
                "Factors must be finite and non-negative"
            )

    factors = list(before.keys())

    contributions = {
        factor: 0.0
        for factor in factors
    }

    sequence_count = factorial(len(factors))

    for sequence in permutations(factors):

        current = before.copy()

        for factor in sequence:

            previous_gmv = calculate_gmv(
                current
            )

            current[factor] = after[factor]

            updated_gmv = calculate_gmv(
                current
            )

            marginal_contribution = (
                updated_gmv - previous_gmv
            )

            contributions[factor] += (
                marginal_contribution
                / sequence_count
            )

    return contributions


def get_comparison_rows(weekly):

    target = weekly.loc[

        weekly["city"] == TARGET_CITY

    ].set_index("dataset_week")

    return (

        target.loc[BASELINE_WEEK],

        target.loc[ANOMALY_WEEK]

    )


def extract_factors(row, level):

    sessions = float(row["sessions"])

    attempts = float(row["total_orders"])

    delivered = float(row["delivered_orders"])

    gmv = float(row["gmv_inr"])

    if min(sessions, attempts, delivered) <= 0:

        raise ValueError(
            "Decomposition requires positive denominators"
        )

    if level == 1:

        return {

            "traffic": sessions,

            "session_conversion":
                delivered / sessions,

            "aov":
                gmv / delivered

        }

    if level == 2:

        return {

            "traffic": sessions,

            "order_attempt_rate":
                attempts / sessions,

            "order_success_rate":
                delivered / attempts,

            "aov":
                gmv / delivered

        }

    raise ValueError(
        "Level must be 1 or 2"
    )


def decompose_weekly_gmv(weekly, level):

    baseline, anomaly = get_comparison_rows(
        weekly
    )

    before = extract_factors(
        baseline,
        level
    )

    after = extract_factors(
        anomaly,
        level
    )

    contributions = shapley_decomposition(
        before,
        after
    )

    actual_change = float(

        anomaly["gmv_inr"]
        - baseline["gmv_inr"]

    )

    results = []

    for factor, contribution in (
        contributions.items()
    ):

        results.append({

            "level": level,

            "factor": factor,

            "baseline_value": before[factor],

            "anomaly_value": after[factor],

            "contribution_inr": contribution,

            "share_of_net_change_pct": (

                100 * contribution / actual_change

                if actual_change != 0

                else np.nan

            )

        })

    result = pd.DataFrame(results)

    if not np.isclose(

        result["contribution_inr"].sum(),

        actual_change,

        atol=0.01,

        rtol=0

    ):

        raise AssertionError(
            "GMV decomposition does not reconcile"
        )

    return result


def reconcile_delivered_orders(weekly):

    baseline, anomaly = get_comparison_rows(
        weekly
    )

    contributions = {

        "order_attempts": float(

            anomaly["total_orders"]
            - baseline["total_orders"]

        ),

        "cancellations": -float(

            anomaly["cancelled_orders"]
            - baseline["cancelled_orders"]

        ),

        "payment_failures": -float(

            anomaly["payment_failed_orders"]
            - baseline["payment_failed_orders"]

        )

    }

    delivered_change = float(

        anomaly["delivered_orders"]
        - baseline["delivered_orders"]

    )

    results = []

    for factor, contribution in (
        contributions.items()
    ):

        results.append({

            "factor": factor,

            "delivered_order_contribution":
                contribution,

            "share_of_net_change_pct": (

                100 * contribution
                / delivered_change

                if delivered_change != 0

                else np.nan

            )

        })

    result = pd.DataFrame(results)

    assert np.isclose(

        result[
            "delivered_order_contribution"
        ].sum(),

        delivered_change

    )

    return result


def plot_waterfall(weekly, decomposition):

    baseline, anomaly = get_comparison_rows(
        weekly
    )

    start = float(baseline["gmv_inr"])

    end = float(anomaly["gmv_inr"])

    labels = {

        "traffic": "Traffic",

        "session_conversion": "Conversion",

        "order_attempt_rate": "Attempt rate",

        "order_success_rate": "Success rate",

        "aov": "AOV"

    }

    fig, ax = plt.subplots(
        figsize=(11, 6)
    )

    ax.bar(

        0,

        start / 100000,

        color="#475569",

        width=0.65

    )

    ax.text(

        0,

        start / 100000 + 0.2,

        f"{start / 100000:.2f}L",

        ha="center"

    )

    current = start

    tick_labels = ["Week 20"]

    for index, row in enumerate(

        decomposition.itertuples(),

        start=1

    ):

        contribution = row.contribution_inr

        updated = current + contribution

        bottom = min(current, updated)

        color = (

            "#DC2626"

            if contribution < 0

            else "#0F766E"

        )

        ax.bar(

            index,

            abs(contribution) / 100000,

            bottom=bottom / 100000,

            color=color,

            width=0.65

        )

        ax.plot(

            [index - 0.675, index - 0.325],

            [current / 100000] * 2,

            color="#64748B",

            linestyle="--",

            linewidth=1

        )

        ax.text(

            index,

            max(current, updated) / 100000 + 0.2,

            f"{contribution / 100000:+.2f}L",

            ha="center",

            fontsize=10

        )

        tick_labels.append(
            labels[row.factor]
        )

        current = updated

    final_index = len(decomposition) + 1

    ax.bar(

        final_index,

        end / 100000,

        color="#475569",

        width=0.65

    )

    ax.plot(

        [final_index - 0.675,
         final_index - 0.325],

        [end / 100000] * 2,

        color="#64748B",

        linestyle="--"

    )

    ax.text(

        final_index,

        end / 100000 + 0.2,

        f"{end / 100000:.2f}L",

        ha="center"

    )

    tick_labels.append("Week 21")

    ax.set_xticks(
        range(len(tick_labels))
    )

    ax.set_xticklabels(tick_labels)

    ax.set_ylabel("GMV (INR lakh)")

    ax.set_title(
        "Kolkata Week 21: GMV Decomposition"
    )

    ax.set_ylim(
        0,
        max(start, end) / 100000 * 1.15
    )

    ax.grid(
        axis="y",
        alpha=0.2
    )

    ax.set_axisbelow(True)

    fig.tight_layout()

    level = int(
        decomposition["level"].iloc[0]
    )

    path = OUTPUT_DIR / (
        f"rca_waterfall_level_{level}.png"
    )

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

    weekly = load_weekly_metrics()

    level_1 = decompose_weekly_gmv(
        weekly,
        level=1
    )

    level_2 = decompose_weekly_gmv(
        weekly,
        level=2
    )

    orders = reconcile_delivered_orders(
        weekly
    )

    for title, result in [

        ("LEVEL 1: GMV DECOMPOSITION", level_1),

        ("LEVEL 2: DETAILED GMV DECOMPOSITION",
         level_2),

        ("DELIVERED ORDER RECONCILIATION",
         orders)

    ]:

        print(f"\n{title}")

        print("=" * 80)

        print(

            result.round(4).to_string(
                index=False
            )

        )

    print("\nRECONCILIATION")

    print("=" * 80)

    print(

        "Level 1 total:",

        round(
            level_1["contribution_inr"].sum(),
            2
        )

    )

    print(

        "Level 2 total:",

        round(
            level_2["contribution_inr"].sum(),
            2
        )

    )

    print(

        "Delivered order change:",

        orders[
            "delivered_order_contribution"
        ].sum()

    )

    level_1.to_csv(

        OUTPUT_DIR / "rca_decomposition_level_1.csv",

        index=False

    )

    level_2.to_csv(

        OUTPUT_DIR / "rca_decomposition_level_2.csv",

        index=False

    )

    orders.to_csv(

        OUTPUT_DIR / "rca_order_reconciliation.csv",

        index=False

    )

    for result in [level_1, level_2]:

        chart = plot_waterfall(
            weekly,
            result
        )

        print(f"Chart saved to: {chart}")

    print(

        "\nContributions are accounting "
        "attributions, not causal estimates."

    )


if __name__ == "__main__":

    main()
