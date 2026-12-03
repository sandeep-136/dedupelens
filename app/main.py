import json
import os
from functools import lru_cache

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from . import data, dedupe, evaluate

BASE = os.path.dirname(os.path.abspath(__file__))
COMMIT = (os.environ.get("RENDER_GIT_COMMIT") or "dev")[:7]
MAX_LINES = 400

app = FastAPI(title="DedupeLens", docs_url=None, redoc_url=None)


class PasteIn(BaseModel):
    text: str
    method: str = "tfidf"
    threshold: float | None = None


@lru_cache(maxsize=1)
def _bench():
    path = os.path.join(BASE, "bench.json")
    if os.path.exists(path):
        with open(path) as fh:
            return json.load(fh)
    return evaluate.run()


@app.get("/favicon.ico", include_in_schema=False)
def favicon():
    return Response(status_code=204)


@app.get("/api/health")
def health():
    return {"ok": True, "commit": COMMIT}


@app.get("/api/config")
def config():
    return {"methods": dedupe.METHODS, "thresholds": dedupe.THRESHOLDS, "levels": list(data.LEVELS)}


@app.get("/api/run")
def run(level: str = "medium", method: str = "minhash", seed: int = 1, threshold: float | None = None):
    if level not in data.LEVELS:
        raise HTTPException(400, "Unknown level.")
    if method not in dedupe.METHODS:
        raise HTTPException(400, "Unknown method.")
    if threshold is not None and not 0.05 <= threshold <= 1.0:
        raise HTTPException(400, "Threshold must be between 0.05 and 1.")
    rows, pred, comps, ms, sc = evaluate.run_one(max(1, min(int(seed), 9999)), level, method, threshold)
    truth = data.true_pairs(rows)
    p = {(a, b): s for a, b, s in pred}
    txt = {r["id"]: r["text"] for r in rows}
    def ex(keys, n=6):
        return [{"a": txt[a], "b": txt[b], "score": round(p.get((a, b), 0), 3)} for a, b in sorted(keys)[:n]]
    return {"level": level, "method": method, "seed": seed, "records": len(rows), "true_pairs": len(truth),
            "threshold": dedupe.THRESHOLDS[method] if threshold is None else threshold,
            "score": sc, "comparisons": comps, "all_pairs": len(rows) * (len(rows) - 1) // 2, "ms": round(ms, 1),
            "found": ex(set(p) & truth), "false_pairs": ex(set(p) - truth), "missed": ex(truth - set(p))}


@app.post("/api/paste")
def paste(b: PasteIn):
    lines = [x.strip() for x in b.text.splitlines() if x.strip()]
    if len(lines) < 2:
        raise HTTPException(400, "Paste at least 2 lines.")
    if len(lines) > MAX_LINES:
        raise HTTPException(400, f"Use at most {MAX_LINES} lines.")
    if b.method not in dedupe.METHODS:
        raise HTTPException(400, "Unknown method.")
    pairs, comps = dedupe.find_pairs(lines, b.method, b.threshold)
    pairs.sort(key=lambda x: -x[2])
    return {"lines": len(lines), "comparisons": comps,
            "pairs": [{"a": lines[i], "b": lines[j], "score": round(s, 3)} for i, j, s in pairs[:30]], "total_pairs": len(pairs)}


@app.get("/api/benchmark")
def benchmark():
    return _bench()


app.mount("/static", StaticFiles(directory=os.path.join(BASE, "static")), name="static")


@app.get("/")
def index():
    return FileResponse(os.path.join(BASE, "static", "index.html"))
