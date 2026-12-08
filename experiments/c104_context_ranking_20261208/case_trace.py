"""Reconcile the pseudonymous C1-04 labels to original structures and spectra."""

import argparse
import hashlib
import json
import math
from pathlib import Path

import polars as pl
from rdkit import Chem, rdBase
from rdkit.Chem import rdMolDescriptors

from numeric_contract import ELECTRON, adduct, identity


SEED = "casmi26-paper-r3dev-cases-20261208"
KINDS = ("class1", "class2", "class3")
RAW_COLUMNS = ("dmax", "dmargin", "n_hit05", "n_hit07", "top1cnt", "emax", "library",
               "analog", "fp_mlp", "v2_int12w", "rep_weighted_evidence")


def digest(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def case_view(prepared, class_name, position):
    universe = pl.scan_parquet(sorted(prepared.glob("p??_universe.parquet")))
    eligible = universe.filter(
        (pl.col("cohort") == "R3DEV") & (pl.col("cls") == class_name)
        & (pl.col("cond") == "clean")
    ).collect().to_dicts()
    ordered = sorted(eligible, key=lambda row: (
        hashlib.sha256(f"{SEED}|{row['key']}".encode()).hexdigest(), row["gid"]
    ))
    distinct = list(dict.fromkeys(row["key"] for row in ordered))
    key = distinct[position - 1]
    return next(row for row in ordered if row["key"] == key)


def ion_summary(row, candidate_smiles):
    molecule = Chem.MolFromSmiles(candidate_smiles)
    multiplier, delta, charge = adduct(row["adduct"])
    exact_mass = rdMolDescriptors.CalcExactMolWt(molecule)
    theoretical = (multiplier * exact_mass + delta - charge * ELECTRON) / abs(charge)
    observed = row["precursor_mz"]
    return {
        "adduct": row["adduct"], "instrument": row["instrument_type"],
        "neutral_exact_mass": exact_mass, "adduct_atomic_delta": delta,
        "charge": charge, "multiplicity": multiplier, "electron_mass": ELECTRON,
        "precursor_mz": observed, "theoretical_mz": theoretical,
        "signed_ppm": 1e6 * (observed / theoretical - 1),
        "collision_energy_ev": row["collision_energy_ev"], "num_peaks": row["num_peaks"],
    }


def extract(root, train, paper):
    publication = json.loads(paper.read_text())
    case = next(row for row in publication["cases"] if row["case"] == "C1-04")
    if rdBase.rdkitVersion != publication["rdkit"] or digest(train) != publication["train_sha256"]:
        raise ValueError("The published training snapshot or RDKit version differs")
    r3 = root / "runs/r3"
    prepared = root / "runs/c1_residual_20261201/prepared"
    view = case_view(prepared, "class1", 4)
    filters = (pl.col("mid") == view["mid"]) & (pl.col("cls") == "class1") & (pl.col("cond") == "clean")
    rows = (pl.scan_parquet(sorted(r3.glob("panels/p*/panels/*.parquet"))).filter(filters).collect())
    scores = (pl.scan_parquet(sorted(prepared.glob("p??.parquet")))
              .filter(pl.col("_group") == view["gid"])
              .select("cand_key", "label", "baseline", "dmax").collect().sort("cand_key"))
    if scores.height != case["replay_pool_candidates"] or set(rows["cand_key"]) != set(scores["cand_key"]):
        raise ValueError("The stored 522 candidate identities do not reconcile")
    number = {key: i for i, key in enumerate(scores["cand_key"], 1)}
    by_key = dict(zip(rows["cand_key"], rows.to_dicts(), strict=True))
    truth = scores.filter("label")["cand_key"].item()
    if number[truth] != 350 or truth != view["key"]:
        raise ValueError("Reference identity does not reconcile to k350")
    truth_mass_error = by_key[truth]["mass_error_ppm"]
    below = rows.filter(pl.col("mass_error_ppm") < truth_mass_error).height
    ties_before = rows.filter((pl.col("mass_error_ppm") == truth_mass_error) & (pl.col("cand_key") < truth)).height
    if 1 + below + ties_before != case["stages"]["mass"]["truth_rank"]:
        raise ValueError("The original panel does not reproduce the stored mass rank")
    rowmap = (pl.scan_parquet(sorted(r3.glob("panels/p*/groups_train*.parquet")))
              .filter(pl.col("mid") == view["mid"]).select("rows").collect()["rows"].item().to_list())
    if len(set(rowmap)) != case["acquisition_summary"]["acquisitions"]:
        raise ValueError("The reference acquisition count differs")
    columns = ["normalized_smiles", "adduct", "instrument_type", "precursor_mz", "collision_energy_ev", "num_peaks"]
    indexed = (pl.scan_parquet(train, row_index_name="source_row")
               .filter(pl.col("source_row").is_in(rowmap)).select("source_row", *columns).collect())
    reference_rows = dict(zip(indexed["source_row"], indexed.to_dicts(), strict=True))
    references = [reference_rows[row] for row in rowmap]
    if any(identity(row["normalized_smiles"])[0] != truth for row in references):
        raise ValueError("Acquisitions do not support the reference metric identity")
    acquisitions = [ion_summary(row, row["normalized_smiles"]) for row in references]
    for observed, stored in zip(acquisitions, case["acquisition_summary"]["precursor_residuals_ppm"], strict=True):
        if not math.isclose(observed["signed_ppm"], stored, abs_tol=1e-8):
            raise ValueError("The signed reference mass residuals differ")

    candidates = {}
    for alias in (346, 350, 500):
        key = scores[alias - 1, "cand_key"]
        spectrum_row = by_key[key]
        smiles = spectrum_row["cand_smiles"]
        molecule = Chem.MolFromSmiles(smiles)
        metric_key = identity(smiles)[0]
        if metric_key != key:
            raise ValueError("Catalogue graph and metric key differ")
        candidates[f"k{alias}"] = {
            "smiles_catalogue": Chem.MolToSmiles(molecule, isomericSmiles=True),
            "metric_key": key, "formula": rdMolDescriptors.CalcMolFormula(molecule),
            "neutral_exact_mass": rdMolDescriptors.CalcExactMolWt(molecule),
            "stereo_centres": [state for _, state in Chem.FindMolChiralCenters(molecule, includeUnassigned=True)],
            "stored_harness_features": {name: spectrum_row[name] for name in RAW_COLUMNS},
            "source": {"coconut": bool(spectrum_row["coconut"]), "pubchem": spectrum_row["pubchem"],
                       "expansion": spectrum_row["expansion"], "t2": bool(spectrum_row["t2"])},
        }
    legacy_order = scores.sort(["baseline", "cand_key"], descending=[True, False])
    trace = [{"candidate": number[row["cand_key"]], "score": row["baseline"], "label": row["label"]}
             for row in legacy_order.head(3).to_dicts()]
    return {
        "paper_evidence_sha256": digest(paper), "train_sha256": publication["train_sha256"],
        "rdkit": rdBase.rdkitVersion, "case": case,
        "candidate_details": candidates,
        "reference_acquisitions": acquisitions,
        "reference_smiles": sorted({row["normalized_smiles"] for row in references}),
        "mass_rank_breakdown": {"strictly_lower_ppm": below, "equal_ppm_sorted_earlier": ties_before,
                                "rank": 1 + below + ties_before},
        "recovered_baseline_top3": trace,
        "recovered_baseline_agrees_on_top2": all(
            t["candidate"] == case["stages"]["e0"][role]["candidate"]
            and math.isclose(t["score"], case["stages"]["e0"][role]["score"], abs_tol=1e-7)
            for t, role in zip(trace, ("top", "truth"))
        ),
        "mass_rmse_ppm": math.sqrt(sum(row["signed_ppm"]**2 for row in acquisitions) / len(acquisitions)),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--train", type=Path, required=True)
    parser.add_argument("--paper", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    evidence = extract(args.root, args.train, args.paper)
    args.output.write_text(json.dumps(evidence, indent=2, allow_nan=False) + "\n")
    print("C1-04 identities, candidate numbers and two signed residuals verified.")


if __name__ == "__main__":
    main()
