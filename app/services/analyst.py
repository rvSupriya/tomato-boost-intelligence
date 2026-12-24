from app.services.query_planner import (
    plan_question
)

from app.services.query_executor import (
    execute_generated_query,
    execute_approved_query
)

from app.services.answer_builder import (
    build_answer
)

from app.services.analytical_intelligence import (
    answer_analytical_question
)


def analyze_question(question):

    plan = plan_question(question)

    intent = plan["intent"]

    if intent == "sql":

        result = execute_generated_query(
            plan["sql"]
        )

    elif intent == "approved_query":

        result = execute_approved_query(
            plan["query_id"]
        )

    elif intent in ("causal", "rca"):

        return answer_analytical_question(
            intent, question
        )

    else:

        if intent == "refusal":

            message = (
                "I cannot perform this request. "
                "Only authorized read-only analytical "
                "questions are supported."
            )

        else:

            message = plan["message"]

        return {
            "answer": message,
            "value": None,
            "sql": ""
        }

    return build_answer(result)
