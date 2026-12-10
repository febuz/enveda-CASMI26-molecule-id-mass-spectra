"""Reproduce the 45 anonymized paper cases from existing node2 DEV artifacts."""

import argparse
from collections import Counter
import hashlib
import json
import math
from pathlib import Path
import sys

import polars as pl
from rdkit import Chem, rdBase
from rdkit.Chem import rdMolDescriptors


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "experiments" / "campaign_20261117"))
from numeric_contract import ELECTRON, adduct, identity


SEED = "casmi26-paper-r3dev-cases-20261208"
TRAIN_SHA = "9423f90ec08b941a9646b535bf0606183e86ff0c5a297978f5a70693d41bcd98"
CLASS_NAMES = ("class1", "class2", "class3")
STAGES = {"mass": "mass_error_ppm", "e5": "_e5", "e0": "baseline", "e1u": "s_E1U"}
EVIDENCE_COLUMNS = ("dmax", "emax", "fp_mlp", "v2_int12w")


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def choose_cases(universe):
    used = set()
    chosen = []
    for kind in CLASS_NAMES:
        eligible = universe.filter(pl.col("cls") == kind).to_dicts()
        eligible.sort(key=lambda row: (
            hashlib.sha256(f"{SEED}|{row['key']}".encode()).hexdigest(), row["gid"]
        ))
        count = 0
        for row in eligible:
            if row["key"] in used:
                continue
            used.add(row["key"])
            count += 1
            chosen.append({**row, "case": f"C{kind[-1]}-{count:02d}"})
            if count == 15:
                break
        if count != 15:
            raise ValueError(f"{kind}: fewer than 15 eligible distinct identities")
    return chosen


def number(value):
    return float(value) if value is not None and math.isfinite(value) else None


def stage_snapshot(rows, score, candidate_numbers):
    if not rows:
        return {"scored": 0, "truth_rank": None, "top": None, "truth": None, "margin": None}
    if any(number(row[score]) is None for row in rows):
        raise ValueError(f"Missing values in mandatory replay score {score}")
    ascending = score == "mass_error_ppm"
    ordered = sorted(rows, key=lambda row: (
        row[score] if ascending else -row[score], row["cand_key"]
    ))

    def evidence(row):
        return {
            "candidate": candidate_numbers[row["cand_key"]],
            "is_reference": bool(row["label"]),
            "score": float(row[score]),
            "abs_error_ppm": number(row["mass_error_ppm"]),
            **{name: number(row[name]) for name in EVIDENCE_COLUMNS},
        }

    truth_rank, truth = next(((rank, evidence(row)) for rank, row in enumerate(ordered, 1)
                              if row["label"]), (None, None))
    margin = abs(ordered[0][score] - ordered[1][score]) if len(ordered) > 1 else None
    return {
        "scored": len(ordered), "truth_rank": truth_rank, "top": evidence(ordered[0]),
        "truth": truth, "margin": margin,
    }


def acquisition_summary(rows):
    errors = []
    keys = set()
    for row in rows:
        identified = identity(row["normalized_smiles"])
        if identified:
            keys.add(identified[0])
        mol = Chem.MolFromSmiles(row["normalized_smiles"]) if identified else None
        ion = adduct(row["adduct"])
        measured = number(row["precursor_mz"])
        if mol is None or ion is None or measured is None or measured <= 0:
            continue
        if len(Chem.GetMolFrags(mol)) != 1 or Chem.GetFormalCharge(mol) != 0:
            continue
        if any(atom.GetIsotope() or atom.GetNumRadicalElectrons() for atom in mol.GetAtoms()):
            continue
        multiplier, delta, charge = ion
        theory = (multiplier * rdMolDescriptors.CalcExactMolWt(mol) + delta - charge * ELECTRON) / abs(charge)
        if math.isfinite(theory) and theory > 0:
            errors.append(1e6 * (measured / theory - 1))
    if len(keys) != 1:
        raise ValueError("A case does not map to a single canonical reference identity")
    return next(iter(keys)), {
        "acquisitions": len(rows),
        "adduct_counts": dict(sorted(Counter(row["adduct"] or "unknown" for row in rows).items())),
        "instrument_counts": dict(sorted(Counter(row["instrument_type"] or "unknown" for row in rows).items())),
        "precursor_residuals_ppm": errors,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--joint", type=Path, required=True)
    parser.add_argument("--r3", type=Path, required=True)
    parser.add_argument("--train", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if rdBase.rdkitVersion != "2026.03.3" or digest(args.train) != TRAIN_SHA:
        raise ValueError("The reference train snapshot and RDKit must match the physical identity policy")

    e5 = args.joint / "e5full"
    universe_paths = sorted(e5.glob("r3_p??_universe.parquet"))
    panel_paths = sorted(e5.glob("r3_p??.parquet"))
    e1_path = args.joint / "e_arms" / "r3dev_scores_E1U.parquet"
    report_path = args.joint / "e_arms" / "e_arms_report_E1U.json"
    universe = pl.scan_parquet(universe_paths).filter(
        (pl.col("cohort") == "R3DEV") & (pl.col("cond") == "clean")
    ).select("gid", "key", "cls", "mid", "catv").collect().unique()
    if universe["gid"].n_unique() != universe.height:
        raise ValueError("Duplicate group identity in the declared R3DEV universe")
    selected = choose_cases(universe)
    gids = [row["gid"] for row in selected]
    mids = [row["mid"] for row in selected]
    panel = pl.scan_parquet(panel_paths).filter(
        pl.col("_group").is_in(gids) & (pl.col("cohort") == "R3DEV")
    ).select("_group", "cand_key", "label", *list(STAGES.values())[:-1], *EVIDENCE_COLUMNS).collect()
    ranks = pl.scan_parquet(e1_path).filter(pl.col("_group").is_in(gids)).select(
        "_group", "cand_key", "s_E1U"
    ).collect()
    pair = ["_group", "cand_key"]
    if ranks.join(panel.select(pair), on=pair, how="anti").height:
        raise ValueError("Stored meta-ranker includes keys outside the replay pool")
    panel = panel.join(ranks, on=pair, how="left", validate="1:1")
    if panel["s_E1U"].null_count():
        raise ValueError("Stored meta-ranker does not cover the paired replay pool")
    panel_groups = {key[0]: frame.to_dicts() for key, frame in panel.group_by("_group")}

    group_paths = sorted(args.r3.glob("panels/p*/groups_train*.parquet"))
    group_rows = pl.scan_parquet(group_paths).filter(pl.col("mid").is_in(mids)).select(
        "mid", "rows"
    ).collect()
    if group_rows.height != len(selected) or group_rows["mid"].n_unique() != len(selected):
        raise ValueError("Expected one raw-acquisition map per distinct teaching example")
    rowmap = dict(group_rows.iter_rows())
    source_rows = sorted({row for ids in rowmap.values() for row in ids})
    train = pl.scan_parquet(args.train, row_index_name="source_row").filter(
        pl.col("source_row").is_in(source_rows)
    ).select("source_row", "normalized_smiles", "adduct", "instrument_type", "precursor_mz").collect()
    train_by_row = {row["source_row"]: row for row in train.to_dicts()}

    raw_paths = sorted(args.r3.glob("panels/p*/panels/*.parquet"))
    raw = pl.scan_parquet(raw_paths).filter(
        pl.col("mid").is_in(mids) & (pl.col("cond") == "clean")
    ).select("mid", "cls", "cand_key", "expansion", "pubchem", "coconut", "t2").collect()
    raw_groups = {(mid, kind): frame.to_dicts() for (mid, kind), frame in raw.group_by("mid", "cls")}
    cases = []
    identities = set()
    for case in selected:
        truth, acquisitions = acquisition_summary([train_by_row[row] for row in rowmap[case["mid"]]])
        if truth in identities:
            raise ValueError("A metric alias repeats a selected identity")
        identities.add(truth)
        before = raw_groups.get((case["mid"], case["cls"]), [])
        before_keys = {row["cand_key"] for row in before}
        recovered = [row for row in before if row["cand_key"] == truth]
        after = panel_groups.get(case["gid"], [])
        after_keys = {row["cand_key"] for row in after}
        if not after_keys <= before_keys or any(row["label"] != (row["cand_key"] == truth) for row in after):
            raise ValueError("A case does not reconcile to raw-panel membership and metric labels")
        numbers = {key: i for i, key in enumerate(sorted(after_keys), 1)}
        cases.append({
            "case": case["case"],
            "class": case["cls"],
            "catalogue_variant": case["catv"],
            "original_panel_candidates": len(before_keys),
            "original_panel_hit": bool(recovered),
            "original_reference_tags": sorted({
                tag for row in recovered for tag, present in (
                    ("expansion", row["expansion"]), ("pubchem", row["pubchem"]),
                    ("coconut", row["coconut"]), ("t2", row["t2"]),
                    ("catalogue", not (row["expansion"] or row["pubchem"])),
                ) if present
            }),
            "replay_pool_candidates": len(after),
            "replay_pool_hit": truth in after_keys,
            "acquisition_summary": acquisitions,
            "stages": {name: stage_snapshot(after, score, numbers) for name, score in STAGES.items()},
        })

    source_sets = {
        "universe": (e5, universe_paths),
        "prepared": (e5, panel_paths),
        "stored_ranker": (args.joint, [e1_path, report_path, e5 / "preparation.json"]),
        "groups": (args.r3, group_paths),
        "raw_panels": (args.r3, raw_paths),
    }
    record = {
        "scope": "45 anonymized clean R3DEV views from existing labelled benchmark artifacts",
        "selection": {"seed": SEED, "universe_views": universe.height,
                      "universe_by_class": dict(Counter(universe["cls"])), "metric_identities": len(identities)},
        "train_sha256": TRAIN_SHA,
        "collector_sha256": digest(Path(__file__)),
        "numeric_contract_sha256": digest(ROOT / "experiments" / "campaign_20261117" / "numeric_contract.py"),
        "polars": pl.__version__,
        "rdkit": rdBase.rdkitVersion,
        "pandas_imported": "pandas" in sys.modules,
        "files": {name: {str(path.relative_to(root)): digest(path) for path in paths}
                  for name, (root, paths) in source_sets.items()},
        "cases": cases,
    }
    args.output.write_text(json.dumps(record, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
