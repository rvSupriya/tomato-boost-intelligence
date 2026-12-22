from db import get_connection


QUERIES = {

    "Normalized order summary": """
        SELECT
            COUNT(*) AS total_rows,

            COUNT(DISTINCT order_id)
                AS unique_order_ids,

            COUNT(DISTINCT city)
                AS unique_cities,

            COUNT(*) FILTER (
                WHERE is_city_corrected
            ) AS corrected_city_rows,

            COUNT(*) FILTER (
                WHERE is_city_valid IS NOT TRUE
            ) AS invalid_city_rows,

            COUNT(*) FILTER (
                WHERE city IS NULL
            ) AS missing_cities

        FROM staging.stg_orders_normalized
    """,

    "City corrections applied": """
        SELECT
            original_city,
            city AS canonical_city,
            COUNT(*) AS corrected_rows

        FROM staging.stg_orders_normalized

        WHERE is_city_corrected

        GROUP BY original_city, city
        ORDER BY corrected_rows DESC
    """,

    "Canonical city distribution": """
        SELECT
            city,
            COUNT(*) AS order_rows

        FROM staging.stg_orders_normalized

        GROUP BY city
        ORDER BY city
    """,

    "Financial reconciliation": """
        WITH source AS (

            SELECT
                COUNT(*) AS row_count,

                SUM(
                    CAST(items_value_inr AS DECIMAL(14, 2))
                ) AS item_value,

                SUM(
                    CAST(delivery_fee_inr AS DECIMAL(14, 2))
                ) AS delivery_fees,

                SUM(
                    CAST(discount_inr AS DECIMAL(14, 2))
                ) AS discounts

            FROM raw.orders

        ),

        normalized AS (

            SELECT
                COUNT(*) AS row_count,
                SUM(items_value_inr) AS item_value,
                SUM(delivery_fee_inr) AS delivery_fees,
                SUM(discount_inr) AS discounts

            FROM staging.stg_orders_normalized

        )

        SELECT
            s.row_count AS raw_rows,
            n.row_count AS normalized_rows,

            s.row_count - n.row_count
                AS row_difference,

            s.item_value - n.item_value
                AS item_value_difference,

            s.delivery_fees - n.delivery_fees
                AS delivery_fee_difference,

            s.discounts - n.discounts
                AS discount_difference

        FROM source s
        CROSS JOIN normalized n
    """,

    "Order value integrity": """
        SELECT
            COUNT(*) FILTER (
                WHERE order_id IS NULL
                   OR order_id = ''
            ) AS missing_order_ids,

            COUNT(*) FILTER (
                WHERE customer_id IS NULL
            ) AS missing_customer_ids,

            COUNT(*) FILTER (
                WHERE items_value_inr IS NULL
                   OR items_value_inr < 0
            ) AS invalid_item_values,

            COUNT(*) FILTER (
                WHERE delivery_fee_inr IS NULL
                   OR delivery_fee_inr < 0
            ) AS invalid_delivery_fees,

            COUNT(*) FILTER (
                WHERE discount_inr IS NULL
                   OR discount_inr < 0
            ) AS invalid_discounts,

            COUNT(*) FILTER (
                WHERE status IS NULL
                   OR status NOT IN (
                       'delivered',
                       'cancelled',
                       'payment_failed'
                   )
            ) AS invalid_statuses

        FROM staging.stg_orders_normalized
    """
}


def validate_normalized_orders():

    con = get_connection(read_only=True)

    try:

        for title, sql in QUERIES.items():

            print("\n" + "=" * 60)
            print(title.upper())
            print("=" * 60)

            result = con.execute(sql).df()

            print(result.to_string(index=False))

    finally:
        con.close()


if __name__ == "__main__":
    validate_normalized_orders()
