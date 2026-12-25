import csv
import json
import sys

from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT_DIR))


from app.config import (
    APP_DATABASE_MODE,
    APP_DATABASE_PATH,
    GEMINI_API_KEY,
    GEMINI_MODEL,
    OUTPUT_DIR
)

from app.services.database import (
    check_database,
    database_connection
)

from app.services.semantic_context import (
    build_semantic_context
)

from build_production_bundle import REQUIRED_FILES


EXPECTED_TABLES = {
    "dim_restaurant",
    "dim_city",
    "dim_date",
    "dim_campaign",
    "dim_city_day",
    "mart_city_daily",
    "mart_restaurant_daily",
    "mart_campaign_daily",
    "mart_city_platform_daily",
    "approved_metrics"
}


def validate_configuration():

    if APP_DATABASE_MODE != "production":

        raise RuntimeError(
            "APP_DATABASE_MODE must be production."
        )

    if not GEMINI_API_KEY.strip():

        raise RuntimeError(
            "Gemini API key is not configured."
        )

    if not GEMINI_MODEL.strip():

        raise RuntimeError(
            "Gemini model is not configured."
        )

    print("PASS: Production configuration")
    print(f"Gemini model: {GEMINI_MODEL}")
    print("Gemini API key: Configured")


def validate_runtime_files():

    for relative_path in REQUIRED_FILES:

        path = ROOT_DIR / relative_path

        if (
            not path.is_file()
            or path.stat().st_size == 0
        ):

            raise RuntimeError(
                f"Missing runtime file: {relative_path}"
            )

        print(f"PASS: {relative_path}")


def validate_database():

    expected_path = (
        ROOT_DIR
        / "data"
        / "processed"
        / "tomato_serving.duckdb"
    )

    if APP_DATABASE_PATH.resolve() != expected_path.resolve():

        raise RuntimeError(
            "Unexpected production database path."
        )

    health = check_database()

    if (
        health.get("status") != "connected"
        or health.get("read_only") is not True
    ):

        raise RuntimeError(
            "Production database health check failed."
        )

    with database_connection() as connection:

        rows = connection.execute("""
            SELECT table_name
            FROM information_schema.tables
            WHERE table_schema = 'analytics'
        """).fetchall()

        actual_tables = {
            row[0] for row in rows
        }

        if actual_tables != EXPECTED_TABLES:

            raise RuntimeError(
                "Unexpected production database tables."
            )

        result = connection.execute("""
            SELECT SUM(gmv_inr)
            FROM analytics.mart_city_daily
        """).fetchone()

        if result[0] != 440228493:

            raise RuntimeError(
                "Production GMV benchmark mismatch."
            )

        result = connection.execute("""
            SELECT metric_value
            FROM analytics.approved_metrics
            WHERE metric_name =
                'attributed_customer_count'
        """).fetchall()

        if result != [(34360,)]:

            raise RuntimeError(
                "Approved customer metric mismatch."
            )

    print("PASS: Read-only database connection")
    print("PASS: Exact approved table inventory")
    print("PASS: Marketplace GMV benchmark")
    print("PASS: Approved customer count benchmark")


def validate_analytical_outputs():

    for relative_path in REQUIRED_FILES:

        path = ROOT_DIR / relative_path

        if path.suffix == ".json":

            with path.open(
                "r",
                encoding="utf-8"
            ) as file:

                data = json.load(file)

            if not isinstance(data, dict) or not data:

                raise RuntimeError(
                    f"Invalid JSON output: {path.name}"
                )

            print(f"PASS: JSON output {path.name}")

        elif path.suffix == ".csv":

            with path.open(
                "r",
                encoding="utf-8-sig",
                newline=""
            ) as file:

                reader = csv.DictReader(file)

                if not reader.fieldnames:

                    raise RuntimeError(
                        f"Missing CSV headers: {path.name}"
                    )

                if next(reader, None) is None:

                    raise RuntimeError(
                        f"Empty CSV output: {path.name}"
                    )

            print(f"PASS: CSV output {path.name}")


def validate_semantic_layer():

    context = build_semantic_context()

    if not isinstance(context, str) or not context.strip():

        raise RuntimeError(
            "Semantic context is empty."
        )

    print("PASS: Semantic layer")
    print(f"Semantic context length: {len(context)}")


def main():

    print("\nPRODUCTION STARTUP VALIDATION")
    print("=" * 65)

    validate_configuration()

    validate_runtime_files()

    validate_database()

    validate_analytical_outputs()

    validate_semantic_layer()

    print("\n" + "=" * 65)

    print("ALL PRODUCTION CHECKS PASSED")

    print("PRODUCTION_STARTUP_READY")


if __name__ == "__main__":

    main()
