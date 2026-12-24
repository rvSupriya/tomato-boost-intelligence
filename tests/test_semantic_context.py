import sys

from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT))


from app.services import semantic_context as sc


@pytest.fixture(autouse=True)
def clear_context_cache():

    sc.build_semantic_context.cache_clear()

    yield

    sc.build_semantic_context.cache_clear()


@pytest.mark.parametrize(
    "filename",
    [
        "metrics.yml",
        "tables.yml",
        "relationships.yml",
        "business_rules.yml"
    ]
)
def test_semantic_file_loading(filename):

    result = sc.load_semantic_file(filename)

    assert isinstance(result, dict)

    assert len(result) > 0


def test_complete_semantic_layer():

    result = sc.load_semantic_layer()

    assert set(result.keys()) == {
        "metrics",
        "tables",
        "relationships",
        "business_rules"
    }


@pytest.mark.parametrize(
    "filename",
    [
        ".env",
        "../.env",
        "unknown.yml",
        "../../requirements.txt"
    ]
)
def test_reject_unsupported_files(filename):

    with pytest.raises(
        sc.SemanticContextError,
        match="Unsupported semantic file"
    ):

        sc.load_semantic_file(filename)


def test_missing_semantic_file(
    monkeypatch, tmp_path
):

    monkeypatch.setattr(
        sc, "SEMANTIC_DIR", tmp_path
    )

    with pytest.raises(
        sc.SemanticContextError,
        match="Missing semantic file"
    ):

        sc.load_semantic_file("metrics.yml")


def test_invalid_yaml(
    monkeypatch, tmp_path
):

    monkeypatch.setattr(
        sc, "SEMANTIC_DIR", tmp_path
    )

    path = tmp_path / "metrics.yml"

    path.write_text(
        "metrics: [invalid",
        encoding="utf-8"
    )

    with pytest.raises(
        sc.SemanticContextError,
        match="Unable to load"
    ):

        sc.load_semantic_file("metrics.yml")


@pytest.mark.parametrize(
    "content",
    [
        "",
        "[]",
        "{}",
        "123"
    ]
)
def test_invalid_semantic_structure(
    monkeypatch, tmp_path, content
):

    monkeypatch.setattr(
        sc, "SEMANTIC_DIR", tmp_path
    )

    path = tmp_path / "metrics.yml"

    path.write_text(
        content,
        encoding="utf-8"
    )

    with pytest.raises(
        sc.SemanticContextError,
        match="Invalid semantic content"
    ):

        sc.load_semantic_file("metrics.yml")


@pytest.mark.parametrize(
    "expected",
    [
        "DATASET CONTEXT",
        "MANDATORY ANALYTICAL RULES",
        "METRIC DEFINITIONS",
        "ANALYTICAL TABLES",
        "TABLE RELATIONSHIPS",
        "BUSINESS RULES"
    ]
)
def test_context_sections(expected):

    context = sc.build_semantic_context()

    assert expected in context


@pytest.mark.parametrize(
    "expected",
    [
        "2026-04-06",
        "2026-10-04",
        "2026-06-01",
        "2026-07-27",
        "Asia/Kolkata",
        "DuckDB",
        "INR"
    ]
)
def test_dataset_context(expected):

    context = sc.build_dataset_context()

    assert expected in context


@pytest.mark.parametrize(
    "expected",
    [
        "total_gmv",
        "conventional_roas",
        "click_conversion_rate",
        "incremental_roas",
        "mart_city_daily",
        "mart_restaurant_daily",
        "mart_campaign_daily",
        "fact_attribution"
    ]
)
def test_existing_semantic_definitions(expected):

    context = sc.build_semantic_context()

    assert expected in context


@pytest.mark.parametrize(
    "expected",
    [
        "Attribution does not establish incrementality",
        "NULLIF",
        "read-only analytical SQL",
        "Never expose individual customer identifiers",
        "Never access raw or staging schemas",
        "Never fabricate query execution results",
        "provisional and"
    ]
)
def test_analytical_rules(expected):

    rules = sc.build_analytical_rules()

    assert expected in rules


def test_context_caching(monkeypatch):

    original_loader = sc.load_semantic_layer

    calls = []

    def tracked_loader():

        calls.append(1)

        return original_loader()

    monkeypatch.setattr(
        sc,
        "load_semantic_layer",
        tracked_loader
    )

    first = sc.build_semantic_context()

    second = sc.build_semantic_context()

    assert first == second

    assert len(calls) == 1


def test_context_metadata():

    metadata = sc.get_context_metadata()

    context = sc.build_semantic_context()

    assert metadata["file_count"] == 4

    assert metadata["context_characters"] == (
        len(context)
    )

    assert metadata["context_words"] == (
        len(context.split())
    )

    assert metadata["data_start_date"] == (
        "2026-04-06"
    )

    assert metadata["data_end_date"] == (
        "2026-10-04"
    )

    assert metadata["currency"] == "INR"


def test_no_api_key_in_context(monkeypatch):

    from app import config

    secret = "fake-secret-key-for-security-test"

    monkeypatch.setattr(
        config, "GEMINI_API_KEY", secret
    )

    context = sc.build_semantic_context()

    assert secret not in context


def test_context_contains_no_order_records():

    context = sc.build_semantic_context()

    assert len(context) > 0

    assert "data/raw/orders.csv" not in context
