import csv
import io
import json
from pathlib import Path

MESSAGE_COLUMNS = ["message", "text", "body", "feedback", "review", "comment", "description", "content", "ticket"]
ID_COLUMNS = ["id", "ticket_id", "ticket id", "message_id", "review_id"]


def read_messages(path):
    path = Path(path)
    file_type = path.suffix.lower()
    if file_type not in (".csv", ".tsv", ".json", ".jsonl", ".txt"):
        raise ValueError(f"Unsupported file type '{path.suffix}'. Use .csv, .tsv, .json, .jsonl or .txt")

    text = decode(path.read_bytes())
    if not text.strip():
        raise ValueError(f"{path.name} is empty")

    lines = [line.strip() for line in io.StringIO(text, newline=None) if line.strip()]
    try:
        if file_type == ".json":
            records = read_json(text)
        elif file_type == ".jsonl":
            records = [json.loads(line) for line in lines]
        elif file_type == ".txt":
            records = lines
        else:
            records = read_csv(text)
    except json.JSONDecodeError as err:
        raise ValueError(f"{path.name} is not valid JSON: {err}") from None

    messages = []
    found_column = False
    for number, record in enumerate(records, 1):
        if not isinstance(record, dict):
            record = {"message": record}
        record = {str(key).strip().lower(): value for key, value in record.items()}
        column = find_message_column(record)
        if column:
            found_column = True
        messages.append({"id": first_value(record, ID_COLUMNS) or str(number), "message": first_value(record, [column])})

    if not messages:
        raise ValueError(f"{path.name} has no messages")
    if not found_column:
        raise ValueError(f"No message column in {path.name}. Name it one of: {', '.join(MESSAGE_COLUMNS)}")
    return messages


def find_message_column(record):
    for name in MESSAGE_COLUMNS:
        if name in record:
            return name
    # also accept names like ticket description
    for name in MESSAGE_COLUMNS:
        for column in record:
            if name in column and not column.endswith("id"):
                return column
    return None


def first_value(record, names):
    for name in names:
        if record.get(name) is not None:
            # a broken emoji can not be saved so replace it
            return str(record[name]).encode("utf-8", "replace").decode("utf-8")
    return ""


def decode(raw):
    if raw.startswith((b"\xff\xfe", b"\xfe\xff")):
        text = raw.decode("utf-16")
    else:
        try:
            text = raw.decode("utf-8-sig")
        except UnicodeDecodeError:
            # old excel files on windows
            text = raw.decode("cp1252", errors="replace")
    return text.replace("\0", "")


def read_csv(text):
    csv.field_size_limit(2**31 - 1)
    text = text.lstrip("\r\n")
    header = text.splitlines()[0]
    separator = max(",;\t|", key=header.count)
    reader = csv.DictReader(io.StringIO(text, newline=None), delimiter=separator)
    rows = list(reader)

    # an open quote swallows all the rows after it
    if text.count('"') % 2 and rows:
        last = [value or "" for key, value in rows[-1].items() if key]
        if any("\n" in value for value in last):
            raise ValueError(f"A quote in the CSV is never closed, near: {' '.join(last).strip()[:60]}")

    # a comma without quotes splits the message so join it again
    last_column = reader.fieldnames[-1]
    for row in rows:
        extra = row.pop(None, [])
        row[last_column] = separator.join([row[last_column] or ""] + extra)
    return rows


def read_json(text):
    data = json.loads(text)
    if isinstance(data, dict):
        lists = [value for value in data.values() if isinstance(value, list)]
        data = lists[0] if lists else [data]
    if not isinstance(data, list):
        raise ValueError("Expected a list of messages in the JSON file")
    return data
