#!/usr/bin/env python3
"""Gate COCONUT 12-2026 (CC0): new structures against the COCONUT 11-2026 copy already in our pools, and V answers outside the pool.
   Run on node2 in casusindex_nbextra_20261214/bronnen. Result 14-12 15:2xZ: 479,689 ik14 in both, 0 new, 0 gone; V outside pool 112 -> 0 in COCONUT."""
import zipfile
import polars as pl
K1 = "/media/knight2/claude-data/knight1"
new = pl.read_csv(zipfile.ZipFile("coconut_csv-12-2026.zip").open("coconut_csv-12-2026.csv").read(), columns=["standard_inchi_key"], infer_schema_length=0)
zo = zipfile.ZipFile(f"{K1}/casmi_data_production_20261208/sources/coconut_original.zip"); old = pl.read_csv(zo.open(zo.namelist()[0]).read(), columns=["standard_inchi_key"], infer_schema_length=0)
N, O = (set(x["standard_inchi_key"].drop_nulls().str.slice(0, 14).to_list()) for x in (new, old))
print("ik14 new", len(N), "old", len(O), "only new", len(N - O), "gone", len(O - N))
d = pl.read_parquet("../plafond/decomp_v3_V.parquet").join(pl.read_parquet(f"{K1}/testcases15k_20261212/V/V_labels.parquet", columns=["molecule_id", "inchikey14_raw"]), left_on="m", right_on="molecule_id")
for nm, s in (("V all", d), ("V outside pool", d.filter(pl.col("cat") == "niet_in_pool"))):
    k = s["inchikey14_raw"].to_list(); print(nm, len(k), "in COCONUT-12", sum(x in N for x in k), "only in 12", sum(x in N and x not in O for x in k))
