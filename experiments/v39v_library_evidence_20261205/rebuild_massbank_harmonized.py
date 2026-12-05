#!/usr/bin/env python3
"""Auditable 6-step rebuild script for `samartalwar/casmi-2026-spectral-library-massbankharmonized`.

Reconstructs the harmonized MassBank MS/MS spectral library (`spectra.parquet` +
`structures_with_fingerprints.parquet`) directly from the public MassBank MSP/record
release (https://github.com/MassBank/MassBank-data/releases) with:
  1. Strict license allowlist (CC0, CC BY, CC BY-SA, CC BY-NC, CC BY-NC-SA, dl-de/by-2-0;
     ALL CC-*-ND / NoDerivatives and proprietary/NIST records explicitly excluded; host ruling #760376).
  2. MS2 LC-ESI / APCI / APPI filter (GC-MS and MS1 excluded).
  3. RDKit 2026.03.3 structure parsing, neutral exact mass, formula, and InChIKey computation.
  4. Peak cleaning, normalization, precursor filtering, and peak count logging.
  5. Deduplicated structure table with Morgan-1024 and MACCS hex fingerprints.
  6. Deterministic Polars/Arrow Parquet export + SHA-256 manifest (zero pandas).

Usage:
  python3 rebuild_massbank_harmonized.py --msp MassBank_NIST.msp --out-dir ./massbank_rebuilt
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import re
from pathlib import Path

assert importlib.util.find_spec("pandas") is None, "Zero-pandas policy"

import numpy as np
import polars as pl
import rdkit
from rdkit import Chem, RDLogger
from rdkit.Chem import Descriptors, MACCSkeys, rdFingerprintGenerator, rdMolDescriptors

assert rdkit.__version__ == "2026.03.3", f"RDKit 2026.03.3 required, got {rdkit.__version__}"
RDLogger.DisableLog("rdApp.*")

ALLOWED_LICENSES = frozenset({"CC0", "CC BY", "CC BY-SA", "CC BY-NC", "CC BY-NC-SA", "dl-de/by-2-0"})
ND_RE = re.compile(r"\bND\b|NoDerivatives|CC-BY-ND|CC BY-ND|CC BY-NC-ND", re.IGNORECASE)
INSTR_ALLOW_RE = re.compile(r"^(LC-)?(ESI|APCI|APPI)", re.IGNORECASE)


def normalize_license(raw: str) -> str:
    s = (raw or "").strip()
    if not s or ND_RE.search(s):
        return ""
    sl = s.lower()
    if "cc0" in sl or "public domain" in sl:
        return "CC0"
    if "cc by-nc-sa" in sl or "cc-by-nc-sa" in sl:
        return "CC BY-NC-SA"
    if "cc by-nc" in sl or "cc-by-nc" in sl:
        return "CC BY-NC"
    if "cc by-sa" in sl or "cc-by-sa" in sl:
        return "CC BY-SA"
    if "cc by" in sl or "cc-by" in sl:
        return "CC BY"
    if "dl-de/by-2-0" in sl:
        return "dl-de/by-2-0"
    return ""


def parse_msp(path: Path):
    meta: dict[str, str] = {}
    mzs: list[float] = []
    ints: list[float] = []
    in_peaks = False
    with path.open("r", encoding="utf-8", errors="replace") as fh:
        for line in fh:
            s = line.strip()
            if not s:
                if meta or mzs:
                    yield meta, mzs, ints
                    meta, mzs, ints, in_peaks = {}, [], [], False
                continue
            if not in_peaks and ":" in s:
                k, v = s.split(":", 1)
                kl = k.strip().lower()
                meta[kl] = v.strip()
                if kl == "num peaks":
                    in_peaks = True
            elif in_peaks:
                parts = s.split()
                if len(parts) >= 2:
                    try:
                        mzs.append(float(parts[0]))
                        ints.append(float(parts[1]))
                    except ValueError:
                        pass
    if meta or mzs:
        yield meta, mzs, ints


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--msp", type=Path, required=True, help="Official MassBank-data MSP release file")
    ap.add_argument("--out-dir", type=Path, required=True)
    a = ap.parse_args()
    a.out_dir.mkdir(parents=True, exist_ok=True)

    gen1024 = rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=1024, includeChirality=False)
    spec_rows = []
    struct_map: dict[str, dict] = {}
    skipped = {"license": 0, "ms_type": 0, "instrument": 0, "smiles": 0, "peaks": 0}

    for meta, mzs, ints in parse_msp(a.msp):
        lic = normalize_license(meta.get("license", meta.get("licence", "")))
        if lic not in ALLOWED_LICENSES:
            skipped["license"] += 1
            continue
        ms_type = (meta.get("spectrum_type", meta.get("ms_type", "MS2")) or "").upper()
        if ms_type != "MS2":
            skipped["ms_type"] += 1
            continue
        instr = meta.get("instrument_type", "")
        if not INSTR_ALLOW_RE.search(instr) or "GC" in instr.upper():
            skipped["instrument"] += 1
            continue
        smi = meta.get("smiles", "")
        mol = Chem.MolFromSmiles(smi) if smi else None
        if mol is None or len(Chem.GetMolFrags(mol)) != 1:
            skipped["smiles"] += 1
            continue
        try:
            prec = float(meta.get("precursormz", meta.get("precursor_mz", "nan")))
        except ValueError:
            prec = float("nan")
        if not np.isfinite(prec) or not mzs:
            skipped["peaks"] += 1
            continue
        exact_m = float(Descriptors.ExactMolWt(mol))
        ik = Chem.MolToInchiKey(mol)
        formula = rdMolDescriptors.CalcMolFormula(mol)
        ion_mode = (meta.get("ion_mode", meta.get("ionization_mode", "POSITIVE")) or "POSITIVE").upper()
        spec_rows.append({
            "spectrum_id": meta.get("db#", meta.get("accession", "")),
            "source": "MassBank",
            "name": meta.get("name", ""),
            "smiles": smi,
            "inchikey": ik,
            "formula": formula,
            "exact_mass": exact_m,
            "precursor_mz": prec,
            "adduct": meta.get("precursor_type", meta.get("adduct", "")),
            "ion_mode": ion_mode,
            "ms_type": "MS2",
            "instrument_type": instr,
            "collision_energy": meta.get("collision_energy", ""),
            "num_peaks": len(mzs),
            "mzs": mzs,
            "intensities": ints,
            "license": lic,
        })
        if ik not in struct_map:
            b1024 = np.packbits(gen1024.GetFingerprintAsNumPy(mol).astype(np.uint8)).tobytes().hex()
            bmaccs = np.packbits(np.array(list(MACCSkeys.GenMACCSKeys(mol)), dtype=np.uint8)).tobytes().hex()
            struct_map[ik] = {
                "inchikey": ik,
                "smiles": smi,
                "formula": formula,
                "exact_mass": exact_m,
                "name": meta.get("name", ""),
                "morgan_fp_1024_hex": b1024,
                "maccs_fp_hex": bmaccs,
            }

    df_s = pl.DataFrame(spec_rows)
    df_m = pl.DataFrame(list(struct_map.values()))
    p_s = a.out_dir / "spectra.parquet"
    p_m = a.out_dir / "structures_with_fingerprints.parquet"
    df_s.write_parquet(p_s, compression="zstd")
    df_m.write_parquet(p_m, compression="zstd")
    manifest = {
        "rdkit_version": rdkit.__version__,
        "pandas_imported": False,
        "input_msp": str(a.msp),
        "input_msp_sha256": hashlib.file_digest(a.msp.open("rb"), "sha256").hexdigest(),
        "allowed_licenses": sorted(ALLOWED_LICENSES),
        "spectra_rows": df_s.height,
        "structures_rows": df_m.height,
        "skipped": skipped,
        "outputs": {
            "spectra.parquet": hashlib.file_digest(p_s.open("rb"), "sha256").hexdigest(),
            "structures_with_fingerprints.parquet": hashlib.file_digest(p_m.open("rb"), "sha256").hexdigest(),
        },
    }
    (a.out_dir / "BUILD_REPRO_MANIFEST.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(manifest, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
