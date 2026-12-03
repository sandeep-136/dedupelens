import json
import os
import time
from . import data, dedupe


def run_one(seed, level, method, threshold=None):
    rows = data.generate(seed, level); texts = [r["text"] for r in rows]
    t0 = time.perf_counter(); pred, comps = dedupe.find_pairs(texts, method, threshold); ms = (time.perf_counter() - t0) * 1000
    return rows, pred, comps, ms, dedupe.score(pred, data.true_pairs(rows))


def tune(method, seeds=range(101, 111), grid=(0.3, 0.4, 0.5, 0.6, 0.7, 0.8)):
    best = (-1, None)
    for th in grid:
        f = sum(run_one(s, lv, method, th)[4]["f1"] for s in seeds for lv in data.LEVELS) / (len(seeds) * 3)
        if f > best[0]: best = (f, th)
    return best[1]


def run(seeds=range(1, 11)):
    out = {}
    for lv in data.LEVELS:
        out[lv] = {}
        for m in dedupe.METHODS:
            tp = fp = fn = 0; comps = 0; ms = 0.0; npairs = 0
            for s in seeds:
                rows, pred, c, t, sc = run_one(s, lv, m)
                tp += sc["tp"]; fp += sc["fp"]; fn += sc["fn"]; comps += c; ms += t
                npairs += len(rows) * (len(rows) - 1) // 2
            pr = tp / (tp + fp) if tp + fp else 1.0; rc = tp / (tp + fn) if tp + fn else 1.0
            out[lv][m] = {"precision": round(pr, 3), "recall": round(rc, 3),
                          "f1": round(2 * pr * rc / (pr + rc), 3) if pr + rc else 0.0,
                          "comparison_share": round(comps / npairs, 4), "ms_per_run": round(ms / len(seeds), 1)}
    return {"seeds": [min(seeds), max(seeds)], "thresholds": dedupe.THRESHOLDS, "by_level": out}


if __name__ == "__main__":
    print("tuning thresholds on seeds 101-110 ...")
    for m in ("jaccard", "tfidf", "minhash"):
        print(m, tune(m))
    res = run()
    with open(os.path.join(os.path.dirname(__file__), "bench.json"), "w") as fh: json.dump(res, fh, indent=1)
    print(json.dumps(res["by_level"], indent=1))
