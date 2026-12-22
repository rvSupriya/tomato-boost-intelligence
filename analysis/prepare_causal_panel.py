import sys
from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(
    0,
    str(ROOT / "scripts")
)

from db import get_connection


OUTPUT_DIR = ROOT / "outputs"


def prepare_panel():

    con = get_connection(read_only=True)

    try:

        panel = con.execute("""
            SELECT
                city,
                date_key,
                dataset_week,
                launch_group,
                launch_date,

                CASE
                    WHEN LOWER(launch_group) = 'early'
                    THEN 1
                    ELSE 0
                END AS early_group,

                CASE
                    WHEN date_key >= DATE '2026-06-01'
                    THEN 1
                    ELSE 0
                END AS post_period,

                treatment AS treated,

                dataset_week - 9 AS event_week,

                delivered_orders,
                total_orders,
                gmv_inr,
                sessions,

                eligible_spend_inr,
                attributed_orders,
                attributed_gmv_inr,

                rain_mm,

                CAST(is_festival AS INTEGER)
                    AS festival,

                CAST(is_weekend AS INTEGER)
                    AS weekend,

                onboarded_restaurants

            FROM analytics.mart_city_daily

            WHERE dataset_week BETWEEN 1 AND 16

            ORDER BY city, date_key
        """).df()

    finally:

        con.close()

    panel["date_key"] = pd.to_datetime(
        panel["date_key"]
    )

    panel["launch_date"] = pd.to_datetime(
        panel["launch_date"]
    )

    panel["did"] = (
        panel["early_group"]
        * panel["post_period"]
    )

    panel["period"] = panel[
        "post_period"
    ].map({
        0: "Pre",
        1: "Post"
    })

    return panel


def validate_panel(panel):

    assert len(panel) == 1008

    assert panel["city"].nunique() == 9

    assert panel["date_key"].nunique() == 112

    assert not panel.duplicated(
        ["city", "date_key"]
    ).any()

    assert panel.groupby(
        "city"
    ).size().eq(112).all()

    assert panel["did"].eq(
        panel["treated"]
    ).all()

    assert panel["did"].sum() == 224

    assert panel["early_group"].sum() == 448

    assert panel["post_period"].sum() == 504

    assert panel["dataset_week"].max() == 16

    assert panel[
        [
            "delivered_orders",
            "gmv_inr",
            "sessions",
            "rain_mm",
            "festival"
        ]
    ].notna().all().all()

    assert panel.loc[
        panel["did"] == 0,
        "eligible_spend_inr"
    ].sum() == 0


def summarize_panel(panel):

    summary = panel.groupby(
        ["launch_group", "period"]
    ).agg(
        city_days=("city", "size"),

        cities=("city", "nunique"),

        total_delivered_orders=(
            "delivered_orders", "sum"
        ),

        avg_daily_orders=(
            "delivered_orders", "mean"
        ),

        total_gmv_inr=(
            "gmv_inr", "sum"
        ),

        avg_daily_gmv_inr=(
            "gmv_inr", "mean"
        ),

        avg_daily_sessions=(
            "sessions", "mean"
        ),

        eligible_spend_inr=(
            "eligible_spend_inr", "sum"
        ),

        attributed_gmv_inr=(
            "attributed_gmv_inr", "sum"
        )

    ).reset_index()

    return summary


def main():

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    panel = prepare_panel()

    validate_panel(panel)

    summary = summarize_panel(panel)

    print("CAUSAL EXPERIMENT PANEL")

    print("=" * 70)

    print(f"Rows: {len(panel):,}")

    print(
        f"Cities: {panel['city'].nunique()}"
    )

    print(
        f"Days: {panel['date_key'].nunique()}"
    )

    print(
        f"Treated city-days: "
        f"{panel['did'].sum()}"
    )

    print(
        f"Untreated city-days: "
        f"{(panel['did'] == 0).sum()}"
    )

    print("\nEXPERIMENT GROUP SUMMARY")

    print("=" * 70)

    print(
        summary.round(4).to_string(
            index=False
        )
    )

    treated = panel[
        panel["did"] == 1
    ]

    spend = treated[
        "eligible_spend_inr"
    ].sum()

    attributed_gmv = treated[
        "attributed_gmv_inr"
    ].sum()

    print("\nTREATMENT PERIOD AD PERFORMANCE")

    print("=" * 70)

    print(
        f"Eligible spend: {spend:,.2f}"
    )

    print(
        f"Attributed GMV: "
        f"{attributed_gmv:,.2f}"
    )

    if spend > 0:

        print(
            f"Conventional ROAS: "
            f"{attributed_gmv / spend:.4f}x"
        )

    panel.to_csv(
        OUTPUT_DIR / "causal_panel.csv",
        index=False
    )

    summary.to_csv(
        OUTPUT_DIR / "causal_group_summary.csv",
        index=False
    )

    print("\nCausal panel validated successfully.")


if __name__ == "__main__":

    main()
