# Ticket Analyzer

This program reads customer messages, ignores spam and greetings, and turns the rest into support tickets. Each ticket gets a category, priority, sentiment, product name and a suggested reply.

## How to run

You need Python 3.10 or newer.

```
pip install -r requirements.txt
python main.py data/sample_tickets.csv
```

The result is saved in `output/results.csv`. The input can be a CSV, JSON, JSONL or TXT file.

To type messages yourself and see the result right away:

```
python main.py --live
```

It works offline. To get AI-written replies, copy `.env.example` to `.env` and add a [free Gemini key](https://aistudio.google.com/apikey). The sample in `output/` was made with Gemini. Google can use data sent with a free key, so don't use real customer messages with it.

## How it works

1. `reader.py` reads the file.
2. `filters.py` cleans the text and ignores empty messages and greetings.
3. `model.py` loads the trained model. It ignores spam and picks the category and sentiment. It ignores a message only when it is more than 80% sure, because losing a real customer is worse than reading one spam message.
4. `rules.py` sets the priority, finds the product name and writes a simple reply.
5. If there is a key, `llm.py` sends the tickets to Gemini and its answers replace the local ones. If Gemini fails, or calls a short review small talk, the local answer stays, so no ticket is lost.

## The model

It is a logistic regression on TF-IDF features, made with scikit-learn. The trained model is in `model/model.joblib`. To train it again, run `python train.py`.

`data/corpus.csv` has 14,949 messages. 8,448 were generated from sentence patterns, 1,200 are short messages like "good product" and "refund please", and 5,301 are real messages from [Banking77](https://github.com/PolyAI-LDN/task-specific-datasets), [Sentiment Labelled Sentences](https://archive.ics.uci.edu/dataset/331/sentiment+labelled+sentences), [SMS Spam Collection](https://archive.ics.uci.edu/dataset/228/sms+spam+collection) (all CC BY 4.0) and [CLINC150](https://github.com/clinc/oos-eval) (CC BY 3.0). I took a sample of each, changed the labels to match these categories and removed adult spam.

## Accuracy

`python evaluate.py` checks messages that were not used for training. Add `--llm` to test Gemini.

| Messages | Category | Priority | Sentiment | Product | Real customers ignored |
|---|---|---|---|---|---|
| 132 new messages, offline | 95% | 86% | 95% | 62% | 0 of 97 |
| 132 new messages, Gemini | 96% | 87% | 95% | 84% | 0 of 97 |
| 448 difficult messages, offline | 89% | 84% | 94% | 58% | 0 of 302 |
| 448 difficult messages, Gemini | 97% | 86% | 99% | 88% | 0 of 302 |

The offline model reads English and some Urdu. It often misses sarcasm.
