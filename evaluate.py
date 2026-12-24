import argparse
import csv
import sys

from analyzer.model import LocalModel
from analyzer.pipeline import process
from main import connect_llm, print_llm_error

FIELDS = ["category", "priority", "sentiment", "product"]


def load(name):
    with open(f"data/{name}.csv", encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    # the model already saw the train rows so test on the others
    return [row for row in rows if row.get("split") != "train"]


def is_correct(field, expected, answer):
    if field == "product":
        # login and login page are the same thing
        return expected.lower() in answer.lower() or answer.lower() in expected.lower()
    return expected == answer


def evaluate(name, rows, model, llm, show):
    results = process([{"id": "", "message": row["message"]} for row in rows], model, llm)
    correct = dict.fromkeys(FIELDS, 0)
    total = dict.fromkeys(FIELDS, 0)
    customers = lost = junk = junk_caught = 0
    mistakes = []

    for row, result in zip(rows, results):
        ignored = result["status"] == "Ignored"
        if row.get("keep") == "no" or row["category"] in ("Spam", "Small Talk"):
            junk += 1
            junk_caught += ignored
            continue

        customers += 1
        if ignored:
            lost += 1
            mistakes.append(f"ignored: {row['message']}")
            continue

        for field in FIELDS:
            if not row[field]:
                continue
            total[field] += 1
            if is_correct(field, row[field], result[field]):
                correct[field] += 1
            else:
                mistakes.append(f"{field}: expected {row[field]}, got {result[field]}: {row['message']}")

    print(f"\n{name}: {len(rows)} messages")
    print(f"  real customers ignored: {lost} of {customers}")
    print(f"  spam and greetings caught: {junk_caught} of {junk}")
    for field in FIELDS:
        print(f"  {field}: {correct[field] / total[field]:.1%}")
    if show:
        for mistake in mistakes:
            print("   ", " ".join(mistake.split())[:150])
    print_llm_error(llm)


def main():
    # some windows consoles can not print emoji or urdu
    sys.stdout.reconfigure(errors="replace")
    parser = argparse.ArgumentParser(description="Check the accuracy on messages the model has not seen")
    parser.add_argument("--llm", action="store_true", help="test the LLM on the two small sets")
    parser.add_argument("--show", action="store_true", help="show every mistake")
    args = parser.parse_args()

    llm = connect_llm() if args.llm else None
    if args.llm and not llm:
        parser.error("set LLM_API_KEY in .env first")

    model = LocalModel()
    names = ["edge_cases", "unseen"] if llm else ["corpus", "edge_cases", "unseen"]
    for name in names:
        evaluate(name, load(name), model, llm, args.show)


if __name__ == "__main__":
    main()
