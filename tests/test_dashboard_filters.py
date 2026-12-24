import sys
from pathlib import Path
from datetime import date

import pytest

from fastapi.testclient import TestClient


ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT))

from app.main import app

from app.services.filters import (
    get_filter_options,
    get_restaurants,
    validate_date_range,
    validate_filters,
    validate_restaurant,
    build_dashboard_filters
)

from app.services.database import (
    database_connection
)


@pytest.fixture(scope="module")
def client():

    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture(scope="module")
def options():

    return get_filter_options()


def test_city_count(options):

    assert len(options["cities"]) == 9


def test_kolkata_available(options):

    assert "Kolkata" in options["cities"]


def test_cuisine_options(options):

    assert "Pizza" in options["cuisines"]


def test_objective_options(options):

    assert len(options["objectives"]) > 0


def test_date_boundaries(options):

    assert options["min_date"] == "2026-04-06"

    assert options["max_date"] == "2026-10-04"


def test_valid_date_range():

    start, end = validate_date_range(
        "2026-04-06",
        "2026-10-04"
    )

    assert start == date(2026, 4, 6)

    assert end == date(2026, 10, 4)


def test_invalid_date_format():

    with pytest.raises(ValueError):

        validate_date_range(
            "invalid-date",
            "2026-10-04"
        )


def test_reversed_date_range():

    with pytest.raises(ValueError):

        validate_date_range(
            "2026-09-01",
            "2026-08-01"
        )


def test_outside_dataset_range():

    with pytest.raises(ValueError):

        validate_date_range(
            "2025-01-01",
            "2026-10-04"
        )


def test_valid_filters():

    validate_filters(
        city="Kolkata",
        cuisine="Pizza"
    )


def test_invalid_city():

    with pytest.raises(ValueError):

        validate_filters(city="London")


def test_invalid_cuisine():

    with pytest.raises(ValueError):

        validate_filters(
            cuisine="Invalid Cuisine"
        )


def test_all_restaurants():

    restaurants = get_restaurants()

    assert len(restaurants) == 1080


def test_city_restaurants():

    restaurants = get_restaurants(
        city="Kolkata"
    )

    assert len(restaurants) == 120

    assert all(
        row["city"] == "Kolkata"
        for row in restaurants
    )


def test_combined_restaurant_filters():

    restaurants = get_restaurants(
        city="Kolkata",
        cuisine="Pizza"
    )

    assert len(restaurants) > 0

    assert all(
        row["city"] == "Kolkata"
        and row["cuisine"] == "Pizza"
        for row in restaurants
    )


def test_valid_restaurant():

    restaurant_id = get_restaurants()[0][
        "restaurant_id"
    ]

    assert (
        validate_restaurant(restaurant_id)
        == restaurant_id
    )


def test_invalid_restaurant():

    with pytest.raises(ValueError):

        validate_restaurant("UNKNOWN_ID")


def test_default_sql_filters():

    where, params = build_dashboard_filters()

    assert where == (
        "WHERE date_key >= ? AND date_key <= ?"
    )

    assert len(params) == 2


def test_combined_sql_filters():

    where, params = build_dashboard_filters(
        city="Kolkata",
        cuisine="Pizza"
    )

    assert "city = ?" in where

    assert "cuisine = ?" in where

    assert params[-2:] == [
        "Kolkata",
        "Pizza"
    ]


def test_unsupported_filter():

    with pytest.raises(ValueError):

        build_dashboard_filters(
            table="city",
            cuisine="Pizza"
        )


def test_unsupported_table():

    with pytest.raises(ValueError):

        build_dashboard_filters(
            table="unknown"
        )


def test_objective_table_compatibility(options):

    objective = options["objectives"][0]

    where, params = build_dashboard_filters(
        table="campaign",
        objective=objective
    )

    assert "objective = ?" in where

    assert params[-1] == objective


def test_parameterized_query_execution():

    where, params = build_dashboard_filters(
        city="Kolkata",
        cuisine="Pizza"
    )

    with database_connection() as con:

        result = con.execute(
            """
            SELECT COUNT(*)
            FROM analytics.mart_restaurant_daily
            """ + where,
            params
        ).fetchone()

    assert result[0] > 0


def test_sql_injection_filter_rejected():

    with pytest.raises(ValueError):

        get_restaurants(
            city="Kolkata' OR 1=1 --"
        )


def test_options_endpoint(client):

    response = client.get(
        "/api/filters/options"
    )

    assert response.status_code == 200

    assert len(
        response.json()["cities"]
    ) == 9


def test_restaurants_endpoint(client):

    response = client.get(
        "/api/filters/restaurants"
    )

    assert response.status_code == 200

    assert response.json()["count"] == 1080


def test_filtered_restaurants_endpoint(client):

    response = client.get(
        "/api/filters/restaurants",
        params={"city": "Kolkata"}
    )

    assert response.status_code == 200

    assert response.json()["count"] == 120


def test_invalid_filter_endpoint(client):

    response = client.get(
        "/api/filters/restaurants",
        params={"city": "London"}
    )

    assert response.status_code == 400
