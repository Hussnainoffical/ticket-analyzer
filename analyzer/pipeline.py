from analyzer.filters import clean, no_request

MAX_CHARS = 4000


def process(messages, model, llm=None):
    texts = [clean(m["message"])[:MAX_CHARS] for m in messages]

    # the same message is checked only once
    answers = {}
    for text in set(texts):
        reason = no_request(text)
        answers[text] = {"ignored_reason": reason} if reason else {**model.analyze(text), "engine": "local"}

    if llm:
        # if the llm fails the local answer stays so no ticket is lost
        tickets = [t for t in dict.fromkeys(texts) if "ignored_reason" not in answers[t]]
        for text, answer in llm.analyze(tickets).items():
            # gemini sometimes calls a short review small talk but a review has an opinion
            if answer.get("ignored_reason") == "Small Talk" and answers[text]["sentiment"] != "Neutral":
                continue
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
