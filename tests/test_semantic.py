from pathlib import Path
from decimal import Decimal

import pytest
import yaml


ROOT = Path(__file__).resolve().parents[1]

SEMANTIC_DIR = ROOT / "semantic"


def load_yaml(filename):

    with open(
        SEMANTIC_DIR / filename,
        encoding="utf-8"
    ) as file:

        return yaml.safe_load(file)


METRICS = load_yaml("metrics.yml")["metrics"]

TABLES = load_yaml("tables.yml")["tables"]

RELATIONSHIPS = load_yaml(
    "relationships.yml"
)["relationships"]


READY_METRICS = [
    name
    for name, metric in METRICS.items()
    if metric.get("status") != "pending_causal_analysis"
]


@pytest.mark.parametrize(
    "filename",
    [
        "metrics.yml",
        "tables.yml",
        "relationships.yml",
        "business_rules.yml",
    ]
)
def test_yaml_valid(filename):

    content = load_yaml(filename)

    assert isinstance(content, dict)
    assert content["version"] == 1


@pytest.mark.parametrize("table", list(TABLES))
def test_semantic_table_columns(con, table):

    columns = con.execute(f"""
        SELECT column_name

        FROM information_schema.columns

        WHERE table_schema = 'analytics'

          AND table_name = '{table}'
    """).fetchall()

    actual = {row[0] for row in columns}

    definition = TABLES[table]

    expected = set(
        definition.get("primary_key", [])
        + definition.get("dimensions", [])
        + definition.get("restricted_columns", [])
    )

    assert actual
    assert expected.issubset(actual)


@pytest.mark.parametrize("name", READY_METRICS)
def test_metric_expression(con, name):

    metric = METRICS[name]

    expression = metric["expression"]

    table = metric["table"]

    result = con.execute(f"""
        SELECT {expression} AS value

        FROM {table}
    """).fetchone()

    assert result is not None
    assert result[0] is not None


@pytest.mark.parametrize(
    "relationship",
    RELATIONSHIPS
)
def test_relationship_keys(con, relationship):

    source = relationship["from"]
    target = relationship["to"]
    keys = relationship["keys"]

    columns = ", ".join(keys)

    duplicates = con.execute(f"""
        SELECT COUNT(*)

        FROM (

            SELECT {columns}

            FROM analytics.{target}

            GROUP BY {columns}

            HAVING COUNT(*) > 1

        ) duplicate_keys
    """).fetchone()[0]

    assert duplicates == 0

    conditions = " AND ".join(
        f"s.{key} = t.{key}"
        for key in keys
    )

    orphans = con.execute(f"""
        SELECT COUNT(*)

        FROM analytics.{source} s

        LEFT JOIN analytics.{target} t
            ON {conditions}

        WHERE t.{keys[0]} IS NULL
    """).fetchone()[0]

    assert orphans == 0


@pytest.mark.parametrize(
    "name,expected",
    [
        ("total_gmv", 440228493),
        ("total_orders", 811935),
        ("delivered_orders", 766975),
        ("recorded_ad_spend", Decimal("7774394.02")),
        ("eligible_ad_spend", Decimal("7770833.48")),
        ("eligible_clicks", 804508),
        ("converted_clicks", 41988),
        ("attributed_orders", 42014),
        ("attributed_gmv", 24197007),
        ("attributed_customer_count", 34360),
        ("sessions", 4520144),
    ]
)
def test_known_metric_values(con, name, expected):

    metric = METRICS[name]

    result = con.execute(
        "SELECT {} FROM {}".format(
            metric["expression"],
            metric["table"]
        )
    ).fetchone()[0]

    assert result == expected


def test_conventional_roas(con):

    metric = METRICS["conventional_roas"]

    result = con.execute(
        "SELECT {} FROM {}".format(
            metric["expression"],
            metric["table"]
        )
    ).fetchone()[0]

    assert result == pytest.approx(
        3.1138,
        abs=0.0001
    )


def test_pending_causal_metrics():

    for name in [
        "incremental_gmv",
        "incremental_orders",
        "incremental_roas",
    ]:

        assert METRICS[name]["status"] == (
            "pending_causal_analysis"
        )

        assert "expression" not in METRICS[name]
