WITH city_ctr AS (
    SELECT
        city,
        SUM(eligible_clicks) AS clicks,
        SUM(eligible_impressions) AS impressions,
        100.0 * SUM(eligible_clicks)
        / NULLIF(SUM(eligible_impressions), 0)
            AS ctr_pct
    FROM analytics.mart_campaign_daily
    GROUP BY city
)

SELECT
    city,
    clicks,
    impressions,
    ROUND(ctr_pct, 4) AS ctr_pct
FROM city_ctr
WHERE ctr_pct IS NOT NULL
ORDER BY city_ctr.ctr_pct DESC, city
LIMIT 1;