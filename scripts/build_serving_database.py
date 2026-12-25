from pathlib import Path

import duckdb


ROOT = Path(__file__).resolve().parents[1]

PROCESSED_DIR = ROOT / "data" / "processed"

SOURCE_DB = PROCESSED_DIR / "tomato.duckdb"

SERVING_DB = PROCESSED_DIR / "tomato_serving.duckdb"

BUILD_DB = PROCESSED_DIR / "tomato_serving_build.duckdb"


APPROVED_TABLES = (
    "dim_restaurant",
    "dim_city",
    "dim_date",
    "dim_campaign",
    "dim_city_day",
    "mart_city_daily",
    "mart_restaurant_daily",
    "mart_campaign_daily",
    "mart_city_platform_daily"
)


RESTRICTED_COLUMNS = {
    "customer_id",
    "order_id",
    "click_id",
    "email",
    "phone",
    "address",
    "password",
    "api_key",
    "secret",
    "token"
}


def validate_source_table(con, table):

    columns = con.execute(f"""
        DESCRIBE SELECT *
        FROM source_db.analytics.{table}
    """).fetchall()

    column_names = {
        row[0].lower()
        for row in columns
    }

    restricted = (
        column_names & RESTRICTED_COLUMNS
    )

    if restricted:

        raise RuntimeError(
            f"Restricted columns in {table}: "
            + ", ".join(sorted(restricted))
        )


def build_serving_database():

    if not SOURCE_DB.is_file():

        raise FileNotFoundError(
            "Source analytical database not found."
        )

    if BUILD_DB.exists():

        BUILD_DB.unlink()

    con = None

    try:

        con = duckdb.connect(
            str(BUILD_DB),
            config={
                "memory_limit": "1GB",
                "threads": "2",
                "preserve_insertion_order": "false"
            }
        )

        source_path = (
            SOURCE_DB.as_posix()
            .replace("'", "''")
        )

        con.execute(f"""
            ATTACH '{source_path}'
            AS source_db (READ_ONLY)
        """)

        con.execute("""
            CREATE SCHEMA analytics
        """)

        print("\nBUILDING SERVING DATABASE")
        print("=" * 65)

        for table in APPROVED_TABLES:

            validate_source_table(
                con,
                table
            )

            con.execute(f"""
                CREATE TABLE analytics.{table}
                AS
                SELECT *
                FROM source_db.analytics.{table}
            """)

            source_count = con.execute(f"""
                SELECT COUNT(*)
                FROM source_db.analytics.{table}
            """).fetchone()[0]

            serving_count = con.execute(f"""
                SELECT COUNT(*)
                FROM analytics.{table}
            """).fetchone()[0]

            if source_count != serving_count:

                raise RuntimeError(
                    f"Row count mismatch: {table}"
                )

            print(
                f"{table:<35}"
                f"{serving_count:>12,} rows"
            )

        # Precompute the approved customer metric.
        # No customer identifiers are copied.

        con.execute("""
            CREATE TABLE analytics.approved_metrics AS

            SELECT
                'attributed_customer_count'
                    AS metric_name,

                COUNT(DISTINCT customer_id)
                    AS metric_value

            FROM source_db.analytics.fact_attribution
        """)

        customer_count = con.execute("""
            SELECT metric_value

            FROM analytics.approved_metrics

            WHERE metric_name =
                'attributed_customer_count'
        """).fetchone()[0]

        print(
            f"\nDistinct attributed customers: "
            f"{customer_count:,}"
        )

        con.execute("DETACH source_db")

        con.execute("CHECKPOINT")

    finally:

        if con is not None:

            con.close()

    # Validate the isolated database independently.

    verify_serving_database(BUILD_DB)

    # Replace the serving database only after
    # the new database passes validation.

    BUILD_DB.replace(SERVING_DB)

    source_size = (
        SOURCE_DB.stat().st_size / (1024 ** 2)
    )

    serving_size = (
        SERVING_DB.stat().st_size / (1024 ** 2)
    )

    reduction = (
        1 - serving_size / source_size
    ) * 100

    print("\nDATABASE SIZE COMPARISON")
    print("=" * 65)

    print(f"Original database: {source_size:.2f} MB")

    print(f"Serving database:  {serving_size:.2f} MB")

    print(f"Size reduction:    {reduction:.2f}%")

    print(f"\nLocation: {SERVING_DB}")

    print("\nSERVING_DATABASE_READY")


def verify_serving_database(path):

    con = duckdb.connect(
        str(path),
        read_only=True,
        config={
            "memory_limit": "1GB",
            "threads": "2",
            "enable_external_access": "false",
            "autoload_known_extensions": "false",
            "autoinstall_known_extensions": "false"
        }
    )

    try:

        tables = con.execute("""
            SELECT
                table_schema,
                table_name

            FROM information_schema.tables

            WHERE table_schema NOT IN (
                'information_schema',
                'pg_catalog'
            )
        """).fetchall()

        expected = {
            ("analytics", table)
            for table in APPROVED_TABLES
        }

        expected.add(
            ("analytics", "approved_metrics")
        )

        if set(tables) != expected:

            raise RuntimeError(
                "Unexpected serving database tables."
            )

        columns = con.execute("""
            SELECT
                table_name,
                column_name

            FROM information_schema.columns

            WHERE table_schema = 'analytics'
        """).fetchall()

        for table, column in columns:

            if column.lower() in RESTRICTED_COLUMNS:

                raise RuntimeError(
                    f"Restricted column found: "
                    f"{table}.{column}"
                )

        metric = con.execute("""
            SELECT metric_value

            FROM analytics.approved_metrics

            WHERE metric_name =
                'attributed_customer_count'
        """).fetchall()

        if len(metric) != 1 or metric[0][0] <= 0:

            raise RuntimeError(
                "Invalid approved customer metric."
            )

        print("\nISOLATION VALIDATION")

        print("Approved tables only: PASS")

        print("Restricted column check: PASS")

        print("Precomputed customer metric: PASS")

    finally:

        con.close()


if __name__ == "__main__":

    build_serving_database()
