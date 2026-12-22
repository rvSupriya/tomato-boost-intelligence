from db import get_connection


def validate_restaurants():

    con = get_connection(read_only=True)

    try:

        result = con.execute("""
            SELECT
                COUNT(*) AS total_restaurants,

                COUNT(DISTINCT restaurant_id)
                    AS unique_restaurants,

                COUNT(DISTINCT city)
                    AS unique_cities,

                COUNT(*) FILTER (
                    WHERE restaurant_id IS NULL
                       OR restaurant_id = ''
                ) AS missing_ids,

                COUNT(*) FILTER (
                    WHERE city IS NULL
                       OR city = ''
                ) AS missing_cities,

                COUNT(*) FILTER (
                    WHERE rating IS NULL
                       OR rating < 0
                       OR rating > 5
                ) AS invalid_ratings,

                COUNT(*) FILTER (
                    WHERE avg_item_price_inr IS NULL
                       OR avg_item_price_inr <= 0
                ) AS invalid_prices

            FROM staging.stg_restaurants
        """).df()

        print("RESTAURANT STAGING VALIDATION")
        print("=" * 60)
        print(result.to_string(index=False))

        print("\nCITY DISTRIBUTION")

        cities = con.execute("""
            SELECT
                city,
                COUNT(*) AS restaurants

            FROM staging.stg_restaurants

            GROUP BY city
            ORDER BY city
        """).df()

        print(cities.to_string(index=False))

        print("\nSOURCE TO STAGING RECONCILIATION")

        reconciliation = con.execute("""
            SELECT
                (SELECT COUNT(*)
                 FROM raw.restaurants) AS raw_rows,

                (SELECT COUNT(*)
                 FROM staging.stg_restaurants) AS staging_rows
        """).df()

        print(reconciliation.to_string(index=False))

    finally:

        con.close()


if __name__ == "__main__":
    validate_restaurants()
