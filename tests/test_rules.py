import itertools

import pytest

from analyzer.rules import NO_PRODUCT, ProductFinder, priority, reply

BUG, FEATURE, BILLING, GENERAL = "Bug Report", "Feature Request", "Billing Issue", "General Inquiry"
KNOWN = ["payment page", "dark mode", "mobile app", "reports page", "Excel export", "Pro plan", "API"]


@pytest.mark.parametrize("text, category, sentiment, expected", [
    ("The payment page crashes every time I click 'Checkout' on Chrome. Please fix this ASAP!", BUG, "Negative", "Urgent"),
    ("Hi team, it would be awesome if you could add a dark mode to the mobile app.", FEATURE, "Positive", "Medium"),
    # something is blocked, or money is missing
    ("The app crashes", BUG, "Negative", "High"),
    ("I can't log in", BUG, "Negative", "High"),
    ("I was charged twice this month", BILLING, "Negative", "High"),
    ("still waiting for my refund", BILLING, "Negative", "High"),
    # normal
    ("The search is slow and shows old prices", BUG, "Negative", "Medium"),
    ("How do I cancel my plan?", BILLING, "Neutral", "Medium"),
    ("Where is my order #48213?", GENERAL, "Neutral", "Medium"),
    ("Worst service I have ever had", GENERAL, "Negative", "Medium"),
    ("What are your opening hours?", GENERAL, "Neutral", "Low"),
    ("Great app, thank you", GENERAL, "Positive", "Low"),
    # the customer says it can wait
    ("No rush at all, but the footer link is broken.", BUG, "Neutral", "Low"),
    ("Not urgent, whenever you get time, could you add a night theme?", FEATURE, "Neutral", "Low"),
    ("Small typo on the pricing page", BUG, "Neutral", "Low"),
    # serious even though nobody wrote "urgent"
    ("My account was hacked and the email was changed", GENERAL, "Negative", "Urgent"),
    ("I can see someone else's order history in my account!", BUG, "Negative", "Urgent"),
    ("Everything was deleted from my account after the update.", BUG, "Negative", "Urgent"),
    ("Whole site is down, we can't take any orders!!", BUG, "Negative", "Urgent"),
    ("I have a flight in two hours and your app won't show my boarding pass", BUG, "Negative", "Urgent"),
    ("I think there's a security issue, I could log in without my password", BUG, "Neutral", "Urgent"),
    ("URGENT!!! Server down, all customers affected", BUG, "Negative", "Urgent"),
    ("My data is missing after the update, please help", BUG, "Neutral", "Urgent"),
    ("Nobody in our office can open the files and people are waiting", BUG, "Negative", "Urgent"),
    ("My account was taken over", BUG, "Negative", "Urgent"),
    ("The booking won't confirm and my father needs it right now", BUG, "Negative", "Urgent"),
    ("The report never finishes", BUG, "Negative", "High"),
    ("You renewed my plan without asking me", BILLING, "Negative", "High"),
    ("The save button is unresponsive", BUG, "Negative", "High"),
    # words that look alarming but are not
    ("It would be nice to have a chatbot", FEATURE, "Neutral", "Medium"),
    ("Where are the security settings?", GENERAL, "Neutral", "Low"),
    ("I copy everything by hand right now, shortcuts would fix that", FEATURE, "Neutral", "Medium"),
    ("It doesn't save my changes unless I refresh twice", BUG, "Negative", "Medium"),
    ("All my issues are gone since the update, thank you", GENERAL, "Positive", "Low"),
    ("Can I transfer my account to someone else?", GENERAL, "Neutral", "Low"),
    ("Please correct the company name on my invoice", BILLING, "Neutral", "Medium"),
    # Urdu, in both scripts
    ("app bar bar crash ho rahi hai", BUG, "Negative", "High"),
    ("paise kat gaye lekin order nahi aya", BILLING, "Negative", "High"),
    ("checkout bilkul band hai, jaldi theek karein", BUG, "Negative", "Urgent"),
    ("ایپ بار بار بند ہو رہی ہے", BUG, "Negative", "High"),
])
def test_priority(text, category, sentiment, expected):
    assert priority(text, category, sentiment) == expected


@pytest.mark.parametrize("text, category, expected", [
    ("The payment page crashes every time I click 'Checkout' on Chrome.", BUG, "payment page"),
    ("Can you add dark mode to the mobile app?", FEATURE, "dark mode"),
    ("Can the reports page support dark mode?", FEATURE, "dark mode"),
    ("DARK MODE PLEASE", FEATURE, "dark mode"),
    ("Please integrate with Google Sheets", FEATURE, "google sheets"),
    ("The api returns 500", BUG, "API"),
    ("Please cancel my pro plan", BILLING, "Pro plan"),
    # not in the known list, so taken from the sentence itself
    ("Could you add a night theme?", FEATURE, "night theme"),
    ("Please add support for split screen", FEATURE, "split screen"),
    ("Can you build something like dark mode for tablets?", FEATURE, "dark mode"),
    ("Please add an option to hide my number on the reports page", FEATURE, "reports page"),
    ("dark mode ka option add kar dein", FEATURE, "dark mode"),
    ("The seating chart doesn't load on my phone", BUG, "seating chart"),
    ("Your loyalty card scanner keeps freezing", BUG, "loyalty card scanner"),
    ("Loan application page keeps timing out", BUG, "loan application page"),
    ("Weather widget shows Karachi even though I live in Quetta", BUG, "weather widget"),
    ("The step counter thinks I walked 40,000 steps", BUG, "step counter"),
    ("map wont load at all, just grey squares", BUG, "map"),
    ("How is there no night theme in this app?", FEATURE, "night theme"),
    ("Any plans to connect with Google Calendar?", FEATURE, "google calendar"),
    ("The mattress is too soft and it was dirty", GENERAL, "mattress"),
    ("This is broken and nothing works", BUG, NO_PRODUCT),
    ("Small typo on the pricing page", BUG, "pricing page"),
    ("Nothing happens when I press the big green button", BUG, "big green button"),
    ("The checkout is broken", BUG, "checkout"),
    ("app bar bar band ho jati hai jab checkout karta hoon", BUG, "checkout"),
    ("The app crashes", BUG, "app"),
    ("I love this app!", GENERAL, "app"),
    # nothing to name
    ("I was charged twice", BILLING, NO_PRODUCT),
    ("It doesn't work", BUG, NO_PRODUCT),
    ("I need this for my team", FEATURE, NO_PRODUCT),
    ("I am happy to apply", GENERAL, NO_PRODUCT),
    ("The other person can't hear me", BUG, NO_PRODUCT),
    ("The driver was rude and my order never came", GENERAL, NO_PRODUCT),
    ("Do you do gift wrapping?", GENERAL, NO_PRODUCT),
    ("She stayed on the line until it was sorted", GENERAL, NO_PRODUCT),
    ("Your support is a joke", GENERAL, NO_PRODUCT),
    ("ایپ بند ہے", BUG, NO_PRODUCT),
])
def test_product(text, category, expected):
    assert ProductFinder(KNOWN)(text, category) == expected


@pytest.mark.parametrize("category, level, sentiment, product", list(itertools.product(
    [BUG, FEATURE, BILLING, GENERAL], ["Low", "Medium", "High", "Urgent"],
    ["Positive", "Neutral", "Negative"], ["dark mode", NO_PRODUCT])))
def test_reply_is_short_polite_and_promises_nothing(category, level, sentiment, product):
    text = reply(category, level, sentiment, product)
    assert 10 < len(text.split()) <= 60
    assert "thank" in text.lower() or "sorry" in text.lower()
    assert NO_PRODUCT not in text and "None" not in text and "  " not in text
    assert not any(word in text.lower() for word in ("will refund", "refunded", "tomorrow", "24 hours", "guarantee"))
