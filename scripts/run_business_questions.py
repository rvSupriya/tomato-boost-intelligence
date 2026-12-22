import csv
import json

from db import get_connection, ROOT


SQL_DIR = ROOT / "sql" / "business_questions"

OUTPUT_DIR = ROOT / "outputs"


QUESTIONS = {
    1: "What was total GMV over the six months?",
    2: "How many restaurants ran Boost at least once?",
    3: "What is the overall CTR of Boost?",
    4: "What share of Boost clicks led to an order?",
    5: "What was total ad spend?",
    6: "What is the conventional ROAS of Boost?",
    7: "Which city has the highest CTR?",
    8: "Which cuisine converts clicks to orders best?",
    9: "After launch, is AOV different at restaurants that ran Boost?",
    10: "Which week had the lowest GMV in Kolkata, and by how much did it fall?",
    11: "What share of orders were cancelled or failed at payment?",
    12: "Which restaurant spent the most on Boost, and how much?",
    13: "What share of spend comes from the top 10% of advertisers?",
    14: "How did all-India GMV change in week 21 compared with week 20?",
    15: "How many distinct customers clicked an ad and then ordered from that restaurant?"
}


def main():

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    con = get_connection(read_only=True)

    results = []

    try:

        print("BUSINESS QUESTION ANSWERS")
        print("=" * 70)

        for number, question in QUESTIONS.items():

            question_id = f"Q{number:02d}"

            filename = f"q{number:02d}.sql"

            path = SQL_DIR / filename

            if not path.is_file():

                raise FileNotFoundError(
                    f"Missing SQL file: {path}"
                )

            sql = path.read_text(
                encoding="utf-8"
            )

            cursor = con.execute(sql)

            columns = [
                column[0]
                for column in cursor.description
            ]

            rows = cursor.fetchall()

            if len(rows) != 1:

                raise ValueError(
                    f"{question_id} expected one row, "
                    f"received {len(rows)}"
                )

            answer = dict(
                zip(columns, rows[0])
            )

            print(f"\n{question_id}. {question}")
            print("-" * 70)

            for key, value in answer.items():

                print(f"{key}: {value}")

            results.append({
                "question_id": question_id,
                "question": question,
                "answer_json": json.dumps(
                    answer,
                    default=str,
                    ensure_ascii=False
                ),
                "sql_file": f"sql/business_questions/{filename}"
            })

        output_path = (
            OUTPUT_DIR / "business_answers.csv"
        )

        with open(
            output_path,
            "w",
            newline="",
            encoding="utf-8"
        ) as file:

            writer = csv.DictWriter(
                file,
                fieldnames=[
                    "question_id",
                    "question",
                    "answer_json",
                    "sql_file"
                ]
            )

            writer.writeheader()

            writer.writerows(results)

        print("\n" + "=" * 70)

        print(
            f"Successfully answered "
            f"{len(results)} business questions."
        )

        print(f"Results saved to: {output_path}")

    finally:

        con.close()


if __name__ == "__main__":

    main()
