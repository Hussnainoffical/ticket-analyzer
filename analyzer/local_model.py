"""Offline engine: a small text classifier trained on data/corpus.csv, plus the rules in rules.py."""
import csv
import re
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import SGDClassifier
from sklearn.pipeline import make_union

from analyzer.filters import URL, clean, no_request
from analyzer.rules import ProductFinder, priority, reply

CORPUS = Path(__file__).parent.parent / "data" / "corpus.csv"
JUNK = ("Spam", "Small Talk")
# Ignoring a real customer costs far more than reading one spam message, so the model has to be sure.
IGNORE_ABOVE = 0.75


class LocalModel:
    """Trains in about a second at start-up, so there is no model file to ship or to go stale."""

    def __init__(self, corpus=CORPUS):
        with open(corpus, encoding="utf-8", newline="") as f:
            rows = [r for r in csv.DictReader(f) if r["split"] == "train"]
        self.words = TfidfVectorizer(preprocessor=_simplify, ngram_range=(1, 2), sublinear_tf=True, min_df=2,
                                     token_pattern=r"\w+|[!?]{2,}|[^\w\s.,'\"-]")  # words, !!!, and emoji
        letters = TfidfVectorizer(preprocessor=_simplify, analyzer="char_wb", ngram_range=(2, 4), sublinear_tf=True,
                                  min_df=3)
        self.features = make_union(self.words, letters)
        X = self.features.fit_transform([clean(r["message"]) for r in rows])
        self.category = _train(X, [r["category"] for r in rows])
        self.sentiment = _train(X, [r["sentiment"] for r in rows])
        self.find_product = ProductFinder({r["product"] for r in rows if r["product"]})

    def analyze(self, texts):
        """Return one dict per text: {"ignored_reason": ...} for junk, otherwise the full analysis."""
        if not texts:
            return []
        X = self.features.transform(texts)
        labels = [str(c) for c in self.category.classes_]
        answers = []
        for text, chances, sentiment in zip(texts, self.category.predict_proba(X), self.sentiment.predict(X)):
            if not self._can_read(text):
                answers.append(self._describe(text, "General Inquiry", "Neutral", level="Medium"))
                continue
            chances = dict(zip(labels, chances))
            if sum(chances[j] for j in JUNK) > IGNORE_ABOVE:
                answers.append({"ignored_reason": max(JUNK, key=chances.get)})
                continue
            category = max((c for c in labels if c not in JUNK), key=chances.get)
            sentiment = str(sentiment)
            if category == "Bug Report" and sentiment == "Positive":
                sentiment = "Negative"
            answers.append(self._describe(text, category, sentiment))
        return answers

    def _can_read(self, text):
        """False if two thirds of the words are new to it, e.g. Spanish. Then a person should look, not a guess."""
        words = re.findall(r"[^\W\d_]+", _simplify(text))
        return sum(w in self.words.vocabulary_ for w in words) > len(words) / 3

    def _describe(self, text, category, sentiment, level=None):
        level = level or priority(text, category, sentiment)
        product = self.find_product(text, category)
        return {"category": category, "priority": level, "sentiment": sentiment, "product": product,
                "suggested_reply": reply(category, level, sentiment, product)}


def _simplify(text):
    """Drop sentences that are only pleasantries, and make all links and all numbers look the same."""
    sentences = re.split(r"(?<=[.!?]) ", text)
    text = " ".join(s for s in sentences if no_request(s) != "Small Talk") or text
    return re.sub(r"\d", "0", URL.sub(" url ", text.lower()))


def _train(X, labels):
    known = [i for i, label in enumerate(labels) if label]  # public datasets don't have every label
    # log_loss makes this a logistic regression, which gives the probabilities IGNORE_ABOVE needs
    model = SGDClassifier(loss="log_loss", alpha=2e-5, class_weight="balanced", random_state=0)
    return model.fit(X[known], [labels[i] for i in known])
