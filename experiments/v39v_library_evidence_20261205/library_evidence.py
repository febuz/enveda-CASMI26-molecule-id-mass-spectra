"""Retrieve external spectral evidence, then apply a frozen identity-aware policy.

Each source is searched independently. Scores are maximum matched-peak cosine
per query spectrum and metric identity. Replicate library entries never count
as independent query support. Thresholds are frozen before execution.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import importlib.util
import json
import time
from collections import Counter
from pathlib import Path

import numpy as np
import rdkit

from competition_safe_inference import prepare_queries
from library_helpers import _ext_peaks, _mcos, load_extlib
from numeric_contract import neutral_mass
from polars_catalogue_inference import official_key

MASSBANK_SHA = "6ebb46b32ddd344d988c3bdb90e7160d4ce46e6d0b900a1217607aa2234c9477"
POLICY = {
    "ppm": 10.0,
    "minimum_mass_tolerance": 0.003,
    "fragment_tolerance": 0.01,
    "minimum_matched_peaks": 6,
    "top1_cosine": 0.85,
    "top1_margin": 0.03,
    "support_cosine": 0.75,
    "tail_cosine": 0.78,
    "maximum_tail_insertions": 2,
    "tail_insert_rank": 5,
}


def sha256(path):
    with Path(path).open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def write_json(path, value):
    Path(path).write_text(json.dumps(value, indent=2, allow_nan=False) + "\n")


def retrieve_evidence(test, massbank, gnps, out):
    started = time.monotonic()
    massbank_file = next(massbank.rglob("spectra.parquet"))
    assert sha256(massbank_file) == MASSBANK_SHA, "MassBank pinned input hash changed"
    query, repairs = prepare_queries(test)
    groups = query.partition_by("molecule_id", maintain_order=True)
    prepared = {}
    for group in groups:
        spectra = group.to_dicts()
        masses = [neutral_mass(s["precursor_mz"], s["adduct"]) for s in spectra]
        masses = [m for m in masses if np.isfinite(m) and m > 0]
        assert masses, f"No neutral mass for {group['molecule_id'][0]}"
        clean = []
        for spectrum in spectra:
            mz, weights = _ext_peaks(spectrum["ms2_mzs"], spectrum["ms2_normalized_intensities"], spectrum["precursor_mz"])
            clean.append((str(spectrum["ionization_mode"]).lower().startswith("pos"), mz, weights))
        prepared[group["molecule_id"][0]] = (float(np.median(masses)), clean)

    matches = {mid: {} for mid in prepared}
    inventory = {}
    key_cache = {}
    for source, mb, gn in (("massbank", massbank, None), ("gnps", None, gnps)):
        library = load_extlib(mb, gn)
        inventory[source] = {"loaded_spectra": library["n"], "raw_unique_smiles": len(set(library["smiles"])), **library["sources"]}
        print(json.dumps({"stage": "external_source_loaded", "source": source, **inventory[source]}), flush=True)
        for mid, (mass, spectra) in prepared.items():
            tolerance = max(POLICY["minimum_mass_tolerance"], abs(mass) * POLICY["ppm"] * 1e-6)
            lo, hi = np.searchsorted(library["mass"], [mass - tolerance, mass + tolerance])
            hi = np.searchsorted(library["mass"], mass + tolerance, side="right")
            hits = matches[mid]
            for index in range(int(lo), int(hi)):
                supported = {}
                peaks = 0
                for query_index, (positive, mz, weights) in enumerate(spectra):
                    if positive != bool(library["pos"][index]):
                        continue
                    cosine, count = _mcos(mz, weights, library["mz"][index], library["w"][index], POLICY["fragment_tolerance"])
                    if count >= POLICY["minimum_matched_peaks"] and cosine >= POLICY["support_cosine"]:
                        supported[str(query_index)] = float(cosine)
                        peaks = max(peaks, count)
                if not supported:
                    continue
                smiles = library["smiles"][index]
                if smiles not in key_cache:
                    key_cache[smiles] = official_key(smiles)
                key = key_cache[smiles]
                if key is None:
                    continue
                hit = hits.setdefault(key, {"key": key, "smiles": smiles, "queries": {}, "sources": {}, "matched_peaks": 0})
                for query_index, cosine in supported.items():
                    hit["queries"][query_index] = max(hit["queries"].get(query_index, 0.0), cosine)
                hit["sources"][source] = max(hit["sources"].get(source, 0.0), max(supported.values()))
                hit["matched_peaks"] = max(hit["matched_peaks"], peaks)
        del library
    result = {}
    for mid, by_identity in matches.items():
        hits = list(by_identity.values())
        for hit in hits:
            hit["cosine"] = max(hit["queries"].values())
            hit["supporting_queries"] = len(hit["queries"])
        result[mid] = sorted(hits, key=lambda hit: (-hit["cosine"], -hit["supporting_queries"], hit["key"]))
    audit = {"policy": POLICY, "inputs": inventory, "test_sha256": sha256(test), "query_molecules": len(prepared), "input_repairs": repairs,
             "molecules_with_external_hits": sum(bool(hits) for hits in result.values()), "candidate_identities": sum(map(len, result.values())),
             "seconds": time.monotonic() - started, "rdkit_version": rdkit.__version__, "labelled_quality_metrics": None}
    write_json(out / "external_evidence.json", result)
    write_json(out / "external_retrieval_audit.json", audit)
    print(json.dumps({"stage": "external_retrieval_complete", **audit}), flush=True)


def fuse_list(baseline, evidence, locked):
    selected = list(baseline)
    baseline_keys = [official_key(smiles) for smiles in baseline]
    keys = list(baseline_keys)
    events = []
    if not evidence or locked:
        return selected, events
    best = evidence[0]
    runner_score = evidence[1]["cosine"] if len(evidence) > 1 else 0.0
    if best["cosine"] >= POLICY["top1_cosine"] and best["cosine"] - runner_score >= POLICY["top1_margin"]:
        if best["key"] != keys[0]:
            if best["key"] in keys:
                position = keys.index(best["key"])
                selected.pop(position)
                keys.pop(position)
            selected.insert(0, best["smiles"])
            keys.insert(0, best["key"])
            events.append({"action": "top1", "key": best["key"], "cosine": best["cosine"], "margin": best["cosine"] - runner_score})
    inserted = 0
    for hit in evidence:
        support = hit["supporting_queries"] >= 2 or len(hit["sources"]) >= 2
        if hit["key"] in keys or hit["cosine"] < POLICY["tail_cosine"] or not support:
            continue
        position = min(POLICY["tail_insert_rank"] - 1 + inserted, len(selected))
        selected.insert(position, hit["smiles"])
        keys.insert(position, hit["key"])
        events.append({"action": "tail_insert", "key": hit["key"], "cosine": hit["cosine"], "rank": position + 1})
        inserted += 1
        if inserted >= POLICY["maximum_tail_insertions"]:
            break
    return selected[:25], events


def apply_evidence(out):
    started = time.monotonic()
    evidence = json.loads((out / "external_evidence.json").read_text())
    details = [json.loads(line) for line in (out / "molecule_detail.jsonl").read_text().splitlines()]
    with (out / "submission.csv").open(newline="") as handle:
        rows = list(csv.DictReader(handle))
    assert {row["molecule_id"] for row in rows} == set(evidence)
    by_id = {item["molecule_id"]: item for item in details}
    assert len(by_id) == len(rows) == len(details)
    (out / "baseline_submission.csv").write_bytes((out / "submission.csv").read_bytes())
    (out / "baseline_molecule_detail.jsonl").write_bytes((out / "molecule_detail.jsonl").read_bytes())
    original_audit = json.loads((out / "submission_audit.json").read_text())
    write_json(out / "baseline_submission_audit.json", original_audit)
    counters = Counter()
    stacks = []
    for row in rows:
        mid = row["molecule_id"]
        detail = by_id[mid]
        baseline = row["smiles"].split(";")
        assert detail["smiles"] == baseline
        baseline_keys = [official_key(smiles) for smiles in baseline]
        assert baseline_keys == detail["keys"]
        stage = {"molecule_id": mid, "baseline_keys": baseline_keys, "library_lock": detail["library_lock"]}
        for source in ("massbank", "gnps"):
            source_hits = []
            for hit in evidence[mid]:
                if source in hit["sources"]:
                    single = {**hit, "cosine": hit["sources"][source], "sources": {source: hit["sources"][source]}, "supporting_queries": 1}
                    source_hits.append(single)
            source_hits.sort(key=lambda hit: (-hit["cosine"], hit["key"]))
            single_list, _ = fuse_list(baseline, source_hits, detail["library_lock"])
            stage[source + "_only_keys"] = [official_key(smiles) for smiles in single_list]
        final, events = fuse_list(baseline, evidence[mid], detail["library_lock"])
        keys = [official_key(smiles) for smiles in final]
        assert 1 <= len(keys) <= 25 and None not in keys and len(set(keys)) == len(keys)
        stage.update(final_keys=keys, events=events, external_identity_count=len(evidence[mid]))
        stacks.append(stage)
        counters["top1_changed"] += int(keys[0] != baseline_keys[0])
        counters["top25_changed"] += int(keys != baseline_keys)
        counters["new_top25_identities"] += len(set(keys) - set(baseline_keys))
        counters["locked_molecules"] += int(detail["library_lock"])
        row["smiles"] = ";".join(final)
        detail.update(smiles=final, keys=keys, external_events=events)
    with (out / "submission.csv").open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=["molecule_id", "smiles"])
        writer.writeheader()
        writer.writerows(rows)
    (out / "molecule_detail.jsonl").write_text("".join(json.dumps(by_id[row["molecule_id"]]) + "\n" for row in rows))
    (out / "fusion_stages.jsonl").write_text("".join(json.dumps(stage) + "\n" for stage in stacks))
    retrieval = json.loads((out / "external_retrieval_audit.json").read_text())
    audit = {**original_audit, "candidate": "V39v-V39s-ExternalEvidence", "external_fusion": dict(counters), "external_retrieval": retrieval,
             "baseline_submission_sha256": sha256(out / "baseline_submission.csv"), "submission_sha256": sha256(out / "submission.csv"),
             "seconds": original_audit["seconds"] + retrieval["seconds"] + time.monotonic() - started}
    write_json(out / "submission_audit.json", audit)
    print(json.dumps({"stage": "done", **audit, "t": audit["seconds"]}), flush=True)


def run_evidence():
    assert rdkit.__version__ == "2026.03.3", rdkit.__version__
    assert importlib.util.find_spec("pandas") is None
    parser = argparse.ArgumentParser()
    parser.add_argument("--phase", choices=["retrieve", "fuse"], required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--test", type=Path)
    parser.add_argument("--massbank", type=Path)
    parser.add_argument("--gnps", type=Path)
    args = parser.parse_args()
    if args.phase == "retrieve":
        retrieve_evidence(args.test, args.massbank, args.gnps, args.out)
    else:
        apply_evidence(args.out)


if __name__ == "__main__":
    run_evidence()
