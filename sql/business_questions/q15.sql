SELECT
    COUNT(DISTINCT customer_id)
        AS distinct_attributed_customers
FROM analytics.fact_attribution;