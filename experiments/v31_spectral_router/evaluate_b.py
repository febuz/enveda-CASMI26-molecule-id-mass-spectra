"""Frozen V31B test on scored panels."""
import argparse
import json
from pathlib import Path
import numpy as np
import polars as pl

ap = argparse.ArgumentParser()
ap.add_argument("scores", type=Path)
ap.add_argument("out", type=Path)
a = ap.parse_args()
df = pl.read_parquet(a.scores)
rows = []
for grp in df.partition_by("gid", maintain_order=True):
    old = grp.sort(["outs", "cand_key"], descending=[True, False])
    new = grp.sort(["outn", "cand_key"], descending=[True, False])
    useold = old["dmax"][0] >= 0.9 and old["dmax"][0] - new["dmax"][0] >= 0.1

    def rr(d):
        matches = np.flatnonzero(d["label"].to_numpy())
        rank = int(matches[0]) + 1 if len(matches) else 26
        return 1 / rank if rank <= 25 else 0.0

    rows.append(
        {
            "key": grp["key"][0],
            "cls": grp["cls"][0],
            "b": rr(new),
            "c": rr(old if useold else new),
            "route": useold,
        }
    )
r = (
    pl.DataFrame(rows)
    .group_by("key", "cls")
    .agg(pl.col("b").mean(), pl.col("c").mean(), pl.col("route").mean())
)
w = {"class1": 0.25, "class2": 0.2, "class3": 0.55}
dc = {
    c: float(
        r.filter(pl.col("cls") == c).select((pl.col("c") - pl.col("b")).mean()).item()
    )
    for c in r["cls"].unique()
}
report = {
    "d_weighted": sum(w[c] * v for c, v in dc.items()),
    "d_class": dc,
    "routed_query_classes": sum(x["route"] for x in rows),
    "ids": r["key"].n_unique(),
}
a.out.write_text(json.dumps(report, indent=2))
print(report)
