import json, glob, polars as pl, numpy as np
exec(open("selfmatch.py").read().split("tr = {}")[0].split("E = pl.read_parquet")[0])   # imports only
src = open("selfmatch.py").read()
ns = {}
exec(src[src.index("def prep"):src.index("tr = {}")], globals())
fk = pl.concat([pl.read_parquet(p, columns=["key", "cls", "cond"]) for p in glob.glob("/mnt/pmem1/casmi26/runs/s1v8_freshdev/panels/panels_FRESHDEV_p*/panels/*.parquet")]).filter(pl.col("cond") == "clean").unique(["key", "cls"])
keys = set(fk["key"].to_list())
E = pl.read_parquet("extclean_spectra.parquet", columns=["source", "inchikey14", "ion_mode", "precursor_mz", "mz", "intensity", "n_peaks"]).filter(pl.col("inchikey14").is_in(list(keys)) & (pl.col("n_peaks") >= 4) & pl.col("precursor_mz").is_not_null())
T = pl.read_parquet("/home/knight2/casmi26/data/train.parquet", columns=["ingest_lib", "inchikey14", "ionization_mode", "precursor_mz", "ms2_mzs", "ms2_normalized_intensities"]).filter(pl.col("inchikey14").is_in(list(keys)) & pl.col("precursor_mz").is_not_null())
tr = {}
for r in T.iter_rows(named=True):
    tr.setdefault((r["inchikey14"], str(r["ionization_mode"]).lower()[:3]), []).append((r["ingest_lib"], *prep(r["ms2_mzs"], r["ms2_normalized_intensities"], r["precursor_mz"])))
best = {}
for r in E.iter_rows(named=True):
    em, ew = prep(r["mz"], r["intensity"], r["precursor_mz"])
    for lib, tm, tw in tr.get((r["inchikey14"], str(r["ion_mode"]).lower()[:3]), []):
        c, n = mcos(tm, tw, em, ew)
        if n >= 4 and c > best.get(r["inchikey14"], (0.0, None))[0]:
            best[r["inchikey14"]] = (c, lib)
ek = set(E["inchikey14"].to_list())
out = {"freshdev_keys": len(keys), "freshdev_keys_in_extclean": len(ek), "by_class_in_extclean": {c: int(fk.filter((pl.col("cls") == c) & pl.col("key").is_in(list(ek))).height) for c in sorted(set(fk["cls"].to_list()))},
       "train_libs_of_freshdev_keys": dict(T["ingest_lib"].value_counts().iter_rows()),
       "keys_with_copy_cos_ge_0.99": sum(1 for v in best.values() if v[0] >= 0.99), "keys_with_copy_cos_ge_0.95": sum(1 for v in best.values() if v[0] >= 0.95), "keys_best_cos_ge_0.80": sum(1 for v in best.values() if v[0] >= 0.80),
       "copy_train_lib_ge_0.99": dict(pl.Series([v[1] for v in best.values() if v[0] >= 0.99]).value_counts().iter_rows()) if any(v[0] >= 0.99 for v in best.values()) else {}}
print(json.dumps(out, indent=1)); json.dump(out, open("fd_selfmatch_report.json", "w"), indent=1)
