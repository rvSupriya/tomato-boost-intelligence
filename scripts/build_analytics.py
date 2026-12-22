from db import get_connection, ROOT


MODELS_DIR = ROOT / "models"

MODELS = [
    "dimensions/dim_restaurant.sql",
    "dimensions/dim_city.sql",
    "dimensions/dim_campaign.sql",
    "dimensions/dim_date.sql",
    "dimensions/dim_city_day.sql",
    
    "facts/fact_orders.sql",
    "facts/fact_ad_clicks.sql",
    "facts/fact_ad_impressions.sql",
    "facts/fact_sessions.sql",
    "facts/fact_attribution.sql",
    "facts/fact_click_conversion.sql",

    "marts/mart_campaign_daily.sql",
    "marts/mart_restaurant_daily.sql",
    "marts/mart_city_daily.sql",
    "marts/mart_city_platform_daily.sql"
]


def build_analytics():

    # Verify every model exists before starting.
    for model in MODELS:

        path = MODELS_DIR / model

        if not path.is_file():
            raise FileNotFoundError(
                f"Missing model: {path}"
            )

    con = get_connection()

    try:

        print("BUILDING ANALYTICAL MODELS")
        print("=" * 60)

        con.execute("BEGIN TRANSACTION")

        con.execute("""
            CREATE SCHEMA IF NOT EXISTS analytics
        """)

        for model in MODELS:

            model_path = MODELS_DIR / model

            sql = model_path.read_text(
                encoding="utf-8"
            )

            con.execute(sql)

            print(f"Built: {model}")

        con.execute("COMMIT")

        print("\nAnalytics models built successfully.")

    except Exception:

        con.execute("ROLLBACK")
        raise

    finally:

        con.close()


if __name__ == "__main__":
    build_analytics()
