"""C1-01 label-audit: verify mass correction restores dapson to the train catalogue window."""
import argparse
import hashlib
import json
from pathlib import Path
from statistics import median

import polars as pl

from numeric_contract import identity, neutral_mass
from competition_safe_inference import estimate_neutral_mass

TARGET_KEY = "MQJKPEGWNLWLTK"
TARGET_SMILES = "Nc1ccc(S(=O)(=O)c2ccc(N)cc2)cc1"
QUERY_ROWS = [1426461, 1426474, 1426475, 1426478]


def sha256(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--train", type=Path, required=True)
    parser.add_argument("--catalogue", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()

    query = (pl.scan_parquet(args.train).with_row_index("source_row_id")
             .filter(pl.col("source_row_id").is_in(QUERY_ROWS)).collect())
    if query.height != len(QUERY_ROWS):
        raise ValueError(f"Expected {len(QUERY_ROWS)} frozen C1-01 rows, got {query.height}")
    rows = query.to_dicts()
    old_masses = [neutral_mass(row["precursor_mz"], row["adduct"]) for row in rows]
    old_mass = float(median(old_masses))
    estimate = estimate_neutral_mass(rows)

    catalog = pl.read_parquet(args.catalogue)
    lo_new = estimate["neutral_mass"]-estimate["search_halfwidth_da"]
    hi_new = estimate["neutral_mass"]+estimate["search_halfwidth_da"]
    old_tol = max(.003, abs(old_mass)*30e-6)
    old_window = catalog.filter(pl.col("mass").is_between(old_mass-old_tol, old_mass+old_tol))
    new_window = catalog.filter(pl.col("mass").is_between(lo_new, hi_new))
    new_keys = {identity(smiles)[0] for smiles in new_window["smiles"].to_list() if identity(smiles)}
    old_keys = {identity(smiles)[0] for smiles in old_window["smiles"].to_list() if identity(smiles)}
    target_rows = new_window.filter(pl.col("smiles") == TARGET_SMILES)
    reference_mass = catalog.filter(pl.col("raw_key") == TARGET_KEY)["mass"].max()
    other_train_rows = (pl.scan_parquet(args.train).with_row_index("source_row_id")
        .filter((pl.col("inchikey14") == TARGET_KEY) & (~pl.col("source_row_id").is_in(QUERY_ROWS)))
        .select(pl.len()).collect().item())
    old_error_ppm = (old_mass/reference_mass-1.)*1e6 if reference_mass is not None else None
    new_error_ppm = (estimate["neutral_mass"]/reference_mass-1.)*1e6 if reference_mass is not None else None

    receipt = {
        "status": "PASS" if TARGET_KEY in new_keys and TARGET_KEY not in old_keys else "FAIL",
        "case": "C1-01",
        "source_hashes": {
            "train_parquet": sha256(args.train),
            "training_candidate_catalog_parquet": sha256(args.catalogue),
        },
        "query_source_rows_used_as_mass_observations": QUERY_ROWS,
        "query_source_rows_used_as_reference_spectra": [],
        "other_training_spectra_of_target_identity_available": other_train_rows,
        "query_rows": query.height,
        "old_unweighted_median_neutral_mass_da": old_mass,
        "corrected_neutral_mass_da": estimate["neutral_mass"],
        "reference_neutral_mass_da_for_posthoc_evaluation": reference_mass,
        "old_mass_error_ppm_posthoc": old_error_ppm,
        "corrected_mass_error_ppm_posthoc": new_error_ppm,
        "reference_used_only_after_candidate_generation": True,
        "mass_estimate": estimate,
        "old_window_da": old_tol,
        "corrected_window_da": [lo_new, hi_new],
        "old_training_catalog_rows": old_window.height,
        "corrected_training_catalog_rows": new_window.height,
        "corrected_training_catalog_metric_keys": len(new_keys),
        "same_formula_training_rows": new_window.filter(pl.col("formula") == "C12H12N2O2S").height,
        "dapson_catalog_rows": target_rows.height,
        "dapson_metric_key_in_old_window": TARGET_KEY in old_keys,
        "dapson_metric_key_in_corrected_window": TARGET_KEY in new_keys,
        "dapson_structure_smiles": TARGET_SMILES,
        "candidate_generation": "Production-equivalent mass slice of training_candidate_catalog.parquet; no review labels used for generation",
        "ranking_rerun": False,
        "scope_note": "This proves candidate-pool recovery in the training-catalogue layer, not a new top-1 rank or whole-source-union pool size.",
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(receipt, indent=2, allow_nan=False)+"\n")
    print(json.dumps(receipt, indent=2, allow_nan=False))
    if receipt["status"] != "PASS":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
