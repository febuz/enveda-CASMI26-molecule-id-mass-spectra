"""Frozen DEV candidate-window diagnostic; see REACHABILITY_PREREG.md."""
import hashlib
import json
import re
from collections import defaultdict
from pathlib import Path
import numpy as np
import polars as pl
import rdkit
from rdkit import Chem

assert rdkit.__version__ == '2026.03.3'
assert 'pandas' not in __import__('sys').modules
ADDUCTS = ['[M+H]+','[M+NH4]+','[M+Na]+','[M+K]+','[M-H2O+H]+','[M-2H2O+H]+','[M]+',
           '[M-H]-','[M-H2O-H]-','[M+CH2O2-H]-','[M+C2H4O2-H]-','[M+Cl]-','[M]-',
           '[M+2H]2+','[M-2H]-','[2M+H]+','[2M+Na]+','[2M+NH4]+','[2M-H]-','[2M+K]+',
           '[2M+CH2O2-H]-','[2M+C2H4O2-H]-','[2M+Na-2H]-','[M+Na-2H]-','[M-H2O]+','<unk>']


def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def neutral_mass(mz, adduct):
    p = re.fullmatch(r'\[(\d*)M([^\]]*)\](\d*)([+-])', adduct or '')
    if not p or not np.isfinite(mz):
        return float('nan')
    parts = re.findall(r'([+-])(\d*)([A-Z][A-Za-z0-9]*)', p[2])
    if ''.join(s+n+f for s, n, f in parts) != p[2]:
        return float('nan')
    pt = Chem.GetPeriodicTable(); delta = 0.
    for sign, n, formula in parts:
        atoms = re.findall(r'([A-Z][a-z]?)(\d*)', formula)
        if ''.join(e+c for e, c in atoms) != formula:
            return float('nan')
        try:
            mass = sum(pt.GetMostCommonIsotopeMass(e)*int(c or 1) for e, c in atoms)
        except RuntimeError:
            return float('nan')
        delta += (1 if sign == '+' else -1)*int(n or 1)*mass
    n = int(p[1] or 1); z = int(p[3] or 1)*(1 if p[4] == '+' else -1)
    return (float(mz)*abs(z) - delta + z*.000548579909065)/n


root = next(Path('/kaggle/input').rglob('preparation_receipt.json')).parent
receipt = json.loads((root/'preparation_receipt.json').read_text())
assert receipt['status'] == 'PREPARED' and receipt['rdkit'] == '2026.03.3'
assert receipt['raw_train_sha256'] == '9423f90ec08b941a9646b535bf0606183e86ff0c5a297978f5a70693d41bcd98'
for name in ('structures.parquet', 'masses.npy', 'structure_roles.npy', 'spectrum_meta.npz'):
    assert sha(root/name) == receipt['files'][name], name
structures = pl.read_parquet(root/'structures.parquet')
keys = structures['metric_key'].to_list()
masses = np.load(root/'masses.npy', allow_pickle=False)
roles = np.load(root/'structure_roles.npy', allow_pickle=False)
assert len(set(keys)) == len(keys) == len(masses) == len(roles)
with np.load(root/'spectrum_meta.npz', allow_pickle=False) as f:
    meta = {key: f[key] for key in ('iid', 'valid', 'adduct', 'precursor')}
order = np.argsort(masses, kind='stable'); sorted_mass = masses[order]
dev_ids = np.flatnonzero(roles == 2)
first = {}
for row in np.flatnonzero(meta['valid']):
    iid = int(meta['iid'][row])
    if roles[iid] == 2:
        first.setdefault(iid, int(row))
records = []
for iid in dev_ids:
    row = first.get(int(iid)); rec = {'iid': int(iid), 'adduct': 'no_usable_spectrum'}
    if row is not None:
        idx = int(meta['adduct'][row]); rec['adduct'] = ADDUCTS[idx]
        mass = neutral_mass(float(meta['precursor'][row]), rec['adduct'])
    else:
        mass = float('nan')
    for ppm in (10, 20, 50):
        inside = np.array([], dtype=int)
        if np.isfinite(mass) and mass > 0:
            tol = max(.003, mass*ppm*1e-6)
            lo, hi = np.searchsorted(sorted_mass, [mass-tol, mass+tol], side='left')
            hi = np.searchsorted(sorted_mass, mass+tol, side='right')
            inside = order[lo:hi]
            inside = np.asarray(sorted(inside.tolist(), key=lambda i: (abs(float(masses[i])-mass), keys[i])), dtype=int)
        rec[str(ppm)] = {'pool': len(inside), 'truth_in_window': bool(int(iid) in inside),
                         'truth_top60_by_mass': bool(int(iid) in inside[:60])}
    records.append(rec)


def aggregate(rows):
    out = {'n': len(rows)}
    for ppm in (10, 20, 50):
        col = [r[str(ppm)] for r in rows]; n = len(rows)
        out[str(ppm)] = {'truth_window': sum(r['truth_in_window'] for r in col),
            'truth_top60_by_mass': sum(r['truth_top60_by_mass'] for r in col),
            'window_recall': sum(r['truth_in_window'] for r in col)/n if n else None,
            'top60_recall': sum(r['truth_top60_by_mass'] for r in col)/n if n else None,
            'mean_pool': float(np.mean([r['pool'] for r in col])) if n else None,
            'p95_pool': float(np.quantile([r['pool'] for r in col], .95)) if n else None}
    return out


out = {'scope': 'one first usable spectrum per DEV identity; prepared-universe mass diagnostic only',
       'prepared_receipt_sha256': sha(root/'preparation_receipt.json'), 'raw_train_sha256': receipt['raw_train_sha256'],
       'candidate_universe': len(keys), 'dev_identities': len(dev_ids), 'without_usable_spectrum': len(dev_ids)-len(first),
       'classes': None, 'holdout_evaluated': False, 'official_submission': False,
       'rdkit': rdkit.__version__, 'pandas_imported': 'pandas' in __import__('sys').modules,
       'overall': aggregate(records), 'by_adduct': {a: aggregate([r for r in records if r['adduct'] == a])
                                                    for a in sorted({r['adduct'] for r in records})}}
Path('/kaggle/working/reachability_report.json').write_text(json.dumps(out, indent=2, allow_nan=False)+'\n')
print(json.dumps(out, indent=2, allow_nan=False))
