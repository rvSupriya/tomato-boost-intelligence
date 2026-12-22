WITH cuisine_conversion AS (
    SELECT
        cuisine,
        COUNT(DISTINCT restaurant_id)
            FILTER (WHERE eligible_clicks > 0)
            AS advertisers,
        SUM(eligible_clicks) AS eligible_clicks,
        SUM(converted_clicks) AS converted_clicks,
        100.0 * SUM(converted_clicks)
        / NULLIF(SUM(eligible_clicks), 0)
            AS conversion_pct
    FROM analytics.mart_campaign_daily
    GROUP BY cuisine
)

SELECT
    cuisine,
    advertisers,
    eligible_clicks,
    converted_clicks,
    ROUND(conversion_pct, 4) AS conversion_pct
FROM cuisine_conversion
WHERE conversion_pct IS NOT NULL
ORDER BY cuisine_conversion.conversion_pct DESC, cuisine
LIMIT 1;