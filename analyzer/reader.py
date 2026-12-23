"""Loads customer messages from a CSV, JSON, JSONL or text file."""
import csv
import io
import json
from pathlib import Path

MESSAGE_COLUMNS = ("message", "text", "body", "feedback", "review", "comment", "description", "content", "ticket")
ID_COLUMNS = ("id", "ticket_id", "ticket id", "message_id", "review_id")


def read_messages(path):
    """Return [{"id": ..., "message": ...}, ...] in file order."""
    path = Path(path)
    readers = {".csv": _csv, ".tsv": _csv, ".json": _json, ".jsonl": _jsonl, ".txt": _lines}
    if path.suffix.lower() not in readers:
        raise ValueError(f"Unsupported file type '{path.suffix}'. Use {', '.join(readers)}")

    text = _decode(path.read_bytes())
    if not text.strip():
        raise ValueError(f"{path.name} is empty")
    try:
        records = readers[path.suffix.lower()](text)
    except json.JSONDecodeError as err:
        raise ValueError(f"{path.name} is not valid JSON: {err}") from None

    records = [r if isinstance(r, dict) else {"message": r} for r in records]
    records = [{str(k).strip().lower(): v for k, v in r.items()} for r in records]
    if not records:
        raise ValueError(f"{path.name} has no messages")
    if not any(map(_message_column, records)):
        raise ValueError(f"No message column in {path.name}. Name it one of: {', '.join(MESSAGE_COLUMNS)}")
    return [{"id": _first(r, ID_COLUMNS) or str(n), "message": _first(r, [_message_column(r)])}
            for n, r in enumerate(records, 1)]


def _message_column(columns):
    """An exact name if there is one, otherwise a close one such as 'Ticket Description'."""
    exact = [name for name in MESSAGE_COLUMNS if name in columns]
    close = [c for name in MESSAGE_COLUMNS for c in columns if name in c and not c.endswith("id")]
    return next(iter(exact + close), None)


def _first(record, names):
    value = next((str(record[n]) for n in names if record.get(n) is not None), "")
    return value.encode("utf-8", "replace").decode("utf-8")  # half an emoji, cut off by an export, can't be saved


def _decode(raw):
    if raw[:2] in (b"\xff\xfe", b"\xfe\xff"):
        text = raw.decode("utf-16")
    else:
        try:
            text = raw.decode("utf-8-sig")
        except UnicodeDecodeError:  # older Excel on Windows
            text = raw.decode("cp1252", errors="replace")
    return text.replace("\0", "")


def _csv(text):
    csv.field_size_limit(2**31 - 1)  # a pasted log can be longer than the 128 KB default
    text = text.lstrip("\r\n")
    separator = max(",;\t|", key=text.splitlines()[0].count)
    reader = csv.DictReader(io.StringIO(text, newline=None), delimiter=separator)
    rows = list(reader)
    if text.count('"') % 2 and rows and any("\n" in (v or "") for k, v in rows[-1].items() if k):
        raise ValueError(f"A quote in the CSV is never closed, near: {' '.join(str(v) for v in rows[-1].values())[:60]}")
    for row in rows:
        # An unquoted comma splits the message into extra cells; put it back together.
        extra = row.pop(None, [])
        row[reader.fieldnames[-1]] = separator.join([row[reader.fieldnames[-1]] or "", *extra])
    return rows


def _json(text):
    data = json.loads(text)
    if isinstance(data, dict):
        data = next((v for v in data.values() if isinstance(v, list)), [data])
    if not isinstance(data, list):
        raise ValueError("Expected a list of messages in the JSON file")
    return data


def _jsonl(text):
    return [json.loads(line) for line in _lines(text)]


def _lines(text):
    return [line.strip() for line in io.StringIO(text, newline=None) if line.strip()]
