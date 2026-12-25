import sys

from contextlib import contextmanager

from app.config import (
    ROOT_DIR,
    APP_DATABASE_MODE,
    APP_DATABASE_PATH
)


SCRIPTS_DIR = ROOT_DIR / "scripts"

if str(SCRIPTS_DIR) not in sys.path:

    sys.path.insert(
        0,
        str(SCRIPTS_DIR)
    )


from db import get_connection as connect_database


def get_connection(read_only=True):
    """
    Open the configured application database.

    Application connections must remain read-only.
    """

    if not read_only:

        raise ValueError(
            "Application database access must be read-only."
        )

    if not APP_DATABASE_PATH.is_file():

        raise RuntimeError(
            "Configured application database is unavailable."
        )

    return connect_database(
        read_only=True,
        database_path=APP_DATABASE_PATH
    )


@contextmanager
def database_connection():
    """
    Open and automatically close a read-only
    application database connection.
    """

    con = get_connection(read_only=True)

    try:

        yield con

    finally:

        con.close()


def check_database():
    """
    Verify database connectivity and required tables.
    """

    required_tables = [
        "mart_city_daily",
        "mart_campaign_daily",
        "mart_restaurant_daily",
        "mart_city_platform_daily"
    ]

    with database_connection() as con:

        tables = con.execute("""
            SELECT table_name

            FROM information_schema.tables

            WHERE table_schema = 'analytics'
        """).fetchall()

        available = {
            row[0]
            for row in tables
        }

        missing = [
            table
            for table in required_tables
            if table not in available
        ]

        if missing:

            raise RuntimeError(
                "Missing analytical tables: "
                + ", ".join(missing)
            )

        if APP_DATABASE_MODE == "production":

            if "approved_metrics" not in available:

                raise RuntimeError(
                    "Production metrics table is missing."
                )

            if "fact_attribution" in available:

                raise RuntimeError(
                    "Unexpected transaction-level table "
                    "in production database."
                )

        con.execute("SELECT 1").fetchone()

    return {
        "status": "connected",
        "read_only": True,
        "required_tables_available": len(
            required_tables
        )
    }
