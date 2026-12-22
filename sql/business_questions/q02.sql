SELECT
    COUNT(DISTINCT restaurant_id) AS advertiser_count
FROM analytics.mart_campaign_daily
WHERE eligible_clicks > 0;