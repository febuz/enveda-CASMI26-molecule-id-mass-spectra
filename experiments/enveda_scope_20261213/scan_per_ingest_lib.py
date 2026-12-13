import sys, json
sys.path.insert(0, "/media/knight2/claude-data/knight1")
from enveda_scope_20261213 import enveda_scope_ok
import polars as pl
d = pl.read_parquet("/home/knight2/casmi26/data/train.parquet", columns=["normalized_smiles", "ingest_lib"])
d = d.unique(subset=["normalized_smiles", "ingest_lib"])
print("unieke (smiles, bron)-paren:", d.height, flush=True)
res = {}
for smi, lib in d.iter_rows():
    ok, why = enveda_scope_ok(smi)
    g = res.setdefault(lib, {"pass": 0, "reject": 0, "redenen": {}})
    if ok:
        g["pass"] += 1
    else:
        g["reject"] += 1
        k = why.split(":")[0].split(" (")[0]
        g["redenen"][k] = g["redenen"].get(k, 0) + 1
for lib in sorted(res):
    g = res[lib]
    print(lib, "pass", g["pass"], "reject", g["reject"], "redenen", g["redenen"], flush=True)
