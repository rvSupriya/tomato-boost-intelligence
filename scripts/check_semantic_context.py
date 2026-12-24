import sys
import json

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT))


from app.services.semantic_context import (
    build_semantic_context,
    get_context_metadata,
    SemanticContextError
)


def main():

    print("=" * 60)
    print("SEMANTIC CONTEXT CHECK")
    print("=" * 60)

    try:

        context = build_semantic_context()

        metadata = get_context_metadata()

        print(
            json.dumps(
                metadata,
                indent=4
            )
        )

        print("\nCONTEXT PREVIEW")
        print("-" * 60)

        print(context[:2000])

        print("\n" + "-" * 60)

        print("Status: SUCCESS")

        return 0

    except SemanticContextError as error:

        print(f"Status: FAILED - {error}")

        return 1


if __name__ == "__main__":

    sys.exit(main())
