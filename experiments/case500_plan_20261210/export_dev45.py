"""Export the 45 R3DEV paper cases (set "dev45" in cases75_finalist_replay.json) with the unchanged
455-case exporter functions, so that all 500 cases share one evidence schema.

Run on node2 from a directory that also holds export_455.py, inventory_455.py, previous_extra.json,
cases75_finalist_replay.json (and optionally inventory.json from `python3 inventory_455.py .`):

    export PYTHONPATH=/mnt/pmem1/casmi26/runs/r3/src POLARS_MAX_THREADS=4 OPENBLAS_NUM_THREADS=1
    nice -n 10 python3 export_dev45.py .

The selection is explicit (the 45 gids in cases75 order, case = DEV45-001..045); choose_cases() is not
used because these identities are exactly the "old_keys" that the 455 selection excludes.
Gids that cannot be exported are listed in summary.skipped with a reason; nothing is substituted.
"""
from collections import Counter
import json
from pathlib import Path
import sys

import polars as pl
from rdkit import rdBase

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import export_455 as ex  # noqa: E402  (unchanged copy of the 455 exporter)
from inventory_455 import (  # noqa: E402
    C104, COHORTS, PREPARED, QNP, R3, TRAIN, TRAIN_SHA,
    classify_taxonomy, digest, keys_from_sources, load_acquisition_rows, load_universe,
    previous_cases, rank_band, read_catalogue, write_json,
)
from collect_cases import choose_cases as choose_old45  # noqa: E402  (C104/src, put on sys.path by inventory_455)

OLD_CASE_EVIDENCE = C104 / "src/case_evidence.json"


def dev45_entries(out):
    plan = json.loads((out / "cases75_finalist_replay.json").read_text())
    rows = [{"old_case": case, **v} for case, v in plan.items() if v.get("set") == "dev45"]
    if len(rows) != 45 or len({r["gid"] for r in rows}) != 45 or len({r["key"] for r in rows}) != 45:
        raise ValueError("cases75 does not hold 45 distinct dev45 gids/keys")
    for i, r in enumerate(rows, 1):
        r["case"] = f"DEV45-{i:03d}"
    return rows


def coverage(entries, universe):
    """Per-gid presence checks for every artifact that the batch exporter functions require."""
    gids = [e["gid"] for e in entries]
    imp = pl.Series(gids).implode()
    u = {r["gid"]: r for r in universe.filter(pl.col("gid").is_in(imp)).to_dicts()}
    mids = sorted({u[g]["mid"] for g in gids if g in u})
    prepared = dict(pl.scan_parquet(sorted(PREPARED.glob("p??.parquet"))).filter(pl.col("_group").is_in(imp))
                    .group_by("_group").len().collect().iter_rows())
    ranking = dict(pl.scan_parquet(C104 / "batch_check/ranking.parquet").filter(pl.col("_group").is_in(imp))
                   .group_by("_group").len().collect().iter_rows())
    shortlist = dict(pl.scan_parquet(C104 / "model/candidate_features.parquet")
                     .filter(pl.col("_group").is_in(imp) & (pl.col("cohort") == "R3DEV"))
                     .group_by("_group").len().collect().iter_rows())
    decided = set(pl.read_parquet(C104 / "batch_check/decisions.parquet", columns=["_group"])["_group"])
    roster = dict(pl.read_parquet(C104 / "model/roster.parquet", columns=["_group", "truth_rank_base"]).iter_rows())
    group_rows = (pl.scan_parquet(sorted(R3.glob("panels/p*/groups_train*.parquet")))
                  .filter(pl.col("mid").is_in(pl.Series(mids).implode())).select("mid", "key", "rows").collect())
    mid_count = Counter(group_rows["mid"])
    maps = {mid: (key, rows) for mid, key, rows in group_rows.iter_rows() if mid_count[mid] == 1}
    raw_count = {(m, c, v, d): k for m, c, v, d, k in
                 pl.scan_parquet(sorted(R3.glob("panels/p*/panels/*.parquet")))
                 .filter(pl.col("mid").is_in(pl.Series(mids).implode()) & (pl.col("cond") == "clean"))
                 .group_by("mid", "cls", "catv", "cond").len().collect().iter_rows()}
    acquisitions = load_acquisition_rows(maps, with_spectra=False)
    validity = keys_from_sources(maps, acquisitions)
    ok, skipped = [], []
    for e in entries:
        g, reasons = e["gid"], []
        row = u.get(g)
        if row is None:
            reasons.append("gid absent from prepared R3DEV/R3TRAIN clean universe")
        else:
            if row["cohort"] != "R3DEV":
                reasons.append(f"cohort {row['cohort']} is not R3DEV")
            if row["key"] != e["key"] or row["cls"] != e["cls"]:
                reasons.append("cases75 key/cls differ from the universe row")
            mid = row["mid"]
            if mid_count[mid] != 1:
                reasons.append(f"groups_train map rows for mid: {mid_count[mid]}")
            elif not validity[mid][0]:
                reasons.append(f"source acquisitions do not map to the single key (observed {validity[mid][1]})")
            elif maps[mid][0] != row["key"]:
                reasons.append("groups_train key differs from universe key")
            if not raw_count.get((mid, row["cls"], row["catv"], "clean")):
                reasons.append("no clean raw R3 panel rows")
        if not prepared.get(g):
            reasons.append("gid absent from prepared p??.parquet")
        elif prepared[g] != ranking.get(g):
            reasons.append(f"prepared rows {prepared[g]} != C104 ranking rows {ranking.get(g)}")
        if not shortlist.get(g):
            reasons.append("gid absent from C104 R3DEV candidate_features")
        if g not in decided:
            reasons.append("gid absent from C104 batch_check/decisions")
        if g not in roster:
            reasons.append("gid absent from C104 roster")
        if reasons:
            skipped.append({"case": e["case"], "old_case": e["old_case"], "gid": g, "key": e["key"],
                            "reasons": reasons})
        else:
            ok.append(e)
    return ok, skipped, u, maps, acquisitions, roster


def build_views(entries, u, maps, acquisitions, roster, catalogue):
    views = []
    for e in entries:
        v = u[e["gid"]]
        aq = [acquisitions[i] for i in maps[v["mid"]][1]]
        rank = roster[v["gid"]]
        views.append({**v, **classify_taxonomy(v["key"], catalogue), "e0_rank": rank, "rank_band": rank_band(rank),
                      "instruments": sorted({r["instrument_type"] or "onbekend" for r in aq}),
                      "libraries": sorted({r["ingest_lib"] or "onbekend" for r in aq}),
                      "acquisitions": len(aq),
                      "formal_adducts": sorted({r["adduct"] or "onbekend" for r in aq}),
                      "case": e["case"]})
    return views


def old45_crosscheck(entries, universe, out):
    """The cases75 dev45 gids must be the collect_cases selection of the earlier 45 paper cases."""
    dev = universe.filter(pl.col("cohort") == "R3DEV")
    rebuilt = {r["case"]: r for r in choose_old45(dev)}
    old_keys, excluded, _ = previous_cases(universe, out / "previous_extra.json")
    diffs = [{"old_case": e["old_case"], "cases75_gid": e["gid"], "rebuilt_gid": rebuilt.get(e["old_case"], {}).get("gid")}
             for e in entries if rebuilt.get(e["old_case"], {}).get("gid") != e["gid"]
             or old_keys.get(e["old_case"]) != e["key"]]
    return diffs, excluded


def main(out):
    if rdBase.rdkitVersion != "2026.03.3" or digest(TRAIN) != TRAIN_SHA:
        raise ValueError("Train snapshot or RDKit metric version differs")
    entries = dev45_entries(out)
    universe = load_universe()
    selection_diffs, excluded = old45_crosscheck(entries, universe, out)
    ok, skipped, u, maps, acquisitions, roster = coverage(entries, universe)
    catalogue = read_catalogue()
    views = build_views(ok, u, maps, acquisitions, roster, catalogue)
    assert all(r["cohort"] == "R3DEV" for r in views) and len({r["key"] for r in views}) == len(views)
    write_json(out / "selection_dev45.json", views)
    print("Selected", len(views), "skipped", len(skipped), Counter(r["cls"] for r in views), flush=True)
    receipt = json.loads((C104 / "batch_check/batch_receipt.json").read_text())
    panel = ex.load_panels(views)
    ranked, proposals, scores, rank_audit = ex.c104_decisions(
        views, panel.select("_group", "cand_key", "baseline_rank"), receipt)
    print("OOF and DEV decisions complete", rank_audit["refit_seconds"], flush=True)
    raw, original = ex.raw_candidates(views)
    records = ex.collect_reports(views, panel, raw, original, ranked, proposals, scores, catalogue)
    old_e0 = {c["case"]: c["stages"]["e0"]["truth_rank"]
              for c in json.loads(OLD_CASE_EVIDENCE.read_text())["cases"]}
    by_case = {e["case"]: e for e in entries}
    e0_check = {}
    for r in records:
        e = by_case[r["selection"]["case"]]
        e0_check[r["selection"]["case"]] = {
            "old_case": e["old_case"], "export_e0": r["stages"]["E0"]["truth_rank"],
            "roster_truth_rank_base": r["selection"]["e0_rank"],
            "cases75_receipt_e0_rank": e.get("receipt_e0_rank"),
            "case_evidence_20261208_e0": old_e0.get(e["old_case"]),
        }
    count = Counter((r["selection"]["cohort"], r["selection"]["cls"]) for r in records)
    inv_path = out / "inventory.json"
    inv_summary = json.loads(inv_path.read_text())["summary"] if inv_path.exists() else {}
    evidence = {
        "summary": {
            **inv_summary, "n_reports": len(records), "n_unique_keys": len({r["key"] for r in views}),
            "n_old_overlap": len({r["key"] for r in views} & excluded),
            "R3HOLD_cases": sum(r["cohort"] == "R3HOLD" for r in views),
            "actual_class_counts": dict(Counter(r["cls"] for r in views)),
            "actual_cohort_counts": dict(Counter(r["cohort"] for r in views)),
            "actual_taxon_counts": dict(Counter(r["taxon"] for r in views)),
            "actual_diagnosis_counts": dict(Counter(r["rank_band"] for r in views)),
            "counts_by_cohort_and_class": {"|".join(k): v for k, v in sorted(count.items())},
            "historical_scope": ("Massa en E0 uit opgeslagen R3-panels (prepared c1_residual), C104 bevroren model; "
                                 "dev45 = de oude 45 R3DEV-papercases; E5/E1U-bon staat apart in "
                                 "c104_context_20261208/src/case_evidence.json"),
            "analysis_metrics": {name: ex.metrics([r for r in records if r["selection"]["cohort"] == name])
                                 for name in COHORTS if any(r["selection"]["cohort"] == name for r in records)},
            "library_verified_dmax_cases": sum(any(a["library_readback"]["dmax_witness"] for a in r["anchors"].values())
                                               for r in records),
            "ranker": rank_audit,
            "selection_source": "cases75_finalist_replay.json set=dev45 (explicit gids, cases75 order)",
            "case_map": {e["case"]: e["old_case"] for e in entries},
            "skipped": skipped,
            "old45_selection_diffs": selection_diffs,
            "e0_crosscheck": e0_check,
            "export_455_sha256": digest(HERE / "export_455.py"),
            "inventory_455_sha256": digest(HERE / "inventory_455.py"),
        },
        "source_sha256": {
            "train.parquet": TRAIN_SHA,
            "r3_manifest.parquet": digest(R3 / "r3_manifest.parquet"),
            "c104_features": digest(C104 / "model/candidate_features.parquet"),
            "c104_roster": digest(C104 / "model/roster.parquet"),
            "c104_batch_ranking": digest(C104 / "batch_check/ranking.parquet"),
            "qnp_meta": digest(QNP / "meta.parquet"),
            "qnp_kingdom_mask": digest(QNP / "kingdom_mask.npy"),
            "prepared_panels": {p.name: digest(p) for p in sorted(PREPARED.glob("p??.parquet"))},
            "exporter": digest(Path(__file__).resolve()),
        },
        "records": records,
    }
    write_json(out / "case_evidence_dev45.json", evidence)
    print(json.dumps({k: v for k, v in evidence["summary"].items()
                      if k.startswith("actual_") or k in ("library_verified_dmax_cases", "n_reports")}), flush=True)
    print("skipped", json.dumps(skipped), "selection_diffs", json.dumps(selection_diffs), flush=True)


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())
