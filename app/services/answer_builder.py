import math


CURRENCY_METRICS = {
    "gmv",
    "total_gmv",
    "gmv_inr",
    "total_gmv_inr",
    "attributed_gmv",
    "attributed_gmv_inr",
    "eligible_spend_inr",
    "recorded_spend_inr",
    "excluded_spend_inr",
    "ad_spend",
    "eligible_ad_spend",
    "recorded_ad_spend",
    "excluded_ad_spend",
    "average_order_value",
    "average_cpc",
    "aov",
    "cpc",
    "spend",
    "incremental_gmv"
}


PERCENTAGE_METRICS = {
    "ctr",
    "click_through_rate",
    "click_conversion_rate",
    "session_conversion_rate",
    "payment_failure_rate",
    "cancellation_rate",
    "viewability_rate"
}


def humanize_column(column):

    special_names = {
        "gmv": "GMV",
        "total_gmv": "Total GMV",
        "gmv_inr": "GMV",
        "total_gmv_inr": "Total GMV",
        "roas": "ROAS",
        "conventional_roas": "Conventional ROAS",
        "ctr": "CTR",
        "ctr_pct": "CTR",
        "attributed_customer_count": (
            "Distinct attributed customers"
        )
    }

    if column.lower() in special_names:

        return special_names[column.lower()]

    label = column.replace("_", " ")

    return label.capitalize()


def format_indian_number(value):

    negative = value < 0

    value = abs(value)

    formatted = f"{value:.2f}"

    whole, fraction = formatted.split(".")

    if len(whole) > 3:

        last_three = whole[-3:]

        remaining = whole[:-3]

        groups = []

        while remaining:

            groups.insert(0, remaining[-2:])

            remaining = remaining[:-2]

        whole = ",".join(
            groups + [last_three]
        )

    result = whole

    if fraction != "00":

        result += "." + fraction

    if negative:

        result = "-" + result

    return result


def format_value(column, value):

    if value is None:

        return "Not available"

    if isinstance(value, bool):

        return "Yes" if value else "No"

    if isinstance(value, str):

        return value

    if not isinstance(value, (int, float)):

        return str(value)

    if not math.isfinite(value):

        return "Not available"

    name = column.lower()

    if (
        name.endswith("_inr")
        or name in CURRENCY_METRICS
    ):

        return "₹" + format_indian_number(value)

    if "roas" in name:

        return f"{value:.2f}x"

    if (
        name.endswith("_pct")
        or name in PERCENTAGE_METRICS
    ):

        return f"{value:.2f}%"

    if isinstance(value, int):

        return format_indian_number(value)

    return f"{value:,.2f}"

def extract_headline_value(result, question=""):

    rows = result["rows"]
    columns = result["columns"]

    if len(rows) != 1 or not columns:
        return None

    row = rows[0]

    if len(columns) == 1:
        return row[columns[0]]

    normalized_question = question.strip().lower()

    label_columns = [
        column
        for column in columns
        if isinstance(row[column], str)
    ]

    numeric_columns = [
        column
        for column in columns
        if isinstance(row[column], (int, float))
        and not isinstance(row[column], bool)
    ]

    entity_question = normalized_question.startswith((
        "which ",
        "who ",
        "what city ",
        "what cuisine ",
        "what restaurant ",
        "what campaign ",
        "what is the name "
    ))

    if entity_question:

        if len(label_columns) == 1:
            return row[label_columns[0]]

        return None

    if len(numeric_columns) == 1:
        return row[numeric_columns[0]]

    return None

def build_answer(result, question=""):

    columns = result["columns"]

    rows = result["rows"]

    sql = result["sql"]

    # No matching records.

    if not rows:

        return {
            "answer": (
                "No matching records were found "
                "for the requested filters."
            ),
            "value": None,
            "sql": sql
        }

    first_row = rows[0]

    # Single row and single column.

    if len(rows) == 1 and len(columns) == 1:

        column = columns[0]

        value = first_row[column]

        label = humanize_column(column)

        formatted = format_value(
            column, value
        )

        return {
            "answer": f"{label}: {formatted}.",
            "value": value,
            "sql": sql
        }

    # Single row with multiple columns.

    if len(rows) == 1:

        parts = []

        for column in columns:

            label = humanize_column(column)

            formatted = format_value(
                column,
                first_row[column]
            )

            parts.append(
                f"{label}: {formatted}"
            )

        return {
            "answer": "; ".join(parts) + ".",
            "value": (
                extract_headline_value(result, question)
                if question.strip()
                else None
            ),
            "sql": sql
        }

    # Multiple rows.

    preview = []

    for row in rows[:5]:

        parts = [
            f"{humanize_column(column)}: "
            f"{format_value(column, row[column])}"
            for column in columns
        ]

        preview.append(
            ", ".join(parts)
        )

    answer = (
        f"Returned {len(rows)} rows. "
        + "; ".join(preview)
        + "."
    )

    if len(rows) > 5:

        answer += (
            " Additional results are available "
            "in the result table."
        )

    return {
        "answer": answer,
        "value": None,
        "sql": sql
    }
