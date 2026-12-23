import csv
import sqlite3

import pytest

from analyzer.store import COLUMNS, save


def row(**values):
    return {**dict.fromkeys(COLUMNS, ""), "status": "Processed", **values}


def load(folder):
    with open(folder / "results.csv", encoding="utf-8-sig", newline="") as f:
        in_csv = list(csv.DictReader(f))
    db = sqlite3.connect(folder / "tickets.db")
    db.row_factory = sqlite3.Row
    in_db = [dict(r) for r in db.execute(f"SELECT {', '.join(COLUMNS)} FROM tickets ORDER BY row")]
    db.close()
    return in_csv, in_db


def test_csv_and_database_hold_the_same_rows(tmp_path):
    rows = [row(id="7", message='He said "no",\nthen left 😡'), row(id="7", message="ایپ بند ہے")]
    save(rows, tmp_path / "new" / "folder")
    in_csv, in_db = load(tmp_path / "new" / "folder")
    assert in_csv == in_db == rows


def test_running_again_replaces_the_old_results(tmp_path):
    save([row(message="old"), row(message="older")], tmp_path)
    save([row(message="new")], tmp_path)
    in_csv, in_db = load(tmp_path)
    assert [r["message"] for r in in_csv] == [r["message"] for r in in_db] == ["new"]


def test_sql_in_a_message_is_just_text(tmp_path):
    save([row(message="'); DROP TABLE tickets; --")], tmp_path)
    assert load(tmp_path)[1][0]["message"] == "'); DROP TABLE tickets; --"


@pytest.mark.parametrize("text", ['=HYPERLINK("http://evil.example","Click")', "+1", "-2+3", "@SUM(A1)"])
def test_excel_does_not_run_a_message_as_a_formula(tmp_path, text):
    save([row(message=text)], tmp_path)
    in_csv, in_db = load(tmp_path)
    assert in_csv[0]["message"] == "'" + text and in_db[0]["message"] == text
