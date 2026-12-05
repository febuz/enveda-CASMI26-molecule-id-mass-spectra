#!/usr/bin/env python3
"""Lineage guard proposal (issue #19, gap G4). Report-only; proposes, never enforces.

Why: `submit_own.py`'s `no_third_party_dataset` check inspects only a notebook's
direct `dataset_sources`. Third-party datasets that enter through the lineage of
`kernel_sources` (the G2 and G3 datasets of the replication map) are not seen.

This tool walks a kernel's inputs one level deeper using the frozen crawl in
`experiments/replication_lineage_20261205/lineage_export.json`, and reports every
third-party source together with the path along which it enters. It never edits a
notebook and never submits. Wiring its verdict into `submit_own.py` is a
canonical-guard change and needs review plus the owner.

Usage:
    python3 lineage_guard.py --metadata PATH [--allowlist PATH] [--lineage PATH] [--json]

`--allowlist` is a JSON array of third-party source ids that the owner has
approved as provenance-only or full. Without it, every third-party source is a
finding. Exit code 0 when nothing unapproved is found, 1 otherwise.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
from pathlib import Path

DEFAULT_LINEAGE = Path(__file__).resolve().parents[1] / "experiments" / "replication_lineage_20261205" / "lineage_export.json"
DEFAULT_ALLOWLIST = [
    # documented allowlist (replication map, G3 discussion): provenance/benchmark only
    "dmitriigluzdov/casmi26-fold-safe-fpnet",
    "dmitriigluzdov/casmi26-natural-product-panel-benchmark",
]


def load_lineage(path: Path) -> dict:
    d = json.loads(path.read_text())
    return {r["kernel"]: r for r in d.get("kernels", [])}


def walk(source: str, lineage: dict, seen: set, paths: list, depth: int = 0):
    """Yield (source, path, depth) for source and everything the frozen crawl knows under it."""
    if source in seen or depth > 6:
        return
    seen.add(source)
    yield source, list(paths), depth
    entry = lineage.get(source)
    if not entry:
        return
    for child in entry.get("dataset_sources", []) + entry.get("kernel_sources", []):
        walk(child, lineage, seen, paths + [source], depth + 1)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--metadata", required=True, type=Path, help="kernel-metadata.json of the candidate")
    ap.add_argument("--lineage", type=Path, default=DEFAULT_LINEAGE)
    ap.add_argument("--allowlist", type=Path, default=None)
    ap.add_argument("--live", action="store_true", help="refresh each lineage kernel's inputs from Kaggle (read-only) instead of the frozen crawl")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()

    meta = json.loads(a.metadata.read_text())
    lineage = load_lineage(a.lineage)
    if a.live:
        import subprocess, tempfile
        live_cache = {}
        with tempfile.TemporaryDirectory() as td:
            for k in list(lineage):
                kd = Path(td) / k.split("/")[-1]
                r = subprocess.run([sys.executable, "-m", "kaggle", "kernels", "pull", k, "-p", str(kd), "-m"],
                                   capture_output=True, text=True, timeout=120)
                mf = kd / "kernel-metadata.json"
                if mf.is_file():
                    m2 = json.loads(mf.read_text())
                    lineage[k] = {"dataset_sources": m2.get("dataset_sources", []), "kernel_sources": m2.get("kernel_sources", [])}
                else:
                    live_cache[k] = r.stderr[-120:]
        report_live = {"refreshed": len(lineage), "errors": live_cache}
    allow = set(DEFAULT_ALLOWLIST)
    if a.allowlist:
        allow |= set(json.loads(a.allowlist.read_text()))

    findings, sources = [], set()
    direct = list(meta.get("dataset_sources", []))
    indirect = list(meta.get("kernel_sources", []))
    for s in direct + indirect:
        for src, path, depth in walk(s, lineage, set(), []):
            sources.add(src)
            owner = src.split("/")[0]
            if owner != "develuse":
                findings.append({"source": src, "kind": "direct" if s == src and s in direct else
                                 ("kernel_source" if s in indirect else "lineage"), "entry_point": s,
                                 "depth": depth, "path_via": path, "allowlisted": src in allow})

    unique = []
    for f in findings:
        if f["source"] not in [u["source"] for u in unique]:
            unique.append(f)
    unapproved = [f for f in unique if not f["allowlisted"]]
    report = {
        "checked_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "metadata": str(a.metadata), "kernel": meta.get("id"),
        "mode": "live" if a.live else "frozen",
        "direct_dataset_sources": len(direct), "direct_kernel_sources": len(indirect),
        "lineage_sources_total": len(sources),
        "third_party_sources": unique,
        "unapproved_third_party": [f["source"] for f in unapproved],
        "verdict": "PASS" if not unapproved else "FINDINGS",
        "note": "report-only proposal for gap G4; wiring this into submit_own.py needs review and the owner",
    }
    if a.live:
        report["live_refresh"] = report_live
    if a.json:
        print(json.dumps(report, indent=1))
    else:
        for f in unique:
            mark = "allowlisted" if f["allowlisted"] else "NIET toegestaan"
            print(f"{f['source']}  [{f['kind']}, diepte {f['depth']}, via {f['entry_point']}]  {mark}")
        print(f"\n{len(sources)} bronnen in de lineage | derde partij: {len(unique)} | niet toegestaan: {len(unapproved)} | oordeel: {report['verdict']}")
    return 0 if not unapproved else 1


if __name__ == "__main__":
    sys.exit(main())
