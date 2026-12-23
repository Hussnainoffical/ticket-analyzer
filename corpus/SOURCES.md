# Where the data comes from

`python corpus/build_corpus.py` rebuilds `data/corpus.csv` from these sources. The `source` column says where each row came from.

| source | Rows | What it is | Licence |
|---|---|---|---|
| generated | 8,448 | Sentence patterns from `patterns.csv`, filled with random products, prices and typos | this project |
| banking77 | 2,463 | Questions from bank customers. [PolyAI](https://github.com/PolyAI-LDN/task-specific-datasets), Casanueva et al. 2020 | CC BY 4.0 |
| reviews | 1,981 | Sentences from Amazon and Yelp reviews. [Sentiment Labelled Sentences](https://archive.ics.uci.edu/dataset/331/sentiment+labelled+sentences), Kotzias et al. 2015 | CC BY 4.0 |
| sms_spam | 466 | Spam texts. [SMS Spam Collection](https://archive.ics.uci.edu/dataset/228/sms+spam+collection), Almeida et al. 2011 | CC BY 4.0 |
| clinc150 | 391 | Small talk. [CLINC150](https://github.com/clinc/oos-eval), Larson et al. 2019 | CC BY 3.0 |

Changes to the public data: rows were sampled, their labels were mapped to the categories used here, and adult spam was removed.

The model trains on rows where `split` is `train`. For generated rows the split is made per pattern, so a test sentence is never a rewording of a training one.

`data/edge_cases.csv` and `data/unseen.csv` were written for this project and are never used for training.
