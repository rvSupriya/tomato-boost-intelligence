import sys
from contextlib import contextmanager

from app.config import ROOT_DIR


SCRIPTS_DIR = ROOT_DIR / "scripts"

if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from db import get_connection


@contextmanager
def database_connection():
    """
    Open a read-only analytical database connection.

    Automatically close the connection after use.
    """

    con = get_connection(read_only=True)

    try:
        yield con

    finally:
        con.close()


def check_database():
    """
    Verify database connectivity and the
    availability of required analytical marts.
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

        con.execute("SELECT 1").fetchone()

    return {
        "status": "connected",
        "read_only": True,
        "required_tables_available": len(
            required_tables
        )
    }