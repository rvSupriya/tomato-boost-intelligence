WITH weekly_gmv AS (
    SELECT
        dataset_week,
        MIN(date_key) AS week_start,
        MAX(date_key) AS week_end,
        SUM(gmv_inr) AS gmv_inr
    FROM analytics.mart_city_daily
    WHERE city = 'Kolkata'
    GROUP BY dataset_week
),

weekly_comparison AS (
    SELECT
        *,
        LAG(gmv_inr) OVER (
            ORDER BY dataset_week
        ) AS previous_week_gmv_inr
    FROM weekly_gmv
)

SELECT
    dataset_week,
    week_start,
    week_end,
    gmv_inr,
    previous_week_gmv_inr,

    previous_week_gmv_inr - gmv_inr
        AS gmv_decline_inr,

    ROUND(
        100.0 * (previous_week_gmv_inr - gmv_inr)
        / NULLIF(previous_week_gmv_inr, 0),
        4
    ) AS gmv_decline_pct

FROM weekly_comparison
ORDER BY gmv_inr ASC, dataset_week
LIMIT 1;