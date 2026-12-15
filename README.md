# DedupeLens

Near-duplicate detection on product listings: four methods compared on generated data where every true duplicate pair is known.

Live demo: https://dedupelens.onrender.com (free hosting: the first load after idle can take up to a minute)

A project by Sandeep Sagar

<p>
  <img src="docs/mobile-top.png" alt="DedupeLens on a phone: noise level, method, threshold and scores" width="300">
  <img src="docs/mobile-pairs.png" alt="DedupeLens showing correctly found duplicate pairs" width="300">
</p>

## What it is

- Generates fictional listings (brand, made-up series name, product kind, model code, colour, two features), then plants duplicates with typos, abbreviations, dropped or swapped words and added noise words at three noise levels.
- Finds duplicate pairs with: exact match after cleanup, word Jaccard, TF-IDF cosine (numpy), and MinHash with LSH banding on character 3-grams (64 permutations, 16 bands of 4).
- Scores each against the planted pairs (precision, recall, F1) and shows the pairs it got right, flagged by mistake and missed. Shows what share of all pairs each method had to compare.
- Accepts pasted lines (up to 400) and lists the closest pairs. There are no labels for pasted data.

## Results (generated data only)

Seeds 1 to 10, about 160 records per run, default thresholds. Regenerate with `python -m app.evaluate`.

| Noise | Method | Precision | Recall | F1 | Pairs compared |
| --- | --- | --- | --- | --- | --- |
| easy | exact | 1.00 | 0.19 | 0.31 | 1.2% |
| easy | jaccard | 0.73 | 0.92 | 0.81 | 100.0% |
| easy | tfidf | 0.73 | 0.97 | 0.83 | 100.0% |
| easy | minhash | 0.76 | 0.98 | 0.86 | 2.5% |
| medium | exact | 1.00 | 0.02 | 0.04 | 1.2% |
| medium | jaccard | 0.69 | 0.63 | 0.66 | 100.0% |
| medium | tfidf | 0.72 | 0.78 | 0.75 | 100.0% |
| medium | minhash | 0.77 | 0.91 | 0.83 | 2.3% |
| hard | exact | 1.00 | 0.01 | 0.02 | 1.2% |
| hard | jaccard | 0.63 | 0.47 | 0.53 | 100.0% |
| hard | tfidf | 0.66 | 0.71 | 0.68 | 100.0% |
| hard | minhash | 0.74 | 0.80 | 0.77 | 2.1% |

## Limits

How to read this honestly:

- The data comes from the same code that plants and grades the duplicates. Real catalogues are messier, so these scores overstate real-world results.
- Thresholds (0.6 for Jaccard, TF-IDF and MinHash) came from a grid search on separate seeds 101 to 110, best average F1 over the three noise levels, then scored on seeds 1 to 10.
- Different products in one line share many words, so precision is the hard part. Exact match is precise but finds almost none once there is noise.
- MinHash with banding compares only a small share of pairs. At this size it is not faster, since the code is plain Python; the saving matters with many more records.

## How to run it

```bash
pip install -r requirements-dev.txt
python -m app.evaluate
uvicorn app.main:app --reload
pytest
```

## Deploy

Render web service, Free plan. Build: `pip install -r requirements.txt && python -m app.evaluate`. Start: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`.
