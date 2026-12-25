import math
import threading

from datetime import date, datetime
from decimal import Decimal
from app.config import APP_DATABASE_MODE
import duckdb

from app.services.database import get_connection

from app.services.sql_safety import (
    validate_sql,
    MAX_RESULT_ROWS
)


QUERY_TIMEOUT_SECONDS = 15


APPROVED_QUERIES = {
    "attributed_customer_count": (
        """
        SELECT metric_value
            AS attributed_customer_count

        FROM analytics.approved_metrics

        WHERE metric_name =
            'attributed_customer_count'
        """
        if APP_DATABASE_MODE == "production"
        else
        """
        SELECT COUNT(DISTINCT customer_id)
            AS attributed_customer_count

        FROM analytics.fact_attribution
        """
    )
}


class QueryExecutionError(RuntimeError):
    pass


def normalize_value(value):

    if value is None:

        return None

    if isinstance(value, bool):

        return value

    if isinstance(value, Decimal):

        value = float(value)

    if isinstance(value, float):

        if not math.isfinite(value):

            return None

        return value

    if isinstance(value, (date, datetime)):

        return value.isoformat()

    if isinstance(value, (int, str)):

        return value

    raise QueryExecutionError(
        "Unsupported query result type."
    )


def open_connection():

    return get_connection(read_only=True)

def execute_read_only(sql):

    connection = None
    timer = None

    timed_out = threading.Event()

    try:

        connection = open_connection()

        def interrupt_query():

            timed_out.set()

            connection.interrupt()

        timer = threading.Timer(
            QUERY_TIMEOUT_SECONDS,
            interrupt_query
        )

        timer.daemon = True

        timer.start()

        cursor = connection.execute(sql)

        columns = [
            item[0]
            for item in cursor.description
        ]

        raw_rows = cursor.fetchmany(
            MAX_RESULT_ROWS + 1
        )

        if timed_out.is_set():

            raise QueryExecutionError(
                "Query execution timed out."
            )

        if len(raw_rows) > MAX_RESULT_ROWS:

            raise QueryExecutionError(
                "Query returned too many rows."
            )

        if len(columns) != len(set(columns)):

            raise QueryExecutionError(
                "Query returned duplicate column names."
            )

        rows = [
            {
                column: normalize_value(value)
                for column, value in zip(
                    columns, row
                )
            }
            for row in raw_rows
        ]

        return {
            "columns": columns,
            "rows": rows,
            "row_count": len(rows),
            "sql": sql
        }

    except duckdb.Error:

        if timed_out.is_set():

            raise QueryExecutionError(
                "Query execution timed out."
            ) from None

        raise QueryExecutionError(
            "Unable to execute the analytical query."
        ) from None

    finally:

        if timer is not None:

            timer.cancel()

            timer.join()

        if connection is not None:

            connection.close()


def execute_generated_query(sql):

    safe_sql = validate_sql(sql)

    return execute_read_only(safe_sql)


def execute_approved_query(query_id):

    if query_id not in APPROVED_QUERIES:

        raise QueryExecutionError(
            "Unknown approved query."
        )

    sql = APPROVED_QUERIES[query_id].strip()

    return execute_read_only(sql)
