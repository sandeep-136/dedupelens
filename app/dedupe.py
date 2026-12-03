"""Near-duplicate detection, numpy and standard library only."""
import re
import zlib
from itertools import combinations
import numpy as np

METHODS = {"exact": "Exact match (after cleanup)", "jaccard": "Word Jaccard", "tfidf": "TF-IDF cosine",
           "minhash": "MinHash + LSH (character 3-grams)"}
THRESHOLDS = {"exact": 1.0, "jaccard": 0.6, "tfidf": 0.6, "minhash": 0.6}
NUM_PERM, BANDS = 64, 16          # 16 bands of 4 rows
_P = (1 << 61) - 1


def clean(t):
    return " ".join(re.findall(r"[a-z0-9]+", t.lower()))


def words(t):
    return set(clean(t).split())


def shingles(t, k=3):
    c = " " + clean(t) + " "
    return {c[i:i + k] for i in range(max(1, len(c) - k + 1))}


def jaccard(a, b):
    return len(a & b) / len(a | b) if (a | b) else 0.0


def _perm_params(seed=7):
    rng = np.random.default_rng(seed)
    return rng.integers(1, _P, NUM_PERM, dtype=np.uint64), rng.integers(0, _P, NUM_PERM, dtype=np.uint64)


def minhash(sh, params):
    a, b = params
    x = np.array([zlib.crc32(s.encode()) for s in sh], dtype=np.uint64)
    # (a*x + b) mod 2^32-ish prime space; uint64 wraparound is fine for hashing purposes
    h = (np.outer(a, x) + b[:, None]) % np.uint64(4294967291)
    return h.min(axis=1)


def sig_similarity(s1, s2):
    return float(np.mean(s1 == s2))


def tfidf_matrix(texts):
    docs = [clean(t).split() for t in texts]
    vocab = {w: i for i, w in enumerate(sorted({w for d in docs for w in d}))}
    tf = np.zeros((len(docs), len(vocab)))
    for i, d in enumerate(docs):
        for w in d: tf[i, vocab[w]] += 1
    df = (tf > 0).sum(axis=0)
    idf = np.log((1 + len(docs)) / (1 + df)) + 1
    m = tf * idf
    n = np.linalg.norm(m, axis=1, keepdims=True); n[n == 0] = 1
    return m / n


def find_pairs(texts, method, threshold=None):
    """Returns (pairs [(i, j, score)], comparisons_made)."""
    th = THRESHOLDS[method] if threshold is None else threshold
    n = len(texts); out = []
    if method == "exact":
        seen = {}
        for i, t in enumerate(texts): seen.setdefault(clean(t), []).append(i)
        for ids in seen.values():
            for a, b in combinations(ids, 2): out.append((a, b, 1.0))
        return out, n
    if method == "jaccard":
        ws = [words(t) for t in texts]
        for i, j in combinations(range(n), 2):
            s = jaccard(ws[i], ws[j])
            if s >= th: out.append((i, j, s))
        return out, n * (n - 1) // 2
    if method == "tfidf":
        m = tfidf_matrix(texts); sim = m @ m.T
        for i, j in combinations(range(n), 2):
            if sim[i, j] >= th: out.append((i, j, float(sim[i, j])))
        return out, n * (n - 1) // 2
    if method == "minhash":
        params = _perm_params(); shs = [shingles(t) for t in texts]
        sigs = [minhash(s, params) for s in shs]; rows = NUM_PERM // BANDS
        cand = set()
        for b in range(BANDS):
            bucket = {}
            for i, s in enumerate(sigs): bucket.setdefault(s[b * rows:(b + 1) * rows].tobytes(), []).append(i)
            for ids in bucket.values():
                for x, y in combinations(ids, 2): cand.add((x, y))
        for i, j in sorted(cand):
            s = sig_similarity(sigs[i], sigs[j])
            if s >= th: out.append((i, j, s))
        return out, len(cand)
    raise ValueError("unknown method")


def score(pred, truth):
    p = {(a, b) for a, b, _ in pred}
    tp, fp, fn = len(p & truth), len(p - truth), len(truth - p)
    pr = tp / (tp + fp) if tp + fp else 1.0
    rc = tp / (tp + fn) if tp + fn else 1.0
    f1 = 2 * pr * rc / (pr + rc) if pr + rc else 0.0
    return {"precision": round(pr, 3), "recall": round(rc, 3), "f1": round(f1, 3), "tp": tp, "fp": fp, "fn": fn}
