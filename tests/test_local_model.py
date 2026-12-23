from analyzer.filters import clean, no_request


def test_tickets_from_the_brief(model):
    crash, dark_mode = model.analyze([
        "The payment page crashes every time I click 'Checkout' on Chrome. Please fix this ASAP!",
        "Hi team, it would be awesome if you could add a dark mode to the mobile app.",
    ])
    assert (crash["category"], crash["priority"], crash["sentiment"]) == ("Bug Report", "Urgent", "Negative")
    assert crash["product"] == "payment page" and "payment page" in crash["suggested_reply"]
    assert (dark_mode["category"], dark_mode["priority"]) == ("Feature Request", "Medium")
    assert dark_mode["sentiment"] == "Positive"
    assert dark_mode["product"] == "dark mode"


def test_no_real_ticket_is_thrown_away(model, edge_cases):
    real = [clean(r["message"]) for r in edge_cases if r["keep"] == "yes"]
    assert [t for t in real if no_request(t)] == []
    assert [t for t, a in zip(real, model.analyze(real)) if "ignored_reason" in a] == []


def test_junk_is_ignored(model, edge_cases):
    junk = [clean(r["message"]) for r in edge_cases if r["keep"] == "no"]
    missed = [t for t, a in zip(junk, model.analyze(junk)) if not no_request(t) and "ignored_reason" not in a]
    assert len(missed) / len(junk) < 0.25, missed


def test_accuracy_on_edge_cases(model, edge_cases):
    real = [r for r in edge_cases if r["keep"] == "yes"]
    answers = model.analyze([clean(r["message"]) for r in real])
    for field, minimum in (("category", 0.85), ("sentiment", 0.90), ("priority", 0.80)):
        pairs = [(r[field], a[field]) for r, a in zip(real, answers) if r[field]]
        accuracy = sum(want == got for want, got in pairs) / len(pairs)
        assert accuracy >= minimum, f"{field}: {accuracy:.2f}"


def test_a_bug_report_is_never_positive(model):
    assert model.analyze(["crash"])[0]["sentiment"] == "Negative"


def test_unknown_language_is_passed_on_not_guessed(model):
    for text in ("La aplicación se cierra sola cada vez que abro", "Die App stürzt beim Öffnen ab", "アプリが起動しません"):
        answer = model.analyze([text])[0]
        assert (answer["category"], answer["priority"], answer["sentiment"]) == ("General Inquiry", "Medium", "Neutral")


def test_nothing_to_analyze(model):
    assert model.analyze([]) == []
