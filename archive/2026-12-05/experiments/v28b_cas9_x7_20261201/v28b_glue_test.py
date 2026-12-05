import ast, hashlib, json, sys, time
from pathlib import Path
import numpy as np, polars as pl
drv = Path('casmi_final_v28b.py').read_text(); t = ast.parse(drv)
code = '\n\n'.join(ast.get_source_segment(drv, n) for n in t.body if isinstance(n, ast.FunctionDef) and n.name in ('cas9_init', 'cas9_rescore'))
ns = {'np': np, 'json': json, 'hashlib': hashlib}; exec(code, ns)
M9 = ns['cas9_init'](Path('asset')); print('device', M9['dev'])
L = Path('/mnt/pmem1/casmi26/runs/L350F'); SRC = Path('/mnt/pmem1/casmi26/src')
P = pl.read_parquet(L/'prefilter'/'topk.parquet').filter(pl.col('src') == 1).with_columns(pl.col('mid').cast(pl.Utf8)).sort('mid', 'rank')
rows = {}
for f in ('groups_eval0.parquet', 'groups_eval1.parquet'):
    for r in pl.read_parquet(SRC/f).to_dicts():
        rows[str(r['mid'])] = [int(x) for x in r['rows']]
mids = [m for m in P['mid'].unique(maintain_order=True).to_list() if m in rows][:5]
need = sorted({i for m in mids for i in rows[m]})
T = pl.read_parquet('/home/knight2/casmi26/data/train.parquet', columns=['ms2_mzs', 'ms2_normalized_intensities', 'precursor_mz', 'ionization_mode', 'adduct', 'collision_energy_ev'])[need]
spec = {}
for i, r in zip(need, T.iter_rows(named=True)):
    ce = r.pop('collision_energy_ev'); r['ce'] = float(np.mean(ce)) if ce else None; spec[i] = r   # the driver's q carries mean eV as 'ce'
t0 = time.time(); ok = 0
for m in mids:
    w = P.filter(pl.col('mid') == m); sm = w['smiles'].to_list(); n = len(sm)
    s_fp = np.linspace(1, 0, n); h1 = s_fp.copy(); pop = np.zeros(n)
    out = ns['cas9_rescore'](M9, sm, s_fp, h1, pop, 0.3, [spec[i] for i in rows[m]], 2000)
    ok += 1; fin = np.isfinite(out); print(m, n, 'finite', int(fin.sum()), 'changed_top10', int((np.argsort(-out)[:10] != np.arange(10)).sum()))
print(json.dumps({'windows_ok': ok, 'seconds': round(time.time() - t0, 1)}))
