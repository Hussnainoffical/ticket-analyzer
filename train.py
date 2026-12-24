import csv

import joblib
from scipy.sparse import hstack
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import SGDClassifier

from analyzer.filters import clean
from analyzer.model import MODEL_FILE, simplify


def train_model(features, labels):
    # some public data has no label so skip those rows
    rows = [i for i, label in enumerate(labels) if label]
    # log loss makes this logistic regression
    model = SGDClassifier(loss="log_loss", alpha=2e-5, class_weight="balanced", random_state=0)
    model.fit(features[rows], [labels[i] for i in rows])
    return model


def main():
    with open("data/corpus.csv", encoding="utf-8", newline="") as f:
        rows = [row for row in csv.DictReader(f) if row["split"] == "train"]
    texts = [clean(row["message"]) for row in rows]

    # one looks at words and the other at parts of words so typos still work
    words = TfidfVectorizer(preprocessor=simplify, ngram_range=(1, 2), min_df=2, sublinear_tf=True,
                            token_pattern=r"\w+|[!?]{2,}|[^\w\s.,'\"-]")
    letters = TfidfVectorizer(preprocessor=simplify, analyzer="char_wb", ngram_range=(2, 4), min_df=3,
                              sublinear_tf=True)
    features = hstack([words.fit_transform(texts), letters.fit_transform(texts)]).tocsr()

    MODEL_FILE.parent.mkdir(exist_ok=True)
    joblib.dump({
        "words": words,
        "letters": letters,
        "category_model": train_model(features, [row["category"] for row in rows]),
        "sentiment_model": train_model(features, [row["sentiment"] for row in rows]),
        "products": sorted({row["product"] for row in rows if row["product"]}),
    }, MODEL_FILE, compress=3)
    print(f"Trained on {len(rows)} messages and saved to {MODEL_FILE}")


if __name__ == "__main__":
    main()
