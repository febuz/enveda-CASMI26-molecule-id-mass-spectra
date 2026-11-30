"""Independent read of the N2 E5 weights (Claude, 30-11; AUDIT 'Pre-registration V27f'): weights fitted on FRESHDEV, applied unchanged to the
R3DEV/R3HOLD panels (v4 DEV/HOLDOUT NP identities, never used to fit these weights), paired against the frozen E5 weights. Same pipeline
as e5_weight_refit.py (S1d_v7 fp, prep_panel h1_pcp300, T2 parent dedupe, frozen rankers, add_m1). No fitting here.
Usage (node2): PYTHONPATH=r3/src:r3/code python3 e5_weight_read.py --panels P... --manifest M --out OUT"""
from __future__ import annotations
import argparse
import json
import sys
import time
from pathlib import Path
import sitecustomize  # noqa: F401
import numpy as np
import polars as pl
import lightgbm as lgb
from s1_dump_eval import W_COMP, SEED, estimate_bit_priors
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
N2 = {"P": 0.25, "B": 0.10, "S": 0.15, "R4b": 0.0, "R4s": 0.25, "pop": 0.15, "m1": 0.42}


def z(column):
    return (pl.col(column) - pl.col(column).mean().over("gid")) / (
        pl.col(column).std(ddof=0).over("gid") + 1e-9
    )


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--panels", type=Path, nargs="+", required=True)
    ap.add_argument("--manifest", type=Path, required=True)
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
    coh = dict(pl.read_parquet(a.manifest).select("key", "cohort").iter_rows())
    gr = {}
    for d in a.panels:
        for g in d.glob("groups_*.parquet"):
            for row in pl.read_parquet(g).iter_rows(named=True):
                gr[row["mid"]] = [int(x) for x in row["rows"]]
    raw = with_gid(
        pl.concat([load(d, ["R3"]) for d in a.panels], how="vertical_relaxed")
    ).filter(pl.col("cond") == "clean")
    raw = raw.with_columns(
        pl.col("key").replace_strict(coh, default=None).alias("cohort")
    ).filter(pl.col("cohort").is_in(["R3DEV", "R3HOLD"]))
    keys = set(raw["key"].unique().to_list())
    gr = {m: r for m, r in gr.items() if m in set(raw["mid"].unique().to_list())}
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
    pi = estimate_bit_priors(TRAIN, excl | keys, max_mols=25000)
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
    global FROZEN, N2
    FROZEN = {
        "P": 0.25,
        "B": 0.1,
        "S": 0.15,
        "R4b": 0.0,
        "R4s": 0.25,
        "pop": 0.15,
        "m1": 0.42,
    }
    N2 = json.loads(
        Path("/mnt/pmem1/casmi26/runs/v31/refit/n2_report.json").read_text()
    )["fit_on_all"]["weights"]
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
    df = df.with_columns([z("s" + k).alias("z" + k) for k in M])
    log(stage="prepared", rows=df.height, ids=len(keys), groups=df["gid"].n_unique())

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

    rep = {"n2_weights": N2, "frozen": FROZEN}
    for name, sub in (
        ("R3EVAL", df),
        ("R3DEV", df.filter(pl.col("cohort") == "R3DEV")),
        ("R3HOLD", df.filter(pl.col("cohort") == "R3HOLD")),
    ):
        b, c = rr(sub, FROZEN), rr(sub, N2)
        J = (
            b.rename({"rr": "b"})
            .join(c.rename({"rr": "c"}), on=["key", "cls"], how="full", coalesce=True)
            .fill_null(0.0)
        )
        byc = {
            k: J.filter(pl.col("cls") == k)
            .select((pl.col("c") - pl.col("b")).alias("d"))["d"]
            .to_numpy()
            for k in W_COMP
        }
        pres = [k for k in W_COMP if len(byc[k])]
        rng = np.random.default_rng(SEED)
        bt = np.asarray(
            [
                sum(W_COMP[k] * rng.choice(byc[k], len(byc[k])).mean() for k in pres)
                for _ in range(a.boot)
            ]
        )

        def lb(col):
            return sum(
                W_COMP[k] * float(J.filter(pl.col("cls") == k)[col].mean())
                for k in pres
            )

        rep[name] = {
            "lb_frozen": round(lb("b"), 5),
            "lb_n2": round(lb("c"), 5),
            "d_lb": round(sum(W_COMP[k] * float(byc[k].mean()) for k in pres), 5),
            "lo90": round(float(np.quantile(bt, 0.05)), 5),
            "hi90": round(float(np.quantile(bt, 0.95)), 5),
            "d_class": {k: round(float(byc[k].mean()), 5) for k in pres},
            "n": {k: int(len(byc[k])) for k in pres},
        }
        log(stage="read", set=name, **rep[name])
    (a.out / "n2_read.json").write_text(json.dumps(rep, indent=1))
    print(json.dumps(rep, indent=1))


if __name__ == "__main__":
    sys.exit(main())
