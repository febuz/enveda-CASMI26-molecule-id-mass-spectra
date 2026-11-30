"""Pack private, labelled development panels on the data host. No competition test input."""
import json
from pathlib import Path
import polars as pl
from numeric_contract import identity

ROOT = Path("/mnt/pmem1/casmi26")
RUN = ROOT / "runs/v30isomers"
OUT = RUN / "asset"
OUT.mkdir(exist_ok=True)
blind = pl.read_parquet(ROOT / "src/groups_blind.parquet")
groups = {}
for name in ["FRESHDEV", "R3EVAL"]:
    frame = pl.read_parquet(RUN / name / "baseline.parquet")
    frame = frame.sort(
        ["gid", "baseline", "cand_key"], descending=[False, True, False]
    ).with_columns(pl.int_range(1, pl.len() + 1).over("gid").alias("rank"))
    truth = frame.group_by("gid").agg(
        pl.col("rank")
        .filter(pl.col("label").cast(pl.Boolean))
        .min()
        .alias("truthrank"),
        pl.len().alias("pool"),
    )
    frame.filter(pl.col("rank") <= 25).join(truth, on="gid").write_parquet(
        OUT / (name + ".parquet")
    )
    groups.update(json.loads((RUN / name / "groups.json").read_text()))
groups.update(dict(blind.select("mid", "rows").iter_rows()))
pool = pl.read_parquet(ROOT / "runs/L350F/prefilter_blind/topk.parquet")
pool = pool.with_columns(
    pl.col("rank").filter(pl.col("is_truth")).min().over("mid").alias("truthrank"),
    pl.len().over("mid").alias("pool"),
)
pool.filter(pl.col("rank") <= 25).join(blind.select("mid", "key"), on="mid").select(
    "mid",
    pl.col("mid").alias("gid"),
    "key",
    pl.lit("instrument").alias("cls"),
    pl.col("smiles").alias("cand_smiles"),
    pl.col("is_truth").alias("label"),
    pl.col("score").alias("baseline"),
    "rank",
    "truthrank",
    "pool",
).write_parquet(OUT / "BLIND.parquet")
manifest = pl.read_parquet(ROOT / "runs/r3/r3_manifest.parquet")
trainkeys = set(manifest.filter(pl.col("cohort") == "R3TRAIN")["key"])
cols = [
    "row",
    "inchikey14",
    "normalized_smiles",
    "instrument_type",
    "adduct",
    "precursor_mz",
    "ms2_mzs",
    "ms2_normalized_intensities",
]
src = pl.scan_parquet(Path.home() / "casmi26/data/train.parquet").with_row_index("row")
rows = sorted({i for ids in groups.values() for i in ids})
queries = src.filter(pl.col("row").is_in(rows)).select(cols).collect()
key_by_row = dict(queries.select("row", "inchikey14").iter_rows())
for mid, ids in groups.items():
    assert len({key_by_row[i] for i in ids}) == 1, mid
queries.write_parquet(OUT / "queries.parquet")
(OUT / "groups.json").write_text(json.dumps(groups))
eval_raw = set(queries["inchikey14"])


def canonical_keys(smiles):
    return {parsed[0] for s in set(smiles) if (parsed := identity(s))}


eval_metric = canonical_keys(queries["normalized_smiles"])
refs = (
    src.filter(
        pl.col("inchikey14").is_in(sorted(trainkeys - eval_raw))
        & (pl.col("adduct") == "[M+H]+")
    )
    .select(cols)
    .collect()
    .sort("row")
    .unique("inchikey14", keep="first", maintain_order=True)
)
refs = refs.filter(
    pl.Series(
        [
            bool((k := identity(s)) and k[0] not in eval_metric)
            for s in refs["normalized_smiles"]
        ]
    )
)
assert not canonical_keys(refs["normalized_smiles"]) & eval_metric
refs.write_parquet(OUT / "refs.parquet")
print("reference identities", refs.height, flush=True)
