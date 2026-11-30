#!/usr/bin/env python3
"""Build a source/instrument manifest for grouped CASMI evaluation panels.

The group file stores stable train.parquet row indices. This utility resolves
those rows to the source library in `ingest_lib`, then applies an explicit,
versioned source-to-instrument map. Unknown sources fail closed; they are never
silently counted as non-timsTOF.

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


def build_manifest(train_path: Path, group_specs: list[tuple[str, Path]], source_map_path: Path) -> pl.DataFrame:
    source_map = json.loads(source_map_path.read_text(encoding="utf-8"))
    if not isinstance(source_map, dict) or not source_map:
        raise ValueError("source map must be a non-empty JSON object: ingest_lib -> instrument family")
    source_map = {str(k): str(v) for k, v in source_map.items()}
    if any(not v for v in source_map.values()):
        raise ValueError("instrument family values must be non-empty strings")

    # The original panel workers use with_row_index on this same Parquet file;
    # reading one metadata column preserves that row-index convention without
    # materializing spectra or importing pandas.
    libs = pl.read_parquet(train_path, columns=["ingest_lib"]).get_column("ingest_lib").cast(pl.String).to_list()
    train_rows = len(libs)
    source_map_sha = file_sha256(source_map_path)
    train_sha = file_sha256(train_path)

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
            row_sources = [libs[r] for r in ids]
            if any(s is None for s in row_sources):
                raise ValueError(f"group {mid} has null ingest_lib values; source strata are incomplete")
            sources = sorted({str(s) for s in row_sources})
            unmapped = [s for s in sources if s not in source_map]
            if unmapped:
                raise ValueError(f"group {mid} uses unmapped ingest_lib values {unmapped}; update the explicit source map")
            families = sorted({source_map[s] for s in sources})
            source = sources[0] if len(sources) == 1 else "mixed:" + "+".join(sources)
            instrument = families[0] if len(families) == 1 else "mixed"
            rec: dict[str, object] = {
                "mid": mid,
                "key": key,
                "split": split,
                "source": source,
                "instrument": instrument,
                "n_spectra": len(ids),
                "rows_sha256": hashlib.sha256(",".join(map(str, ids)).encode()).hexdigest(),
                "train_sha256": train_sha,
                "source_map_sha256": source_map_sha,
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
    ap.add_argument("--cohort", action="append", required=True, type=parse_cohort, help="SPLIT=groups.parquet; repeat for disjoint cohorts")
    ap.add_argument("--source-map", required=True, type=Path, help="JSON mapping ingest_lib to instrument family")
    ap.add_argument("--out", required=True, type=Path)
    a = ap.parse_args()
    result = build_manifest(a.train, a.cohort, a.source_map)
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
