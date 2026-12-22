import pytest
from decimal import Decimal


@pytest.mark.parametrize(
    "table,keys",
    [
        (
            "mart_campaign_daily",
            ["campaign_id", "date_key"]
        ),
        (
            "mart_restaurant_daily",
            ["restaurant_id", "date_key"]
        ),
        (
            "mart_city_daily",
            ["city", "date_key"]
        ),
        (
            "mart_city_platform_daily",
            ["city", "date_key", "platform", "app_version"]
        ),
    ]
)
def test_mart_grain(con, table, keys):

    columns = ", ".join(keys)

    duplicates = con.execute(f"""
        SELECT COUNT(*)
        FROM (
            SELECT {columns}

            FROM analytics.{table}

            GROUP BY {columns}

            HAVING COUNT(*) > 1
        ) duplicate_keys
    """).fetchone()[0]

    assert duplicates == 0


@pytest.mark.parametrize(
    "table,expected",
    [
        ("mart_restaurant_daily", 196560),
        ("mart_city_daily", 1638),
    ]
)
def test_complete_grid(con, table, expected):

    total = con.execute(f"""
        SELECT COUNT(*)
        FROM analytics.{table}
    """).fetchone()[0]

    assert total == expected


@pytest.mark.parametrize(
    "table",
    [
        "mart_restaurant_daily",
        "mart_city_daily",
        "mart_city_platform_daily",
    ]
)
def test_order_reconciliation(con, table):

    actual = con.execute(f"""
        SELECT
            SUM(total_orders),
            SUM(delivered_orders),
            SUM(cancelled_orders),
            SUM(payment_failed_orders),
            SUM(gmv_inr)

        FROM analytics.{table}
    """).fetchone()

    expected = con.execute("""
        SELECT
            SUM(order_count),
            SUM(delivered_order_count),
            SUM(cancelled_order_count),
            SUM(payment_failed_order_count),
            SUM(delivered_gmv_inr)

        FROM analytics.fact_orders
    """).fetchone()

    assert actual == expected


@pytest.mark.parametrize(
    "table",
    [
        "mart_campaign_daily",
        "mart_restaurant_daily",
        "mart_city_daily",
    ]
)
def test_advertising_reconciliation(con, table):

    actual = con.execute(f"""
        SELECT
            SUM(recorded_spend_inr),
            SUM(eligible_spend_inr),
            SUM(excluded_spend_inr),
            SUM(eligible_clicks),
            SUM(eligible_impressions),
            SUM(converted_clicks),
            SUM(attributed_orders),
            SUM(attributed_gmv_inr)

        FROM analytics.{table}
    """).fetchone()

    expected = (
        Decimal("7774394.02"),
        Decimal("7770833.48"),
        Decimal("3560.54"),
        804508,
        35075238,
        41988,
        42014,
        24197007
    )

    assert actual == expected


@pytest.mark.parametrize(
    "table",
    [
        "mart_city_daily",
        "mart_city_platform_daily",
    ]
)
def test_session_reconciliation(con, table):

    sessions = con.execute(f"""
        SELECT SUM(sessions)

        FROM analytics.{table}
    """).fetchone()[0]

    assert sessions == 4520144


def test_treatment_integrity(con):

    invalid = con.execute("""
        SELECT COUNT(*)

        FROM analytics.mart_city_daily

        WHERE treatment IS DISTINCT FROM

            CASE
                WHEN date_key >= launch_date THEN 1
                ELSE 0
            END
    """).fetchone()[0]

    assert invalid == 0


def test_no_eligible_prelaunch_ads(con):

    invalid = con.execute("""
        SELECT COUNT(*)

        FROM analytics.mart_city_daily

        WHERE treatment = 0

          AND (
              eligible_clicks > 0
              OR eligible_impressions > 0
              OR eligible_spend_inr > 0
          )
    """).fetchone()[0]

    assert invalid == 0


@pytest.mark.parametrize(
    "table",
    [
        "mart_campaign_daily",
        "mart_restaurant_daily",
        "mart_city_daily",
    ]
)
def test_conversion_upper_bound(con, table):

    invalid = con.execute(f"""
        SELECT COUNT(*)

        FROM analytics.{table}

        WHERE converted_clicks > eligible_clicks
    """).fetchone()[0]

    assert invalid == 0


def test_city_day_gmv_decomposition(con):

    invalid = con.execute("""
        SELECT COUNT(*)

        FROM analytics.mart_city_daily

        WHERE gmv_inr > 0

          AND (
              sessions <= 0

              OR delivered_orders <= 0

              OR ABS(
                  gmv_inr -
                  (
                      sessions
                      * session_conversion_pct / 100.0
                      * aov_inr
                  )
              ) > 0.01
          )
    """).fetchone()[0]

    assert invalid == 0
