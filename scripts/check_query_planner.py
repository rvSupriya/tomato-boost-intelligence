import sys
import json

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT))


from app.services.query_planner import (
    plan_question,
    QueryPlanningError
)

from app.services.gemini import GeminiError


def main():

    print("=" * 60)
    print("AI QUERY PLANNER")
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

            plan = plan_question(question)

            print(
                json.dumps(
                    plan,
                    indent=4,
                    ensure_ascii=False
                )
            )

        except (
            QueryPlanningError,
            GeminiError
        ) as error:

            print(f"Error: {error}")

    return 0


if __name__ == "__main__":

    sys.exit(main())
