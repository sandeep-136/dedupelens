import numpy as np
import pytest
from fastapi.testclient import TestClient

from app import data, dedupe, evaluate
from app.main import app

client = TestClient(app)


def test_clean_and_sets():
    assert dedupe.clean("  Hello, WORLD-1! ") == "hello world 1"
    assert dedupe.words("a b a") == {"a", "b"}
    assert dedupe.jaccard({"a", "b"}, {"b", "c"}) == pytest.approx(1 / 3)
    assert dedupe.jaccard(set(), set()) == 0.0


def test_minhash_estimates_true_jaccard_of_shingles():
    params = dedupe._perm_params()
    a = "norlight wireless headphones black 40h battery"
    b = "norlight wireless headphone black 40h batery"
    sa, sb = dedupe.shingles(a), dedupe.shingles(b)
    est = dedupe.sig_similarity(dedupe.minhash(sa, params), dedupe.minhash(sb, params))
    assert abs(est - dedupe.jaccard(sa, sb)) < 0.15       # 64 permutations: sd about 0.06
    assert dedupe.sig_similarity(dedupe.minhash(sa, params), dedupe.minhash(sa, params)) == 1.0


def test_tfidf_rows_are_unit_length_and_identical_texts_match():
    m = dedupe.tfidf_matrix(["red apple pie", "red apple pie", "blue car"])
    assert np.allclose(np.linalg.norm(m, axis=1), 1)
    assert (m[0] @ m[1]) == pytest.approx(1.0) and (m[0] @ m[2]) == pytest.approx(0.0)


def test_exact_ignores_case_and_punctuation():
    pairs, _ = dedupe.find_pairs(["Red Apple!", "red apple", "green pear"], "exact")
    assert [(a, b) for a, b, _ in pairs] == [(0, 1)]


def test_data_is_reproducible_and_truth_matches_groups():
    r1, r2 = data.generate(3, "medium"), data.generate(3, "medium")
    assert r1 == r2 and r1 != data.generate(4, "medium")
    truth = data.true_pairs(r1)
    for a, b in truth:
        assert r1[a]["group"] == r1[b]["group"] and a < b
    assert len(truth) > 10


def test_score_math():
    s = dedupe.score([(0, 1, 1), (2, 3, 1)], {(0, 1), (4, 5)})
    assert (s["tp"], s["fp"], s["fn"]) == (1, 1, 1) and s["precision"] == 0.5 and s["recall"] == 0.5


def test_methods_beat_chance_on_easy_data_and_lsh_compares_fewer_pairs():
    rows, pred, comps, _, sc = evaluate.run_one(1, "easy", "minhash")
    assert sc["recall"] > 0.8 and sc["precision"] > 0.5
    assert comps < 0.1 * len(rows) * (len(rows) - 1) / 2
    assert evaluate.run_one(1, "easy", "tfidf")[4]["f1"] > 0.6


def test_harder_noise_lowers_exact_match_recall():
    easy = evaluate.run_one(2, "easy", "exact")[4]["recall"]
    hard = evaluate.run_one(2, "hard", "exact")[4]["recall"]
    assert hard <= easy and hard < 0.1


def test_api():
    assert client.get("/api/health").json()["ok"]
    r = client.get("/api/run", params={"level": "easy", "method": "tfidf", "seed": 2}).json()
    assert r["records"] > 100 and r["score"]["f1"] > 0 and r["comparisons"] == r["all_pairs"]
    assert client.get("/api/run", params={"method": "x"}).status_code == 400
    assert client.get("/api/run", params={"level": "x"}).status_code == 400
    assert client.get("/api/run", params={"threshold": 5}).status_code == 400
    assert set(client.get("/api/benchmark").json()["by_level"]) == {"easy", "medium", "hard"}
    p = client.post("/api/paste", json={"text": "Blue Ceramic Mug 350 ml Matte\nblue ceramic mug 350 ml\nsteel bottle insulated", "method": "tfidf", "threshold": 0.5}).json()
    assert p["total_pairs"] == 1 and p["pairs"][0]["a"] == "Blue Ceramic Mug 350 ml Matte"
    assert client.post("/api/paste", json={"text": "only one"}).status_code == 400
    assert client.post("/api/paste", json={"text": "a\n" * 500}).status_code == 400
