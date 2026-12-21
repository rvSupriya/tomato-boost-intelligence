from db import get_connection


QUERIES = {

    "Missing customer IDs": """
        SELECT
            COUNT(*) AS total_orders,
            COUNT(*) FILTER (
                WHERE customer_id IS NULL
                   OR TRIM(customer_id) = ''
            ) AS missing_customer_ids,

            ROUND(
                100.0 * COUNT(*) FILTER (
                    WHERE customer_id IS NULL
                       OR TRIM(customer_id) = ''
                ) / NULLIF(COUNT(*), 0),
                4
            ) AS missing_pct

        FROM raw.orders
    """,

    "Missing customer IDs by order status": """
        SELECT
            status,
            COUNT(*) AS total_orders,

            COUNT(*) FILTER (
                WHERE customer_id IS NULL
                   OR TRIM(customer_id) = ''
            ) AS missing_customer_ids

        FROM raw.orders
        GROUP BY status
        ORDER BY status
    """,

    "Missing customer ID financial impact": """
        SELECT
            COUNT(*) AS delivered_orders,
            SUM(items_value_inr) AS gross_item_value_inr

        FROM raw.orders

        WHERE status = 'delivered'
          AND (
              customer_id IS NULL
              OR TRIM(customer_id) = ''
          )
    """,

    "Canonical restaurant cities": """
        SELECT
            city,
            COUNT(*) AS restaurants

        FROM raw.restaurants
        GROUP BY city
        ORDER BY city
    """,

    "Order city inconsistencies": """
        SELECT
            o.city AS order_city,
            r.city AS restaurant_city,
            COUNT(*) AS affected_rows

        FROM raw.orders o

        JOIN raw.restaurants r
            ON o.restaurant_id = r.restaurant_id

        WHERE o.city IS DISTINCT FROM r.city

        GROUP BY o.city, r.city
        ORDER BY affected_rows DESC
    """,

    "Missing festival name validation": """
        SELECT
            is_festival,
            COUNT(*) AS total_days,
            COUNT(*) FILTER (
                WHERE festival_name IS NULL
                   OR TRIM(festival_name) = ''
            ) AS missing_festival_names

        FROM raw.calendar

        GROUP BY is_festival
        ORDER BY is_festival
    """
}


def inspect_missing_values():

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
    inspect_missing_values()
