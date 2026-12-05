"""Issue #11, step 1: freeze a group-level manifest from the existing validation manifest.

CPU only, pyarrow only (no pandas), small evidence. The input is the 28 kB
``validation_manifest.parquet`` from the private dataset
``develuse/casmi26-ensemble-assets``; its SHA-256 is pinned below.

Identity is the metric key ``truth_key`` (RDKit 2026.03.3, stereo removed before
tautomer canonicalization, InChIKey14), as produced by ``make_validation.py``.
The raw ``inchikey14`` is carried alongside, because the two differ for some
identities: an exclusion list built from either column alone would miss them.

What this script does not do: it does not prove the instrument type. The manifest
has no instrument column; ``row_id`` indexes the official ``train.parquet`` (3 GB),
which stays off the laptop. See ``verify_train_rows.py`` for the remote check.

Usage: python3 freeze_manifest.py --parquet PATH --out DIR
"""
from __future__ import annotations

import argparse
import collections
import csv
import datetime as dt
import hashlib
import json
from pathlib import Path

EXPECTED_SHA256 = "178ac4383d636dafc1b63ae2b16cab66bceed3b5fb456d884ef6a30202917798"
REQUIRED = ["ingest_lib", "normalized_smiles", "inchikey14", "molecular_formula", "ionization_mode",
            "adduct", "precursor_mz", "row_id", "cohort", "molecule_id", "truth_key", "split"]
EXPECTED_IDENTITIES = {(("np", "dev")): 46, ("np", "holdout"): 34, ("synthetic", "dev"): 39, ("synthetic", "holdout"): 37}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--parquet", required=True, type=Path)
    ap.add_argument("--out", required=True, type=Path)
    a = ap.parse_args()
    import pyarrow.parquet as pq

    out = a.out
    out.mkdir(parents=True, exist_ok=True)
    digest = hashlib.sha256(a.parquet.read_bytes()).hexdigest()
    table = pq.read_table(a.parquet)
    cols = table.schema.names
    rows = table.to_pylist()
    checks = {}

    def check(name: str, ok: bool, detail=None) -> None:
        checks[name] = {"pass": bool(ok), **({"detail": detail} if detail is not None else {})}

    check("source_sha256_matches_issue", digest == EXPECTED_SHA256, digest)
    check("required_columns_present", all(c in cols for c in REQUIRED), [c for c in REQUIRED if c not in cols])
    check("rows_414", len(rows) == 414, len(rows))
    check("row_id_unique", len({r["row_id"] for r in rows}) == len(rows))
    check("row_id_nonnegative_int", all(isinstance(r["row_id"], int) and r["row_id"] >= 0 for r in rows))
    check("no_empty_required_field", all(r[c] not in (None, "") for r in rows for c in REQUIRED))

    by_key = collections.defaultdict(list)
    for r in rows:
        by_key[r["truth_key"]].append(r)
    check("identity_count_156", len(by_key) == 156, len(by_key))
    one = {"split": {"dev", "holdout"}, "cohort": {"np", "synthetic"}, "ingest_lib": None}
    for field, allowed in one.items():
        bad = sorted(k for k, g in by_key.items() if len({r[field] for r in g}) != 1)
        check(f"one_{field}_per_identity", not bad, bad[:10])
    counts = collections.Counter((g[0]["cohort"], g[0]["split"]) for g in by_key.values())
    check("identity_counts_match_issue", dict(counts) == EXPECTED_IDENTITIES, {f"{c}/{s}": n for (c, s), n in sorted(counts.items())})
    raw_to_key, key_to_raw = collections.defaultdict(set), collections.defaultdict(set)
    for r in rows:
        raw_to_key[r["inchikey14"]].add(r["truth_key"])
        key_to_raw[r["truth_key"]].add(r["inchikey14"])
    check("raw_key_to_metric_key_is_one_to_one", all(len(v) == 1 for v in raw_to_key.values()))
    check("metric_key_to_raw_key_is_one_to_one", all(len(v) == 1 for v in key_to_raw.values()))
    check("split_is_hash_of_metric_key", all(
        r["split"] == ("dev" if int(hashlib.sha256(r["truth_key"].encode()).hexdigest()[:8], 16) % 2 == 0 else "holdout") for r in rows))
    differing = sorted(k for k, g in key_to_raw.items() if next(iter(g)) != k)
    check("report_only_metric_key_differs_from_raw_key", True, {"identities": len(differing), "keys": differing})
    dev, hold = {k for k, g in by_key.items() if g[0]["split"] == "dev"}, {k for k, g in by_key.items() if g[0]["split"] == "holdout"}
    check("dev_holdout_groups_disjoint", not (dev & hold))

    exclusion = sorted(set(raw_to_key) | set(key_to_raw))
    adducts = collections.Counter(r["adduct"] for r in rows)

    # group manifest: one row per identity
    with (out / "group_manifest.csv").open("w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["truth_key", "inchikey14_raw", "keys_differ", "cohort", "split", "ingest_lib", "n_rows", "row_ids",
                    "adducts", "ionization_modes"])
        for k in sorted(by_key):
            g = sorted(by_key[k], key=lambda r: r["row_id"])
            w.writerow([k, g[0]["inchikey14"], int(g[0]["inchikey14"] != k), g[0]["cohort"], g[0]["split"], g[0]["ingest_lib"], len(g),
                        ";".join(str(r["row_id"]) for r in g),
                        ";".join(sorted({r["adduct"] for r in g})), ";".join(sorted({r["ionization_mode"] for r in g}))])

    ex_path = out / "exclusion_keys.json"
    ex_path.write_text(json.dumps({"meaning": "union of the metric keys and the raw InChIKey14 of all 156 validation identities; "
                                              "every trained model must exclude all of them",
                                   "n_metric_keys": len(key_to_raw), "n_raw_keys": len(raw_to_key), "n_union": len(exclusion),
                                   "keys": exclusion}, indent=1) + "\n")
    ex_sha = hashlib.sha256(ex_path.read_bytes()).hexdigest()

    report = {
        "generated_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "issue": 11, "step": 1, "by": "zcode (second session)",
        "source": {"dataset": "develuse/casmi26-ensemble-assets", "file": "validation_manifest.parquet",
                   "sha256": digest, "bytes": a.parquet.stat().st_size, "dataset_manifest_version": 4,
                   "dataset_manifest_created_utc": "2026-11-15T05:17:50.386926+00:00"},
        "identity_definition": "truth_key: RDKit 2026.03.3, stereo removed before tautomer canonicalization, InChIKey14",
        "row_id_meaning": "0-based row index into the official competition train.parquet at the 2026-11-14 download "
                          "(make_validation.py: meta['row_id'] = np.arange(len(meta)))",
        "counts": {"rows": len(rows), "identities": len(by_key), "per_cohort_split": {f"{c}/{s}": n for (c, s), n in sorted(counts.items())},
                   "rows_per_identity": dict(collections.Counter(len(g) for g in by_key.values())),
                   "adducts": dict(adducts.most_common())},
        "exclusion_keys": {"path": ex_path.name, "sha256": ex_sha, "n": len(exclusion)},
        "checks": checks,
        "all_assertions_pass": all(v["pass"] for v in checks.values()),
        "open": [
            "instrument type: the manifest has no instrument column. 'every query is timsTOF' and 'all source rows resolve "
            "to the exact train SHA' need the official train.parquet; run verify_train_rows.py on Kaggle CPU.",
            "step 2 (FPNet exclusion set plus retraining) and step 4 (panels) need a coordinated GPU/CPU slot on the bus.",
            "step 3 (ranker training and OOF inputs audit) needs the training inputs, which live in the Kaggle assets.",
        ],
    }
    (out / "freeze_checks.json").write_text(json.dumps(report, indent=1) + "\n")
    print(json.dumps({"all_assertions_pass": report["all_assertions_pass"], "failed": [k for k, v in checks.items() if not v["pass"]],
                      "identities": len(by_key), "exclusion_keys": len(exclusion), "metric_key_differs": len(differing),
                      "exclusion_sha256": ex_sha}, indent=1))


if __name__ == "__main__":
    main()
