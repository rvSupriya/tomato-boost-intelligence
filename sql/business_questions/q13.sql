WITH advertiser_spend AS (
    SELECT
        restaurant_id,
        SUM(recorded_spend_inr) AS spend_inr
    FROM analytics.mart_campaign_daily
    GROUP BY restaurant_id
    HAVING SUM(recorded_spend_inr) > 0
),

ranked AS (
    SELECT
        restaurant_id,
        spend_inr,

        ROW_NUMBER() OVER (
            ORDER BY spend_inr DESC, restaurant_id
        ) AS spend_rank,

        COUNT(*) OVER () AS advertiser_count

    FROM advertiser_spend
),

classified AS (
    SELECT
        *,
        spend_rank <= CEIL(advertiser_count * 0.10)
            AS is_top_10_pct
    FROM ranked
)

SELECT
    COUNT(*) AS total_advertisers,

    COUNT(*) FILTER (
        WHERE is_top_10_pct
    ) AS top_advertiser_count,

    SUM(spend_inr) AS total_spend_inr,

    SUM(spend_inr) FILTER (
        WHERE is_top_10_pct
    ) AS top_advertiser_spend_inr,

    ROUND(
        100.0 * SUM(spend_inr) FILTER (
            WHERE is_top_10_pct
        )
        / NULLIF(SUM(spend_inr), 0),
        4
    ) AS top_10_pct_spend_share

FROM classified;