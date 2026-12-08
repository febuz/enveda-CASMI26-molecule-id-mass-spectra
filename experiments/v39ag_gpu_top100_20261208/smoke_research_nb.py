"""Smoke test of the V39ag-FX research notebook on tiny synthetic panels (Claude, 8 December 2026).

Executes every code cell of the built notebook in one namespace, with the Kaggle paths pointed at a scratch dir and the
round counts cut down, so API and shape errors show up in seconds instead of after hours on Kaggle. Synthetic data only;
nothing here is a quality read. XGBoost and CatBoost run on the GPU given by CUDA_VISIBLE_DEVICES; the LightGBM cell runs
its API path on CPU here (tiny data) only to avoid an OpenCL context on a busy card.
Usage: CUDA_VISIBLE_DEVICES=1 python3 smoke_research_nb.py NOTEBOOK WORKDIR
"""
import json, sys, time, traceback
from pathlib import Path

import numpy as np
import polars as pl


def synth(d, seed=7):
    rng = np.random.default_rng(seed)
    feats = [f'f{i}' for i in range(10)] + ['emargin', 'dmargin', 'st_emax_gap', 'st_dmax_gap', 'pc_rank']
    keys_tr = [f'IKTRAIN{i:03d}' for i in range(60)]; keys_dv = [f'IKDEV{i:03d}' for i in range(20)]; keys_fr = [f'IKFRESH{i:03d}' for i in range(30)]
    def panel(path, cohorts, n_groups, start):
        rows = []
        for g in range(n_groups):
            coh = cohorts[g % len(cohorts)]; pool = keys_tr if coh == 'R3TRAIN' else keys_dv if coh == 'R3DEV' else keys_fr
            key = pool[rng.integers(len(pool))]; n = int(rng.integers(60, 160)); cls = ['class1', 'class2', 'class3'][g % 3] if coh != 'FRESHDEV' else ['class2', 'class3'][g % 2]
            lab = np.zeros(n, np.int64)
            if rng.random() < 0.9:
                lab[rng.integers(n)] = 1
            X = rng.normal(size=(n, len(feats))); X[:, 0] += 1.5 * lab; X[:, 1] += 0.8 * lab * X[:, 2]
            base = X[:, 0] * 0.6 + rng.normal(size=n)
            r = {'_group': [start + g] * n, 'key': [key] * n, 'cls': [cls] * n, 'mid': [f'm{start + g}'] * n, 'catv': ['x'] * n, 'cond': ['c'] * n,
                 'cohort': [coh] * n, 'cand_key': [f'C{int(v)}' for v in rng.integers(0, 400, n)], 'label': lab, 'draw': [0] * n,
                 'n_cand': [n] * n, 'n_spectra': [1] * n, 'baseline': base}
            r.update({f: X[:, j] for j, f in enumerate(feats)})
            rows.append(pl.DataFrame(r))
        pl.concat(rows).write_parquet(path)
    d.mkdir(parents=True, exist_ok=True)
    for i in range(8):
        panel(d / f'r3_p0{i}.parquet', ['R3TRAIN', 'R3TRAIN', 'R3TRAIN', 'R3DEV'], 24, 1000 * i)
    for i in range(2):
        panel(d / f'FRESHDEV_panels_FRESHDEV_p{i}.parquet', ['FRESHDEV'], 30, 50000 + 1000 * i)


def main():
    nb, work = Path(sys.argv[1]), Path(sys.argv[2])
    synth(work / 'input' / 'e5full'); (work / 'working').mkdir(parents=True, exist_ok=True)
    subs = [('/kaggle/input', str(work / 'input')), ('/kaggle/working', str(work / 'working')), ('n_estimators=2000', 'n_estimators=40'),
            ('iterations=2000', 'iterations=40'), ('early_stopping_rounds=100', 'early_stopping_rounds=10'), ('od_wait=100', 'od_wait=10'),
            ('lgb.early_stopping(100', 'lgb.early_stopping(10'), ('N_INTER = 16', 'N_INTER = 5'),
            ('MIN_KEEP, MAX_KEEP, SHADOW_PCT = 48, 600, 90.0', 'MIN_KEEP, MAX_KEEP, SHADOW_PCT = 8, 60, 90.0'),
            ("device_type='gpu'", "device_type='cpu'")]
    cells = [c for c in json.loads(nb.read_text())['cells'] if c['cell_type'] == 'code']
    ns = {'__name__': '__main__'}; t0 = time.monotonic()
    for i, c in enumerate(cells):
        src = ''.join(c['source'])
        if 'FX_SRC = ' not in src:
            for a, b in subs:
                src = src.replace(a, b)
        else:
            src = src.replace('/kaggle/working', str(work / 'working'))
        try:
            exec(compile(src, f'cell_{i}', 'exec'), ns)
        except Exception:
            print(f'SMOKE_FAIL code cell {i}'); traceback.print_exc(); sys.exit(1)
    rep = json.loads((work / 'working' / 'v39ag_fx' / 'report.json').read_text())
    print('SMOKE_OK', round(time.monotonic() - t0, 1), json.dumps({k: rep[k] for k in ('features', 'fx', 'shadow', 'fusion') if k in rep}, default=str)[:900])
    print('LGB', json.dumps(rep['cv'].get('lgb_fx', {}).get('oof', rep['cv'].get('lgb_fx')))[:300])


if __name__ == '__main__':
    main()
