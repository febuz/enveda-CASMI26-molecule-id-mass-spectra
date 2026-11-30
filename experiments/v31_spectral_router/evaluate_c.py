"""One identity-grouped decision stump, fitted to paired reciprocal-rank gains."""
import hashlib
import json
import sys
from pathlib import Path
import numpy as np
import polars as pl

data = pl.read_parquet(sys.argv[1])
weights = {"class1": 0.25, "class2": 0.2, "class3": 0.55}
rows = []
for grp in data.partition_by("gid", maintain_order=True):
    old = grp.sort(["outs", "cand_key"], descending=[True, False])
    new = grp.sort(["outn", "cand_key"], descending=[True, False])

    def rr(d):
        inds = np.flatnonzero(d["label"].to_numpy())
        rank = int(inds[0]) + 1 if len(inds) else 26
        return 1 / rank if rank <= 25 else 0.0

    om = float(old["outs"][0] - old["outs"][1])
    nm = float(new["outn"][0] - new["outn"][1])
    dmold = float(old["dmax"][0])
    dmnew = float(new["dmax"][0])
    rows.append(
        {
            "key": grp["key"][0],
            "cls": grp["cls"][0],
            "b": rr(new),
            "gain": rr(old) - rr(new),
            "x": [
                float(grp["dmax"].max()),
                dmold,
                dmnew,
                dmold - dmnew,
                om,
                nm,
                om - nm,
            ],
        }
    )
keys = sorted({r["key"] for r in rows})
# Multiple query spectra within an identity-class have equal total weight.
counts = {}
for r in rows:
    token = (r["key"], r["cls"])
    counts[token] = counts.get(token, 0) + 1
for r in rows:
    r["w"] = weights[r["cls"]] / counts[(r["key"], r["cls"])]


def fit(sub):
    best = {"feature": 0, "threshold": 0.0, "left": False, "right": False, "gain": 0.0}
    for feature in range(7):
        values = np.array([r["x"][feature] for r in sub])
        unique = np.unique(values)
        for t in (unique[:-1] + unique[1:]) / 2:
            left = values <= t
            if (
                min(
                    len({r["key"] for r, k in zip(sub, left) if k}),
                    len({r["key"] for r, k in zip(sub, left) if not k}),
                )
                < 30
            ):
                continue
            gains = [
                sum(r["w"] * r["gain"] for r, k in zip(sub, left) if bool(k) == side)
                for side in (True, False)
            ]
            total = sum(max(0, g) for g in gains)
            if total > best["gain"] + 1e-12:
                best = {
                    "feature": feature,
                    "threshold": float(t),
                    "left": gains[0] > 0,
                    "right": gains[1] > 0,
                    "gain": total,
                }
    return best


def route(row, model):
    return (
        model["left"]
        if row["x"][model["feature"]] <= model["threshold"]
        else model["right"]
    )


half = {k: hashlib.sha256((k + "v31c").encode()).digest()[0] % 2 for k in keys}
models = []
for h in (0, 1):
    m = fit([r for r in rows if half[r["key"]] == h])
    models.append(m)
    for r in rows:
        if half[r["key"]] != h:
            r["delta"] = r["gain"] if route(r, m) else 0.0
perkey = {k: sum(r["w"] * r["delta"] for r in rows if r["key"] == k) for k in keys}
rng = np.random.default_rng(31)
bootstrap = np.mean(rng.choice(list(perkey.values()), size=(4000, len(keys))), axis=1)
dc = {
    c: sum(r["w"] * r["delta"] for r in rows if r["cls"] == c)
    / (weights[c] * len(keys))
    for c in sorted({r["cls"] for r in rows})
}
report = {
    "d_oof": sum(perkey.values()) / len(keys),
    "ci90": np.quantile(bootstrap, [0.05, 0.95]).tolist(),
    "d_class": dc,
    "folds": models,
    "full_model": fit(rows),
    "ids": len(keys),
}
Path(sys.argv[2]).write_text(json.dumps(report, indent=2))
print(report)
