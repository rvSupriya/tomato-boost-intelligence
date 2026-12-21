from pathlib import Path
import duckdb

# Locate the project and dataset folders
ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"

# Expected source files
TABLES = [
    "ad_clicks",
    "ad_impressions",
    "calendar",
    "campaigns",
    "orders",
    "restaurants",
    "sessions"
]

# Create a lightweight DuckDB connection
con = duckdb.connect(
    ":memory:",
    config={
        "memory_limit": "1GB",
        "threads": "2"
    }
)

print("TOMATO BOOST - DATASET VERIFICATION")
print("-" * 50)

total_rows = 0

try:
    for table in TABLES:
        file_path = RAW_DIR / f"{table}.csv"

        if not file_path.is_file():
            raise FileNotFoundError(file_path)

        count = con.execute(
            "SELECT COUNT(*) FROM read_csv_auto(?)",
            [str(file_path)]
        ).fetchone()[0]

        total_rows += count

        print(f"{table:<25} {count:>12,}")

    print("-" * 50)
    print(f"{'Total records':<25} {total_rows:>12,}")
    print("\nDataset verification successful!")

finally:
    con.close()
