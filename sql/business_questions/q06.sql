SELECT
    SUM(attributed_gmv_inr) AS attributed_gmv_inr,
    SUM(eligible_spend_inr) AS eligible_spend_inr,
    ROUND(
        SUM(attributed_gmv_inr)
        / NULLIF(SUM(eligible_spend_inr), 0),
        4
    ) AS conventional_roas
FROM analytics.mart_campaign_daily;