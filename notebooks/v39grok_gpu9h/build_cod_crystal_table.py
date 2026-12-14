"""Build cod_crystal_features.parquet: the crystal dimension for v39grok_gpu9h.

For every structure in the given SMILES tables that has a crystal structure in
the Crystallography Open Database (COD, CC0), the table holds the cell, the
density, the space group and an own kinematic powder-diffraction pattern
(Cu K-alpha, 3-53 degrees two-theta, 50 detector bins of 1 degree).

The match is on the molecule: COD publishes one SMILES per entry
(https://www.crystallography.net/cod/smi/allcod.smi); each component of it is
keyed by the first block of its InChIKey. One CIF per identity is used: the
entry with the lowest COD number that parses.

Run where COD is reachable and the candidate tables are present:

    python3 build_cod_crystal_table.py --out cod_crystal_features.parquet \
        --cache /path/to/cache train.parquet training_candidate_catalog.parquet

Then attach the parquet to the Kaggle notebook as a dataset. Real structures
only: an identity without a COD entry is absent from the table.
"""
import argparse
import collections
import json
import os
import time
import urllib.request
import warnings
from concurrent.futures import ThreadPoolExecutor
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

COD = "https://www.crystallography.net/cod/"
TT_LO, TT_HI, NB = 3.0, 53.0, 50
SCALAR_COLS = ["a", "b", "c", "alpha", "beta", "gamma", "volume", "density", "sg", "n_sites", "vol_per_heavy",
               "n_reflections", "first_peak", "strongest_peak", "pattern_entropy"]
XRD_COLS = ["xrd_%02d" % i for i in range(NB)]
FEATURE_COLS = SCALAR_COLS + XRD_COLS


def ik14(smiles):
    from rdkit import Chem, RDLogger
    RDLogger.DisableLog("rdApp.*")
    mol = Chem.MolFromSmiles(smiles) if smiles else None
    if mol is None:
        return None
    try:
        return Chem.MolToInchiKey(mol)[:14] or None
    except Exception:
        return None


def cod_keys(line):
    """One allcod.smi line -> [(ik14, cod_id)] for every component with at least 5 heavy atoms."""
    from rdkit import Chem, RDLogger
    RDLogger.DisableLog("rdApp.*")
    parts = line.rstrip("\n").split("\t")
    if len(parts) < 2:
        return []
    out = []
    for part in set(parts[0].split(".")):
        mol = Chem.MolFromSmiles(part) if len(part) >= 6 else None
        if mol is None or mol.GetNumHeavyAtoms() < 5:
            continue
        try:
            out.append((Chem.MolToInchiKey(mol)[:14], parts[1]))
        except Exception:
            pass
    return out


def crystal_features(path):
    """Cell, density, space group and the simulated powder pattern of one CIF; None when it does not parse."""
    warnings.filterwarnings("ignore")
    from pymatgen.analysis.diffraction.xrd import XRDCalculator
    from pymatgen.core import Structure
    from pymatgen.symmetry.analyzer import SpacegroupAnalyzer
    try:
        s = Structure.from_file(path, occupancy_tolerance=1.5)
        lat = s.lattice
        heavy = sum(sp.Z > 1 for site in s for sp in site.species)
        try:
            sg = SpacegroupAnalyzer(s, symprec=0.1).get_space_group_number()
        except Exception:
            sg = s.get_space_group_info()[1]
        pat = XRDCalculator(wavelength="CuKa").get_pattern(s, two_theta_range=(TT_LO, TT_HI))
        tt, inten = np.asarray(pat.x), np.asarray(pat.y)
        hist = np.zeros(NB)
        np.add.at(hist, np.clip(((tt - TT_LO) / (TT_HI - TT_LO) * NB).astype(int), 0, NB - 1), inten)
        hist = hist / max(hist.max(), 1e-12)
        q = hist / max(hist.sum(), 1e-12)
        q = q[q > 0]
        f = dict(a=lat.a, b=lat.b, c=lat.c, alpha=lat.alpha, beta=lat.beta, gamma=lat.gamma, volume=lat.volume,
                 density=float(s.density), sg=int(sg), n_sites=len(s), vol_per_heavy=lat.volume / max(heavy, 1),
                 n_reflections=len(tt), first_peak=float(tt.min()) if len(tt) else np.nan,
                 strongest_peak=float(tt[np.argmax(inten)]) if len(tt) else np.nan, pattern_entropy=float(-(q * np.log(q)).sum()))
        f.update({c: float(v) for c, v in zip(XRD_COLS, hist)})
        return f
    except Exception:
        return None


def fetch(url, path, tries=3):
    if path.exists() and path.stat().st_size > 200:
        return True
    for _ in range(tries):
        try:
            path.write_bytes(urllib.request.urlopen(url, timeout=120).read())
            return True
        except Exception:
            time.sleep(2)
    return False


def identity_row(args):
    key, ids, cif_dir = args
    for cid in ids:
        f = crystal_features(str(Path(cif_dir) / (cid + ".cif")))
        if f is not None:
            return key, cid, f
    return key, None, None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("tables", nargs="+", help="parquet files with a smiles or normalized_smiles column")
    ap.add_argument("--out", default="cod_crystal_features.parquet")
    ap.add_argument("--cache", default="cod_cache")
    ap.add_argument("--fallbacks", type=int, default=2, help="COD entries tried per identity when a CIF does not parse")
    ap.add_argument("--workers", type=int, default=max(1, min(4, os.cpu_count() or 1)))
    a = ap.parse_args()
    cache = Path(a.cache)
    (cache / "cif").mkdir(parents=True, exist_ok=True)

    smiles = set()
    for t in a.tables:
        names = pq.read_schema(t).names
        col = next((c for c in ("normalized_smiles", "smiles") if c in names), None)
        if col is None:
            raise SystemExit(t + " has no smiles column: " + str(names))
        smiles.update(s for s in pq.read_table(t, columns=[col]).column(col).unique().to_pylist() if s)
    with Pool(a.workers) as pool:
        wanted = {k for k in pool.map(ik14, sorted(smiles), chunksize=1000) if k}
    print("structures", len(smiles), "| identities", len(wanted), flush=True)

    smi_path = cache / "allcod.smi"
    if not fetch(COD + "smi/allcod.smi", smi_path):
        raise SystemExit("could not download allcod.smi from COD")
    key_path = cache / "cod_ik14.json"
    if key_path.exists():
        cod = json.loads(key_path.read_text())
    else:
        cod = collections.defaultdict(list)
        with Pool(a.workers) as pool:
            for res in pool.imap_unordered(cod_keys, smi_path.read_text().splitlines(), chunksize=2000):
                for k, cid in res:
                    cod[k].append(cid)
        key_path.write_text(json.dumps(cod))
    matched = sorted(wanted & set(cod))
    print("cod identities", len(cod), "| matched", len(matched), "| share", round(len(matched) / max(len(wanted), 1), 4), flush=True)

    pick = {k: sorted(set(cod[k]), key=int)[: 1 + a.fallbacks] for k in matched}
    need = sorted({c for v in pick.values() for c in v})
    with ThreadPoolExecutor(4) as ex:                       # 4 polite connections
        ok = sum(ex.map(lambda c: fetch(COD + c + ".cif", cache / "cif" / (c + ".cif")), need))
    print("cif files", ok, "of", len(need), flush=True)

    with Pool(a.workers) as pool:
        rows = pool.map(identity_row, [(k, pick[k], str(cache / "cif")) for k in matched], chunksize=8)
    out = []
    for key, cid, f in rows:
        row = dict(ik14=key, n_cod_entries=len(set(cod[key])), cod_id=cid or "", crystal_parsed=f is not None)
        row.update({c: (f[c] if f is not None else np.nan) for c in FEATURE_COLS})
        out.append(row)
    df = pd.DataFrame(out)
    df[FEATURE_COLS] = df[FEATURE_COLS].astype(np.float32)
    df.to_parquet(a.out, index=False)
    print("wrote", a.out, "| rows", len(df), "| with parsed crystal", int(df.crystal_parsed.sum()))


if __name__ == "__main__":
    main()
