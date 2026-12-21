from db import get_connection


QUERIES = {

    "Campaign date validity": """
        SELECT
            COUNT(*) AS total_campaigns,

            COUNT(*) FILTER (
                WHERE start_date > end_date
            ) AS invalid_date_ranges,

            COUNT(*) FILTER (
                WHERE daily_budget_inr <= 0
            ) AS invalid_budgets,

            COUNT(*) FILTER (
                WHERE cpc_bid_inr <= 0
            ) AS invalid_bids

        FROM raw.campaigns
    """,

    "Click campaign integrity": """
        SELECT
            COUNT(*) AS total_clicks,

            COUNT(*) FILTER (
                WHERE c.campaign_id IS NULL
            ) AS orphan_clicks,

            COUNT(*) FILTER (
                WHERE a.restaurant_id <> c.restaurant_id
            ) AS restaurant_mismatches,

            COUNT(*) FILTER (
                WHERE a.cost_inr < 0
            ) AS negative_costs

        FROM raw.ad_clicks a

        LEFT JOIN raw.campaigns c
            ON a.campaign_id = c.campaign_id
    """,

    "Clicks outside campaign dates": """
        SELECT
            COUNT(*) FILTER (
                WHERE CAST(a.click_ts AS DATE) < c.start_date
            ) AS before_campaign,

            COUNT(*) FILTER (
                WHERE CAST(a.click_ts AS DATE) > c.end_date
            ) AS after_campaign,

            ROUND(
                SUM(a.cost_inr) FILTER (
                    WHERE CAST(a.click_ts AS DATE) < c.start_date
                       OR CAST(a.click_ts AS DATE) > c.end_date
                ),
                2
            ) AS affected_spend_inr

        FROM raw.ad_clicks a

        JOIN raw.campaigns c
            ON a.campaign_id = c.campaign_id
    """,

    "Impressions outside campaign dates": """
        SELECT
            COUNT(*) FILTER (
                WHERE i.date < c.start_date
            ) AS before_campaign,

            COUNT(*) FILTER (
                WHERE i.date > c.end_date
            ) AS after_campaign,

            SUM(i.impressions) FILTER (
                WHERE i.date < c.start_date
                   OR i.date > c.end_date
            ) AS affected_impressions

        FROM raw.ad_impressions i

        JOIN raw.campaigns c
            ON i.campaign_id = c.campaign_id
    """,

    "Impression integrity": """
        SELECT
            COUNT(*) AS total_rows,

            COUNT(*) FILTER (
                WHERE impressions < 0
                   OR viewable_impressions < 0
            ) AS negative_impressions,

            COUNT(*) FILTER (
                WHERE viewable_impressions > impressions
            ) AS invalid_viewability

        FROM raw.ad_impressions
    """,

    "Clicks before official city launch": """
        WITH click_launch AS (

            SELECT
                a.click_id,
                a.cost_inr,
                CAST(a.click_ts AS DATE) AS click_date,
                r.city,

                CASE
                    WHEN r.city IN (
                        'Bengaluru',
                        'Hyderabad',
                        'Pune',
                        'Chennai'
                    )
                    THEN DATE '2026-06-01'

                    ELSE DATE '2026-07-27'

                END AS launch_date

            FROM raw.ad_clicks a

            JOIN raw.restaurants r
                ON a.restaurant_id = r.restaurant_id
        )

        SELECT
            city,
            launch_date,
            COUNT(*) AS prelaunch_clicks,
            ROUND(SUM(cost_inr), 2) AS prelaunch_spend_inr

        FROM click_launch

        WHERE click_date < launch_date

        GROUP BY city, launch_date
        ORDER BY prelaunch_clicks DESC
    """,

    "Impressions before official city launch": """
        WITH impression_launch AS (

            SELECT
                i.date,
                i.impressions,
                r.city,

                CASE
                    WHEN r.city IN (
                        'Bengaluru',
                        'Hyderabad',
                        'Pune',
                        'Chennai'
                    )
                    THEN DATE '2026-06-01'

                    ELSE DATE '2026-07-27'

                END AS launch_date

            FROM raw.ad_impressions i

            JOIN raw.campaigns c
                ON i.campaign_id = c.campaign_id

            JOIN raw.restaurants r
                ON c.restaurant_id = r.restaurant_id
        )

        SELECT
            city,
            launch_date,
            COUNT(*) AS prelaunch_rows,
            SUM(impressions) AS prelaunch_impressions

        FROM impression_launch

        WHERE date < launch_date

        GROUP BY city, launch_date
        ORDER BY prelaunch_impressions DESC
    """
}


def inspect_campaigns():

    con = get_connection(read_only=True)

    try:

        for title, sql in QUERIES.items():

            print("\n" + "=" * 60)
            print(title.upper())
            print("=" * 60)

            result = con.execute(sql).df()

            print(result.to_string(index=False))

    finally:
        con.close()


if __name__ == "__main__":
    inspect_campaigns()
