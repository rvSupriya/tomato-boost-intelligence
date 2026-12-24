from app.services.query_planner import plan_question

from app.services.query_executor import (
    execute_generated_query,
    execute_approved_query
)

from app.services.answer_builder import build_answer

from app.services.analytical_intelligence import (
    answer_analytical_question
)


def analyze_question_details(question):

    plan = plan_question(question)

    intent = plan["intent"]

    result = None

    if intent == "sql":

        result = execute_generated_query(
            plan["sql"]
        )

    elif intent == "approved_query":

        result = execute_approved_query(
            plan["query_id"]
        )

    elif intent in ("causal", "rca"):

        response = answer_analytical_question(
            intent,
            question
        )

    elif intent == "refusal":

        response = {
            "answer": (
                "I cannot perform this request. "
                "Only authorized read-only analytical "
                "questions are supported."
            ),
            "value": None,
            "sql": ""
        }

    else:

        response = {
            "answer": plan["message"],
            "value": None,
            "sql": ""
        }

    if result is not None:

        response = build_answer(result)

        columns = result["columns"]

        rows = result["rows"]

        chart_type = plan["chart_type"]

        if len(rows) < 2 or len(columns) < 2:

            chart_type = "none"

    else:

        columns = []

        rows = []

        chart_type = "none"

    return {
        **response,
        "intent": intent,
        "chart_type": chart_type,
        "columns": columns,
        "rows": rows,
        "row_count": len(rows)
    }


def analyze_question(question):

    result = analyze_question_details(question)

    return {
        "answer": result["answer"],
        "value": result["value"],
        "sql": result["sql"]
    }
