#!/usr/bin/env python3
"""Dual-representation retention sidecar (PR #104 / Chapter 138) for V39ac.

Reads WORK/e5_dump.parquet (before final output dedup) + TEST parquet using pure polars,
preserves immutable source fields + fast stereochemical metadata (defined @/@@ and E/Z
verified by RDKit on stereo-bearing SMILES, plus multi_smiles_per_ik14) into
WORK/retention_sidecar.parquet, and records retention_contract compliance in
WORK/submission_audit.json. Zero pandas.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from collections import defaultdict
from pathlib import Path

import polars as pl
from rdkit import Chem, RDLogger

RDLogger.DisableLog("rdApp.*")


def sha256_file(p: Path) -> str:
    return hashlib.file_digest(p.open("rb"), "sha256").hexdigest()


def main():
    t0 = time.monotonic()
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", type=Path, required=True)
    ap.add_argument("--dump", type=Path, required=True)
    ap.add_argument("--test", type=Path, required=True)
    args = ap.parse_args()

    # 1. Read query-level source provenance from TEST via pure polars (no pyarrow/pandas)
    t_df = pl.read_parquet(args.test)
    t_cols = set(t_df.columns)
    keep_t = [c for c in ("molecule_id", "adduct", "adduct_orig", "precursor_mz", "collision_energy_ev", "collision_energy_orig", "collision_energy_orig_units", "instrument_type") if c in t_cols]
    q_meta = {}
    for row in t_df.select(keep_t).iter_rows(named=True):
        mid = row["molecule_id"]
        if mid not in q_meta:
            q_meta[mid] = row

    # 2. Read pre-dedup candidate dump
    d_df = pl.read_parquet(args.dump)
    d_cols = set(d_df.columns)
    smi_col = "smiles" if "smiles" in d_cols else ("cand_smiles" if "cand_smiles" in d_cols else None)
    ck_col = "cand_key" if "cand_key" in d_cols else None
    assert smi_col and "molecule_id" in d_cols, f"Missing required dump cols in {sorted(d_cols)}"

    mids = d_df["molecule_id"].to_list()
    smis = d_df[smi_col].to_list()
    cks = d_df[ck_col].to_list() if ck_col else None

    # 3. Fast O(1) stereo-token filter -> RDKit verification only on SMILES with @ / \
    uniq_smis = sorted({sm for sm in smis if sm})
    stereo_cache = {}
    for sm in uniq_smis:
        has_token = ("@" in sm) or ("/" in sm) or ("\\" in sm)
        if not has_token and cks is not None:
            stereo_cache[sm] = (0, False, "")
            continue
        mol = Chem.MolFromSmiles(sm)
        if mol is None:
            stereo_cache[sm] = (0, False, "")
            continue
        n_def = 0
        has_ez = False
        if has_token:
            ch = Chem.FindMolChiralCenters(mol, includeUnassigned=False, useLegacyImplementation=False)
            n_def = sum(1 for _i, tag in ch if tag in ("R", "S"))
            has_ez = any(
                b.GetBondType() == Chem.rdchem.BondType.DOUBLE
                and b.GetStereo() in (Chem.rdchem.BondStereo.STEREOE, Chem.rdchem.BondStereo.STEREOZ)
                for b in mol.GetBonds()
            )
        ik14 = Chem.MolToInchiKey(mol)[:14] if cks is None else ""
        stereo_cache[sm] = (n_def, (n_def > 0 or has_ez), ik14)

    if cks is None:
        cks = [stereo_cache[sm][2] if sm in stereo_cache else "" for sm in smis]

    pair_smis = defaultdict(set)
    for m, ck, sm in zip(mids, cks, smis):
        if sm:
            pair_smis[(m, ck)].add(sm)
    multi_pairs = sum(1 for s in pair_smis.values() if len(s) > 1)

    n_def_col = [stereo_cache[sm][0] if sm in stereo_cache else 0 for sm in smis]
    has_st_col = [stereo_cache[sm][1] if sm in stereo_cache else False for sm in smis]
    adduct_col = [str(q_meta.get(m, {}).get("adduct") or "") for m in mids]
    inst_col = [str(q_meta.get(m, {}).get("instrument_type") or "") for m in mids]

    sidecar = pl.DataFrame({
        "molecule_id": mids,
        "metric_key": cks,
        "original_smiles_when_available": smis,
        "adduct": adduct_col,
        "instrument_type": inst_col,
        "n_chiral_def": n_def_col,
        "raw_stereo_available": has_st_col,
    })
    out_pq = args.work / "retention_sidecar.parquet"
    sidecar.write_parquet(out_pq)

    assert sys.modules.get("pandas") is None, "pandas must not be imported"
    summary = {
        "status": "ACTIVE_SIDECAR_PRE_DEDUP",
        "sidecar_path": str(out_pq),
        "sidecar_sha256": sha256_file(out_pq),
        "dump_rows": len(mids),
        "unique_mid_cand_key_pairs": len(pair_smis),
        "multi_smiles_per_ik14_pairs": multi_pairs,
        "unique_candidate_smiles": len(uniq_smis),
        "rows_with_defined_stereo": sum(1 for x in has_st_col if x),
        "pandas_imported": sys.modules.get("pandas") is not None,
        "seconds": round(time.monotonic() - t0, 2),
    }
    audit_path = args.work / "submission_audit.json"
    if audit_path.exists():
        audit = json.loads(audit_path.read_text(encoding="utf-8"))
        audit["retention_contract"] = summary
        audit_path.write_text(json.dumps(audit, indent=1), encoding="utf-8")
    print(json.dumps(summary), flush=True)


if __name__ == "__main__":
    main()
