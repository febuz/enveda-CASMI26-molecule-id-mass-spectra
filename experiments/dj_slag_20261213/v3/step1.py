#!/usr/bin/env python3
"""dj_slag v3 step 1b (PREREG_DJ_SLAG_V3_20261213.md): base, N, M and the sham S on U0 out of fold, three fold splits. No test set is opened."""
import hashlib, json, sys
from pathlib import Path
import numpy as np, polars as pl, lightgbm as lgb
H = Path(__file__).resolve().parent; sys.path[:0] = [str(H), str(H.parent)]
import rerank as Q, rerank_v2 as R2, djfeat as F
from joblib import Parallel, delayed


def isdb_cols(st, x, neutral=True):
    z, gap = np.full(len(x), np.nan), np.full(len(x), np.nan)
    for a, b in zip(st[:-1], st[1:]):
        v = x[a:b]; k = np.isfinite(v)
        if not k.any(): continue
        sd = v[k].std(); z[a:b][k] = (v[k]-v[k].mean())/sd if sd > 1e-9 else 0.; gap[a:b][k] = v[k].max()-v[k]
        if neutral: z[a:b][~k] = 0.; gap[a:b][~k] = v[k].max()-v[k].mean()
    return z, gap


def base(n='U0'):
    d = R2.load(n, ['ums']); d['isdb'] = d['df'].join(pl.read_parquet(H/f'isdb_{n}.parquet'), on=['molecule_id', 'cand_key'], how='left', maintain_order='left')['isdb'].to_numpy().astype(float); return d


def arm(d, kind, seed=0):
    if kind == 'base': return d
    x = d['isdb'].copy()
    if kind == 'S':
        g = np.random.default_rng(seed)
        for a, b in zip(d['st'][:-1], d['st'][1:]): k = a+np.flatnonzero(np.isfinite(x[a:b])); x[k] = x[g.permutation(k)]
    z, gap = isdb_cols(d['st'], x, kind != 'M'); e = dict(d); e['X'] = np.c_[d['X'], z, gap].astype(np.float32); e['names'] = d['names']+['z_isdb', 'gap_isdb']; e['mono'] = d['mono']+[1, -1]; return e


def folds(gk, k, rep): return np.array([int.from_bytes(hashlib.sha256((f'{rep}|' if rep else '').encode()+str(g).encode()).digest()[:4], 'big') % k for g in gk])


def params(c, mono, th): return dict(objective='lambdarank', metric='None', learning_rate=c['lr'], num_leaves=c['leaves'], max_depth=c.get('depth', 4), min_data_in_leaf=c['min_leaf'], lambda_l2=c['l2'], feature_fraction=c['ff'], bagging_fraction=c['bag'], bagging_freq=1, lambdarank_truncation_level=30, num_threads=th, verbosity=-1, deterministic=True, force_row_wise=True, monotone_constraints=mono)


V2 = dict(beta=1., leaves=7, min_leaf=200, l2=20., lr=.03, rounds=300, ff=.7, bag=.8)


def fit(d, mols, c, seeds=Q.SEEDS, th=4):
    i, g = Q.rows(d, mols); return [lgb.train(dict(params(c, d['mono'], th), seed=s), lgb.Dataset(d['X'][i], label=d['y'][i], group=g, feature_name=d['names'], init_score=F.prior(d['rank'][i], c['beta'])), num_boost_round=c['rounds']) for s in seeds]


def rr_on(d, ms, c, mols, th=4):
    out = []
    for m in mols:
        a, b = d['st'][m], d['st'][m+1]; out.append((a, b))
    ix = np.concatenate([np.arange(a, b) for a, b in out]); s = F.prior(d['rank'][ix], c['beta'])+np.mean([m.predict(d['X'][ix], num_threads=th) for m in ms], 0); st = np.r_[0, np.cumsum([b-a for a, b in out])]; y = d['y'][ix]
    return np.array([next((1./(k+1) for k, q in enumerate(p[:25]) if y[q]), 0.) for p in F.final_order(st, s, d['libmax'][ix], F.SHIELD)])


def oof(d, c, k=5, rep=0, seeds=Q.SEEDS):
    f = folds(d['gk'], k, rep); r, t = np.zeros(len(f)), []
    for q in range(k): tr, te = np.flatnonzero(f != q), np.flatnonzero(f == q); ms = fit(d, tr, c, seeds); r[te] = rr_on(d, ms, c, te); t.append(rr_on(d, ms, c, tr).mean())
    return r, float(np.mean(t))


if __name__ == '__main__':
    d = base(); jobs = [('base', 0), ('N', 0), ('M', 0)]+[('S', s) for s in range(1, 6)]; arms = {j: arm(d, *j) for j in jobs}
    res = Parallel(n_jobs=12, max_nbytes='1M')(delayed(oof)(arms[j], V2, 5, r) for j in jobs for r in range(3)); it = iter(res); rr = {j: [next(it) for _ in range(3)] for j in jobs}; m = {j: np.mean([x[0] for x in rr[j]], 0) for j in jobs}; b = m[('base', 0)]; rep = {}
    x = d['isdb']; y = d['y'] == 1; hit = []
    for a, q in zip(d['st'][:-1], d['st'][1:]):
        v, t = x[a:q], np.flatnonzero(y[a:q])
        if len(t) and np.isfinite(v[t[0]]) and np.isfinite(v).sum() > 1: w = v[np.isfinite(v)]; hit.append([1./(1+(w > v[t[0]]).sum()+((w == v[t[0]]).sum()-1)/2), np.mean(1./np.arange(1, len(w)+1)), 1./(1+np.argsort(np.argsort(-v[np.isfinite(v)]*0+np.arange(len(w))))[np.flatnonzero(np.isfinite(v)).tolist().index(t[0])])])
    rep['isdb_alone_within_covered'] = dict(zip(('mrr', 'chance', 'e5_order_same_candidates'), np.round(np.mean(hit, 0), 4).tolist()), molecules=len(hit))
    for j in jobs: rep['-'.join(map(str, j))] = {'mrr': round(float(m[j].mean()), 5), 'per_split': [round(float(q[0].mean()), 5) for q in rr[j]], 'train': round(float(np.mean([q[1] for q in rr[j]])), 5), **({'vs_base': Q.boot(d['gk'], m[j]-b)} if j[0] != 'base' else {})}
    s = np.mean([m[('S', q)] for q in range(1, 6)], 0); rep['N_vs_S'] = Q.boot(d['gk'], m[('N', 0)]-s); rep['S_vs_base'] = Q.boot(d['gk'], s-b); rep['M_vs_N'] = Q.boot(d['gk'], m[('M', 0)]-m[('N', 0)]); rep['isdb_in'] = bool(m[('N', 0)].mean() > b.mean() and m[('N', 0)].mean() > s.mean()); rep['variant'] = 'M' if m[('M', 0)].mean() >= m[('N', 0)].mean()+.002 else 'N'
    print(json.dumps(rep, indent=1)); (H/'step1_report.json').write_text(json.dumps(rep, indent=1))
