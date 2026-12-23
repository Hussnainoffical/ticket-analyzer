import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from analyzer.llm import LLM

GOOD = {"category": "Bug Report", "priority": "High", "sentiment": "Negative", "product": "login",
        "suggested_reply": "Sorry about that."}


class FakeAPI(ThreadingHTTPServer):
    """Speaks the chat-completions protocol on localhost, so the real OpenAI client is what gets tested."""

    def __init__(self):
        super().__init__(("127.0.0.1", 0), Handler)
        self.batches = []
        self.has_json_mode = True
        self.answer = lambda tickets: (200, json.dumps({"tickets": [{"id": t["id"], **GOOD} for t in tickets]}))


class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        tickets = json.loads(body["messages"][1]["content"])
        self.server.batches.append(tickets)
        status, content = self.server.answer(tickets)
        if "response_format" in body and not self.server.has_json_mode:
            status = 400
        reply = {"id": "1", "object": "chat.completion", "created": 0, "model": "fake",
                 "choices": [{"index": 0, "finish_reason": "stop", "message": {"role": "assistant", "content": content}}]}
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps(reply).encode())

    def log_message(self, *args):
        pass


@pytest.fixture
def api():
    server = FakeAPI()
    threading.Thread(target=server.serve_forever, args=(0.01,), daemon=True).start()
    yield server
    server.shutdown()
    server.server_close()


def connect(api, **options):
    return LLM("test-key", f"http://127.0.0.1:{api.server_port}/v1", "fake", **{"retries": 0, **options})


def answering(*items):
    return lambda tickets: (200, json.dumps({"tickets": list(items)}))


def test_every_message_gets_its_answer_across_batches(api):
    texts = [f"message {n}" for n in range(45)]
    results = connect(api).analyze(texts)
    assert [len(b) for b in api.batches] == [20, 20, 5]
    assert list(results) == texts and results["message 7"] == GOOD


def test_answers_are_matched_by_id_not_by_order(api):
    api.answer = answering({"id": 2, **GOOD, "product": "second"}, {"id": "1", **GOOD, "product": "first"})
    results = connect(api).analyze(["a", "b"])
    assert (results["a"]["product"], results["b"]["product"]) == ("first", "second")


def test_small_format_slips_are_repaired(api):
    item = {"id": 1, "category": "bug report", "priority": "URGENT", "sentiment": " negative", "product": None,
            "suggested_reply": "Sorry."}
    api.answer = lambda tickets: (200, "Here you go:\n```json\n" + json.dumps({"tickets": [item]}) + "\n```")
    assert connect(api).analyze(["a"])["a"] == {**GOOD, "priority": "Urgent", "product": "Not specified",
                                                      "suggested_reply": "Sorry."}


def test_junk_the_filter_missed(api):
    api.answer = answering({"id": 1, "category": "Spam"}, {"id": 2, "category": "small talk"})
    assert connect(api).analyze(["a", "b"]) == {"a": {"ignored_reason": "Spam"}, "b": {"ignored_reason": "Small Talk"}}


@pytest.mark.parametrize("bad", [
    {"id": 2, **GOOD, "priority": "Critical"},
    {"id": 2, **GOOD, "category": "Complaint"},
    {"id": 2, **GOOD, "suggested_reply": ""},
    {"id": 2, "category": "Bug Report"},
    {"id": 9, **GOOD},
    {"id": 0, **GOOD},
    {**GOOD},
    "not an object",
])
def test_one_bad_answer_does_not_spoil_the_batch(api, bad):
    api.answer = answering({"id": 1, **GOOD}, bad)
    assert connect(api).analyze(["a", "b"]) == {"a": GOOD}


@pytest.mark.parametrize("content", [None, "", "Sorry, I can't help with that.", '{"tickets": [{"id": 1, "cat',
                                     '{"other": 1}', '{"tickets": null}',
                                     '{"tickets": 5}', "[1, 2]"])
def test_unusable_output_gives_no_answer(api, content):
    api.answer = lambda tickets: (200, content)
    assert connect(api).analyze(["a"]) == {}


def test_a_dead_api_is_not_asked_again(api):
    api.answer = lambda tickets: (500, None)
    llm = connect(api, batch_size=1)
    assert llm.analyze(["a", "b", "c"]) == {}
    assert len(api.batches) == 1 and llm.error


def test_api_that_dies_halfway_keeps_what_it_answered(api):
    replies = [answering({"id": 1, **GOOD})(None), (503, None)]
    api.answer = lambda tickets: replies.pop(0)
    assert connect(api, batch_size=1).analyze(["a", "b", "c"]) == {"a": GOOD}


def test_provider_without_json_mode(api):
    api.has_json_mode = False
    assert connect(api).analyze(["a"]) == {"a": GOOD}


def test_rate_limit_is_retried(api):
    replies = [(429, None), answering({"id": 1, **GOOD})(None)]
    api.answer = lambda tickets: replies.pop(0)
    assert connect(api, retries=1).analyze(["a"]) == {"a": GOOD}


def test_a_rejected_key_says_why(api):
    api.answer = lambda tickets: (400, "Please pass a valid API key")
    llm = connect(api)
    assert llm.analyze(["a"]) == {} and "Please pass a valid API key" in str(llm.error)
