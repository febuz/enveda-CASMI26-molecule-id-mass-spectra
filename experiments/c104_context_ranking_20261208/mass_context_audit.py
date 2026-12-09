"""Measure catalogue coverage under a separate integer-precursor hypothesis."""

import argparse
import json
import math
from pathlib import Path
import time

import numpy as np
import polars as pl
from rdkit import Chem
from rdkit.Chem import rdMolDescriptors

from case_trace import digest
from numeric_contract import adduct, neutral_mass


def measurement_window(acquisitions):
    rows = []
    for row in acquisitions:
        info = adduct(row["adduct"])
        mz = row["precursor_mz"]
        if info and mz is not None and math.isfinite(mz) and mz > 0:
            rows.append((row, info, neutral_mass(mz, row["adduct"])))
    if not rows:
        raise ValueError("A mass window needs a supported precursor")
    center = float(np.median([item[2] for item in rows]))
    half = max(.003, center * 30e-6)
    normal = (center - half, center + half)
    integer_qq = len(rows) >= 2 and all(
        str(row["instrument_type"]).upper() == "LC-ESI-QQ" and
        abs(row["precursor_mz"] - round(row["precursor_mz"])) < 1e-8 for row, _, _ in rows
    )
    if not integer_qq:
        return normal, normal, False
    intervals = [(m - 0.5 * abs(z) / n, m + 0.5 * abs(z) / n) for _, (n, _, z), m in rows]
    low, high = max(i[0] for i in intervals), min(i[1] for i in intervals)
    if low > high:
        return normal, normal, False
    return normal, (min(low, normal[0]), max(high, normal[1])), True


def contains(interval, value):
    return value is not None and interval[0] <= value <= interval[1]


def audit(root, train, series):
    started = time.monotonic()
    r3 = root / "runs/r3"
    catalog = root / "runs/s1v7/data/casmi26-quantized-np-library/out"
    meta = pl.read_parquet(catalog / "meta.parquet")
    masses = np.load(catalog / "mono_mass.npy")
    if len(masses) != meta.height or not np.isfinite(masses).all():
        raise ValueError("Catalogue mass file differs from its metadata")
    catalog_mass = dict(zip(meta["ik14"], map(float, masses), strict=True))
    sorted_masses = np.sort(masses)
    evaluation = pl.read_parquet(r3 / "r3_manifest.parquet").filter(pl.col("cohort") == "R3DEV").select("key")
    maps = (pl.scan_parquet(sorted(r3.glob("panels/p*/groups_train*.parquet"))).join(evaluation.lazy(), on="key", how="semi")
            .select("key", "rows").collect())
    if maps.height != evaluation.height or maps["key"].n_unique() != maps.height:
        raise ValueError("Reference cohort does not map to unique acquisitions")
    ids = sorted({row for ords in maps["rows"] for row in ords})
    raw = pl.scan_parquet(train, row_index_name="row_id").filter(pl.col("row_id").is_in(ids)).select(
        "row_id", "normalized_smiles", "precursor_mz", "instrument_type", "adduct").collect()
    acquired = dict(zip(raw["row_id"], raw.to_dicts(), strict=True))
    external = {item["reference"]["metric_key"]: item["case"]["case"] for item in series["cases"]}
    changed = []
    population = 0
    candidate_count = lambda bounds: int(np.searchsorted(sorted_masses, bounds[1], side="right") -
                                          np.searchsorted(sorted_masses, bounds[0], side="left"))
    for key, sample in maps.iter_rows():
        rows = [acquired[i] for i in sample]
        normal, broad, flagged = measurement_window(rows)
        population += 1
        if not flagged:
            continue
        truth_mass = catalog_mass.get(key)
        rdkit_mass = rdMolDescriptors.CalcExactMolWt(Chem.MolFromSmiles(rows[0]["normalized_smiles"]))
        before, after = candidate_count(normal), candidate_count(broad)
        changed.append({
            "case": external.get(key), "base_interval_da": list(normal), "integer_interval_da": list(broad),
            "acquisitions": len(rows), "reference_in_catalogue": truth_mass is not None,
            "reference_exact_mass": rdkit_mass,
            "catalogue_structure_within_base": contains(normal, truth_mass),
            "catalogue_structure_within_integer_window": contains(broad, truth_mass),
            "catalogue_candidates_base": before, "catalogue_candidates_integer_window": after,
        })
    return {
        "cohort": "R3DEV", "evaluation_identities": population,
        "flagged_identities": len(changed),
        "catalogue_mass_hits_base_for_flagged": sum(row["catalogue_structure_within_base"] for row in changed),
        "catalogue_mass_hits_broader_for_flagged": sum(row["catalogue_structure_within_integer_window"] for row in changed),
        "new_catalogue_mass_hits_excluding_c3_06": sum(
            row["case"] != "C3-06" and row["catalogue_structure_within_integer_window"] and not row["catalogue_structure_within_base"]
            for row in changed),
        "candidate_ranks_measured": False, "class3_source_exclusion_replayed": False,
        "cases": changed, "catalogue_manifest_sha256": digest(catalog / "quantized_np_manifest.json"),
        "elapsed_seconds": round(time.monotonic() - started, 3),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", required=True, type=Path)
    parser.add_argument("--train", required=True, type=Path)
    parser.add_argument("--series", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    result = audit(args.root, args.train, json.loads(args.series.read_text()))
    args.output.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    print(json.dumps({key: value for key, value in result.items() if key != "cases"}))


if __name__ == "__main__":
    main()
