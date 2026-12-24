import json
import csv

from app.config import OUTPUT_DIR


def read_json_result(filename):

    path = OUTPUT_DIR / filename

    if not path.is_file():

        raise FileNotFoundError(
            f"Required RCA result unavailable: {filename}"
        )

    with path.open("r", encoding="utf-8") as file:

        return json.load(file)


def read_csv_result(filename):

    path = OUTPUT_DIR / filename

    if not path.is_file():

        raise FileNotFoundError(
            f"Required RCA result unavailable: {filename}"
        )

    with path.open(
        "r",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        return list(csv.DictReader(file))


def get_rca_results():

    return {

        "incident": read_json_result(
            "rca_incident_summary.json"
        ),

        "daily_metrics": read_csv_result(
            "rca_daily_metrics.csv"
        ),

        "city_comparison": read_csv_result(
            "rca_city_comparison.csv"
        ),

        "metric_comparison": read_csv_result(
            "rca_metric_comparison.csv"
        ),

        "decomposition": read_csv_result(
            "rca_decomposition_level_2.csv"
        ),

        "daily_segment": read_csv_result(
            "rca_segment_daily.csv"
        ),

        "payment_controls": read_csv_result(
            "rca_payment_controls.csv"
        ),

        "impact_scenarios": read_csv_result(
            "rca_impact_scenarios.csv"
        )
    }