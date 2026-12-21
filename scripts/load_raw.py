from db import get_connection, RAW_DIR

TABLES = [
    "restaurants",
    "campaigns",
    "calendar",
    "sessions",
    "ad_impressions",
    "ad_clicks",
    "orders"
]


def load_raw_data():

    # Check that all source files exist
    for table in TABLES:
        file_path = RAW_DIR / f"{table}.csv"

        if not file_path.is_file():
            raise FileNotFoundError(file_path)

    con = get_connection()

    try:
        con.execute("BEGIN TRANSACTION")
        con.execute("CREATE SCHEMA IF NOT EXISTS raw")

        print("LOADING RAW DATA")
        print("-" * 50)

        total_rows = 0

        for table in TABLES:

            file_path = RAW_DIR / f"{table}.csv"

            con.execute(
                f"""
                CREATE OR REPLACE TABLE raw.{table} AS
                SELECT *
                FROM read_csv_auto(?)
                """,
                [str(file_path)]
            )

            count = con.execute(
                f"SELECT COUNT(*) FROM raw.{table}"
            ).fetchone()[0]

            total_rows += count

            print(f"{table:<25} {count:>12,}")

        con.execute("COMMIT")

        print("-" * 50)
        print(f"{'Total records':<25} {total_rows:>12,}")
        print("\nRaw data loaded successfully.")

    except Exception:
        con.execute("ROLLBACK")
        raise

    finally:
        con.close()


if __name__ == "__main__":
    load_raw_data()
