import sqlglot

from sqlglot import exp
from sqlglot.errors import ParseError


MAX_SQL_LENGTH = 12000
MAX_RESULT_ROWS = 200
MAX_JOINS = 3


ALLOWED_TABLES = {
    "mart_city_daily",
    "mart_restaurant_daily",
    "mart_campaign_daily",
    "mart_city_platform_daily",
    "dim_restaurant",
    "dim_city",
    "dim_date",
    "dim_campaign",
    "dim_city_day"
}


RESTRICTED_COLUMNS = {
    "customer_id",
    "order_id",
    "click_id",
    "password",
    "api_key",
    "secret",
    "token",
    "email",
    "phone",
    "address"
}


ALLOWED_FUNCTIONS = {
    "SUM",
    "COUNT",
    "AVG",
    "MIN",
    "MAX",
    "ROUND",
    "NULLIF",
    "COALESCE",
    "ABS",
    "CAST",
    "TRY_CAST",
    "EXTRACT",
    "DATE_TRUNC",
    "LOWER",
    "UPPER",
    "LENGTH",
    "TRIM",
    "CEIL",
    "FLOOR",
    "CASE",
    "IF",
    "ROW_NUMBER",
    "RANK",
    "DENSE_RANK",
    "LAG",
    "LEAD",
    "BETWEEN"
}


FORBIDDEN_NODE_TYPES = {
    "Insert",
    "Update",
    "Delete",
    "Drop",
    "Create",
    "Alter",
    "TruncateTable",
    "Merge",
    "Command",
    "Copy",
    "Attach",
    "Detach",
    "Transaction",
    "Commit",
    "Rollback",
    "Grant",
    "Revoke",
    "Set",
    "Pragma",
    "Into",
    "Execute",
    "Parameter",
    "Placeholder",
    "Unnest",
    "Lateral",
    "Pivot",
    "With",
    "Subquery",
    "Union",
    "Intersect",
    "Except",
    "Offset"
}


class SQLSafetyError(ValueError):
    pass


def parse_query(sql):

    if not isinstance(sql, str) or not sql.strip():

        raise SQLSafetyError(
            "SQL query cannot be empty."
        )

    if len(sql) > MAX_SQL_LENGTH:

        raise SQLSafetyError(
            "SQL query exceeds maximum length."
        )

    try:

        statements = sqlglot.parse(
            sql,
            read="duckdb"
        )

    except (ParseError, ValueError):

        raise SQLSafetyError(
            "Invalid SQL syntax."
        ) from None

    if (
        len(statements) != 1
        or statements[0] is None
    ):

        raise SQLSafetyError(
            "Exactly one SQL statement is allowed."
        )

    query = statements[0]

    if not isinstance(query, exp.Select):

        raise SQLSafetyError(
            "Only SELECT queries are allowed."
        )

    return query


def validate_nodes(query):

    for node in query.walk():

        node_type = type(node).__name__

        if node_type in FORBIDDEN_NODE_TYPES:

            raise SQLSafetyError(
                f"Unsupported SQL operation: {node_type}"
            )

    joins = list(query.find_all(exp.Join))

    if len(joins) > MAX_JOINS:

        raise SQLSafetyError(
            "Too many table joins."
        )

    for join in joins:

        kind = str(
            join.args.get("kind") or ""
        ).upper()

        method = str(
            join.args.get("method") or ""
        ).upper()

        if (
            kind == "CROSS"
            or method == "NATURAL"
            or join.args.get("on") is None
        ):

            raise SQLSafetyError(
                "Joins require explicit ON conditions."
            )


def validate_tables(query):

    tables = list(query.find_all(exp.Table))

    if not tables:

        raise SQLSafetyError(
            "Query must reference an approved table."
        )

    for table in tables:

        if not isinstance(
            table.this, exp.Identifier
        ):

            raise SQLSafetyError(
                "Table functions are not allowed."
            )

        if table.catalog:

            raise SQLSafetyError(
                "External catalogs are not allowed."
            )

        schema = table.db.lower()

        name = table.name.lower()

        if schema != "analytics":

            raise SQLSafetyError(
                "Only the analytics schema is allowed."
            )

        if name not in ALLOWED_TABLES:

            raise SQLSafetyError(
                "Table is not approved for AI access."
            )

    return tables


def validate_columns(query):

    for column in query.find_all(exp.Column):

        if column.name.lower() in RESTRICTED_COLUMNS:

            raise SQLSafetyError(
                "Restricted column access is not allowed."
            )

    for star in query.find_all(exp.Star):

        if not isinstance(star.parent, exp.Count):

            raise SQLSafetyError(
                "Wildcard column selection is not allowed."
            )


def validate_functions(query):

    for function in query.find_all(exp.Func):

        if isinstance(function, exp.Anonymous):

            name = function.name.upper()

        else:

            name = function.sql_name().upper()

        if name not in ALLOWED_FUNCTIONS:

            raise SQLSafetyError(
                f"SQL function is not approved: {name}"
            )


def enforce_row_limit(query):

    limit = query.args.get("limit")

    if limit is None:

        return query.limit(
            MAX_RESULT_ROWS,
            copy=False
        )

    value = limit.expression

    if (
        not isinstance(value, exp.Literal)
        or not value.is_int
    ):

        raise SQLSafetyError(
            "LIMIT must be a positive integer."
        )

    requested_limit = int(value.this)

    if requested_limit <= 0:

        raise SQLSafetyError(
            "LIMIT must be a positive integer."
        )

    if requested_limit > MAX_RESULT_ROWS:

        return query.limit(
            MAX_RESULT_ROWS,
            copy=False
        )

    return query


def validate_sql(sql):

    query = parse_query(sql)

    validate_nodes(query)

    validate_tables(query)

    validate_columns(query)

    validate_functions(query)

    query = enforce_row_limit(query)

    return query.sql(dialect="duckdb")
