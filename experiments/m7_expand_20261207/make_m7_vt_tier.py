"""Convert the packed M7 bands into a VT EXTRA tier (Claude, 7 December 2026; PREREG_TRACKB addendum TB-M7, 22:41 UTC).

Layout, read from the base kernel's vt_core._tier (cell 34, body sha256 f9adc25c...):
  <pre>mass.npy    float64, ascending (searchsorted per query window, -3.0..+4.6 ppm)
  <pre>off.npy     int64, length n+1, byte offsets into the SMILES blob
  <pre>smiles.npy  uint8 ASCII blob
  <pre>pc.npy      int8, optional (absent = every row counts as a PubChem compound); here in_pubchem
  prior file     one float16 per row (W_LP 0.25); here a constant, the median of vt0's vt_lp_e1 (no tuning)
The prefix is 'm7_'. A 'vt_' prefix would make _tier load vt0's own pid/lp arrays and fail its length asserts.

Rows kept: formal_charge 0, not in PubChem, not a seed (seeds are COCONUT/train structures the pool already holds), ASCII SMILES.
The pack is already one row per standard IK14; the VT stage de-duplicates by metric key at runtime.
Usage: python3 make_m7_vt_tier.py --pack pack_v1 --out vt_tier_v1 --lp-const <median of vt_lp_e1> --lp-source "<how it was computed>"
"""
import argparse, glob, hashlib, json
from pathlib import Path

import numpy as np
import polars as pl


def sha_file(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 22), b''):
            h.update(b)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--pack', required=True); ap.add_argument('--out', required=True)
    ap.add_argument('--lp-const', type=float, required=True); ap.add_argument('--lp-source', required=True)
    a = ap.parse_args()
    files = sorted(glob.glob(str(Path(a.pack) / 'm7_expand_*.parquet')))
    assert files, 'no packed bands'
    lf = pl.scan_parquet(files)
    n_all = lf.select(pl.len()).collect().item()
    df = (lf.filter((pl.col('formal_charge') == 0) & ~pl.col('in_pubchem') & ~pl.col('in_seeds'))
          .select('isomeric_smiles', 'exact_mass', 'in_pubchem').collect().sort('exact_mass'))
    enc, keep = [], []
    for i, s in enumerate(df['isomeric_smiles'].to_list()):
        try:
            enc.append(s.encode('ascii')); keep.append(i)
        except (UnicodeEncodeError, AttributeError):
            pass
    n_non_ascii = df.height - len(keep)
    df = df[keep] if n_non_ascii else df
    mass = df['exact_mass'].to_numpy().astype(np.float64)
    assert np.all(np.diff(mass) >= 0), 'mass not ascending'
    lens = np.fromiter((len(e) for e in enc), np.int64, len(enc))
    off = np.zeros(len(enc) + 1, np.int64); np.cumsum(lens, out=off[1:])
    blob = np.frombuffer(b''.join(enc), np.uint8)
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    arrays = {'m7_mass.npy': mass, 'm7_off.npy': off, 'm7_smiles.npy': blob,
              'm7_pc.npy': df['in_pubchem'].cast(pl.Int8).to_numpy().astype(np.int8),
              'm7_lp.npy': np.full(len(mass), a.lp_const, np.float16)}
    for name, arr in arrays.items():
        np.save(out / name, arr)
    pack_man = Path(a.pack) / 'manifest.json'
    man = {'builder': 'claude', 'source': 'm7_expand_rules_v1 step 1, packed', 'pack_manifest_sha256': sha_file(pack_man) if pack_man.exists() else None,
           'rows_in_pack': n_all, 'rows_in_tier': int(len(mass)), 'rows_dropped_non_ascii': n_non_ascii,
           'filters': 'formal_charge == 0, in_pubchem false, in_seeds false', 'prefix': 'm7_',
           'lp_const': a.lp_const, 'lp_source': a.lp_source, 'mass_range': [float(mass[0]), float(mass[-1])] if len(mass) else None,
           'files': {n: {'sha256': sha_file(out / n), 'bytes': (out / n).stat().st_size} for n in arrays},
           'vt_cfg_line': "VT_CFG['EXTRA'] = [['m7_mass.npy', 'm7_lp.npy']]", 'track_tags': ['A'],
           'prereg': 'PREREG_TRACKB.md addendum TB-M7 (22:41 UTC 07-12)'}
    (out / 'manifest.json').write_text(json.dumps(man, indent=1))
    print(json.dumps({k: v for k, v in man.items() if k != 'files'}))


if __name__ == '__main__':
    main()
