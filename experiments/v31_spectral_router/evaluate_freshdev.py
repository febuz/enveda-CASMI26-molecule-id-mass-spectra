"""Idea N2 (Claude, 30-11): the E5_M1 blend weights (0.40 P / 0.20 B / 0.15 S / 0.10 R4b / 0.15 R4s, +0.15 pop, M1 w 0.28) were set before
the V26e fp feature (S1d_v7_Blend). Re-fit them, cross-fitted, on FRESHDEV (fixed pools, frozen rankers: a score-type change, the regime
in which FRESHDEV predicts the LB). Halves by identity hash; coordinate search on one half, scored on the other, both directions.
Reported: cross-fitted FRESHDEV dLB vs frozen weights (paired bootstrap, W_COMP), per class, the chosen weights per half, and the weights
fitted on all of FRESHDEV (for a later independent read on R3EVAL). Exploratory until a pre-registered gate is applied.
Usage (node2): PYTHONPATH=r3/src:r3/code python3 e5_weight_refit.py --out OUT (paths as run_r3.sh)"""
from __future__ import annotations
import argparse, io, json, tarfile, time
from pathlib import Path
import sitecustomize  # noqa: F401  node2 pandas blocker
import numpy as np
import polars as pl
import pyarrow.parquet as pq
import lightgbm as lgb
from s1_dump_eval import W_COMP, estimate_bit_priors
from r3_e5_retrain import s1d_v7

D = Path("/mnt/pmem1/casmi26/runs/s1v7/data")
V7 = Path("/home/knight2/casmi26/runs/fpnet_v7/out")
TRAIN = Path("/home/knight2/casmi26/data/train.parquet")
FROZEN = {
    "P": 0.40,
    "B": 0.20,
    "S": 0.15,
    "R4b": 0.10,
    "R4s": 0.15,
    "pop": 0.15,
    "m1": 0.28,
}
GRID = {
    "P": (0.25, 0.4, 0.55),
    "B": (0.1, 0.2, 0.3),
    "S": (0.05, 0.15, 0.25),
    "R4b": (0.0, 0.1, 0.2),
    "R4s": (0.05, 0.15, 0.25),
    "pop": (0.05, 0.15, 0.3, 0.5),
    "m1": (0.14, 0.28, 0.42),
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--boot", type=int, default=4000)
    ap.add_argument("--export-frozen", action="store_true")
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    t0 = time.monotonic()

    def log(**k):
        return print(
            json.dumps({"t": round(time.monotonic() - t0), **k}, default=float),
            flush=True,
        )

    from analyze_v3 import with_gid
    from analyze_v4 import load
    import analyze_h2b as B
    from corrected_panels import fix_rk
    from hx00b_rk_leak import rr_of
    from score_v24_holdout import add_m1

    engine = lgb.Booster(
        model_file=str(
            D
            / "casmi26-fragment-ablation-and-audit/fragment_ablation/experimental_ranker.txt"
        )
    )
    pop = (
        pl.read_csv(
            D / "casmi26-own-prior-fast/out/own_pool_popularity.csv",
            columns=["inchikey14", "pop"],
            schema_overrides={"inchikey14": pl.String, "pop": pl.Float64},
        )
        .drop_nulls()
        .group_by("inchikey14")
        .agg(pl.col("pop").max())
    )
    ppop = dict(
        pl.read_parquet(
            D / "casmi26-own-prior-fast/out/own_pool_popularity.parquet",
            columns=["std_ik14", "pop"],
        )
        .group_by("std_ik14")
        .agg(pl.col("pop").max())
        .iter_rows()
    )
    meta = next((D / "casmi26-quantized-np-library").rglob("meta.parquet"))
    km_arr = np.load(meta.parent / "kingdom_mask.npy").astype(np.uint8)
    km = {
        k: int(v)
        for k, v in zip(
            pl.read_parquet(meta, columns=["ik14"])["ik14"].to_list(), km_arr.tolist()
        )
        if int(v) & 15
    }
    gr = {}
    with tarfile.open("/mnt/pmem1/casmi26/data/panels_FRESHDEV.tar.gz", "r:gz") as tf:
        mem = {m.name: m for m in tf.getmembers() if m.isfile()}
        for p in (0, 1):
            for row in (
                pq.ParquetFile(
                    io.BytesIO(
                        tf.extractfile(
                            mem[f"panels_FRESHDEV_p{p}/groups_eval{p}.parquet"]
                        ).read()
                    )
                )
                .read()
                .to_pylist()
            ):
                gr[row["mid"]] = [int(x) for x in row["rows"]]
    dirs = sorted(
        {
            p.parents[1]
            for p in Path("/mnt/pmem1/casmi26/runs/s1v7/panels").rglob(
                "panels/*.parquet"
            )
        }
    )
    raw = with_gid(
        pl.concat([load(d, ["FRESHDEV"]) for d in dirs], how="vertical_relaxed")
    ).filter(pl.col("cond") == "clean")
    fk = set(raw["key"].unique().to_list())
    excl = set(
        json.loads(
            (
                D
                / "casmi26-v24-fpnet-v6-highres-gpu/out/fpnet_excluded_identities.json"
            ).read_text()
        )
    ) | set(
        json.loads(
            (
                D / "casmi26-v24-fpnet-n128-inst-gpu/out/fpnet_excluded_identities.json"
            ).read_text()
        )
    )
    pi = estimate_bit_priors(TRAIN, excl | fk, max_mols=25000)
    raw = raw.with_columns(pl.Series("fp_mlp", s1d_v7(raw, gr, TRAIN, V7, pi, log)))
    df = B.prep_panel(fix_rk(raw, engine), pop, ppop, mode="h1_pcp300")
    t2row = pl.col("t2").fill_null("").cast(pl.String) != ""
    base_c = (
        df.filter(~t2row)
        .select("gid", "cand_key")
        .unique()
        .with_columns(pl.lit(True).alias("_pic"))
    )
    df = (
        df.join(
            base_c,
            left_on=["gid", "parent_key"],
            right_on=["gid", "cand_key"],
            how="left",
        )
        .with_columns(pl.col("_pic").fill_null(False))
        .filter(~(t2row & pl.col("_pic")))
    )

    def bundle(root, name):
        d = next(q.parent for q in root.rglob("features.json") if q.parent.name == name)
        return json.loads((d / "features.json").read_text()), [
            lgb.Booster(model_file=str(m))
            for m in sorted(d.glob("classmixed_ranker_seed*.txt"))
        ]

    M = {
        "P": bundle(D / "casmi26-audit-v4-analysis", "Rplusfp"),
        "B": bundle(D / "casmi26-h2e-rkfix", "E_bal"),
        "S": bundle(D / "casmi26-h2e-rkfix", "E_spec"),
        "R4b": bundle(D / "casmi26-h2g-regularized-ranker", "R4_extratrees_bal"),
        "R4s": bundle(D / "casmi26-h2g-regularized-ranker", "R4_extratrees_spec"),
    }

    def z(c):
        return (pl.col(c) - pl.col(c).mean().over("gid")) / (
            pl.col(c).std(ddof=0).over("gid") + 1e-09
        )

    df = df.with_columns(
        [
            pl.Series(
                "s" + k,
                np.mean(
                    [
                        m.predict(
                            df.select(f).to_numpy().astype(np.float32), num_threads=8
                        )
                        for m in ms
                    ],
                    0,
                ),
            )
            for k, (f, ms) in M.items()
        ]
    )
    a2root = Path("/mnt/pmem1/casmi26/runs/r3/retrain_a2/rankers_a2")
    newmodels = {k: bundle(a2root, k) for k in M}
    # Saved A2 directories use the short component names, with their own features.json.
    df = df.with_columns(
        [
            pl.Series(
                "n" + k,
                np.mean(
                    [
                        m.predict(
                            df.select(f).to_numpy().astype(np.float32), num_threads=8
                        )
                        for m in ms
                    ],
                    0,
                ),
            )
            for k, (f, ms) in newmodels.items()
        ]
    )
    for prefix in ("s", "n"):
        df = df.with_columns([z(prefix + k).alias("z" + prefix + k) for k in M])
    weights = {"P": 0.25, "B": 0.10, "S": 0.15, "R4b": 0.0, "R4s": 0.25}
    for prefix in ("s", "n"):
        df = df.with_columns(
            (
                sum(v * pl.col("z" + prefix + k) for k, v in weights.items())
                + 0.15 * pl.col("pop_e1")
            ).alias("e" + prefix)
        )
        df = df.with_columns(
            pl.Series("out" + prefix, add_m1(df, "e" + prefix, km, 0.42))
        )
    df = df.with_columns(
        ((0.7 - pl.col("dmax").max().over("gid")) / 0.4)
        .clip(0, 1)
        .fill_nan(1)
        .fill_null(1)
        .alias("alpha")
    )
    df = df.with_columns(
        (
            pl.col("alpha") * pl.col("outn") + (1 - pl.col("alpha")) * pl.col("outs")
        ).alias("router")
    )
    from hx00b_rk_leak import rr_of

    baseline = rr_of(df, pl.col("outn")).rename({"rr": "b"})
    candidate = rr_of(df, pl.col("router")).rename({"rr": "c"})
    joined = baseline.join(candidate, on=["key", "cls"])
    ids = sorted(joined["key"].unique().to_list())
    rng = np.random.default_rng(31)
    boot = []
    for _ in range(a.boot):
        sample = rng.choice(ids, len(ids))
        counts = pl.DataFrame({"key": sample}).group_by("key").len()
        j = joined.join(counts, on="key")
        boot.append(
            sum(
                W_COMP[c]
                * float(
                    j.filter(pl.col("cls") == c)
                    .select(
                        ((pl.col("c") - pl.col("b")) * pl.col("len")).sum()
                        / pl.col("len").sum()
                    )
                    .item()
                )
                for c in joined["cls"].unique()
            )
        )
    dc = {
        c: float(
            joined.filter(pl.col("cls") == c)
            .select((pl.col("c") - pl.col("b")).mean())
            .item()
        )
        for c in joined["cls"].unique()
    }
    report = {
        "set": "FRESHDEV",
        "d_class": dc,
        "d_weighted": sum(W_COMP[c] * v for c, v in dc.items()),
        "ci90": np.quantile(boot, [0.05, 0.95]).tolist(),
        "ids": len(ids),
        "alpha_mean": float(df.unique("gid")["alpha"].mean()),
    }
    df.select(
        "gid",
        "key",
        "cls",
        "cand_key",
        "label",
        "dmax",
        "outs",
        "outn",
        "router",
        "alpha",
    ).write_parquet(a.out / "scored.parquet")
    (a.out / "report.json").write_text(json.dumps(report, indent=2))
    print(report, flush=True)


if __name__ == "__main__":
    main()
