"""v4-wissel against v3 on the same V shards, per molecule (exported top 25 lists); counts place-1 differences."""
import json
from pathlib import Path
import numpy as np, polars as pl
H = Path(__file__).resolve().parent; H3 = H.parent / "dj_slag_v3_20261214"
lab = pl.read_parquet("/media/knight2/claude-data/knight1/testcases15k_20261212/V/V_labels.parquet", columns=["molecule_id", "metric_key"]); truth = dict(lab.iter_rows())
def lists(h):
    out = {}
    for d in sorted((h / "results").glob("shard_*")):
        for line in (d / "molecule_detail.jsonl").read_text().splitlines():
            if line.strip(): r = json.loads(line); out[r["molecule_id"]] = r["keys"][:25]
    return out
a, b = lists(H), lists(H3); assert set(a) == set(b), (len(a), len(b))
rr = lambda l, t: 1.0 / (l.index(t) + 1) if t in l else 0.0
x = np.array([rr(a[m], truth[m]) for m in sorted(a)]); y = np.array([rr(b[m], truth[m]) for m in sorted(a)])
idx = np.random.default_rng(20261214).integers(0, len(x), (10000, len(x))); lo, hi = np.quantile((x - y)[idx].mean(1), [0.025, 0.975])
first = sum(a[m][0] != b[m][0] for m in a); rest = sum(a[m][0] == b[m][0] and a[m] != b[m] for m in a)
rep = dict(n=len(x), v4w=round(float(x.mean()), 5), v3=round(float(y.mean()), 5), delta=round(float((x - y).mean()), 5), ci95=[round(float(lo), 5), round(float(hi), 5)], wins=int((x > y).sum()), losses=int((x < y).sum()), place1_changed_vs_v3=int(first), other_changes_vs_v3=int(rest))
(H / "vs_v3_report.json").write_text(json.dumps(rep, indent=1)); print(json.dumps(rep))
