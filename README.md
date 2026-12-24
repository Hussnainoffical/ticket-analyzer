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

Add `--local` to use only the offline model.

It works offline. To get AI-written replies, copy `.env.example` to `.env` and add a [free Gemini key](https://aistudio.google.com/apikey). The sample in `output/` was made with Gemini. Google can use data sent with a free key, so don't use real customer messages with it.

## How it works

1. `reader.py` reads the file.
2. `filters.py` cleans the text and ignores empty messages and greetings.
3. `model.py` loads the trained model. It ignores spam and picks the category and sentiment. It ignores a message only when it is more than 80% sure, because losing a real customer is worse than reading one spam message.
4. `rules.py` sets the priority, finds the product name and writes a simple reply.
5. If there is a key, `llm.py` sends the messages to Gemini, also the ones the local model wants to ignore, and its answers replace the local ones. The priority still comes from `rules.py`, so similar messages get the same priority. If Gemini fails, or calls a short review small talk, the local answer stays, so no ticket is lost.

## The model

It is a logistic regression on TF-IDF features, made with scikit-learn. The trained model is in `model/model.joblib`. To train it again, run `python train.py`.

`data/corpus.csv` has 16,361 messages. 8,448 were generated from sentence patterns, 2,612 are short and casual messages like "good product" and "app not opening bro", and 5,301 are real messages from [Banking77](https://github.com/PolyAI-LDN/task-specific-datasets), [Sentiment Labelled Sentences](https://archive.ics.uci.edu/dataset/331/sentiment+labelled+sentences), [SMS Spam Collection](https://archive.ics.uci.edu/dataset/228/sms+spam+collection) (all CC BY 4.0) and [CLINC150](https://github.com/clinc/oos-eval) (CC BY 3.0). I took a sample of each, changed the labels to match these categories and removed adult spam.

## Accuracy

`python evaluate.py` checks messages that were not used for training. Add `--llm` to test Gemini.

| Messages | Category | Priority | Sentiment | Product | Real customers ignored |
|---|---|---|---|---|---|
| 132 new messages, offline | 94% | 86% | 96% | 66% | 0 of 97 |
| 132 new messages, Gemini | 98% | 88% | 96% | 91% | 0 of 97 |
| 448 difficult messages, offline | 89% | 84% | 93% | 62% | 0 of 302 |
| 448 difficult messages, Gemini | 98% | 89% | 99% | 86% | 0 of 302 |

The offline model reads English and some Urdu. It often misses sarcasm.
