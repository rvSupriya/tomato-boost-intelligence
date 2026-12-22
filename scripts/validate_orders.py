from db import get_connection


def validate_orders():

    con = get_connection(read_only=True)

    try:

        print("CLEANED ORDER VALIDATION")
        print("=" * 60)

        summary = con.execute("""
            SELECT
                COUNT(*) AS total_orders,

                COUNT(DISTINCT order_id)
                    AS unique_orders,

                COUNT(*) FILTER (
                    WHERE order_id IS NULL
                       OR order_id = ''
                ) AS missing_order_ids,

                COUNT(DISTINCT city)
                    AS unique_cities,

                COUNT(*) FILTER (
                    WHERE customer_id IS NULL
                ) AS missing_customer_ids,

                COUNT(*) FILTER (
                    WHERE is_delivered
                ) AS delivered_orders,

                COUNT(*) FILTER (
                    WHERE is_attribution_candidate
                ) AS attribution_candidates,

                SUM(delivered_gmv_inr)
                    AS delivered_gmv_inr

            FROM staging.stg_orders
        """).df()

        print(summary.to_string(index=False))

        print("\nDUPLICATE RECONCILIATION")

        reconciliation = con.execute("""
            SELECT
                (SELECT COUNT(*)
                 FROM raw.orders) AS raw_rows,

                (SELECT COUNT(*)
                 FROM staging.stg_orders) AS cleaned_rows,

                (SELECT COUNT(*)
                 FROM raw.orders)
                -
                (SELECT COUNT(*)
                 FROM staging.stg_orders)
                    AS removed_rows
        """).df()

        print(reconciliation.to_string(index=False))

        print("\nCUSTOMER ID RECOVERY")

        recovery = con.execute("""
            WITH source_missing AS (

                SELECT DISTINCT order_id

                FROM staging.stg_orders_normalized

                WHERE customer_id IS NULL

            )

            SELECT
                COUNT(*) AS affected_order_ids,

                COUNT(*) FILTER (
                    WHERE o.customer_id IS NOT NULL
                ) AS recovered_order_ids,

                COUNT(*) FILTER (
                    WHERE o.customer_id IS NULL
                ) AS unresolved_order_ids

            FROM source_missing s

            JOIN staging.stg_orders o
                ON s.order_id = o.order_id
        """).df()

        print(recovery.to_string(index=False))

        print("\nCITY AND RESTAURANT INTEGRITY")

        integrity = con.execute("""
            SELECT
                COUNT(*) FILTER (
                    WHERE r.restaurant_id IS NULL
                ) AS orphan_orders,

                COUNT(*) FILTER (
                    WHERE o.city IS DISTINCT FROM r.city
                ) AS city_mismatches

            FROM staging.stg_orders o

            LEFT JOIN staging.stg_restaurants r
                ON o.restaurant_id = r.restaurant_id
        """).df()

        print(integrity.to_string(index=False))

        print("\nFINANCIAL RECONCILIATION")

        financial = con.execute("""
            WITH source AS (

                SELECT
                    SUM(items_value_inr)
                        FILTER (
                            WHERE status = 'delivered'
                        ) AS raw_gmv

                FROM staging.stg_orders_normalized

            ),

            cleaned AS (

                SELECT
                    SUM(delivered_gmv_inr)
                        AS cleaned_gmv

                FROM staging.stg_orders

            )

            SELECT
                raw_gmv,
                cleaned_gmv,
                raw_gmv - cleaned_gmv
                    AS duplicate_gmv_removed

            FROM source
            CROSS JOIN cleaned
        """).df()

        print(financial.to_string(index=False))

        print("\nAUTOMATED VALIDATION TESTS")
        print("=" * 60)

        row = summary.iloc[0]
        check = integrity.iloc[0]

        tests = {

            "Expected order count":
                row["total_orders"] == 811935,

            "Unique order IDs":
                row["total_orders"]
                == row["unique_orders"],

            "No missing order IDs":
                row["missing_order_ids"] == 0,

            "Nine canonical cities":
                row["unique_cities"] == 9,

            "Exactly 1200 excess rows removed":
                reconciliation.iloc[0]["removed_rows"]
                == 1200,

            "No orphan restaurant references":
                check["orphan_orders"] == 0,

            "No city mismatches":
                check["city_mismatches"] == 0,

            "Three customer IDs recovered":
                recovery.iloc[0]["recovered_order_ids"]
                == 3

        }

        failed = []

        for name, passed in tests.items():

            print(
                f"{'PASS' if passed else 'FAIL'}: {name}"
            )

            if not passed:
                failed.append(name)

        if failed:
            raise AssertionError(
                f"Failed tests: {failed}"
            )

        print("\nAll order validation tests passed.")

    finally:
        con.close()


if __name__ == "__main__":
    validate_orders()
