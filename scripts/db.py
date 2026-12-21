from pathlib import Path
import duckdb

# Project paths
ROOT = Path(__file__).resolve().parents[1]

RAW_DIR = ROOT / "data" / "raw"
PROCESSED_DIR = ROOT / "data" / "processed"
DB_PATH = PROCESSED_DIR / "tomato.duckdb"
TEMP_DIR = PROCESSED_DIR / "temp"

# Ensure required directories exist
PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
TEMP_DIR.mkdir(parents=True, exist_ok=True)


def get_connection(read_only=False):

    con = duckdb.connect(
        str(DB_PATH),
        read_only=read_only,
        config={
            "memory_limit": "1GB",
            "threads": "2",
            "temp_directory": str(TEMP_DIR),
            "preserve_insertion_order": "false"
        }
    )

    return con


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
