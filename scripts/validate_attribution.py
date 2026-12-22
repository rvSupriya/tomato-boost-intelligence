from db import get_connection


def main():

    con = get_connection(read_only=True)

    try:

        print("\nATTRIBUTION SUMMARY")
        print("=" * 60)

        print(con.execute("""
            SELECT
                COUNT(*) AS attributed_orders,

                COUNT(DISTINCT click_id)
                    AS converted_clicks,

                COUNT(DISTINCT customer_id)
                    AS distinct_customers,

                COUNT(DISTINCT restaurant_id)
                    AS attributed_restaurants,

                SUM(attributed_gmv_inr)
                    AS attributed_gmv_inr,

                ROUND(AVG(attribution_lag_hours), 2)
                    AS avg_lag_hours,

                ROUND(MEDIAN(attribution_lag_hours), 2)
                    AS median_lag_hours,

                ROUND(MAX(attribution_lag_hours), 2)
                    AS max_lag_hours

            FROM analytics.fact_attribution

        """).df().to_string(index=False))


        print("\nADVERTISING PERFORMANCE")
        print("=" * 60)

        print(con.execute("""
            SELECT
                SUM(eligible_click_count)
                    AS eligible_clicks,

                SUM(converted_click_count)
                    AS converted_clicks,

                SUM(attributed_order_count)
                    AS attributed_orders,

                ROUND(
                    100.0 * SUM(converted_click_count)
                    / NULLIF(SUM(eligible_click_count), 0),
                    4
                ) AS click_conversion_pct,

                SUM(eligible_spend_inr)
                    AS eligible_spend_inr,

                SUM(attributed_gmv_inr)
                    AS attributed_gmv_inr,

                ROUND(
                    SUM(attributed_gmv_inr)
                    / NULLIF(SUM(eligible_spend_inr), 0),
                    4
                ) AS conventional_roas

            FROM analytics.fact_click_conversion

        """).df().to_string(index=False))


        print("\nATTRIBUTION LAG DISTRIBUTION")
        print("=" * 60)

        print(con.execute("""
            WITH buckets AS (

                SELECT
                    CASE
                        WHEN attribution_lag_hours <= 1
                            THEN '00-01 hours'

                        WHEN attribution_lag_hours <= 6
                            THEN '01-06 hours'

                        WHEN attribution_lag_hours <= 12
                            THEN '06-12 hours'

                        ELSE '12-24 hours'
                    END AS lag_bucket

                FROM analytics.fact_attribution

            )

            SELECT
                lag_bucket,
                COUNT(*) AS attributed_orders

            FROM buckets

            GROUP BY lag_bucket

            ORDER BY lag_bucket

        """).df().to_string(index=False))


        print("\nRIGHT CENSORING SENSITIVITY")
        print("=" * 60)

        print(con.execute("""
            SELECT
                is_right_censored,

                COUNT(*) AS clicks,

                SUM(converted_click_count)
                    AS converted_clicks,

                ROUND(
                    100.0 * SUM(converted_click_count)
                    / NULLIF(COUNT(*), 0),
                    4
                ) AS conversion_pct

            FROM analytics.fact_click_conversion

            GROUP BY is_right_censored

            ORDER BY is_right_censored

        """).df().to_string(index=False))

    finally:

        con.close()


if __name__ == "__main__":
    main()
