"""Measures accuracy on labelled messages that the local model was not trained on.

    python evaluate.py           local model
    python evaluate.py --llm     the LLM from .env, on the two small sets (about 25 API calls)
    python evaluate.py --show    also list every mistake
"""
import argparse
import csv
import sys

from analyzer.local_model import JUNK, LocalModel
from analyzer.pipeline import process
from main import connect_llm

FIELDS = ("category", "priority", "sentiment", "product")


def load(name, keep_row=lambda r: True):
    with open(f"data/{name}.csv", encoding="utf-8", newline="") as f:
        return [r for r in csv.DictReader(f) if keep_row(r)]


def is_match(field, expected, actual):
    if field == "product":  # "login" and "login page" name the same thing
        return expected.lower() in actual.lower() or actual.lower() in expected.lower()
    return expected == actual


def evaluate(name, rows, local, llm, show):
    results = process([{"id": "", "message": r["message"]} for r in rows], local, llm)
    real = [(r, a) for r, a in zip(rows, results) if r.get("keep", "yes") == "yes" and r["category"] not in JUNK]
    lost = [r for r, a in real if a["status"] == "Ignored"]
    ignored = sum(a["status"] == "Ignored" for a in results)
    junk_caught = f"{ignored - len(lost)} of {len(rows) - len(real)}"
    print(f"{name:12}{len(rows):>9}{f'{len(lost)} of {len(real)}':>12}{junk_caught:>13}", end="")

    mistakes = [f"ignored: {r['message']}" for r in lost]
    for field in FIELDS:
        labelled = [(r, a) for r, a in real if r[field] and a["status"] == "Processed"]
        wrong = [(r, a) for r, a in labelled if not is_match(field, r[field], a[field])]
        mistakes += [f"{field}: expected {r[field]}, got {a[field]}: {r['message']}" for r, a in wrong]
        print(f"{1 - len(wrong) / len(labelled):>11.1%}" if labelled else f"{'-':>11}", end="")
    print()
    if show:
        print(*(f"    {' '.join(m.split())[:150]}" for m in mistakes), sep="\n")


def main():
    sys.stdout.reconfigure(errors="replace")  # some Windows consoles can't print emoji or Urdu
    parser = argparse.ArgumentParser()
    parser.add_argument("--llm", action="store_true")
    parser.add_argument("--show", action="store_true")
    args = parser.parse_args()
    llm = connect_llm() if args.llm else None
    if args.llm and not llm:
        parser.error("set LLM_API_KEY in .env first")

    sets = {"Edge cases": load("edge_cases"), "Unseen": load("unseen")}
    if not llm:
        sets = {"Corpus": load("corpus", lambda r: r["split"] == "test"), **sets}
    # "lost" is the number that matters most: real tickets that were ignored by mistake
    print(f"{'':12}{'messages':>9}{'lost':>12}{'junk caught':>13}" + "".join(f"{f:>11}" for f in FIELDS))
    local = LocalModel()
    for name, rows in sets.items():
        evaluate(name, rows, local, llm, args.show)
    if llm and llm.error:
        print(f"The LLM stopped answering, so these numbers include local answers. Reason: {str(llm.error)[:200]}")


if __name__ == "__main__":
    main()
