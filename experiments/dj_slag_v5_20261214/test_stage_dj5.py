#!/usr/bin/env python3
import hashlib, json, os, shutil, sys, time
from pathlib import Path
import numpy as np, polars as pl

H = Path("/media/knight2/claude-data/knight1/experimenten_20261213/dj_slag_20261213")
K1 = Path("/media/knight2/claude-data/knight1")
BASE = Path("/media/knight2/claude-data/knight1/experimenten_20261214/finale_v5")

def main():
    
    pkg3 = H / "pkg3"
    pkg5 = BASE / "pkg5"
    cell = BASE / "stage_cell_dj5.py"
    ncpu = 8
    cand = pl.read_parquet(H / "frame250_U0.parquet")
    ids = cand["molecule_id"].unique().to_list()[:40]
    cand = cand.filter(pl.col("molecule_id").is_in(ids)).drop([c for c in ("label", "group_key", "fold", "cov_class", "truth_rank_pool", "pool") if c in cand.columns])
    cand = cand.with_columns(((pl.col("_e5") - pl.col("_e5").mean().over("molecule_id")) / pl.col("_e5").std().over("molecule_id")).fill_nan(0).fill_null(0).alias("e5_unbiased"))
    test = pl.read_parquet(K1 / "testcases15k_20261212/U/U_test.parquet").filter(pl.col("molecule_id").is_in(ids))
    print("Testing on open U0 molecules:", len(ids), "rows:", cand.height)
    
    class Ctx:
        candidates = cand
        stage_timings, diagnostics = {}, {}
    
    work, inp = BASE / "stagetest5/work", BASE / "stagetest5/input"
    shutil.rmtree(BASE / "stagetest5", ignore_errors=True)
    work.mkdir(parents=True); inp.mkdir()
    shutil.copytree(pkg3, inp / "casmi26-dj-slag")
    shutil.copytree(pkg5, inp / "casmi26-dj-slag-v5")
    shutil.copytree("/mnt/pmem1/casmi26/sim_1907/_extra/casmi26-stage10d-20261212", inp / "casmi26-stage10d-20261212")
    for d, f in (("ultrams", K1/"casmi26_ultrams/kaggle_ultrams"), ("uhead", K1/"kaggle_input_stage_20261211/casmi26-ultrams-head-20261206"), ("extlib", H/"pub"), ("isdb", H/"v3/isdb_pub")):
        shutil.copytree(f, inp/d)
    
    sys.path.insert(0, str(H / "nbmods"))
    os.sched_setaffinity(0, set(range(0, ncpu)))
    os.cpu_count = lambda: ncpu
    cfg = {
        "stage10d_receipt_sha256": "b9166e306f9a83dd7887d514e66d227d029a3afd607205a71dc0efa7c08824da",
        "dj_slag_receipt_sha256": hashlib.sha256((pkg3 / "dj_slag_receipt.json").read_bytes()).hexdigest(),
        "dj_slag_v5_receipt_sha256": hashlib.sha256((pkg5 / "dj_slag_v5_receipt.json").read_bytes()).hexdigest(),
        "v5_mode": "SAFE",
        "budget_s": 3600.0, "budget_s_per_molecule": 6.0,
        "ums_budget_s": 3000.0, "ums_budget_s_per_molecule": 5.0,
        "ext_budget_s": 1200.0,
        "extlib_sha256": {f: hashlib.sha256((H/"pub"/f).read_bytes()).hexdigest() for f in ("ext_LT.npz", "ext_refs.npz")},
        "isdb_budget_s": 900.0,
        "isdb_sha256": json.loads((H/"v3/isdb_sha.json").read_text()),
    }
    g = {"__name__": "stage", "np": np, "pl": pl, "json": json, "hashlib": hashlib, "os": os, "sys": sys, "time": time, "Path": Path, "INPUT": inp, "WORK": work, "_test_df": test, "CTX": Ctx(), "IS_RERUN": False, "CFG": {"dj_slag": cfg}}
    sys.path.insert(0, str(H / "smr"))
    import shared_matrix_runtime as smr
    assert "pandas" not in sys.modules
    smr.install_zero_pandas_guard()
    exec(compile(cell.read_text(), "stage_cell_dj5", "exec"), g)
    r = g["DJ_SLAG"]
    assert "pandas" not in sys.modules, "pandas left in sys.modules!"
    print("seconds per molecule:", round(r["seconds"] / r["molecules"], 2), "-> 400:", round(r["seconds"] / r["molecules"] * 400), "s, 1200:", round(r["seconds"] / r["molecules"] * 1200), "s")
    print(json.dumps(r, indent=2))

if __name__ == "__main__":
    main()
