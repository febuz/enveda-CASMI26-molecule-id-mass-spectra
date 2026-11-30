"""V31D A2 ensemble recalibration with identity grouped cross-fitting; see PREREG_D.md."""
from __future__ import annotations
import argparse
import hashlib
import io
import json
import sys
import tarfile
import time
from pathlib import Path
import sitecustomize  # noqa: F401  node2 pandas blocker
import numpy as np
import polars as pl
import pyarrow.parquet as pq
import lightgbm as lgb
from s1_dump_eval import W_COMP, SEED, estimate_bit_priors
from r3_e5_retrain import s1d_v7

D = Path("/mnt/pmem1/casmi26/runs/s1v7/data")
V7 = Path("/home/knight2/casmi26/runs/fpnet_v7/out")
TRAIN = Path("/home/knight2/casmi26/data/train.parquet")
FROZEN = {
    "P": 0.25,
    "B": 0.10,
    "S": 0.15,
    "R4b": 0.0,
    "R4s": 0.25,
    "pop": 0.15,
    "m1": 0.42,
}
GRID = {
    "P": (0.15, 0.25, 0.4),
    "B": (0.05, 0.1, 0.2),
    "S": (0.05, 0.15, 0.25),
    "R4b": (0.0, 0.1),
    "R4s": (0.15, 0.25, 0.4),
    "pop": (0.05, 0.15, 0.3),
    "m1": (0.28, 0.42, 0.56),
}


def z(column):
    return (pl.col(column) - pl.col(column).mean().over("gid")) / (
        pl.col(column).std(ddof=0).over("gid") + 1e-9
    )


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

    root = Path("/mnt/pmem1/casmi26/runs/r3/retrain_a2/rankers_a2")
    M = {k: bundle(root, k) for k in ("P", "B", "S", "R4b", "R4s")}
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
    df = df.with_columns([z("s" + k).alias("z" + k) for k in M]).select(
        "gid", "key", "cls", "label", "cand_key", "pop_e1", *["z" + k for k in M]
    )
    half = {
        k: int(hashlib.sha256((k + "n2-half").encode()).digest()[0]) % 2
        for k in df["key"].unique().to_list()
    }
    df = df.with_columns(pl.col("key").replace_strict(half).alias("_h"))
    log(stage="prepared", rows=df.height, ids=len(half))

    def rr(d, w):
        s = (
            sum(w[k] * d["z" + k].to_numpy() for k in M)
            + w["pop"] * d["pop_e1"].to_numpy()
        )
        d = d.with_columns(pl.Series("E5", s))
        return rr_of(
            d.with_columns(pl.Series("E5_M1", add_m1(d, "E5", km, w["m1"]))),
            pl.col("E5_M1"),
        )

    def lb(r):
        return sum(
            W_COMP[c] * float(r.filter(pl.col("cls") == c)["rr"].mean())
            for c in W_COMP
            if r.filter(pl.col("cls") == c).height
        )

    def fit(d):
        w = dict(FROZEN)
        best = lb(rr(d, w))
        for _ in range(2):
            for k, vals in GRID.items():
                for v in vals:
                    c = {**w, k: v}
                    s = lb(rr(d, c))
                    if s > best + 1e-9:
                        best, w = s, c
        return w, best

    parts, chosen = [], {}
    for h in (0, 1):
        w, s = fit(df.filter(pl.col("_h") == h))
        chosen[f"fit_on_half{h}"] = {"weights": w, "in_half_lb": round(s, 5)}
        parts.append(rr(df.filter(pl.col("_h") != h), w))
        log(stage="fit", half=h, weights=w, lb=s)
    cf = pl.concat(parts)
    fr = rr(df, FROZEN)
    J = (
        fr.rename({"rr": "b"})
        .join(cf.rename({"rr": "c"}), on=["key", "cls"], how="full", coalesce=True)
        .fill_null(0.0)
    )
    byc = {
        c: J.filter(pl.col("cls") == c)
        .select((pl.col("c") - pl.col("b")).alias("d"))["d"]
        .to_numpy()
        for c in W_COMP
    }
    pres = [c for c in W_COMP if len(byc[c])]
    rng = np.random.default_rng(SEED)
    bt = np.asarray(
        [
            sum(W_COMP[c] * rng.choice(byc[c], len(byc[c])).mean() for c in pres)
            for _ in range(a.boot)
        ]
    )
    w_all, s_all = fit(df)
    rep = {
        "idea": "N2 E5 weight re-fit (cross-fitted, FRESHDEV)",
        "frozen": FROZEN,
        "lb_frozen": round(lb(fr), 5),
        "lb_crossfit": round(lb(cf), 5),
        "d_lb": round(sum(W_COMP[c] * float(byc[c].mean()) for c in pres), 5),
        "lo90": round(float(np.quantile(bt, 0.05)), 5),
        "hi90": round(float(np.quantile(bt, 0.95)), 5),
        "d_class": {c: round(float(byc[c].mean()), 5) for c in pres},
        "chosen": chosen,
        "fit_on_all": {"weights": w_all, "lb_in_sample": round(s_all, 5)},
        "seconds": round(time.monotonic() - t0),
    }
    (a.out / "n2_report.json").write_text(json.dumps(rep, indent=1))
    print(json.dumps(rep, indent=1))


if __name__ == "__main__":
    sys.exit(main())
