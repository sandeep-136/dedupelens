"""Fictional product listings with duplicates injected on purpose, so every true pair is known."""
import random

BRANDS = ["Norlight", "Veyra", "Kestrel", "Altona", "Brindle", "Quillon", "Marrow", "Tessel", "Ardent", "Pellam"]
KINDS = [("wireless headphones", ["black", "white", "blue"], ["40h battery", "noise cancelling", "foldable"]),
         ("stainless steel water bottle", ["silver", "green", "red"], ["750 ml", "insulated", "leak proof"]),
         ("running shoes", ["grey", "orange", "navy"], ["lightweight", "breathable mesh", "cushioned sole"]),
         ("laptop backpack", ["black", "olive", "grey"], ["15 inch", "water resistant", "usb port"]),
         ("desk lamp", ["white", "black", "wood"], ["led", "dimmable", "touch control"]),
         ("mechanical keyboard", ["black", "white", "pink"], ["tenkeyless", "hot swappable", "rgb"]),
         ("yoga mat", ["purple", "teal", "grey"], ["6 mm", "non slip", "eco friendly"]),
         ("bluetooth speaker", ["black", "blue", "red"], ["waterproof", "20h playtime", "stereo pairing"]),
         ("ceramic coffee mug", ["white", "cream", "black"], ["350 ml", "dishwasher safe", "matte finish"]),
         ("portable charger", ["black", "white", "silver"], ["10000 mah", "fast charging", "dual port"])]
ABBR = {"wireless": "wrls", "stainless": "ss", "steel": "stl", "bluetooth": "bt", "portable": "port", "keyboard": "kbd",
        "water": "h2o", "black": "blk", "white": "wht", "charging": "chrg", "resistant": "resist", "lightweight": "lite"}
LEVELS = {"easy": 0.5, "medium": 1.0, "hard": 1.6}


def _base(rng):
    b = rng.choice(BRANDS); k, cols, feats = rng.choice(KINDS)
    f = rng.sample(feats, 2)
    syl = ["ra", "vo", "li", "ken", "tar", "mu", "sol", "dex", "fi", "no", "zar", "bel", "cor", "yu", "pex"]
    series = "".join(rng.choice(syl) for _ in range(rng.choice([2, 3])))
    model = f"{rng.choice('ABCDEFGHJKMNPQRSTVWXZ')}{rng.choice('ABCDEFGHJKMNPQRSTVWXZ')}{rng.randint(1000, 9999)}"
    return f"{b} {series} {k} {model} {rng.choice(cols)} {f[0]} {f[1]}"


def _typo(w, rng):
    if len(w) < 4: return w
    i = rng.randrange(1, len(w) - 1); op = rng.choice("swap drop dup".split())
    if op == "swap": return w[:i] + w[i + 1] + w[i] + w[i + 2:]
    if op == "drop": return w[:i] + w[i + 1:]
    return w[:i] + w[i] + w[i:]


def perturb(text, rng, level):
    w = text.split()
    for _ in range(rng.choice([0, 1, 1, 2]) if level < 1 else rng.choice([1, 2, 3])):
        i = rng.randrange(len(w)); w[i] = _typo(w[i], rng)
    if rng.random() < 0.5 * level:
        w = [ABBR.get(x, x) if rng.random() < 0.6 else x for x in w]
    if rng.random() < 0.4 * level and len(w) > 5:
        del w[rng.randrange(2, len(w))]
    if rng.random() < 0.4 * level:
        i = rng.randrange(len(w) - 1); w[i], w[i + 1] = w[i + 1], w[i]
    if rng.random() < 0.3 * level:
        w.insert(rng.randrange(len(w)), rng.choice(["new", "sale", "official", "2024", "free shipping"]))
    return " ".join(w)


def generate(seed, level="medium", n_unique=120, dup_rate=0.35):
    rng = random.Random(seed); lv = LEVELS[level]
    seen, base = set(), []
    while len(base) < n_unique:
        t = _base(rng)
        if t not in seen: seen.add(t); base.append(t)
    rows = [{"id": i, "text": t, "group": i} for i, t in enumerate(base)]
    for i, t in enumerate(base):
        for _ in range(1 if rng.random() < dup_rate else 0):
            rows.append({"id": len(rows), "text": perturb(t, rng, lv), "group": i})
    rng.shuffle(rows)
    for j, r in enumerate(rows): r["id"] = j
    return rows


def true_pairs(rows):
    by = {}
    for r in rows: by.setdefault(r["group"], []).append(r["id"])
    return {(a, b) for ids in by.values() for x, a in enumerate(ids) for b in ids[x + 1:]}
