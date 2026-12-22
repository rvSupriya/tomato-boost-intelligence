from db import get_connection, ROOT

STAGING_DIR = ROOT / "models" / "staging"

MODELS = [
    "stg_restaurants.sql",
    "stg_cities.sql",
    "stg_city_aliases.sql",
    "stg_orders_normalized.sql",
    "stg_orders.sql",
    "stg_campaigns.sql",
    "stg_ad_clicks.sql",
    "stg_ad_impressions.sql",
    "stg_sessions.sql",
    "stg_calendar.sql"
]


def build_staging():

    con = get_connection()

    try:
        con.execute("BEGIN TRANSACTION")

        con.execute("""
            CREATE SCHEMA IF NOT EXISTS staging
        """)

        print("BUILDING STAGING MODELS")
        print("=" * 60)

        for model in MODELS:

            model_path = STAGING_DIR / model

            sql = model_path.read_text(
                encoding="utf-8"
            )

            con.execute(sql)

            print(f"Built: {model}")

        con.execute("COMMIT")

        print("\nStaging models built successfully.")

    except Exception:

        con.execute("ROLLBACK")
        raise

    finally:

        con.close()


if __name__ == "__main__":
    build_staging()
