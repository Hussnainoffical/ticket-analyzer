import argparse
import csv
import os
import sys
from collections import Counter
from pathlib import Path

from dotenv import load_dotenv

from analyzer.llm import LLM
from analyzer.model import LocalModel
from analyzer.pipeline import process
from analyzer.reader import read_messages

GEMINI = "https://generativelanguage.googleapis.com/v1beta/openai/"


def main(argv=None):
    # some windows consoles can not print emoji or urdu
    sys.stdout.reconfigure(errors="replace")
    parser = argparse.ArgumentParser(description="Turn customer messages into support tickets")
    parser.add_argument("input", nargs="?", default="data/sample_tickets.csv", help="CSV, JSON, JSONL or TXT file")
    parser.add_argument("--live", action="store_true", help="type messages and see the result")
    parser.add_argument("--local", action="store_true", help="do not use the LLM")
    parser.add_argument("--out", default="output", help="folder for results.csv")
    args = parser.parse_args(argv)

    try:
        if args.live:
            # fewer retries so you do not wait long for an answer
            live(LocalModel(), None if args.local else connect_llm(retries=2))
        else:
            run_file(args.input, args.out, None if args.local else connect_llm())
    except PermissionError as err:
        sys.exit(f"Error: can't open {err.filename}. If it is open in Excel, close it and run again.")
    except (OSError, ValueError) as err:
        sys.exit(f"Error: {err}")


def connect_llm(retries=8):
    load_dotenv()
    key = os.getenv("LLM_API_KEY")
    if not key:
        return None
    return LLM(key, os.getenv("LLM_BASE_URL") or GEMINI, os.getenv("LLM_MODEL") or "gemini-3.5-flash-lite", retries)


def run_file(path, folder, llm):
    messages = read_messages(path)
    rows = process(messages, LocalModel(), llm)
    save_csv(rows, folder)
    print_summary(rows)
    print_llm_error(llm)
    print(f"\nSaved to {folder}/results.csv")


def live(model, llm):
    print("Type a message and press Enter. Type exit to stop.")
    while True:
        try:
            message = input("\nMessage: ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if message.lower() in ("exit", "quit"):
            break
        if not message:
            continue

        row = process([{"id": "1", "message": message}], model, llm)[0]
        if row["status"] == "Ignored":
            print(f"Ignored: {row['ignored_reason']}")
        else:
            print(f"Category:  {row['category']}")
            print(f"Priority:  {row['priority']}")
            print(f"Sentiment: {row['sentiment']}")
            print(f"Product:   {row['product']}")
            print(f"Reply:     {row['suggested_reply']}")
            print(f"Engine:    {row['engine']}")
        print_llm_error(llm)


def save_csv(rows, folder):
    Path(folder).mkdir(parents=True, exist_ok=True)
    # this encoding makes excel show urdu and emoji correctly
    with open(Path(folder) / "results.csv", "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, rows[0].keys())
        writer.writeheader()
        for row in rows:
            writer.writerow({column: safe_cell(value) for column, value in row.items()})


def safe_cell(value):
    # excel runs a cell that starts with these as a formula
    if value.startswith(("=", "+", "-", "@", "\t", "\r")):
        return "'" + value
    return value


def print_summary(rows):
    tickets = [row for row in rows if row["status"] == "Processed"]
    ignored = Counter(row["ignored_reason"] for row in rows if row["status"] == "Ignored")
    print(f"\n{len(rows)} messages, {len(tickets)} processed, {len(rows) - len(tickets)} ignored")
    for reason, count in ignored.items():
        print(f"  {reason}: {count}")

    for column in ("category", "priority", "engine"):
        print(f"\n{column.title()}")
        for name, count in Counter(row[column] for row in tickets).most_common():
            print(f"  {name}: {count}")


def print_llm_error(llm):
    if llm and llm.error:
        print(f"\nThe LLM did not answer so the local model was used. Reason: {str(llm.error)[:200]}")


if __name__ == "__main__":
    main()
