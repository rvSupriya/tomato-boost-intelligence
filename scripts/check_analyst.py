import sys
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


from app.services.analytical_intelligence import (
    AnalyticalIntelligenceError
)

from app.services.analyst import analyze_question

from app.services.gemini import GeminiError

from app.services.query_planner import QueryPlanningError

from app.services.query_executor import QueryExecutionError

from app.services.sql_safety import SQLSafetyError

def main():

    print("=" * 60)
    print("TOMATO BOOST AI ANALYST")
    print("Type exit to stop.")
    print("=" * 60)

    while True:

        try:

            question = input("\nQuestion: ").strip()

        except (EOFError, KeyboardInterrupt):

            break

        if question.lower() == "exit":

            break

        if not question:

            continue

        try:

            result = analyze_question(question)

            print(
                json.dumps(
                    result,
                    indent=4,
                    ensure_ascii=False
                )
            )

        except (
            GeminiError,
            QueryPlanningError,
            QueryExecutionError,
            SQLSafetyError,
            AnalyticalIntelligenceError
        ) as error:

            print(f"Error: {error}")

    return 0


if __name__ == "__main__":

    sys.exit(main())
