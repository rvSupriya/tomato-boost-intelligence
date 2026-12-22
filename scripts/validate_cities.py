from db import get_connection


QUERIES = {

    "City reference": """
        SELECT *
        FROM staging.stg_cities
        ORDER BY city
    """,

    "Launch group distribution": """
        SELECT
            launch_group,
            launch_date,
            COUNT(*) AS cities,
            SUM(restaurant_count) AS restaurants

        FROM staging.stg_cities

        GROUP BY launch_group, launch_date
        ORDER BY launch_date
    """,

    "City reference integrity": """
        SELECT
            COUNT(*) AS total_cities,
            COUNT(DISTINCT city) AS unique_cities,

            COUNT(*) FILTER (
                WHERE launch_date IS NULL
                   OR launch_group IS NULL
            ) AS missing_launch_details

        FROM staging.stg_cities
    """,

    "Alias reference integrity": """
        SELECT
            COUNT(*) AS total_mappings,

            COUNT(DISTINCT a.source_city)
                AS unique_source_cities,

            COUNT(*) FILTER (
                WHERE c.city IS NULL
            ) AS invalid_canonical_cities

        FROM staging.stg_city_aliases a

        LEFT JOIN staging.stg_cities c
            ON a.canonical_city = c.city
    """,

    "Order city mapping validation": """
        SELECT
            COUNT(*) AS total_rows,

            COUNT(*) FILTER (
                WHERE a.source_city IS NULL
            ) AS unmapped_city_rows,

            COUNT(*) FILTER (
                WHERE r.restaurant_id IS NULL
            ) AS orphan_restaurant_rows,

            COUNT(*) FILTER (
                WHERE a.canonical_city
                    IS DISTINCT FROM r.city
            ) AS unresolved_city_mismatches,

            COUNT(*) FILTER (
                WHERE o.city <> a.canonical_city
            ) AS rows_to_standardize

        FROM raw.orders o

        LEFT JOIN staging.stg_city_aliases a
            ON TRIM(o.city) = a.source_city

        LEFT JOIN staging.stg_restaurants r
            ON TRIM(o.restaurant_id) = r.restaurant_id
    """
}


def validate_cities():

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
    validate_cities()
