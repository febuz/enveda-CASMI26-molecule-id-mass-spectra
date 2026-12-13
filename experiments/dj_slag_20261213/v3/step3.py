#!/usr/bin/env python3
"""dj_slag v3 step 3 (PREREG_DJ_SLAG_V3_20261213.md): fit on U0 + R3DEV with the chosen setting and read V once. step3.py i|p   (i = with ISDB, p = without)"""
import json, sys
from pathlib import Path
import numpy as np, polars as pl, lightgbm as lgb
H = Path(__file__).resolve().parent; sys.path[:0] = [str(H), str(H.parent)]
import step1 as S, step2 as T, rerank as Q, rerank_v2 as R2, djfeat as F, isdbmod as X
if __name__ == '__main__':
    k = sys.argv[1]; out = H/f'v3{k}_report.json'; assert k in 'ip' and not out.exists(), 'V is read only once per version'
    o = json.loads((H/('step2_optuna.json' if k == 'i' else 'step2_optuna_noisdb.json')).read_text()); assert o['isdb'] == (k == 'i'); c = o['config']; arm = 'N' if k == 'i' else 'base'
    d = S.arm(T.pool(), arm); n = len(d['mids']); ms = S.fit(d, np.arange(n), c, Q.SEEDS, 16); [m.save_model(str(H/f'dj_slag_v3{k}_seed{s}.txt')) for m, s in zip(ms, Q.SEEDS)]
    if k == 'i': z = np.c_[S.isdb_cols(d['st'], d['isdb'])]; assert np.allclose(z, X.columns(d['st'], d['isdb']), equal_nan=True)
    gain = np.sum([m.feature_importance('gain') for m in ms], 0); rep = {'version': f'v3{k}', 'config': c, 'n_train': n, 'nested': o['nested'], 'gap': o['gap'], 'used_optuna': o['use_optuna'], 'features': d['names'], 'importance': sorted(([a, round(float(b), 4)] for a, b in zip(d['names'], gain/gain.sum())), key=lambda t: -t[1])[:16]}
    b = S.base('V'); v = S.arm(b, arm); i = np.arange(len(v['mids'])); s = F.prior(v['rank'], c['beta'])+np.mean([m.predict(v['X'], num_threads=16) for m in ms], 0); x, rule = R2.rr2(v, s, 'V')
    old = [lgb.Booster(model_file=str(H.parent/f'dj_slag_v2_seed{q}.txt')) for q in Q.SEEDS]; w, _ = R2.rr2(b, F.prior(b['rank'], 1.)+np.mean([m.predict(b['X'], num_threads=16) for m in old], 0), 'V'); e = Q.rr(b, -b['rank'].astype(float), 0.)
    rep['V'] = {'n': len(x), 'e5': round(float(e.mean()), 5), 'v2': round(float(w.mean()), 5), 'v3': round(float(x.mean()), 5), 'vs_v2': Q.boot(b['gk'], x-w), 'vs_e5': Q.boot(b['gk'], x-e), 'external_rule': rule}
    t = {r['molecule_id']: r['isdb'] for r in b['df'].with_columns(pl.Series('isdb', b['isdb'])).filter(pl.col('label') == 1).select('molecule_id', 'isdb').iter_rows(named=True)}; cov = np.array([m in t and np.isfinite(t[m]) for m in b['mids']]); rep['V']['answer_in_isdb'] = {'n': int(cov.sum()), **Q.boot(b['gk'][cov], (x-w)[cov])}; rep['V']['answer_not_in_isdb'] = {'n': int((~cov).sum()), **Q.boot(b['gk'][~cov], (x-w)[~cov])}
    r3 = o['nested']['optuna_vs_v2' if o['use_optuna'] else 'setting_vs_v2']; rep['test'] = {'1 genest minstens v2': r3['all']['delta'] >= 0, '2 V minstens v2': rep['V']['vs_v2']['delta'] >= 0, '3 geen R3DEV-klasse onder -0,005': min(r3[q]['delta'] for q in ('class1', 'class2', 'class3')) >= -.005}; rep['passed'] = all(rep['test'].values())
    np.save(H/f'V_rr_v3{k}.npy', x); out.write_text(json.dumps(rep, indent=1)); print(json.dumps({q: r for q, r in rep.items() if q != 'features'}, indent=1))
