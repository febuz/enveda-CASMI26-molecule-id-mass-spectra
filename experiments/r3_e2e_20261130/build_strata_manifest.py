#!/usr/bin/env python3
"""Build a source/instrument manifest for grouped CASMI evaluation panels.

The group file stores stable train.parquet row indices. This utility resolves
those rows against the exact `ingest_lib` and `instrument_type` metadata columns
in that train snapshot. It does not infer instrument from a library name. Null
or sentinel values become the explicit `unknown` category, never non-timsTOF.

No spectra, labels, or structures are exported. The output contains group IDs,
identity keys, source/instrument strata, row counts, and hashes only.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import polars as pl


def file_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _metadata_value(value: object) -> str:
    if value is None:
        return "unknown"
    value = str(value).strip()
    if value.casefold() in {"", "nan", "n/a", "na", "none", "null", "unknown"}:
        return "unknown"
    return value


def _combine_categories(values: list[str]) -> str:
    unique = sorted(set(values))
    if len(unique) == 1:
        return unique[0]
    return "mixed:" + "+".join(unique)


def build_manifest(train_path: Path, group_specs: list[tuple[str, Path]], expected_train_sha256: str) -> pl.DataFrame:
    expected = expected_train_sha256.strip().lower()
    if len(expected) != 64 or any(ch not in "0123456789abcdef" for ch in expected):
        raise ValueError("expected train SHA-256 must be exactly 64 hexadecimal characters")
    train_sha = file_sha256(train_path)
    if train_sha != expected:
        raise ValueError(f"train snapshot SHA-256 mismatch: expected {expected}, found {train_sha}")

    # The original panel workers use with_row_index on this same Parquet file;
    # Reading the two metadata columns preserves the row-index convention
    # without materializing spectra or importing a dataframe bridge.
    metadata = pl.read_parquet(train_path, columns=["ingest_lib", "instrument_type"])
    libs = metadata.get_column("ingest_lib").to_list()
    instruments = metadata.get_column("instrument_type").to_list()
    train_rows = len(libs)

    records: list[dict[str, object]] = []
    seen_mid: set[str] = set()
    key_split: dict[str, str] = {}
    for split, groups_path in group_specs:
        if not split.strip():
            raise ValueError("cohort/split names may not be blank")
        groups = pl.read_parquet(groups_path)
        required = {"mid", "key", "rows"}
        missing = required - set(groups.columns)
        if missing:
            raise ValueError(f"{groups_path}: missing group columns {sorted(missing)}")
        if groups.get_column("mid").n_unique() != groups.height:
            raise ValueError(f"{groups_path}: duplicate mid values")

        for row in groups.select([c for c in ("mid", "key", "rows", "cls", "class") if c in groups.columns]).iter_rows(named=True):
            mid, key = str(row["mid"]), str(row["key"])
            if mid in seen_mid:
                raise ValueError(f"duplicate mid across cohort files: {mid}")
            seen_mid.add(mid)
            prior_split = key_split.setdefault(key, split)
            if prior_split != split:
                raise ValueError(f"identity {key} occurs in multiple splits: {prior_split}, {split}")
            row_ids = row["rows"] or []
            if not row_ids:
                raise ValueError(f"group {mid} has no source spectra")
            ids = sorted({int(r) for r in row_ids})
            if len(ids) != len(row_ids):
                raise ValueError(f"group {mid} contains duplicate source row indices")
            if ids[0] < 0 or ids[-1] >= train_rows:
                raise ValueError(f"group {mid} has row indices outside train.parquet [0,{train_rows})")
            sources = [_metadata_value(libs[r]) for r in ids]
            instrument_types = [_metadata_value(instruments[r]) for r in ids]
            rec: dict[str, object] = {
                "mid": mid,
                "key": key,
                "split": split,
                "source": _combine_categories(sources),
                "instrument": _combine_categories(instrument_types),
                "n_spectra": len(ids),
                "rows_sha256": hashlib.sha256(",".join(map(str, ids)).encode()).hexdigest(),
                "train_sha256": train_sha,
                "group_file_sha256": file_sha256(groups_path),
            }
            if "cls" in row:
                rec["cls"] = None if row["cls"] is None else str(row["cls"])
            elif "class" in row:
                rec["cls"] = None if row["class"] is None else str(row["class"])
            records.append(rec)

    if not records:
        raise ValueError("no groups supplied")
    return pl.DataFrame(records).sort(["split", "mid"])


def parse_cohort(spec: str) -> tuple[str, Path]:
    split, sep, path = spec.partition("=")
    if not sep or not split or not path:
        raise argparse.ArgumentTypeError("use SPLIT=/path/to/groups.parquet")
    return split, Path(path)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--train", required=True, type=Path, help="train.parquet used by the group row indices")
    ap.add_argument("--expected-train-sha256", required=True, help="exact train snapshot hash recorded when groups were built")
    ap.add_argument("--cohort", action="append", required=True, type=parse_cohort, help="SPLIT=groups.parquet; repeat for disjoint cohorts")
    ap.add_argument("--out", required=True, type=Path)
    a = ap.parse_args()
    result = build_manifest(a.train, a.cohort, a.expected_train_sha256)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    tmp = a.out.with_suffix(a.out.suffix + ".tmp")
    result.write_parquet(tmp)
    tmp.replace(a.out)
    print(json.dumps({
        "status": "ok",
        "groups": result.height,
        "splits": result.group_by("split").len().sort("split").to_dicts(),
        "instruments": result.group_by("instrument").len().sort("instrument").to_dicts(),
        "sha256": file_sha256(a.out),
        "output": str(a.out),
    }, sort_keys=True))


if __name__ == "__main__":
    main()
