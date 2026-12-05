#!/usr/bin/env python3
"""Optional Tier-2 offline structure-only precomputation script (for Colab / Kaggle CPU).

Adds pure structure-derived columns (ZERO labels, ZERO competition test data, 100% general for unseen
finale molecules) to existing static Parquet shards so the `-fast` V24/V25 notebooks auto-detect them:
  - np_expansion_*.parquet : adds `metric_key` (str) and `canonical_smiles` (str) using pinned RDKit 2026.03.3
  - pubchem_own_*.parquet  : adds `metric_key` (str), `canonical_smiles` (str), and `fp4096_onbits` (list[uint16])

Performs a 32-sample SHA-seeded independent parity check per shard before writing.
Zero pandas (Polars/Arrow only).

Usage (on Colab / Kaggle CPU):
  python3 build_tier2_structure_assets.py --mode expansion --in-dir /path/to/np_expansion --out-dir /path/to/out --workers 4
  python3 build_tier2_structure_assets.py --mode pubchem   --in-dir /path/to/pubchem_own  --out-dir /path/to/out --workers 4
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import multiprocessing
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

assert importlib.util.find_spec("pandas") is None, "Zero-pandas policy"

import numpy as np
import polars as pl
import rdkit
from rdkit import Chem, RDLogger
from rdkit.Chem import rdFingerprintGenerator
from rdkit.Chem.MolStandardize import rdMolStandardize

assert rdkit.__version__ == "2026.03.3", f"RDKit 2026.03.3 required, got {rdkit.__version__}"
RDLogger.DisableLog("rdApp.*")

_TAUT = None
_GEN4 = None


def _worker_canon_only(smiles_chunk: list[str]):
    global _TAUT
    RDLogger.DisableLog("rdApp.*")
    if _TAUT is None:
        _TAUT = rdMolStandardize.TautomerEnumerator()
    keys, canons = [], []
    for s in smiles_chunk:
        try:
            m = Chem.MolFromSmiles(s) if s else None
            if m is None:
                keys.append(None); canons.append(None); continue
            Chem.RemoveStereochemistry(m)
            cm = _TAUT.Canonicalize(m)
            ik = Chem.MolToInchiKey(cm)
            if not ik:
                keys.append(None); canons.append(None); continue
            cs = Chem.MolToSmiles(cm, isomericSmiles=False)
            if Chem.MolFromSmiles(cs) is None:
                cs = s
            keys.append(ik[:14]); canons.append(cs)
        except Exception:
            keys.append(None); canons.append(None)
    return keys, canons


def _worker_pubchem_full(smiles_chunk: list[str]):
    global _TAUT, _GEN4
    RDLogger.DisableLog("rdApp.*")
    if _TAUT is None:
        _TAUT = rdMolStandardize.TautomerEnumerator()
    if _GEN4 is None:
        _GEN4 = rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=4096, includeChirality=False)
    keys, canons, bits = [], [], []
    for s in smiles_chunk:
        try:
            m = Chem.MolFromSmiles(s) if s else None
            if m is None:
                keys.append(None); canons.append(None); bits.append(None); continue
            on = [int(b) for b in _GEN4.GetFingerprint(m).GetOnBits()]
            Chem.RemoveStereochemistry(m)
            cm = _TAUT.Canonicalize(m)
            ik = Chem.MolToInchiKey(cm)
            if not ik:
                keys.append(None); canons.append(None); bits.append(on); continue
            cs = Chem.MolToSmiles(cm, isomericSmiles=False)
            if Chem.MolFromSmiles(cs) is None:
                cs = s
            keys.append(ik[:14]); canons.append(cs); bits.append(on)
        except Exception:
            keys.append(None); canons.append(None); bits.append(None)
    return keys, canons, bits


def verify_sample(df: pl.DataFrame, check_bits: bool):
    taut = rdMolStandardize.TautomerEnumerator()
    gen4 = rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=4096, includeChirality=False)
    valid_idx = np.flatnonzero(df["metric_key"].is_not_null().to_numpy())
    if len(valid_idx) == 0:
        return 0
    rng = np.random.default_rng(20261126)
    pick = rng.choice(valid_idx, size=min(32, len(valid_idx)), replace=False)
    for i in pick:
        row = df.row(int(i), named=True)
        m = Chem.MolFromSmiles(row["smiles"])
        assert m is not None
        if check_bits:
            assert [int(b) for b in gen4.GetFingerprint(m).GetOnBits()] == list(row["fp4096_onbits"])
        Chem.RemoveStereochemistry(m)
        cm = taut.Canonicalize(m)
        ik = Chem.MolToInchiKey(cm)[:14]
        assert ik == row["metric_key"]
    return len(pick)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["expansion", "pubchem"], required=True)
    ap.add_argument("--in-dir", type=Path, required=True)
    ap.add_argument("--out-dir", type=Path, required=True)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--chunk-size", type=int, default=256)
    a = ap.parse_args()
    a.out_dir.mkdir(parents=True, exist_ok=True)
    pattern = "np_expansion_*.parquet" if a.mode == "expansion" else "pubchem_own_*.parquet"
    files = sorted(a.in_dir.rglob(pattern))
    assert files, f"No {pattern} found under {a.in_dir}"
    t0 = time.monotonic()
    ctx = multiprocessing.get_context("spawn")
    manifest = []
    with ProcessPoolExecutor(max_workers=a.workers, mp_context=ctx) as pool:
        for f in files:
            ts = time.monotonic()
            df = pl.read_parquet(f)
            smis = df["smiles"].to_list()
            chunks = [smis[i : i + a.chunk_size] for i in range(0, len(smis), a.chunk_size)]
            if a.mode == "expansion":
                res = list(pool.map(_worker_canon_only, chunks))
                keys = [k for ks, _ in res for k in ks]
                canons = [c for _, cs in res for c in cs]
                out_df = df.with_columns(
                    pl.Series("metric_key", keys, dtype=pl.String),
                    pl.Series("canonical_smiles", canons, dtype=pl.String),
                )
            else:
                res = list(pool.map(_worker_pubchem_full, chunks))
                keys = [k for ks, _, _ in res for k in ks]
                canons = [c for _, cs, _ in res for c in cs]
                bits = [b for _, _, bs in res for b in bs]
                out_df = df.with_columns(
                    pl.Series("metric_key", keys, dtype=pl.String),
                    pl.Series("canonical_smiles", canons, dtype=pl.String),
                    pl.Series("fp4096_onbits", bits, dtype=pl.List(pl.UInt16)),
                )
            checked = verify_sample(out_df, check_bits=(a.mode == "pubchem"))
            out_path = a.out_dir / f.name
            out_df.write_parquet(out_path, compression="zstd")
            sha = hashlib.file_digest(out_path.open("rb"), "sha256").hexdigest()
            rec = {"file": f.name, "rows": out_df.height, "verified_samples": checked, "seconds": round(time.monotonic() - ts, 1), "sha256": sha}
            manifest.append(rec)
            print(json.dumps(rec), flush=True)
    (a.out_dir / f"tier2_{a.mode}_manifest.json").write_text(
        json.dumps({"mode": a.mode, "rdkit": rdkit.__version__, "labels_read": False, "total_seconds": round(time.monotonic() - t0, 1), "files": manifest}, indent=2)
    )


if __name__ == "__main__":
    main()
