from db import get_connection, ROOT
import pandas as pd

OUTPUT_DIR = ROOT / "outputs"
OUTPUT_DIR.mkdir(exist_ok=True)


def profile_data():

    con = get_connection(read_only=True)

    try:
        tables = con.execute("""
            SELECT table_name
            FROM information_schema.tables
            WHERE table_schema = 'raw'
            ORDER BY table_name
        """).fetchall()

        reports = []

        print("DATA PROFILING")
        print("-" * 50)

        for (table,) in tables:

            print(f"Profiling {table}...")

            profile = con.execute(f"""
                SUMMARIZE raw.{table}
            """).df()

            profile.insert(0, "table_name", table)

            reports.append(profile)

        final_report = pd.concat(
            reports,
            ignore_index=True
        )

        output_path = OUTPUT_DIR / "data_profile.csv"

        final_report.to_csv(
            output_path,
            index=False
        )

        print("-" * 50)
        print(f"Tables profiled: {len(tables)}")
        print(f"Columns profiled: {len(final_report)}")
        print(f"Report saved to: {output_path}")

    finally:
        con.close()


if __name__ == "__main__":
    profile_data()
