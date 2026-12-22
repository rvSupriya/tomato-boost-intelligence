def test_attribution_unique_orders(con):

    total, unique_orders, unique_clicks = con.execute("""
        SELECT
            COUNT(*),
            COUNT(DISTINCT order_id),
            COUNT(DISTINCT click_id)

        FROM analytics.fact_attribution
    """).fetchone()

    assert total > 0
    assert total == unique_orders
    assert unique_clicks > 0
    assert unique_clicks <= total


def test_attribution_required_keys(con):

    invalid = con.execute("""
        SELECT COUNT(*)

        FROM analytics.fact_attribution

        WHERE order_id IS NULL
           OR click_id IS NULL
           OR customer_id IS NULL
           OR restaurant_id IS NULL
           OR campaign_id IS NULL
           OR order_ts IS NULL
           OR click_ts IS NULL
    """).fetchone()[0]

    assert invalid == 0


def test_attribution_window(con):

    invalid = con.execute("""
        SELECT COUNT(*)

        FROM analytics.fact_attribution

        WHERE order_ts < click_ts

           OR order_ts >
               click_ts + INTERVAL '24 hours'
    """).fetchone()[0]

    assert invalid == 0


def test_attributed_order_integrity(con):

    invalid = con.execute("""
        SELECT COUNT(*)

        FROM analytics.fact_attribution a

        LEFT JOIN analytics.fact_orders o
            ON a.order_id = o.order_id

        WHERE o.order_id IS NULL

           OR o.is_attribution_candidate IS NOT TRUE

           OR a.customer_id IS DISTINCT FROM o.customer_id

           OR a.restaurant_id IS DISTINCT FROM o.restaurant_id

           OR a.order_ts IS DISTINCT FROM o.order_ts

           OR a.attributed_gmv_inr
               IS DISTINCT FROM o.delivered_gmv_inr
    """).fetchone()[0]

    assert invalid == 0


def test_attributed_click_integrity(con):

    invalid = con.execute("""
        SELECT COUNT(*)

        FROM analytics.fact_attribution a

        LEFT JOIN analytics.fact_ad_clicks c
            ON a.click_id = c.click_id

        WHERE c.click_id IS NULL

           OR c.is_attribution_candidate IS NOT TRUE

           OR a.customer_id IS DISTINCT FROM c.customer_id

           OR a.restaurant_id IS DISTINCT FROM c.restaurant_id

           OR a.campaign_id IS DISTINCT FROM c.campaign_id

           OR a.click_ts IS DISTINCT FROM c.click_ts
    """).fetchone()[0]

    assert invalid == 0


def test_last_click_rule(con):

    invalid = con.execute("""
        SELECT COUNT(*)

        FROM analytics.fact_attribution a

        WHERE EXISTS (

            SELECT 1

            FROM analytics.fact_ad_clicks c

            WHERE c.customer_id = a.customer_id

              AND c.restaurant_id = a.restaurant_id

              AND c.is_attribution_candidate

              AND c.click_ts <= a.order_ts

              AND (
                  c.click_ts > a.click_ts

                  OR (
                      c.click_ts = a.click_ts
                      AND c.click_id > a.click_id
                  )
              )
        )
    """).fetchone()[0]

    assert invalid == 0


def test_click_conversion_grain(con):

    total, unique_clicks = con.execute("""
        SELECT
            COUNT(*),
            COUNT(DISTINCT click_id)

        FROM analytics.fact_click_conversion
    """).fetchone()

    assert total == 804508
    assert total == unique_clicks


def test_click_conversion_flags(con):

    invalid = con.execute("""
        SELECT COUNT(*)

        FROM analytics.fact_click_conversion

        WHERE converted_click_count IS DISTINCT FROM
            CASE
                WHEN attributed_order_count > 0 THEN 1
                ELSE 0
            END
    """).fetchone()[0]

    assert invalid == 0


def test_attribution_reconciliation(con):

    order_metrics = con.execute("""
        SELECT
            COUNT(*),
            COUNT(DISTINCT click_id),
            SUM(attributed_gmv_inr),
            SUM(attributed_net_value_inr)

        FROM analytics.fact_attribution
    """).fetchone()

    click_metrics = con.execute("""
        SELECT
            SUM(attributed_order_count),
            SUM(converted_click_count),
            SUM(attributed_gmv_inr),
            SUM(attributed_net_value_inr)

        FROM analytics.fact_click_conversion
    """).fetchone()

    assert order_metrics == click_metrics


def test_attribution_spend_reconciliation(con):

    source = con.execute("""
        SELECT SUM(eligible_spend_inr)

        FROM analytics.fact_ad_clicks
    """).fetchone()[0]

    actual = con.execute("""
        SELECT SUM(eligible_spend_inr)

        FROM analytics.fact_click_conversion
    """).fetchone()[0]

    assert source == actual


def test_attributed_gmv_upper_bound(con):

    attributed = con.execute("""
        SELECT SUM(attributed_gmv_inr)

        FROM analytics.fact_attribution
    """).fetchone()[0]

    total = con.execute("""
        SELECT SUM(delivered_gmv_inr)

        FROM analytics.fact_orders
    """).fetchone()[0]

    assert 0 <= attributed <= total


def test_right_censoring_flag(con):

    invalid = con.execute("""
        SELECT COUNT(*)

        FROM analytics.fact_click_conversion

        WHERE is_right_censored IS DISTINCT FROM (

            click_ts + INTERVAL '24 hours'
                >= TIMESTAMP '2026-10-05 00:00:00'

        )
    """).fetchone()[0]

    assert invalid == 0
python -m pytest tests/ -q