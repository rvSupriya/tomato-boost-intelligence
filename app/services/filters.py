from datetime import date

from app.config import (
    DATA_START_DATE,
    DATA_END_DATE
)

from app.services.database import (
    database_connection
)


def get_filter_options():

    with database_connection() as con:

        cities = con.execute("""
            SELECT DISTINCT city
            FROM analytics.dim_city
            ORDER BY city
        """).fetchall()

        cuisines = con.execute("""
            SELECT DISTINCT cuisine
            FROM analytics.dim_restaurant
            ORDER BY cuisine
        """).fetchall()

        objectives = con.execute("""
            SELECT DISTINCT objective
            FROM analytics.dim_campaign
            WHERE objective IS NOT NULL
            ORDER BY objective
        """).fetchall()

    return {
        "cities": [row[0] for row in cities],
        "cuisines": [row[0] for row in cuisines],
        "objectives": [row[0] for row in objectives],
        "min_date": DATA_START_DATE,
        "max_date": DATA_END_DATE
    }


def validate_date_range(start_date, end_date):

    try:

        start = date.fromisoformat(start_date)
        end = date.fromisoformat(end_date)

    except (ValueError, TypeError):

        raise ValueError(
            "Dates must use YYYY-MM-DD format."
        )

    minimum = date.fromisoformat(
        DATA_START_DATE
    )

    maximum = date.fromisoformat(
        DATA_END_DATE
    )

    if start > end:

        raise ValueError(
            "Start date cannot be after end date."
        )

    if start < minimum or end > maximum:

        raise ValueError(
            "Date range is outside the dataset period."
        )

    return start, end


def validate_filters(
    city=None,
    cuisine=None,
    objective=None
):

    if all(
        value is None
        for value in [city, cuisine, objective]
    ):
        return

    options = get_filter_options()

    selections = [
        ("city", city, options["cities"]),
        ("cuisine", cuisine, options["cuisines"]),
        ("objective", objective, options["objectives"])
    ]

    for name, value, allowed in selections:

        if value is not None and value not in allowed:

            raise ValueError(
                "Invalid " + name + " selection."
            )


def get_restaurants(city=None, cuisine=None):

    validate_filters(
        city=city,
        cuisine=cuisine
    )

    conditions = []
    parameters = []

    if city is not None:

        conditions.append("city = ?")
        parameters.append(city)

    if cuisine is not None:

        conditions.append("cuisine = ?")
        parameters.append(cuisine)

    where_clause = (
        " WHERE " + " AND ".join(conditions)
        if conditions
        else ""
    )

    query = """
        SELECT
            restaurant_id,
            restaurant_name,
            city,
            cuisine

        FROM analytics.dim_restaurant
    """ + where_clause + """
        ORDER BY restaurant_name, restaurant_id
    """

    with database_connection() as con:

        rows = con.execute(
            query,
            parameters
        ).fetchall()

    return [

        {
            "restaurant_id": row[0],
            "restaurant_name": row[1],
            "city": row[2],
            "cuisine": row[3]
        }

        for row in rows
    ]


def validate_restaurant(restaurant_id):

    with database_connection() as con:

        result = con.execute("""
            SELECT COUNT(*)
            FROM analytics.dim_restaurant
            WHERE restaurant_id = ?
        """, [restaurant_id]).fetchone()

    if result[0] == 0:

        raise ValueError(
            "Restaurant not found."
        )

    return restaurant_id


def build_dashboard_filters(
    start_date=DATA_START_DATE,
    end_date=DATA_END_DATE,
    city=None,
    cuisine=None,
    restaurant_id=None,
    objective=None,
    table="restaurant"
):

    supported_tables = {
        "city": {
            "city"
        },
        "restaurant": {
            "city",
            "cuisine",
            "restaurant_id"
        },
        "campaign": {
            "city",
            "cuisine",
            "restaurant_id",
            "objective"
        }
    }

    if table not in supported_tables:

        raise ValueError(
            "Unsupported dashboard table."
        )

    start, end = validate_date_range(
        start_date,
        end_date
    )

    selections = {
        "city": city,
        "cuisine": cuisine,
        "restaurant_id": restaurant_id,
        "objective": objective
    }

    for column, value in selections.items():

        if (
            value is not None
            and column not in supported_tables[table]
        ):

            raise ValueError(
                "Filter not supported by table: "
                + column
            )

    validate_filters(
        city=city,
        cuisine=cuisine,
        objective=objective
    )

    if restaurant_id is not None:

        validate_restaurant(restaurant_id)

    conditions = [
        "date_key >= ?",
        "date_key <= ?"
    ]

    parameters = [
        start,
        end
    ]

    for column, value in selections.items():

        if value is not None:

            conditions.append(
                column + " = ?"
            )

            parameters.append(value)

    where_clause = (
        "WHERE " + " AND ".join(conditions)
    )

    return where_clause, parameters
