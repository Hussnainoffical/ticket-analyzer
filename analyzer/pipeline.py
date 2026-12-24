import re

from analyzer.filters import GREETINGS, clean, no_request
from analyzer.rules import priority

MAX_CHARS = 4000


def process(messages, model, llm=None):
    texts = [clean(m["message"])[:MAX_CHARS] for m in messages]

    # the same message is checked only once
    answers = {}
    to_check = []
    for text in dict.fromkeys(texts):
        reason = no_request(text)
        if reason:
            answers[text] = {"ignored_reason": reason}
        else:
            answers[text] = {**model.analyze(text), "engine": "local"}
            to_check.append(text)

    if llm:
        # if the llm fails the local answer stays so no ticket is lost
        for text, answer in llm.analyze(to_check).items():
            if "ignored_reason" in answer:
                # gemini sometimes calls a short review small talk but a review has an opinion
                has_opinion = answers[text].get("sentiment") in ("Positive", "Negative")
                has_greeting = GREETINGS & set(re.findall(r"\w+", text.lower()))
                if answer["ignored_reason"] == "Small Talk" and has_opinion and not has_greeting:
                    continue
            else:
                # the same rules set the priority every time so similar messages get the same one
                answer["priority"] = priority(text, answer["category"], answer["sentiment"])
            answers[text] = {**answer, "engine": llm.model}

    return [make_row(message, answers[text]) for message, text in zip(messages, texts)]


def make_row(message, answer):
    row = {"id": message["id"], "message": message["message"], "status": "Processed", "ignored_reason": ""}
    if "ignored_reason" in answer:
        row["status"] = "Ignored"
        row["ignored_reason"] = answer["ignored_reason"]
        answer = {}
    for field in ("category", "priority", "sentiment", "product", "suggested_reply", "engine"):
        row[field] = answer.get(field, "")
    return row
