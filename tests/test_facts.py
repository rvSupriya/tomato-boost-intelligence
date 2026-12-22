import pytest
from decimal import Decimal


@pytest.mark.parametrize(
    "table,keys,expected",
    [
        (
            "fact_orders",
            ["order_id"],
            811935
        ),
        (
            "fact_ad_clicks",
            ["click_id"],
            804876
        ),
        (
            "fact_ad_impressions",
            ["campaign_id", "date_key"],
            30821
        ),
        (
            "fact_sessions",
            ["city", "date_key", "platform", "app_version"],
            4920
        ),
    ]
)
def test_fact_grain(con, table, keys, expected):

    key_columns = ", ".join(keys)

    null_condition = " OR ".join(
        f"{key} IS NULL" for key in keys
    )

    total = con.execute(f"""
        SELECT COUNT(*)
        FROM analytics.{table}
    """).fetchone()[0]

    duplicates = con.execute(f"""
        SELECT COUNT(*)
        FROM (
            SELECT {key_columns}
            FROM analytics.{table}
            GROUP BY {key_columns}
            HAVING COUNT(*) > 1
        ) duplicate_keys
    """).fetchone()[0]

    missing = con.execute(f"""
        SELECT COUNT(*)
        FROM analytics.{table}
        WHERE {null_condition}
    """).fetchone()[0]

    assert total == expected
    assert duplicates == 0
    assert missing == 0


@pytest.mark.parametrize(
    "fact,dimension,key",
    [
        ("fact_orders", "dim_restaurant", "restaurant_id"),
        ("fact_ad_clicks", "dim_restaurant", "restaurant_id"),
        ("fact_ad_impressions", "dim_restaurant", "restaurant_id"),
        ("fact_ad_clicks", "dim_campaign", "campaign_id"),
        ("fact_ad_impressions", "dim_campaign", "campaign_id"),
        ("fact_orders", "dim_date", "date_key"),
        ("fact_ad_clicks", "dim_date", "date_key"),
        ("fact_ad_impressions", "dim_date", "date_key"),
        ("fact_sessions", "dim_date", "date_key"),
        ("fact_orders", "dim_city", "city"),
        ("fact_ad_clicks", "dim_city", "city"),
        ("fact_ad_impressions", "dim_city", "city"),
        ("fact_sessions", "dim_city", "city"),
    ]
)
def test_fact_relationships(
    con, fact, dimension, key
):

    orphans = con.execute(f"""
        SELECT COUNT(*)

        FROM analytics.{fact} f

        LEFT JOIN analytics.{dimension} d
            ON f.{key} = d.{key}

        WHERE d.{key} IS NULL
    """).fetchone()[0]

    assert orphans == 0


@pytest.mark.parametrize(
    "fact",
    [
        "fact_orders",
        "fact_ad_clicks",
        "fact_ad_impressions",
        "fact_sessions",
    ]
)
def test_city_day_relationship(con, fact):

    orphans = con.execute(f"""
        SELECT COUNT(*)

        FROM analytics.{fact} f

        LEFT JOIN analytics.dim_city_day d
            ON f.city = d.city
            AND f.date_key = d.date_key

        WHERE d.date_key IS NULL
    """).fetchone()[0]

    assert orphans == 0


def test_order_metrics(con):

    result = con.execute("""
        SELECT
            SUM(order_count),
            SUM(delivered_order_count),
            SUM(cancelled_order_count),
            SUM(payment_failed_order_count),
            SUM(delivered_gmv_inr)

        FROM analytics.fact_orders
    """).fetchone()

    total, delivered, cancelled, failed, gmv = result

    assert total == 811935
    assert delivered == 766975
    assert total == delivered + cancelled + failed
    assert gmv == 440228493


def test_click_metrics(con):

    result = con.execute("""
        SELECT
            SUM(recorded_click_count),
            SUM(eligible_click_count),
            SUM(excluded_click_count),
            SUM(recorded_spend_inr),
            SUM(eligible_spend_inr),
            SUM(excluded_spend_inr)

        FROM analytics.fact_ad_clicks
    """).fetchone()

    total, eligible, excluded, spend, valid_spend, invalid_spend = result

    assert total == 804876
    assert eligible == 804508
    assert excluded == 368
    assert total == eligible + excluded

    assert spend == Decimal("7774394.02")
    assert valid_spend == Decimal("7770833.48")
    assert invalid_spend == Decimal("3560.54")

    assert spend == valid_spend + invalid_spend


def test_impression_metrics(con):

    recorded, eligible, excluded = con.execute("""
        SELECT
            SUM(recorded_impressions),
            SUM(eligible_impressions),
            SUM(excluded_impressions)

        FROM analytics.fact_ad_impressions
    """).fetchone()

    assert recorded == 35090638
    assert eligible == 35075238
    assert excluded == 15400

    assert recorded == eligible + excluded


def test_session_metrics(con):

    sessions = con.execute("""
        SELECT SUM(session_count)
        FROM analytics.fact_sessions
    """).fetchone()[0]

    assert sessions == 4520144


def test_order_attribution_population(con):

    candidates = con.execute("""
        SELECT COUNT(*)

        FROM analytics.fact_orders

        WHERE is_attribution_candidate
    """).fetchone()[0]

    assert candidates == 766593


def test_click_attribution_population(con):

    candidates = con.execute("""
        SELECT COUNT(*)

        FROM analytics.fact_ad_clicks

        WHERE is_attribution_candidate
    """).fetchone()[0]

    assert candidates == 804508
