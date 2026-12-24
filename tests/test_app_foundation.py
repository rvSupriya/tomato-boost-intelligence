import sys
from pathlib import Path

import pytest

from fastapi.testclient import TestClient


ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT))

from app.main import app

from app.config import (
    DATABASE_PATH,
    APP_NAME,
    DATA_START_DATE,
    DATA_END_DATE
)

from app.services.database import (
    database_connection,
    check_database
)


@pytest.fixture(scope="module")
def client():

    with TestClient(app) as test_client:
        yield test_client


def test_database_exists():

    assert DATABASE_PATH.exists()


def test_application_home(client):

    response = client.get("/api/info")

    assert response.status_code == 200

    assert response.json()["application"] == APP_NAME


def test_application_status(client):

    response = client.get("/api/info")

    assert response.json()["status"] == "running"


def test_data_period(client):

    response = client.get("/api/info")

    period = response.json()["data_period"]

    assert period["start"] == DATA_START_DATE

    assert period["end"] == DATA_END_DATE


def test_health_endpoint(client):

    response = client.get("/health")

    assert response.status_code == 200

    assert response.json()["status"] == "healthy"


def test_database_health():

    result = check_database()

    assert result["status"] == "connected"

    assert result["read_only"] is True

    assert result["required_tables_available"] == 4


def test_database_query():

    with database_connection() as con:

        result = con.execute(
            "SELECT 1"
        ).fetchone()

    assert result[0] == 1


def test_database_read_only():

    with database_connection() as con:

        with pytest.raises(Exception) as error:

            con.execute("""
                CREATE TABLE main.app_write_probe (
                    id INTEGER
                )
            """)

        message = str(error.value).lower()

        assert (
            "read-only" in message
            or "read only" in message
        )


def test_connection_closed():

    with database_connection() as con:

        con.execute("SELECT 1").fetchone()

    with pytest.raises(Exception):

        con.execute("SELECT 1")


def test_swagger_documentation(client):

    response = client.get("/docs")

    assert response.status_code == 200


def test_openapi_schema(client):

    response = client.get("/openapi.json")

    assert response.status_code == 200

    schema = response.json()

    assert "/api/info" in schema["paths"]

    assert "/health" in schema["paths"]


def test_unknown_route(client):

    response = client.get("/unknown-route")

    assert response.status_code == 404