#!/usr/bin/env python3
"""Gate TIMS-Bench (Zenodo 20816379, CC BY 4.0): only the timsTOF library files (REFRAME, plant spike-in) are taken, read from the zip by
   range requests (rzip.py); the NIST SRM spike-in file is excluded. Overlap with train.parquet, extlib and the V/U answers.
   Result 14-12 ~15:25Z: REFRAME 5,356 compounds, all in train; plant 39, all in train; V outside pool 0; V not on place 1: 1 + 1 => at most ~+0.002."""
import glob
import polars as pl
K1 = "/media/knight2/claude-data/knight1"; ik = lambda s: set(x[:14] for x in s if x)
R = ik(pl.read_parquet("timsbench/reframe_ms2s_with_ccs.parquet")["inchikey_2d"].to_list()) | ik(pl.read_parquet("timsbench/reframe_spikein_lib.pq")["inchikey_2d"].to_list())
P = ik(pl.read_parquet("timsbench/plant_spikein_lib.pq")["inchikey_2d"].to_list())
T = set(pl.scan_parquet(f"{K1}/casmi26/data/train.parquet").select("inchikey14").unique().collect()["inchikey14"].to_list())
print("REFRAME", len(R), "in train", len(R & T), "| plant", len(P), "in train", len(P & T))
d = pl.read_parquet("../plafond/decomp_v3_V.parquet").join(pl.read_parquet(f"{K1}/testcases15k_20261212/V/V_labels.parquet", columns=["molecule_id", "inchikey14_raw"]), left_on="m", right_on="molecule_id")
for nm, s in (("V all", d), ("V outside pool", d.filter(pl.col("cat") == "niet_in_pool")), ("V not on 1", d.filter(pl.col("rr") < 1))):
    k = set(s["inchikey14_raw"].to_list()); print(nm, len(k), "REFRAME", len(k & R), "plant", len(k & P))
