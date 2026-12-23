"""Saves the results to a SQLite database and a CSV that opens cleanly in Excel."""
import csv
import sqlite3
from contextlib import closing
from pathlib import Path

COLUMNS = ("id", "message", "status", "ignored_reason", "category", "priority", "sentiment", "product",
           "suggested_reply", "engine")


def save(rows, folder):
    """Write tickets.db and results.csv, replacing the previous run."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)

    with closing(sqlite3.connect(folder / "tickets.db")) as db, db:
        db.execute("DROP TABLE IF EXISTS tickets")
        # Ids come from the input file and may repeat, so each row gets its own key.
        db.execute(f"CREATE TABLE tickets (row INTEGER PRIMARY KEY, {', '.join(c + ' TEXT' for c in COLUMNS)})")
        values = ", ".join(f":{c}" for c in COLUMNS)
        db.executemany(f"INSERT INTO tickets ({', '.join(COLUMNS)}) VALUES ({values})", rows)

    # utf-8-sig, because without the marker Excel garbles Urdu and emoji
    with open(folder / "results.csv", "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, COLUMNS)
        writer.writeheader()
        writer.writerows({c: _as_text(row[c]) for c in COLUMNS} for row in rows)


def _as_text(value):
    """Excel runs cells that start with these characters as formulas, and messages come from strangers."""
    return "'" + value if value.startswith(("=", "+", "-", "@", "\t", "\r")) else value
