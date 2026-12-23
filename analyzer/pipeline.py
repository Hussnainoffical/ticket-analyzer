"""Runs every message through the filter, the local model and, if there is one, the LLM."""
from analyzer.filters import clean, no_request

MAX_CHARS = 4000  # how much of each message is analyzed; the whole message is still saved


def process(messages, local, llm=None):
    """Return one row per message, in the same order."""
    texts = [clean(m["message"])[:MAX_CHARS] for m in messages]
    unique = list(dict.fromkeys(texts))  # repeated messages are only analyzed once

    answers = {t: {"ignored_reason": no_request(t)} for t in unique if no_request(t)}
    rest = [t for t in unique if t not in answers]
    answers.update((t, {**a, "engine": "local"}) for t, a in zip(rest, local.analyze(rest)))
    if llm:
        # The local answer stays in place wherever the LLM gives none, so an outage never loses a ticket.
        real = [t for t in rest if "ignored_reason" not in answers[t]]
        answers.update((t, {**a, "engine": llm.model}) for t, a in llm.analyze(real).items())
    return [_row(m, answers[t]) for m, t in zip(messages, texts)]


def _row(message, answer):
    reason = answer.get("ignored_reason", "")
    details = ("category", "priority", "sentiment", "product", "suggested_reply", "engine")
    return {**message, "status": "Ignored" if reason else "Processed", "ignored_reason": reason,
            **{field: "" if reason else answer[field] for field in details}}
