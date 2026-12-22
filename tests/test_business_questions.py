from pathlib import Path
from decimal import Decimal

import pytest


ROOT = Path(__file__).resolve().parents[1]

SQL_DIR = ROOT / "sql" / "business_questions"


def run_question(con, number):

    path = SQL_DIR / f"q{number:02d}.sql"

    sql = path.read_text(encoding="utf-8")

    cursor = con.execute(sql)

    columns = [
        column[0]
        for column in cursor.description
    ]

    rows = cursor.fetchall()

    assert len(rows) == 1

    return dict(zip(columns, rows[0]))


@pytest.mark.parametrize(
    "number",
    range(1, 16)
)
def test_business_question_executes(con, number):

    result = run_question(con, number)

    assert result

    assert any(
        value is not None
        for value in result.values()
    )


@pytest.mark.parametrize(
    "number,column,expected",
    [
        (1, "total_gmv_inr", 440228493),

        (3, "clicks", 804508),

        (3, "impressions", 35075238),

        (4, "converted_clicks", 41988),

        (4, "attributed_orders", 42014),

        (
            5,
            "total_ad_spend_inr",
            Decimal("7774394.02")
        ),

        (
            5,
            "eligible_spend_inr",
            Decimal("7770833.48")
        ),

        (
            5,
            "excluded_spend_inr",
            Decimal("3560.54")
        ),

        (6, "attributed_gmv_inr", 24197007),

        (7, "city", "Ahmedabad"),

        (11, "total_orders", 811935),

        (15, "distinct_attributed_customers", 34360),
    ]
)
def test_known_business_answers(
    con, number, column, expected
):

    result = run_question(con, number)

    assert result[column] == expected


@pytest.mark.parametrize(
    "number,column,expected",
    [
        (4, "click_conversion_pct", 5.2191),
        (6, "conventional_roas", 3.1138),
        (7, "ctr_pct", 3.3280),
    ]
)
def test_known_ratio_answers(
    con, number, column, expected
):

    result = run_question(con, number)

    assert result[column] == pytest.approx(
        expected,
        abs=0.0001
    )


def test_spend_concentration(con):

    result = run_question(con, 13)

    assert (
        result["top_advertiser_spend_inr"]
        <= result["total_spend_inr"]
    )

    assert (
        0 <= result["top_10_pct_spend_share"] <= 100
    )

    expected_count = (
        result["total_advertisers"] + 9
    ) // 10

    assert (
        result["top_advertiser_count"]
        == expected_count
    )


def test_weekly_gmv_change(con):

    result = run_question(con, 14)

    expected_change = (
        result["week_21_gmv_inr"]
        - result["week_20_gmv_inr"]
    )

    assert (
        result["gmv_change_inr"]
        == expected_change
    )


def test_order_status_rates(con):

    result = run_question(con, 11)

    assert (
        0 <= result["cancellation_pct"] <= 100
    )

    assert (
        0 <= result["payment_failure_pct"] <= 100
    )

    assert (
        result["cancellation_pct"]
        + result["payment_failure_pct"]
        <= 100
    )


def test_advertiser_population(con):

    result = run_question(con, 2)

    expected = con.execute("""
        SELECT COUNT(DISTINCT restaurant_id)

        FROM analytics.fact_ad_clicks

        WHERE is_eligible
    """).fetchone()[0]

    assert result["advertiser_count"] == expected
