"""Issue #11, step 1 (remote half): resolve the frozen validation manifest against the official train.parquet.

Kaggle CPU, pyarrow only, no pandas, no model, no GPU. Read-only on inputs.

The manifest has no instrument column and its row_id is a positional row index
into the official competition train.parquet. This script proves, or disproves,
three things the issue's acceptance criteria depend on:

1. every one of the 414 manifest rows still exists, field for field, at its
   row_id in the train file that Kaggle mounts today;
2. which column carries the instrument type, and whether all 414 rows are timsTOF;
3. the SHA-256 and row count of that train file, so the snapshot is pinned.

Whole columns stay in Arrow; only the 414 selected rows become Python objects.
It writes one small JSON to /kaggle/working and prints a one-line summary.
"""
from __future__ import annotations

import collections
import datetime as dt
import hashlib
import json
import math
import sys
import time
from pathlib import Path

import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq

MANIFEST_SHA256 = "178ac4383d636dafc1b63ae2b16cab66bceed3b5fb456d884ef6a30202917798"
FIELDS = ["ingest_lib", "normalized_smiles", "inchikey14", "molecular_formula", "ionization_mode", "adduct"]


def find_one(root: Path, name: str) -> Path:
    hits = sorted(p for p in root.rglob(name) if p.is_file())
    if len(hits) != 1:
        raise SystemExit(f"expected exactly one {name} under {root}, found {len(hits)}: {hits[:4]}")
    return hits[0]


def file_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for block in iter(lambda: fh.read(1 << 22), b""):
            h.update(block)
    return h.hexdigest()


def counts_to_dict(counts) -> dict:
    return {str(item["values"]): int(item["counts"]) for item in counts.to_pylist()}


def main() -> None:
    t0 = time.monotonic()
    # Kaggle mounts inputs read-only under /kaggle/input; the override exists for a local synthetic test.
    inputs = Path(__import__("os").environ.get("CASMI_INPUT_ROOT", "/kaggle/input"))
    manifest_path = find_one(inputs, "validation_manifest.parquet")
    train_path = find_one(inputs, "train.parquet")
    out = {"generated_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "issue": 11,
           "by": "zcode (second session)", "kernel_platform": "Kaggle CPU",
           "manifest_path": str(manifest_path), "train_path": str(train_path)}
    out["manifest_sha256"] = file_sha256(manifest_path)
    if out["manifest_sha256"] != MANIFEST_SHA256:
        raise SystemExit(f"manifest hash differs from the frozen one: {out['manifest_sha256']}")

    manifest = pq.read_table(manifest_path).to_pylist()
    names = pq.read_schema(train_path).names
    out["train_columns"] = names
    missing = [f for f in FIELDS + ["precursor_mz"] if f not in names]
    if missing:
        raise SystemExit(f"train.parquet lacks columns needed to resolve the manifest: {missing}")
    instrument_cols = [c for c in names if "instrument" in c.lower()]
    out["instrument_columns"] = instrument_cols

    read_cols = FIELDS + ["precursor_mz"] + instrument_cols
    table = pq.read_table(train_path, columns=read_cols)
    out["train_rows"] = table.num_rows
    if max(r["row_id"] for r in manifest) >= table.num_rows:
        raise SystemExit("a manifest row_id is beyond the end of train.parquet: the snapshot differs")

    taken = table.take(pa.array([r["row_id"] for r in manifest], type=pa.int64())).to_pylist()
    mismatches = collections.Counter()
    examples = []
    for r, t in zip(manifest, taken):
        for f in FIELDS:
            if t[f] != r[f]:
                mismatches[f] += 1
                if len(examples) < 5:
                    examples.append({"row_id": r["row_id"], "field": f, "train": str(t[f])[:80], "manifest": str(r[f])[:80]})
        a, b = t["precursor_mz"], r["precursor_mz"]
        same = (a is None and b is None) or (
            a is not None and b is not None and math.isclose(float(a), float(b), rel_tol=0, abs_tol=1e-6))
        if not same:
            mismatches["precursor_mz"] += 1
    out["row_resolution"] = {"manifest_rows": len(manifest), "fields_compared": FIELDS + ["precursor_mz"],
                             "mismatching_cells_per_field": dict(mismatches), "all_rows_resolve_exactly": not mismatches,
                             "examples": examples}

    instruments = {}
    for c in instrument_cols:
        at_rows = collections.Counter(str(t[c]) for t in taken)
        overall = counts_to_dict(pc.value_counts(table.column(c)))
        timstof_rows = sum(n for v, n in at_rows.items() if v.lower() == "timstof")
        instruments[c] = {"manifest_rows_by_value": dict(at_rows.most_common()),
                          "train_rows_by_value": dict(sorted(overall.items(), key=lambda kv: -kv[1])[:12]),
                          "manifest_rows_timstof": timstof_rows,
                          "all_manifest_rows_timstof": timstof_rows == len(manifest)}
    out["instrument"] = {
        "columns_found": bool(instrument_cols), "per_column": instruments,
        "every_manifest_row_is_timstof": bool(instrument_cols) and all(v["all_manifest_rows_timstof"] for v in instruments.values()),
        "note": None if instrument_cols else
        "train.parquet has no column whose name contains 'instrument'; the timsTOF claim cannot be settled from this file"}
    if instrument_cols:
        c = instrument_cols[0]
        cross = collections.Counter((t["ingest_lib"], str(t[c])) for t in taken)
        out["by_ingest_lib_and_instrument"] = {f"{lib} | {ins}": n for (lib, ins), n in cross.most_common()}

    exclusion = set()
    for r in manifest:
        exclusion.update((r["truth_key"], r["inchikey14"]))
    keys = table.column("inchikey14")
    hit = keys.filter(pc.is_in(keys, value_set=pa.array(sorted(exclusion))))
    present = counts_to_dict(pc.value_counts(hit))
    out["exposure"] = {
        "exclusion_keys": len(exclusion),
        "train_rows_whose_inchikey14_is_an_exclusion_key": int(sum(present.values())),
        "distinct_exclusion_keys_present_in_train": len(present),
        "exclusion_keys_absent_from_train_by_inchikey14": sorted(exclusion - set(present)),
        "limit": "matches on the raw inchikey14 only; a train row that is an alias of an identity under another key is not counted"}
    out["train_sha256"] = file_sha256(train_path)
    out["train_bytes"] = train_path.stat().st_size
    out["elapsed_seconds"] = round(time.monotonic() - t0, 1)
    out["pandas_imported"] = "pandas" in sys.modules
    output_dir = Path(__import__("os").environ.get("CASMI_OUTPUT_ROOT", "/kaggle/working"))
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "train_row_verification.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps({"all_rows_resolve_exactly": out["row_resolution"]["all_rows_resolve_exactly"],
                      "instrument_columns": instrument_cols,
                      "every_manifest_row_is_timstof": out["instrument"]["every_manifest_row_is_timstof"],
                      "train_rows": out["train_rows"], "train_sha256": out["train_sha256"],
                      "train_rows_on_exclusion_keys": out["exposure"]["train_rows_whose_inchikey14_is_an_exclusion_key"],
                      "elapsed_seconds": out["elapsed_seconds"]}))


if __name__ == "__main__":
    main()
