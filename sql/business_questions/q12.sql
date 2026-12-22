SELECT
    restaurant_id,
    restaurant_name,
    city,
    SUM(recorded_spend_inr) AS total_ad_spend_inr,
    SUM(eligible_spend_inr) AS eligible_spend_inr
FROM analytics.mart_restaurant_daily
GROUP BY
    restaurant_id,
    restaurant_name,
    city
ORDER BY
    total_ad_spend_inr DESC,
    restaurant_id
LIMIT 1;