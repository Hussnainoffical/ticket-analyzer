# Ticket Analyzer

This is a Python program that helps a support team sort customer messages. It reads messages from a file, ignores spam, promotions and greetings, and turns the real ones into support tickets. For every ticket it gives a category (Bug Report, Feature Request, Billing Issue or General Inquiry), a priority (Low, Medium, High or Urgent), the sentiment, the product name and a suggested reply.

## How to run it

You need Python 3.10 or newer. First download the project and install the packages:

```
git clone https://github.com/Hussnainoffical/ticket-analyzer
cd ticket-analyzer
pip install -r requirements.txt
```

### Without an API key

The program works without a key and without internet, because the trained model comes with the project. Run it on the sample file, or use live mode to type a message and see the answer right away:

```
python main.py data/sample_tickets.csv
python main.py --live
```

The result of the first command is saved in `output/results.csv`. You can also use your own CSV, JSON, JSONL or TXT file.

### With an API key

With a Gemini key you get better answers and replies written by AI. Get a [free Gemini key](https://aistudio.google.com/apikey), make a copy of `.env.example` with the name `.env`, and put your key in it like this:

```
LLM_API_KEY=your_key_here
```

Then run the same commands as above. The program finds the key and uses Gemini. The line "Engine" shows which model gave the answer. If you have a key but want to use only the offline model, add `--local` to the command.

A free key has a daily limit, and when it is used up the program goes on with the offline model. Please don't use real customer messages with a free key, because Google can use that data. The sample result in `output/` was made with Gemini.

## How it works

First, `reader.py` reads the file and `filters.py` cleans the text and removes empty messages and greetings. Then `model.py` uses my trained model to find spam and to choose the category and sentiment. It ignores a message only when it is more than 80% sure, because losing a real customer is worse than reading one spam message. After that, `rules.py` sets the priority, finds the product name and writes a simple reply.

If there is a Gemini key, `llm.py` also sends the messages to Gemini and uses its answers instead. The priority still comes from my rules, so similar messages get the same priority. If Gemini fails, the program keeps the offline answer, so no ticket is lost.

## The model and the data

The offline model is a logistic regression with TF-IDF, made with scikit-learn. It is already trained and saved in `model/model.joblib`. You can train it again with `python train.py`.

The training file `data/corpus.csv` has 16,475 messages. 8,448 of them were generated from sentence patterns and 2,726 are short, casual messages like "good product" or "app not opening bro". The other 5,301 are real messages from public datasets: [Banking77](https://github.com/PolyAI-LDN/task-specific-datasets), [Sentiment Labelled Sentences](https://archive.ics.uci.edu/dataset/331/sentiment+labelled+sentences) and [SMS Spam Collection](https://archive.ics.uci.edu/dataset/228/sms+spam+collection), which are CC BY 4.0, and [CLINC150](https://github.com/clinc/oos-eval), which is CC BY 3.0. Only a part of each dataset is used, the labels were changed to fit this project, and adult spam was removed.

## How good is it

You can check the accuracy with `python evaluate.py`, and add `--llm` to check Gemini. It uses messages that were not used for training.

On 132 normal messages, the offline model got 94% of the categories, 86% of the priorities, 96% of the sentiments and 66% of the product names right. With Gemini it was 97%, 86%, 96% and 100%.

I also tested 448 difficult messages. The offline model got 89% of the categories, 84% of the priorities, 94% of the sentiments and 62% of the product names right. With Gemini it was 98%, 89%, 99% and 94%. No real customer message was ignored in these tests.

The program is not perfect. The offline model understands English and some Urdu, but it often misses sarcasm and product names. Sometimes a spam or chat message still becomes a ticket.
