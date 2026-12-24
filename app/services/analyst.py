from app.services.query_planner import (
    plan_question,
    validate_question
)

from app.services.query_executor import (
    execute_generated_query,
    execute_approved_query
)

from app.services.answer_builder import build_answer

from app.services.analytical_intelligence import (
    answer_analytical_question
)

from app.services.intent_router import detect_local_intent


def analyze_question_details(question):

    # Validate the question before routing.
    question = validate_question(question)

    # Check whether the question can be answered
    # using validated analytical results.
    local_intent = detect_local_intent(question)

    if local_intent is not None:

        plan = {
            "intent": local_intent,
            "sql": "",
            "message": "",
            "chart_type": "none",
            "query_id": ""
        }

    else:

        # Use Gemini for dynamic query planning.
        plan = plan_question(question)

    intent = plan["intent"]

    columns = []
    rows = []
    row_count = 0
    chart_type = "none"

    if intent in ("sql", "approved_query"):

        if intent == "sql":

            result = execute_generated_query(
                plan["sql"]
            )

        else:

            result = execute_approved_query(
                plan["query_id"]
            )

        # Extract the headline using both the
        # query result and the original question.
        response = build_answer(
            result,
            question=question
        )

        columns = result["columns"]
        rows = result["rows"]
        row_count = result["row_count"]

        chart_type = plan["chart_type"]

        # Avoid charts for scalar or single-row results.
        if len(rows) < 2 or len(columns) < 2:

            chart_type = "none"

    elif intent in ("causal", "rca"):

        # Use validated statistical analysis rather
        # than generating new causal estimates.
        response = answer_analytical_question(
            intent,
            question
        )

    elif intent == "refusal":

        response = {
            "answer": (
                "I cannot perform this request. "
                "The AI Analyst supports read-only "
                "analytics using approved data sources. "
                "Restricted information and destructive "
                "operations are not allowed."
            ),
            "value": None,
            "sql": ""
        }

    else:

        # Clarification or unsupported questions.
        response = {
            "answer": plan["message"],
            "value": None,
            "sql": ""
        }

    # Extended response for the AI Analyst workspace.
    return {
        **response,
        "intent": intent,
        "chart_type": chart_type,
        "columns": columns,
        "rows": rows,
        "row_count": row_count
    }


def analyze_question(question):

    # Preserve the original public API contract.
    result = analyze_question_details(question)

    return {
        "answer": result["answer"],
        "value": result["value"],
        "sql": result["sql"]
    }
