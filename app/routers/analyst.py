from typing import Any, Dict, List
import logging

from typing import Union, Optional

from fastapi import APIRouter, HTTPException

from pydantic import (
    BaseModel,
    Field,
    StrictInt,
    StrictFloat,
    StrictStr,
    StrictBool
)

from app.services.analyst import (
    analyze_question,
    analyze_question_details
)

from app.services.gemini import GeminiError

from app.services.query_planner import (
    QueryPlanningError,
    MAX_QUESTION_LENGTH
)

from app.services.query_executor import (
    QueryExecutionError
)

from app.services.sql_safety import (
    SQLSafetyError
)

from app.services.analytical_intelligence import (
    AnalyticalIntelligenceError
)


logger = logging.getLogger(__name__)


router = APIRouter(
    prefix="/api",
    tags=["AI Analyst"]
)


class AskRequest(BaseModel):

    question: StrictStr = Field(
        ...,
        min_length=1,
        max_length=MAX_QUESTION_LENGTH,
        description="Natural language analytical question"
    )


class AskResponse(BaseModel):

    answer: str

    value: Optional[
        Union[
            StrictBool,
            StrictInt,
            StrictFloat,
            StrictStr
        ]
    ] = None

    sql: str

class AskDetailsResponse(AskResponse):

    intent: str

    chart_type: str

    columns: List[str]

    rows: List[Dict[str, Any]]

    row_count: int


def handle_question(request, service):

    question = request.question.strip()

    if not question:

        raise HTTPException(
            status_code=422,
            detail="Question cannot be empty."
        )

    try:

        return service(question)

    except QueryPlanningError:

        raise HTTPException(
            status_code=422,
            detail=(
                "Unable to interpret the question. "
                "Please rephrase it."
            )
        ) from None

    except SQLSafetyError:

        return {
            "answer": (
                "The request could not satisfy "
                "the SQL safety requirements."
            ),
            "value": None,
            "sql": "",
            "intent": "refusal",
            "chart_type": "none",
            "columns": [],
            "rows": [],
            "row_count": 0
        }

    except GeminiError:

        logger.warning(
            "AI planning service unavailable."
        )

        raise HTTPException(
            status_code=503,
            detail=(
                "The AI service is temporarily "
                "unavailable. Please try again."
            )
        ) from None

    except AnalyticalIntelligenceError:

        logger.warning(
            "Validated analysis unavailable."
        )

        raise HTTPException(
            status_code=503,
            detail=(
                "The requested analytical results "
                "are temporarily unavailable."
            )
        ) from None

    except QueryExecutionError:

        logger.warning(
            "Analytical query execution failed."
        )

        raise HTTPException(
            status_code=422,
            detail=(
                "Unable to execute the analytical "
                "query. Please rephrase your question."
            )
        ) from None

    except Exception:

        logger.error(
            "Unexpected AI Analyst error."
        )

        raise HTTPException(
            status_code=500,
            detail="An unexpected analytical error occurred."
        ) from None


@router.post(
    "/ask",
    response_model=AskResponse,
    summary="Ask the AI Analyst"
)
def ask_question(request: AskRequest):

    return handle_question(
        request,
        analyze_question
    )


@router.post(
    "/ask/details",
    response_model=AskDetailsResponse,
    summary="Ask with detailed analytical results"
)
def ask_question_details(request: AskRequest):

    return handle_question(
        request,
        analyze_question_details
    )
