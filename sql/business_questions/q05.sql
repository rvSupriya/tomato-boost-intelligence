SELECT
    SUM(recorded_spend_inr) AS total_ad_spend_inr,
    SUM(eligible_spend_inr) AS eligible_spend_inr,
    SUM(excluded_spend_inr) AS excluded_spend_inr
FROM analytics.mart_campaign_daily;