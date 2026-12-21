from db import get_connection


def inspect_duplicates():

    con = get_connection(read_only=True)

    try:

        print("ORDER DUPLICATE INVESTIGATION")
        print("=" * 60)

        # 1. Check order ID uniqueness
        summary = con.execute("""
            SELECT
                COUNT(*) AS total_rows,
                COUNT(DISTINCT order_id) AS unique_orders,
                COUNT(*) - COUNT(DISTINCT order_id)
                    AS excess_rows
            FROM raw.orders
        """).df()

        print("\n1. Order ID Summary")
        print(summary.to_string(index=False))

        # 2. Count exact duplicate rows
        exact = con.execute("""
            SELECT
                COUNT(*) - (
                    SELECT COUNT(*)
                    FROM (
                        SELECT DISTINCT *
                        FROM raw.orders
                    ) AS unique_rows
                ) AS exact_duplicates
            FROM raw.orders
        """).fetchone()[0]

        print("\n2. Exact Duplicate Rows")
        print(f"Exact duplicates: {exact:,}")

        # 3. Identify conflicting duplicate records
        conflicts = con.execute("""
            WITH distinct_orders AS (
                SELECT DISTINCT *
                FROM raw.orders
            ),

            conflicting_ids AS (
                SELECT order_id
                FROM distinct_orders
                GROUP BY order_id
                HAVING COUNT(*) > 1
            )

            SELECT d.*
            FROM distinct_orders d
            INNER JOIN conflicting_ids c
                ON d.order_id = c.order_id
            ORDER BY d.order_id
        """).df()

        print("\n3. Conflicting Duplicate Records")
        print(conflicts.to_string(index=False))

        print(
            f"\nConflicting order IDs: "
            f"{conflicts['order_id'].nunique()}"
        )

        print(f"Conflicting rows: {len(conflicts)}")

    finally:
        con.close()


if __name__ == "__main__":
    inspect_duplicates()
