"""R3 parity gate (Claude, 29-11; advisor: parity before fan-out). Re-runs the FRESHDEV harness (harness_t9_fresh.py, the exact T1-cc
flags and the fold-safe v5 FPNet) on node2 for the first N groups, then diffs every panel column per (mid, cls, cand_key) against the
existing FRESHDEV panels (built on Colab, used by the lever lab / S1d_v7 = V26e line). Pass = same candidate sets and max |diff| <= 1e-4
on every numeric column (fp columns reported separately). Only after a pass do the R3 parts fan out.
Usage (node2): python3 r3_parity_freshdev.py --n 24"""
from __future__ import annotations
import argparse, json, os, subprocess, sys, time
from pathlib import Path
import numpy as np
import polars as pl
BASE = Path('/mnt/pmem1/casmi26/runs/r3'); SRC = BASE/'src'; DATA = BASE/'data'; OUT = BASE/'parity'
OLD = Path('/mnt/pmem1/casmi26/runs/s1v7/panels'); ENS = Path('/mnt/pmem1/casmi26/data/ensemble_assets')
V5 = Path('/mnt/pmem1/casmi26/runs/r3/data/casmi26-fpnet-foldsafe-v5/fpnet')   # fix 30-11: the exact Kaggle v5 output (MLP head) the FRESHDEV panels used
FRESH = Path('/mnt/pmem1/casmi26/submit_repo/reports/fresh_np_manifest/fresh_np_manifest.parquet')


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--n', type=int, default=24); ap.add_argument('--skip-run', action='store_true'); a = ap.parse_args()
    inp = json.loads((BASE/'inputs.json').read_text()); OUT.mkdir(parents=True, exist_ok=True); t0 = time.time()
    model = next(p for p in Path('/mnt/pmem1/casmi26/runs/s1v7/data').rglob('experimental_ranker.txt'))
    if not a.skip_run:
        args = ['--train', '/home/knight2/casmi26/data/train.parquet', '--test', '/home/knight2/casmi26/data/test.parquet', '--assets', str(ENS), '--model', str(model),
                '--cache', inp['cache'], '--out', str(OUT), '--validation-manifest', str(ENS/'validation_manifest.parquet'),
                '--audit-keys-json', (BASE/'audit_keys.json').read_text(), '--part', 'eval', '--expansion', inp['expansion'], '--t9-cap', str(a.n), '--fpnet', str(V5),
                '--t9-part', '0', '--t9-nparts', '1', '--t9-split', 'FRESHDEV', '--t2-k', '80', '--t2-two-step-top', '20', '--novel-hide', 'truth',
                '--pubchem-layer', inp['layer'], '--pubchem-k', '500', '--pubchem-popw', '0.3', '--pubchem-k2', '300']
        env = {**os.environ, 'PYTHONPATH': str(SRC), 'PYTHONUNBUFFERED': '1', 'CASMI_FRESH_MANIFEST': str(FRESH), 'CUDA_VISIBLE_DEVICES': '',
               'OMP_NUM_THREADS': '2', 'MKL_NUM_THREADS': '2', 'POLARS_MAX_THREADS': '4'}
        with open(OUT/'harness.log', 'w') as fh:
            rc = subprocess.run(['nice', '-n', '19', sys.executable, str(SRC/'harness_t9_fresh.py'), *args], cwd=str(SRC), env=env, stdout=fh, stderr=subprocess.STDOUT).returncode
        assert rc == 0, f'harness rc {rc}'
    new = pl.read_parquet(sorted((OUT/'panels').glob('*.parquet')))
    old = pl.read_parquet(sorted(OLD.glob('panels_FRESHDEV_p*/panels/*.parquet'))).filter(pl.col('mid').is_in(new['mid'].unique().to_list()))
    k = ['mid', 'cls', 'cand_key']
    sn = set(map(tuple, new.select(k).rows())); so = set(map(tuple, old.select(k).rows()))
    rep = {'groups_new': new['mid'].n_unique(), 'groups_old_matched': old['mid'].n_unique(), 'rows_new': new.height, 'rows_old': old.height,
           'only_new': len(sn - so), 'only_old': len(so - sn), 'seconds': round(time.time()-t0)}
    j = new.join(old, on=k, how='inner', suffix='_old'); diffs = {}
    for c in new.columns:
        if c in k or c+'_old' not in j.columns or not new.schema[c].is_numeric():
            continue
        x = j[c].cast(pl.Float64).to_numpy(); y = j[c+'_old'].cast(pl.Float64).to_numpy(); ok = np.isfinite(x) & np.isfinite(y)
        d = float(np.max(np.abs(x[ok]-y[ok]))) if ok.any() else 0.; nan_mis = int((np.isfinite(x) != np.isfinite(y)).sum())
        if d > 1e-4 or nan_mis:
            diffs[c] = {'max_abs': d, 'nan_mismatch': nan_mis}
    for c in ('label', 'pubchem', 'expansion', 't2'):
        if c in new.columns and c+'_old' in j.columns:
            rep[f'{c}_equal'] = bool((j[c].cast(pl.String).fill_null('') == j[c+'_old'].cast(pl.String).fill_null('')).all())   # t2 is a string column
    rep['numeric_diffs'] = diffs; rep['fp_only'] = all(c.startswith('fp') or 'fusion' in c or c in ('rk',) for c in diffs)
    rep['pass'] = rep['only_new'] == 0 and rep['only_old'] == 0 and not diffs
    (OUT/'parity_report.json').write_text(json.dumps(rep, indent=1)); print(json.dumps(rep, indent=1))


if __name__ == '__main__':
    main()
