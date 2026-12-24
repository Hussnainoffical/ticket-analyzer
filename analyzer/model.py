import re
from pathlib import Path

import joblib
from scipy.sparse import hstack

from analyzer.filters import URL, no_request
from analyzer.rules import BLOCKED, DANGER, ProductFinder, priority, reply

MODEL_FILE = Path(__file__).parent.parent / "model" / "model.joblib"

# losing a real customer is worse than reading one spam message
SPAM_LIMIT = 0.8


def simplify(text):
    # drop greeting sentences and make all links and numbers look the same
    sentences = re.split(r"(?<=[.!?]) ", text)
    useful = [s for s in sentences if no_request(s) != "Small Talk"]
    text = " ".join(useful) or text
    text = URL.sub(" url ", text.lower())
    return re.sub(r"\d", "0", text)


class LocalModel:
    def __init__(self):
        if not MODEL_FILE.exists():
            raise ValueError("The trained model is missing. Run python train.py first")
        saved = joblib.load(MODEL_FILE)
        self.words = saved["words"]
        self.letters = saved["letters"]
        self.category_model = saved["category_model"]
        self.sentiment_model = saved["sentiment_model"]
        self.products = ProductFinder(saved["products"])

    def analyze(self, text):
        # a message in another language goes to a person
        if not self.can_read(text):
            return self.make_ticket(text, "General Inquiry", "Neutral", "Medium")

        features = hstack([self.words.transform([text]), self.letters.transform([text])])
        chances = dict(zip(self.category_model.classes_, self.category_model.predict_proba(features)[0]))
        spam = chances.pop("Spam")
        small_talk = chances.pop("Small Talk")
        if spam + small_talk > SPAM_LIMIT:
            return {"ignored_reason": "Spam" if spam > small_talk else "Small Talk"}

        category = str(max(chances, key=chances.get))
        sentiment = str(self.sentiment_model.predict(features)[0])
        if any(emoji in text for emoji in "😡😠🤬👎"):
            sentiment = "Negative"
        if category == "Bug Report" and sentiment == "Positive":
            sentiment = "Negative"
        return self.make_ticket(text, category, sentiment, priority(text, category, sentiment))

    def can_read(self, text):
        # words like hacked and crash are enough even when the rest has typing mistakes
        if DANGER.search(text) or BLOCKED.search(text):
            return True
        # at least one third of the words must be known
        words = re.findall(r"[^\W\d_]+", simplify(text))
        known = [w for w in words if w in self.words.vocabulary_]
        return len(known) > len(words) / 3

    def make_ticket(self, text, category, sentiment, level):
        product = self.products.find(text, category)
        return {
            "category": category,
            "priority": level,
            "sentiment": sentiment,
            "product": product,
            "suggested_reply": reply(category, level, sentiment, product),
        }
