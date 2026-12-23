import time

import pytest

from analyzer.pipeline import process


class FakeLLM:
    model = "fake-llm"

    def __init__(self, answers):
        self.answers, self.asked = answers, []

    def analyze(self, texts):
        self.asked += texts
        return {t: self.answers[t] for t in texts if t in self.answers}


def tickets(*texts):
    return [{"id": str(n), "message": t} for n, t in enumerate(texts, 1)]


ANSWER = {"category": "Bug Report", "priority": "Urgent", "sentiment": "Negative", "product": "login",
          "suggested_reply": "From the LLM."}


def test_every_message_comes_back_in_order(model):
    texts = ["The app crashes", "hi", "", "Please add dark mode", "WIN a FREE iPhone! Click http://x.example.com"]
    rows = process(tickets(*texts), model)
    assert [r["message"] for r in rows] == texts
    assert [r["status"] for r in rows] == ["Processed", "Ignored", "Ignored", "Processed", "Ignored"]
    assert [r["ignored_reason"] for r in rows] == ["", "Small Talk", "Empty", "", "Spam"]
    assert rows[0]["engine"] == "local" and rows[1]["category"] == rows[1]["engine"] == ""


def test_llm_sees_each_real_message_once(model):
    llm = FakeLLM({})
    process(tickets("The app crashes", "hello", "The  app crashes", "50% off all shoes this weekend only"), model, llm)
    assert llm.asked == ["The app crashes"]


def test_llm_answer_wins_and_gaps_stay_local(model):
    rows = process(tickets("The app crashes", "Please add dark mode"), model, FakeLLM({"The app crashes": ANSWER}))
    assert rows[0]["suggested_reply"] == "From the LLM." and rows[0]["engine"] == "fake-llm"
    assert rows[1]["category"] == "Feature Request" and rows[1]["engine"] == "local"


def test_llm_can_still_ignore_a_message(model):
    rows = process(tickets("The app crashes"), model, FakeLLM({"The app crashes": {"ignored_reason": "Spam"}}))
    assert (rows[0]["status"], rows[0]["ignored_reason"], rows[0]["category"]) == ("Ignored", "Spam", "")


def test_only_the_start_of_a_pasted_log_is_analyzed(model):
    llm = FakeLLM({})
    message = "The export fails. " + "ERROR timeout " * 5000
    assert process(tickets(message), model, llm)[0]["message"] == message
    assert len(llm.asked[0]) == 4000


@pytest.mark.parametrize("piece", ["<a", "all ", "a-", "the the ", "!?", "😡", "&lt;"])
def test_a_huge_hostile_message_is_not_slow(model, piece):
    start = time.perf_counter()
    process(tickets(piece * (1_000_000 // len(piece))), model)
    assert time.perf_counter() - start < 5


def test_original_text_is_kept(model):
    raw = "<p>The app&#39;s search\n is broken</p>"
    assert process(tickets(raw), model)[0]["message"] == raw
