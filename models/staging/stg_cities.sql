CREATE OR REPLACE TABLE staging.stg_cities AS

WITH launch_schedule AS (

    SELECT *
    FROM (
        VALUES
            ('Ahmedabad', DATE '2026-07-27', 'late'),
            ('Bengaluru', DATE '2026-06-01', 'early'),
            ('Chennai',   DATE '2026-06-01', 'early'),
            ('Delhi',     DATE '2026-07-27', 'late'),
            ('Hyderabad', DATE '2026-06-01', 'early'),
            ('Jaipur',    DATE '2026-07-27', 'late'),
            ('Kolkata',   DATE '2026-07-27', 'late'),
            ('Mumbai',    DATE '2026-07-27', 'late'),
            ('Pune',      DATE '2026-06-01', 'early')
    ) AS t(city, launch_date, launch_group)

),

restaurant_cities AS (

    SELECT
        city,
        COUNT(*) AS restaurant_count

    FROM staging.stg_restaurants

    GROUP BY city

)

SELECT
    r.city,
    l.launch_date,
    l.launch_group,
    r.restaurant_count,

    DATE_DIFF(
        'week',
        DATE '2026-04-06',
        l.launch_date
    ) + 1 AS launch_week

FROM restaurant_cities r

LEFT JOIN launch_schedule l
    ON r.city = l.city;
