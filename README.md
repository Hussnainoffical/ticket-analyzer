# Ticket Analyzer

Reads customer messages from a file, drops the spam and greetings, and turns the rest into structured tickets: category, priority, sentiment, product and a suggested reply.

## Run it

```
pip install -r requirements.txt
python main.py data/sample_tickets.csv
```

You need Python 3.10 or newer. The tickets are saved to `output/results.csv` and `output/tickets.db` (SQLite). This works offline, and the sample in `output/` was made with Gemini. To use an LLM, copy `.env.example` to `.env` and add an API key. A [free Gemini key](https://aistudio.google.com/apikey) is enough.

## How it works

1. `reader.py` loads a CSV, JSON, JSONL or TXT file.
2. `filters.py` drops empty messages and greetings. A small scikit-learn classifier (`local_model.py`) drops spam, but only when it is 75% sure, because ignoring a real customer is worse than reading an advert.
3. The same classifier picks one category and a sentiment for the rest. A bug that also cost the customer money counts as a Billing Issue. `rules.py` adds the priority, product and a template reply.
4. If there is an API key, `llm.py` sends the tickets to the LLM, 20 per request, and checks each answer against a schema. Valid answers replace the local ones, so if the API fails no ticket is lost.
5. `store.py` saves everything, including the ignored messages and the reason.

## Tests

`python -m pytest` runs the unit tests. `python evaluate.py` scores the offline model on messages it was not trained on (add `--llm` for the LLM).

| Test set | Messages | Lost | Category | Priority | Sentiment | Product |
|---|---|---|---|---|---|---|
| Corpus | 2,517 | 1 of 2,179 | 91% | 84% | 88% | 96% |
| Edge cases | 448 | 0 of 302 | 88% | 84% | 92% | 58% |
| Unseen | 132 | 1 of 97 | 95% | 85% | 96% | 62% |
| Edge cases, Gemini | 448 | 2 of 302 | 97% | 82% | 99% | 88% |
| Unseen, Gemini | 132 | 2 of 97 | 94% | 88% | 96% | 88% |

"Lost" is a real ticket ignored by mistake. Only the unseen set is a blind test, the others were used while building it. The Gemini rows are one run of `gemini-3.5-flash-lite` and will vary a little. The corpus has 13,749 messages, 5,301 of them real ([sources](corpus/SOURCES.md)), and takes about 5 seconds to process.

The offline model reads English and some Urdu, and it often misses sarcasm. The LLM is there for the rest.
