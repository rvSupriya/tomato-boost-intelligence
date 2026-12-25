from pathlib import Path
import os
import duckdb


# Project paths

ROOT = Path(__file__).resolve().parents[1]

RAW_DIR = ROOT / "data" / "raw"

PROCESSED_DIR = ROOT / "data" / "processed"

DB_PATH = PROCESSED_DIR / "tomato.duckdb"

TEMP_DIR = PROCESSED_DIR / "temp"


# Ensure required directories exist.

PROCESSED_DIR.mkdir(
    parents=True,
    exist_ok=True
)

TEMP_DIR.mkdir(
    parents=True,
    exist_ok=True
)


def get_connection(
    read_only=False,
    database_path=None
):

    selected_path = (
        Path(database_path)
        if database_path is not None
        else DB_PATH
    )

    config = {
        "memory_limit": os.getenv(
        "DUCKDB_MEMORY_LIMIT", "1GB"
    ),
    "threads": int(
        os.getenv("DUCKDB_THREADS", "2")
    ),
        "preserve_insertion_order": "false"
    }

    if read_only:

        config.update({
            "enable_external_access": "false",
            "autoload_known_extensions": "false",
            "autoinstall_known_extensions": "false"
        })

    else:

        config["temp_directory"] = str(TEMP_DIR)

    return duckdb.connect(
        str(selected_path),
        read_only=read_only,
        config=config
    )


if __name__ == "__main__":

    con = get_connection()

    try:

        print("Database connection successful!")

        print(f"Database location: {DB_PATH}")

        settings = con.execute("""
            SELECT name, value

            FROM duckdb_settings()

            WHERE name IN (
                'memory_limit',
                'threads',
                'temp_directory',
                'preserve_insertion_order'
            )

            ORDER BY name
        """).fetchall()

        for name, value in settings:

            print(f"{name}: {value}")

    finally:

        con.close()
