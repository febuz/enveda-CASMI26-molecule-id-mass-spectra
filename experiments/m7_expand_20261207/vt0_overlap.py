"""Read 2 of PREREG_TRACKB addendum TB-M7 (Claude, 7 December 2026): how much of M7 is already in vt0 (label-free).

(a) Share: a seeded random sample of M7 tier candidates (formal charge 0, not in PubChem, not a seed). For each sampled row,
    the vt0 rows within +-2 ppm of its exact mass are read from the memory-mapped vt0 arrays (vt_mass/vt_off/vt_smiles, as in
    the base's vt_core.window). The row counts as "in vt0" if one of them has the same standard IK14.
(b) Recovered panel identities: for every key in measure_step1s.json 'recovered_keys_absent', the vt0 rows within +-2 ppm of
    the truth mass are checked for that key, as a standard IK14 or as a metric key (RemoveStereo -> canonical tautomer).
The metric key comes from m7_expand.metric_key_of, the code that produced the measure read.
Usage: python3 vt0_overlap.py --pack pack_v1 --vt0 vt0_ref --measure measure_step1s.json --panel in/pubchem_coverage_per_identity.parquet
       --out vt0_overlap.json [--sample 50000] [--workers 24]
"""
import argparse, json, sys
from multiprocessing import get_context
from pathlib import Path

import numpy as np

_V = {}


def _init(vt0):
    _V['mass'] = np.load(Path(vt0) / 'vt_mass.npy', mmap_mode='r')
    _V['off'] = np.load(Path(vt0) / 'vt_off.npy', mmap_mode='r')
    _V['smi'] = np.load(Path(vt0) / 'vt_smiles.npy', mmap_mode='r')


def _window_smiles(mass, ppm=2.0):
    m = _V['mass']
    a = int(np.searchsorted(m, mass * (1 - ppm * 1e-6), 'left')); b = int(np.searchsorted(m, mass * (1 + ppm * 1e-6), 'right'))
    if b <= a:
        return []
    off = np.asarray(_V['off'][a:b + 1]).astype(np.int64)
    raw = bytes(_V['smi'][off[0]:off[-1]]); base = off[0]
    return [raw[off[i] - base:off[i + 1] - base].decode('ascii', 'replace') for i in range(b - a)]


def _ik14(smi):
    from rdkit import Chem
    m = Chem.MolFromSmiles(smi)
    return Chem.MolToInchiKey(m)[:14] if m is not None else None


def _share_task(args):
    from rdkit import RDLogger
    RDLogger.DisableLog('rdApp.*')
    ik, mass = args
    ws = _window_smiles(mass)
    return ik, len(ws), any(_ik14(s) == ik for s in ws)


def _panel_task(args):
    from rdkit import Chem, RDLogger
    RDLogger.DisableLog('rdApp.*')
    import m7_expand as M
    key, mass = args
    ws = _window_smiles(mass)
    hit = False
    for s in ws:
        mol = Chem.MolFromSmiles(s)
        if mol is None:
            continue
        if Chem.MolToInchiKey(mol)[:14] == key or M.metric_key_of(mol) == key:
            hit = True; break
    return key, len(ws), hit


def main():
    ap = argparse.ArgumentParser()
    for n in ('pack', 'vt0', 'measure', 'panel', 'out'):
        ap.add_argument('--' + n, required=True)
    ap.add_argument('--sample', type=int, default=50000); ap.add_argument('--workers', type=int, default=24)
    a = ap.parse_args()
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import polars as pl
    lf = pl.scan_parquet(str(Path(a.pack) / 'm7_expand_*.parquet'))
    tier = (lf.filter((pl.col('formal_charge') == 0) & ~pl.col('in_pubchem') & ~pl.col('in_seeds'))
            .select('ik14_std', 'exact_mass').collect())
    samp = tier.sample(n=min(a.sample, tier.height), seed=20261207)
    rec = json.loads(Path(a.measure).read_text()).get('recovered_keys_absent', [])
    panel = pl.read_parquet(a.panel).filter(pl.col('key').is_in(rec)).select('key', 'truth_exact_mass')
    ctx = get_context('spawn')
    with ctx.Pool(a.workers, initializer=_init, initargs=(a.vt0,)) as p:
        share = list(p.imap_unordered(_share_task, zip(samp['ik14_std'].to_list(), samp['exact_mass'].to_list()), chunksize=200))
        prs = list(p.imap_unordered(_panel_task, zip(panel['key'].to_list(), panel['truth_exact_mass'].to_list())))
    n_in = sum(1 for _, _, h in share if h)
    wsz = np.array([w for _, w, _ in share])
    rep = {'tier_rows': tier.height, 'sample': len(share), 'sample_seed': 20261207, 'ppm': 2.0,
           'share_in_vt0': round(n_in / max(len(share), 1), 4), 'in_vt0': n_in,
           'vt0_rows_per_2ppm_window': dict(zip(('median', 'p90', 'max'), np.percentile(wsz, [50, 90, 100]).round(1).tolist())) if len(wsz) else None,
           'recovered_absent_keys': len(rec), 'recovered_absent_also_in_vt0': sorted(k for k, _, h in prs if h),
           'recovered_absent_not_in_vt0': sorted(k for k, _, h in prs if not h),
           'prereg': 'PREREG_TRACKB.md addendum TB-M7 (22:41 UTC 07-12), read 2'}
    Path(a.out).write_text(json.dumps(rep, indent=1))
    print(json.dumps(rep))


if __name__ == '__main__':
    main()
