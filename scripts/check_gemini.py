import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT))


from app.config import (
    GEMINI_API_KEY,
    GEMINI_MODEL
)

from app.services.gemini import (
    generate_text,
    GeminiError
)


def main():

    print("=" * 50)
    print("GEMINI CONNECTIVITY CHECK")
    print("=" * 50)

    print(f"Model: {GEMINI_MODEL}")

    print(
        "API key configured:",
        "Yes" if GEMINI_API_KEY else "No"
    )

    try:

        answer = generate_text(
            prompt="Reply with exactly: CONNECTION_OK",
            system_instruction=(
                "Follow the requested output format. "
                "Do not provide explanations."
            )
        )

        print(f"Model response: {answer}")

        if answer.strip() != "CONNECTION_OK":

            print("Status: Unexpected model response")

            return 1

        print("Status: SUCCESS")

        return 0

    except GeminiError as error:

        print(f"Status: FAILED - {error}")

        return 1


if __name__ == "__main__":

    sys.exit(main())
