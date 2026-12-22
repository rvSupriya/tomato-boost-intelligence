WITH weekly_gmv AS (
    SELECT
        dataset_week,
        SUM(gmv_inr) AS gmv_inr
    FROM analytics.mart_city_daily
    WHERE dataset_week IN (20, 21)
    GROUP BY dataset_week
),

comparison AS (
    SELECT
        MAX(gmv_inr) FILTER (
            WHERE dataset_week = 20
        ) AS week_20_gmv_inr,

        MAX(gmv_inr) FILTER (
            WHERE dataset_week = 21
        ) AS week_21_gmv_inr

    FROM weekly_gmv
)

SELECT
    week_20_gmv_inr,
    week_21_gmv_inr,

    week_21_gmv_inr - week_20_gmv_inr
        AS gmv_change_inr,

    ROUND(
        100.0 * (week_21_gmv_inr - week_20_gmv_inr)
        / NULLIF(week_20_gmv_inr, 0),
        4
    ) AS gmv_change_pct

FROM comparison;