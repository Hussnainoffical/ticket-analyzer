"""Turns a file of customer messages into structured tickets.

    python main.py data/sample_tickets.csv
"""
import argparse
import os
import sqlite3
import sys
from collections import Counter

from dotenv import load_dotenv

from analyzer.llm import LLM
from analyzer.local_model import LocalModel
from analyzer.pipeline import process
from analyzer.reader import read_messages
from analyzer.rules import LEVELS
from analyzer.store import save

GEMINI = "https://generativelanguage.googleapis.com/v1beta/openai/"


def main(argv=None):
    parser = argparse.ArgumentParser(description="Turn a file of customer messages into structured tickets.")
    parser.add_argument("input", nargs="?", default="data/sample_tickets.csv", help="CSV, JSON, JSONL or TXT file")
    parser.add_argument("--out", default="output", help="folder for results.csv and tickets.db")
    parser.add_argument("--local", action="store_true", help="don't call the LLM even if a key is set")
    args = parser.parse_args(argv)

    try:
        messages = read_messages(args.input)
        llm = None if args.local else connect_llm()
        rows = process(messages, LocalModel(), llm)
        save(rows, args.out)
    except PermissionError as err:
        sys.exit(f"Error: can't open {err.filename}. If it's open in Excel, close it and run again.")
    except (OSError, ValueError, sqlite3.Error) as err:
        sys.exit(f"Error: {err}")

    print()
    print_summary(rows)
    if llm and llm.error:
        print(f"\nThe LLM stopped answering, so the local model filled in. Reason: {str(llm.error)[:200]}")
    print(f"\nSaved to {args.out}/results.csv and {args.out}/tickets.db")


def connect_llm():
    load_dotenv()
    key = os.getenv("LLM_API_KEY")
    if key:
        return LLM(key, os.getenv("LLM_BASE_URL") or GEMINI, os.getenv("LLM_MODEL") or "gemini-3.5-flash-lite")


def print_summary(rows):
    ignored = Counter(r["ignored_reason"] for r in rows if r["status"] == "Ignored")
    kept = [r for r in rows if r["status"] == "Processed"]
    reasons = ", ".join(f"{n} {reason}" for reason, n in ignored.most_common())
    print(f"{len(rows)} messages: {len(kept)} processed, {ignored.total()} ignored{f' ({reasons})' if reasons else ''}\n")

    counts = Counter((r["category"], r["priority"]) for r in kept)
    print(f"{'':17}" + "".join(f"{level:>8}" for level in reversed(LEVELS)))
    for category in ("Bug Report", "Billing Issue", "Feature Request", "General Inquiry"):
        print(f"{category:17}" + "".join(f"{counts[category, level]:>8}" for level in reversed(LEVELS)))
    engines = Counter(r["engine"] for r in kept)
    print("\nAnalyzed by: " + ", ".join(f"{engine} ({n})" for engine, n in engines.most_common()))


if __name__ == "__main__":
    main()
