WITH group_metrics AS (
    SELECT
        ever_advertised,
        COUNT(DISTINCT restaurant_id) AS restaurants,
        SUM(delivered_orders) AS delivered_orders,
        SUM(gmv_inr) AS gmv_inr,
        SUM(gmv_inr)
        / NULLIF(SUM(delivered_orders), 0)
            AS aov_inr
    FROM analytics.mart_restaurant_daily
    WHERE is_post_launch
      AND is_onboarded
    GROUP BY ever_advertised
),

comparison AS (
    SELECT
        MAX(restaurants) FILTER (
            WHERE ever_advertised
        ) AS advertiser_restaurants,

        MAX(restaurants) FILTER (
            WHERE NOT ever_advertised
        ) AS non_advertiser_restaurants,

        MAX(delivered_orders) FILTER (
            WHERE ever_advertised
        ) AS advertiser_orders,

        MAX(delivered_orders) FILTER (
            WHERE NOT ever_advertised
        ) AS non_advertiser_orders,

        MAX(aov_inr) FILTER (
            WHERE ever_advertised
        ) AS advertiser_aov,

        MAX(aov_inr) FILTER (
            WHERE NOT ever_advertised
        ) AS non_advertiser_aov

    FROM group_metrics
)

SELECT
    advertiser_restaurants,
    non_advertiser_restaurants,
    advertiser_orders,
    non_advertiser_orders,

    ROUND(advertiser_aov, 2)
        AS advertiser_aov_inr,

    ROUND(non_advertiser_aov, 2)
        AS non_advertiser_aov_inr,

    ROUND(
        advertiser_aov - non_advertiser_aov,
        2
    ) AS aov_difference_inr,

    ROUND(
        100.0 * (advertiser_aov - non_advertiser_aov)
        / NULLIF(non_advertiser_aov, 0),
        4
    ) AS aov_difference_pct

FROM comparison;