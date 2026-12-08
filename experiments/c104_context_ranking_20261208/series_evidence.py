"""Recover source evidence and the recorded stages for five teaching cases."""

import argparse
import json
import math
from pathlib import Path

import numpy as np
import polars as pl
from rdkit import Chem
from rdkit.Chem import rdMolDescriptors

from case_trace import digest, ion_summary
from collect_cases import choose_cases
from numeric_contract import identity, spectral_matrix
from replay_e5 import replay


CASES = ("C1-04", "C1-03", "C2-02", "C3-12", "C3-06")
CHEMISTRY = {
    "aromatische ring": "a1aaaaa1",
    "fenol": "c[OX2H]",
    "amide": "[CX3](=O)[NX3]",
    "carboxylzuur of carboxylaat": "[CX3](=O)[OX2H1,O-]",
    "suikerring met O-koppeling": (
        "[O;r6]1[C;X4]([OX2;!R][#6])[C;X4]([OX2H])[C;X4]([OX2H])[C;X4][C;X4]1"
    ),
    "lange acylketen": "[C;!R]-[C;!R]-[C;!R]-[C;!R]-[C;!R]-[C;!R]-[CX3](=O)O",
}
KINGDOM = {"plant": "Plant", "fungi": "Schimmel", "bacteria": "Bacterie", "animal": "Dier"}
PEAKS = ("ms2_mzs", "ms2_normalized_intensities", "precursor_mz")
META = ("normalized_smiles", "inchikey14", "molecular_formula", "ingest_lib", "adduct",
        "instrument_type", "ionization_mode", "collision_energy_ev", "num_peaks")
FEATURES = ("mass_error_ppm", "dmax", "dmargin", "n_hit05", "n_hit07", "top1cnt", "emax",
            "library", "analog", "fp_mlp", "v2_int12w", "v2_precision", "v2_loghyp",
            "rep_weighted_evidence", "rep_hit_fraction", "hbd", "hba", "logp", "tpsa", "rings")


def catalog_index(root):
    catalog = root / "runs/s1v7/data/casmi26-quantized-np-library/out"
    meta = pl.read_parquet(catalog / "meta.parquet")
    masks = np.load(catalog / "kingdom_mask.npy")
    shards = {label: set(map(int, np.load(catalog / f"shard_{part}.npy"))) for part, label in KINGDOM.items()}
    if len(masks) != meta.height or meta["ik14"].n_unique() != meta.height:
        raise ValueError("Invalid catalogue taxonomy index")
    return catalog, dict(zip(meta["ik14"], range(meta.height), strict=True)), masks, shards


def graph_evidence(smiles, info):
    catalog, keys, masks, shards = info
    mol = Chem.MolFromSmiles(smiles)
    if mol is None:
        raise ValueError(f"Invalid panel structure {smiles!r}")
    key = identity(smiles)[0]
    index = keys.get(key)
    categories = [name for name, rows in shards.items() if index in rows]
    return {
        "smiles": Chem.MolToSmiles(mol, isomericSmiles=True), "metric_key": key,
        "formula": rdMolDescriptors.CalcMolFormula(mol),
        "neutral_exact_mass": rdMolDescriptors.CalcExactMolWt(mol),
        "catalogue_row": index, "kingdom_mask": int(masks[index]) if index is not None else None,
        "catalogue_categories": categories,
        "graph_tags": [tag for tag, smarts in CHEMISTRY.items() if mol.HasSubstructMatch(Chem.MolFromSmarts(smarts))],
    }


def query_rows(train, r3, mids):
    maps = (pl.scan_parquet(sorted(r3.glob("panels/p*/groups_train*.parquet"))).filter(pl.col("mid").is_in(mids))
            .select("mid", "rows").collect())
    if maps.height != len(mids):
        raise ValueError("Acquisition map is missing or ambiguous")
    rowmap = dict(maps.iter_rows())
    ordinals = sorted({row for ords in rowmap.values() for row in ords})
    fetched = (pl.scan_parquet(train, row_index_name="row_id").filter(pl.col("row_id").is_in(ordinals))
               .select("row_id", *META, *PEAKS).collect())
    by_id = dict(zip(fetched["row_id"], fetched.to_dicts(), strict=True))
    return {mid: [by_id[i] for i in ids] for mid, ids in rowmap.items()}


def reference_library(train, r3, candidates):
    formulas = sorted({c["formula"] for c in candidates})
    needed = {c["metric_key"] for c in candidates}
    qlib = (pl.read_parquet(r3 / "r3_manifest.parquet", columns=["key", "query_lib"])
            .rename({"key": "inchikey14", "query_lib": "ingest_lib"}))
    refs = (pl.scan_parquet(train, row_index_name="row_id")
            .filter(pl.col("inchikey14").is_in(sorted(needed)) | pl.col("molecular_formula").is_in(formulas))
            .select("row_id", *META)
            .join(qlib.lazy(), on=["inchikey14", "ingest_lib"], how="anti").collect())
    ce = pl.col("collision_energy_ev").list.mean().cast(pl.Float64, strict=False)
    priority = (pl.when(pl.col("ingest_lib") == "enveda-np-examples").then(0)
                .when(pl.col("ingest_lib") == "enveda-180").then(1)
                .when(pl.col("ingest_lib") == "pluskal_ms2").then(2).otherwise(3))
    refs = (refs.with_columns(priority.alias("priority"), (ce.fill_null(30) - 30).abs().alias("distance"),
                              pl.col("ionization_mode").str.to_lowercase())
            .sort(["priority", "distance", "row_id"])
            .group_by(["inchikey14", "ionization_mode"], maintain_order=True).head(3).sort("row_id"))
    keyed = []
    for row in refs.to_dicts():
        result = identity(row["normalized_smiles"])
        if result is not None and result[0] in needed:
            keyed.append({**row, "metric_key": result[0]})
    if not keyed:
        return {}
    ids = [row["row_id"] for row in keyed]
    read = (pl.scan_parquet(train, row_index_name="row_id").filter(pl.col("row_id").is_in(ids))
            .select("row_id", *PEAKS).collect())
    peaks = dict(zip(read["row_id"], read.to_dicts(), strict=True))
    result = {}
    for row in keyed:
        packed = {**row, **peaks[row["row_id"]]}
        result.setdefault(row["metric_key"], []).append(packed)
    return result


def direct_witnesses(candidate, queries, refs, hidden):
    if hidden:
        return []
    expected = candidate["raw_features"]["dmax"]
    if expected is None or expected <= 0 or not refs:
        return []
    q = spectral_matrix(tuple(r[field] for field in PEAKS) for r in queries)
    m = spectral_matrix(tuple(r[field] for field in PEAKS) for r in refs)
    scores = (q @ m.T).toarray()
    found = []
    for i, row in enumerate(queries):
        for j, (reference, score) in enumerate(zip(refs, scores[i], strict=True)):
            if (str(row["ionization_mode"]).lower() == reference["ionization_mode"]
                    and abs(float(score) - expected) < 2e-6 and np.max(scores[i, :j], initial=0) <= expected + 2e-6):
                found.append({
                    "acquisition": i + 1, "reference_row": int(reference["row_id"]),
                    "library": reference["ingest_lib"], "adduct": reference["adduct"],
                    "instrument": reference["instrument_type"], "score_recalculated": float(score),
                    "stored_dmax": expected, "criterion": "same identity, polarity, and reproduced stored dmax",
                })
    return found


def prepare_case(case, view, prepared, r3, queries, catalog):
    scores = (pl.scan_parquet(sorted(prepared.glob("p??.parquet"))).filter(pl.col("_group") == view["gid"])
              .select("cand_key", "label").collect().sort("cand_key"))
    raw = (pl.scan_parquet(sorted(r3.glob("panels/p*/panels/*.parquet"))).filter(
        (pl.col("mid") == view["mid"]) & (pl.col("cls") == view["cls"]) &
        (pl.col("cond") == "clean") & (pl.col("catv") == view["catv"])
    ).collect().unique("cand_key"))
    if scores.height != case["replay_pool_candidates"] or raw.height != case["original_panel_candidates"]:
        raise ValueError(f"{case['case']}: panel counts diverge from the published case")
    raw_by_key = dict(zip(raw["cand_key"], raw.to_dicts(), strict=True))
    aliases = {key: f"k{i}" for i, key in enumerate(scores["cand_key"], 1)}
    anchors = {f"k{row['candidate']}" for stage in case["stages"].values() for row in (stage["top"], stage["truth"]) if row}
    details = {}
    for key, alias in aliases.items():
        if alias in anchors:
            row = raw_by_key[key]
            graph = graph_evidence(row["cand_smiles"], catalog)
            if graph["metric_key"] != key:
                raise ValueError(f"{case['case']}: a candidate changed metric identity")
            details[alias] = {**graph, "raw_features": {name: row[name] for name in FEATURES},
                              "catalogue_coconut": bool(row["coconut"]), "pubchem": bool(row["pubchem"]),
                              "pubchem_rank": row["pc_rank"], "expansion": bool(row["expansion"]),
                              "t2_tag": row["t2"], "parent_key": row["parent_key"]}
    ref = graph_evidence(queries[0]["normalized_smiles"], catalog)
    legacy_truth = scores.filter("label")["cand_key"].to_list()
    if (legacy_truth != [ref["metric_key"]] if legacy_truth else case["replay_pool_hit"]):
        raise ValueError("Stored labels differ from the original acquisitions")
    origins = []
    for query in queries:
        ion = ion_summary(query, query["normalized_smiles"])
        origins.append({**ion, "library": query["ingest_lib"], "source_row": query["row_id"]})
    return {"case": case, "view": view, "truth_metric_key": ref["metric_key"], "reference": ref,
            "reference_alias": aliases.get(ref["metric_key"]), "candidate_details": details,
            "acquisitions": origins, "truth_in_original_panel": ref["metric_key"] in raw_by_key}


def make(root, train, fpnet, old_case):
    import time
    from rdkit import rdBase

    start = time.monotonic()
    evidence = json.loads(old_case.read_text())
    if digest(train) != evidence["train_sha256"] or rdBase.rdkitVersion != evidence["rdkit"]:
        raise ValueError("Reference training snapshot or molecular identity method differs")
    r3 = root / "runs/r3"
    saved = root / "runs/c1_residual_20261201/prepared"
    universe = pl.scan_parquet(sorted(saved.glob("p??_universe.parquet"))).filter(
        (pl.col("cohort") == "R3DEV") & (pl.col("cond") == "clean")
    ).collect()
    views = {row["case"]: row for row in choose_cases(universe) if row["case"] in CASES}
    queries = query_rows(train, r3, [row["mid"] for row in views.values()])
    original = {row["case"]: row for row in evidence["cases"]}
    catalog = catalog_index(root)
    cases = [prepare_case(original[name], views[name], saved, r3, queries[views[name]["mid"]], catalog)
             for name in CASES]
    reference = reference_library(train, r3, [c for case in cases for c in case["candidate_details"].values()])
    for trace in cases:
        tag = trace["case"]["case"]
        current_queries = queries[trace["view"]["mid"]]
        for c in trace["candidate_details"].values():
            refs = reference.get(c["metric_key"], [])
            hidden = trace["case"]["class"] != "class1" and c["metric_key"] == trace["truth_metric_key"]
            c["library_witnesses"] = direct_witnesses(c, current_queries, refs, hidden)
            c["same_identity_reference_rows_before_class_mask"] = len(refs)
            c["exact_reference_masked_for_class"] = hidden
        trace["train_sha256"] = evidence["train_sha256"]
        result = replay(root, train, fpnet, trace)
        trace["recomputed_e5_e0"] = result
        del trace["view"]
        print("Verified", tag, result["pool_size"], result["truth_ranks"], flush=True)
    catalog_dir = catalog[0]
    source_files = [catalog_dir / "meta.parquet", catalog_dir / "kingdom_mask.npy"] + [
        catalog_dir / f"shard_{name}.npy" for name in KINGDOM
    ]
    return {"originating_case_receipt_sha256": digest(old_case), "train_sha256": evidence["train_sha256"],
            "catalogue_sources_sha256": {p.name: digest(p) for p in source_files}, "cases": cases,
            "elapsed_seconds": round(time.monotonic() - start, 2)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", required=True, type=Path)
    parser.add_argument("--train", required=True, type=Path)
    parser.add_argument("--fpnet", required=True, type=Path)
    parser.add_argument("--case-evidence", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    evidence = make(args.root, args.train, args.fpnet, args.case_evidence)
    args.output.write_text(json.dumps(evidence, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
