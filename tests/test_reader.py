import pytest

from analyzer.reader import read_messages


def read(tmp_path, name, content, encoding="utf-8"):
    path = tmp_path / name
    path.write_bytes(content if isinstance(content, bytes) else content.encode(encoding))
    return read_messages(path)


def messages(rows):
    return [r["message"] for r in rows]


@pytest.mark.parametrize("column", ["message", "Message", " TEXT ", "feedback", "body", "Description",
                                    "Ticket Description", "customer_message", "Review Text"])
def test_csv_finds_the_message_column(tmp_path, column):
    rows = read(tmp_path, "in.csv", f"id,{column}\n7,The app crashes\n")
    assert rows == [{"id": "7", "message": "The app crashes"}]


def test_ids_keep_leading_zeros_and_are_numbered_when_missing(tmp_path):
    assert read(tmp_path, "a.csv", "ticket_id,message\n007,hi\n")[0]["id"] == "007"
    assert [r["id"] for r in read(tmp_path, "b.csv", "message\nfirst\nsecond\n")] == ["1", "2"]


def test_csv_quotes_commas_and_newlines(tmp_path):
    rows = read(tmp_path, "in.csv", 'message\n"Hi,\nit said ""error"", then closed"\n')
    assert messages(rows) == ['Hi,\nit said "error", then closed']


def test_unquoted_commas_do_not_cut_the_message(tmp_path):
    rows = read(tmp_path, "in.csv", "id,message\n1,Hi team, please add dark mode, thanks\n")
    assert messages(rows) == ["Hi team, please add dark mode, thanks"]


@pytest.mark.parametrize("sep", [";", "\t", "|"])
def test_other_separators(tmp_path, sep):
    assert messages(read(tmp_path, "in.csv", f"id{sep}message\n1{sep}Refund, please\n")) == ["Refund, please"]


@pytest.mark.parametrize("encoding", ["utf-8", "utf-8-sig", "utf-16", "cp1252"])
def test_encodings_saved_by_excel(tmp_path, encoding):
    assert messages(read(tmp_path, "in.csv", "message\nCafé “menu” crashes\n", encoding)) == ["Café “menu” crashes"]


def test_urdu_and_emoji_survive(tmp_path):
    assert messages(read(tmp_path, "in.csv", "message\nایپ بند ہو جاتی ہے 😡\n")) == ["ایپ بند ہو جاتی ہے 😡"]


def test_row_with_no_message_is_kept_as_empty(tmp_path):
    assert messages(read(tmp_path, "in.csv", "id,message\n1,\n2\n3,ok\n")) == ["", "", "ok"]


@pytest.mark.parametrize("name, content", [
    ("in.json", '["App crashes", "Add dark mode"]'),
    ("in.json", '[{"text": "App crashes"}, {"text": "Add dark mode"}]'),
    ("in.json", '{"count": 2, "tickets": [{"text": "App crashes"}, {"text": "Add dark mode"}]}'),
    ("in.jsonl", '{"text": "App crashes"}\n\n{"text": "Add dark mode"}\n'),
    ("in.txt", "App crashes\n\nAdd dark mode\n"),
])
def test_json_jsonl_and_text(tmp_path, name, content):
    assert messages(read(tmp_path, name, content)) == ["App crashes", "Add dark mode"]


def test_jsonl_line_separator_inside_a_string(tmp_path):
    assert messages(read(tmp_path, "in.jsonl", '{"text": "one\u2028two"}\n')) == ["one\u2028two"]


def test_json_null_and_numbers(tmp_path):
    assert messages(read(tmp_path, "in.json", '[{"message": null}, {"message": 404}]')) == ["", "404"]


def test_half_an_emoji_can_still_be_saved(tmp_path):
    message = messages(read(tmp_path, "in.json", '["App broken \\ud83d"]'))[0]
    assert message.encode("utf-8").startswith(b"App broken")


def test_inch_mark_is_not_an_open_quote(tmp_path):
    rows = read(tmp_path, "in.csv", 'id,message\n1,My 5" screen is black\n2,Refund please\n')
    assert messages(rows) == ['My 5" screen is black', "Refund please"]


@pytest.mark.parametrize("name, content, problem", [
    ("in.csv", "name,age\nAli,20\n", "No message column"),
    ("in.csv", "message_id,age\n4,20\n", "No message column"),
    ("in.csv", "id,message\n", "has no messages"),
    ("in.json", '[{"name": "Ali"}]', "No message column"),
    ("in.json", '[{"message": "a"', "not valid JSON"),
    ("in.json", '{"a": 1}', "No message column"),
    ("in.json", "42", "list of messages"),
    ("in.csv", 'id,message\n1,"App broken\n2,Refund please\n3,Add dark mode\n', "never closed"),
    ("in.csv", "", "is empty"),
    ("in.txt", "  \n", "is empty"),
    ("in.pdf", "x", "Unsupported file type"),
])
def test_bad_files_explain_the_problem(tmp_path, name, content, problem):
    with pytest.raises(ValueError, match=problem):
        read(tmp_path, name, content)
