SELECT
    SUM(eligible_clicks) AS eligible_clicks,
    SUM(converted_clicks) AS converted_clicks,
    SUM(attributed_orders) AS attributed_orders,
    ROUND(
        100.0 * SUM(converted_clicks)
        / NULLIF(SUM(eligible_clicks), 0),
        4
    ) AS click_conversion_pct
FROM analytics.mart_campaign_daily;