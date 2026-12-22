from db import get_connection


def main():

    con = get_connection(read_only=True)

    try:

        print("\nANALYTICAL MART ROW COUNTS")
        print("=" * 60)

        tables = [
            "mart_campaign_daily",
            "mart_restaurant_daily",
            "mart_city_daily",
            "mart_city_platform_daily",
        ]

        for table in tables:

            count = con.execute(f"""
                SELECT COUNT(*)

                FROM analytics.{table}
            """).fetchone()[0]

            print(f"{table}: {count:,}")


        print("\nCITY PERFORMANCE SUMMARY")
        print("=" * 60)

        print(con.execute("""
            SELECT
                city,

                SUM(gmv_inr) AS gmv_inr,

                SUM(delivered_orders) AS delivered_orders,

                SUM(sessions) AS sessions,

                SUM(eligible_spend_inr) AS eligible_spend_inr,

                SUM(attributed_gmv_inr) AS attributed_gmv_inr,

                ROUND(
                    SUM(attributed_gmv_inr)
                    / NULLIF(SUM(eligible_spend_inr), 0),
                    4
                ) AS roas,

                ROUND(
                    100.0 * SUM(eligible_clicks)
                    / NULLIF(SUM(eligible_impressions), 0),
                    4
                ) AS ctr_pct

            FROM analytics.mart_city_daily

            GROUP BY city

            ORDER BY gmv_inr DESC

        """).df().to_string(index=False))


        print("\nPLATFORM SESSION COVERAGE")
        print("=" * 60)

        print(con.execute("""
            SELECT
                has_order_records,
                has_session_records,

                COUNT(*) AS segment_days,

                SUM(total_orders) AS total_orders,

                SUM(gmv_inr) AS gmv_inr,

                SUM(sessions) AS sessions

            FROM analytics.mart_city_platform_daily

            GROUP BY
                has_order_records,
                has_session_records

            ORDER BY
                has_order_records,
                has_session_records

        """).df().to_string(index=False))

    finally:

        con.close()


if __name__ == "__main__":
    main()
