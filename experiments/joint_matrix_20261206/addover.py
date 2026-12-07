"""Add-over rule between two gated arms (Claude, 6 December 2026; PREREG_P1_P3 addenda E1SF / E1SD / E1SA).

X replaces E1S only if R3DEV dS3 (X - E1S) >= +0.004 with lo90 > 0 and FRESHDEV dS3 (X - E1S) lo90 >= -0.005, and X passes
S3 legs 1-3 on its own. Paired per-view deltas of the gated arms (e_arms.py writes {r3dev,freshdev}_gated_views_{arm}.parquet
and views_universe.parquet). Same S3 weights, strata renormalisation and identity bootstrap (2,000, seed 20261206) as e_arms.
Usage: python3 addover.py E_ARMS_DIR ARM_X ARM_BASE
"""
import json, sys
from pathlib import Path
import numpy as np
import polars as pl

D, AX, AB = Path(sys.argv[1]), sys.argv[2], sys.argv[3]
S3W = {'lock_c1': 0.128, 'lock_c23': 0.842, 'unlocked': 0.030}
uni = pl.read_parquet(D / 'views_universe.parquet')
out = {'what': 'add-over, paired gated arms', 'x': AX, 'base': AB}
for cohort, nm in (('R3DEV', 'r3dev'), ('FRESHDEV', 'freshdev')):
    va = pl.read_parquet(D / f'{nm}_gated_views_{AX}.parquet'); vb = pl.read_parquet(D / f'{nm}_gated_views_{AB}.parquet')
    t = uni.filter(pl.col('cohort') == cohort).join(va.select('_group', 'rr'), on='_group', how='left').join(
        vb.select('_group', pl.col('rr').alias('rr_b')), on='_group', how='left').with_columns(pl.col('rr').fill_null(0.0), pl.col('rr_b').fill_null(0.0))
    keys = sorted(set(t['key'].to_list())); kidx = {k: i for i, k in enumerate(keys)}; ki = np.array([kidx[k] for k in t['key'].to_list()])
    dl = (t['rr'] - t['rr_b']).to_numpy(); sr = t['stratum'].to_numpy()

    def s3(w):
        ww = w[ki]; r = {s: (ww[sr == s] * dl[sr == s]).sum() / ww[sr == s].sum() for s in S3W if (sr == s).any() and ww[sr == s].sum() > 0}
        return sum(S3W[s] * r[s] for s in r) / sum(S3W[s] for s in r)
    pt = s3(np.ones(len(keys))); rng = np.random.default_rng(20261206)
    bs = [s3(np.bincount(rng.integers(0, len(keys), len(keys)), minlength=len(keys)).astype(float)) for _ in range(2000)]
    out[cohort] = {'dS3': round(float(pt), 4), 'ci90': [round(float(np.percentile(bs, 5)), 4), round(float(np.percentile(bs, 95)), 4)],
                   'views': t.height, 'views_differ': int((dl != 0).sum())}
r, f = out['R3DEV'], out['FRESHDEV']
out['add_over'] = bool(r['dS3'] >= 0.004 and r['ci90'][0] > 0 and f['ci90'][0] >= -0.005)
out['note'] = 'add_over is necessary, not sufficient: X must also pass S3 legs 1-3 in its own e_arms report'
print(json.dumps(out, indent=1)); (D / f'addover_{AX}_vs_{AB}.json').write_text(json.dumps(out, indent=1))
