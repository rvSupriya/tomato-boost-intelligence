CREATE OR REPLACE TABLE staging.stg_city_aliases AS

SELECT
    city AS source_city,
    city AS canonical_city

FROM staging.stg_cities

UNION ALL

SELECT
    source_city,
    canonical_city

FROM (
    VALUES
        ('New Delhi', 'Delhi'),
        ('Calcutta',  'Kolkata'),
        ('Bangalore', 'Bengaluru'),
        ('Bombay',    'Mumbai')
) AS aliases(source_city, canonical_city);
