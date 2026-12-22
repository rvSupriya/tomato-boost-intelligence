SELECT
    SUM(eligible_clicks) AS clicks,
    SUM(eligible_impressions) AS impressions,
    ROUND(
        100.0 * SUM(eligible_clicks)
        / NULLIF(SUM(eligible_impressions), 0),
        4
    ) AS ctr_pct
FROM analytics.mart_campaign_daily;