#!/usr/bin/env python3
"""dj_slag v5-ext: every v5 head refitted on the CAS9-2.5M features of epoch 23 (slots 3 and 4, 14-12-2026, claude casusindex). CPU, fixed settings, nothing is searched, set V is not scored.
v3 ranker (3 seeds, 62 features) | rank90 + binary90 (5 folds) | head14 (5 folds, 102 features) | xgb_pc (5) | PyCaret teacher -> pc_distill (5) | place-1 swap model A (3 seeds, 358 features)."""
import hashlib, itertools, json, sys, time
from pathlib import Path
C = Path(__file__).resolve().parent; sys.argv = ['fit.py', 'ep23']; sys.path.insert(0, str(C))
import fit as B   # writes the epoch-23 frames in this folder and gives wide(), base(), the settings and the 96 columns
import numpy as np, polars as pl, lightgbm as lgb, xgboost as xgb
from joblib import Parallel, delayed
S, T, Q, F, CM, R2 = B.S, B.T, B.Q, B.F, B.CM, B.R2; K1 = B.K1; H = B.H; FAST = H/'risk4codex/fast/automl'; M = C/'models_v5x'; M.mkdir(exist_ok=True); T0 = time.time()
def log(*a): print(f'[{time.time()-T0:4.0f}s]', *a, flush=True)
V5 = K1/'experimenten_20261214/finale_v5'; sys.path.insert(0, str(H/'v4w')); import wisselmod as WM
src = (V5/'v5mod.py').read_text(); names90 = eval(src[src.index('ALL_COLS_90 = [')+14:src.index(']', src.index('ALL_COLS_90 = ['))+1])
d = S.arm(T.pool(), 'N'); n = len(d['mids']); b = B.B['R3DEV']; ix = np.concatenate([np.arange(b['st'][m], b['st'][m+1]) for m in np.flatnonzero(B.keep['R3DEV'])]); par = Parallel(n_jobs=24, max_nbytes='1M')
X = np.concatenate([B.wide(B.B['U0'], par)[1], B.wide(b, par)[1][ix]])[:, :90]; hit = np.concatenate([B.B['U0']['static'][2], b['static'][2][ix]]); smi = np.array(list(B.B['U0']['static'][3])+list(np.array(b['static'][3], dtype=object)[ix]), dtype=object)
assert d['names']+CM.EXTRA == names90 and X.shape[1] == 90 and np.array_equal(X[:, :62], d['X'].astype(np.float32), equal_nan=True) and n == 1873; st, y, rank, gk, c = d['st'], d['y'], d['rank'], d['gk'], B.c; fold = S.folds(gk, 5, 0); rows = np.repeat(fold, np.diff(st)); every = np.arange(n); log('features', X.shape, 'molecules', n)
th = lambda k, f: Parallel(n_jobs=k, prefer='threads')(f)
# 1 v3 ranker; must equal the one session 1907 fitted on the same features
for m, s in zip(S.fit(d, every, c, Q.SEEDS, 16), Q.SEEDS): m.save_model(str(M/f'dj_slag_seed{s}.txt'))
ref = K1/'experimenten_20261214/cas9nova/comb/models_ep23'; same = [(M/f'dj_slag_seed{s}.txt').read_bytes() == (ref/f'dj_slag_seed{s}.txt').read_bytes() for s in Q.SEEDS]; p = [np.abs(lgb.Booster(model_file=str(M/f'dj_slag_seed{s}.txt')).predict(d['X'][:50000])-lgb.Booster(model_file=str(ref/f'dj_slag_seed{s}.txt')).predict(d['X'][:50000])).max() for s in Q.SEEDS]; log('v3 ranker, byte-equal to 1907:', same, 'max diff', max(p)); assert max(p) < 1e-6
# 2 base models
def lgbase(mols, kind, k):
    i, g = Q.rows(d, mols); r = kind == 'lambdarank'; q = dict(objective=kind, learning_rate=.04, num_leaves=9, max_depth=4, min_data_in_leaf=150, lambda_l2=25, feature_fraction=.7, bagging_fraction=.8, bagging_freq=1, num_threads=k, force_col_wise=True, verbosity=-1, seed=141, max_bin=127)
    return lgb.train(q, lgb.Dataset(X[i], label=y[i], group=g if r else None, init_score=-np.log(rank[i]) if r else None), num_boost_round=180)
def pair(i, j):
    a, z = np.flatnonzero((fold != i) & (fold != j)), np.flatnonzero((rows == i) | (rows == j)); return (i, j), z, np.column_stack([m.predict(d['X'][z], num_threads=3) for m in S.fit(d, a, c, Q.SEEDS, 3)]+[lgbase(a, k, 3).predict(X[z], raw_score=True, num_threads=3) for k in ('lambdarank', 'binary')])
def single(k, kind): lgbase(np.flatnonzero(fold != k), kind, 3).save_model(str(M/f'{kind}90_fold{k}.txt'))
PZ = {q: (z, v) for q, z, v in th(10, (delayed(pair)(i, j) for i, j in itertools.combinations(range(5), 2)))}; th(10, (delayed(single)(k, q) for k in range(5) for q in ('lambdarank', 'binary'))); log('base models')
# 3 head14
sub = lambda mols: (np.concatenate([np.arange(st[m], st[m+1]) for m in mols]), np.r_[0, np.cumsum(np.diff(st)[mols])]); h0, h1 = np.full(len(X), np.nan), np.full(len(X), np.nan)
prm = dict(objective='rank:ndcg', tree_method='hist', max_bin=128, max_depth=3, eta=.025, min_child_weight=5, reg_lambda=30, nthread=30, seed=143, lambdarank_num_pair_per_sample=25, subsample=.85, colsample_bytree=.8)
for k in range(5):
    G, off, outside = np.full((len(X), 102), np.nan, np.float32), np.full(len(X), np.nan), []
    for j in range(5):
        if j == k: continue
        z, v = PZ[tuple(sorted((k, j)))]; m = rows[z] == j; r, s = sub(np.flatnonzero(fold == j)); assert np.array_equal(r, z[m]); G[r], off[r] = CM.context(X[r], s, rank[r], d['isdb'][r], v[m]); outside.append(v[~m])
    r, s = sub(np.flatnonzero(fold == k)); x, h0[r] = CM.context(X[r], s, rank[r], d['isdb'][r], np.mean(outside, 0)); i, g = Q.rows(d, np.flatnonzero(fold != k)); assert np.isfinite(off[i]).all()
    m = xgb.train(prm, xgb.QuantileDMatrix(G[i], label=y[i], group=g, base_margin=off[i], max_bin=128, nthread=30), num_boost_round=140); m.save_model(str(M/f'head14_fold{k}.json')); h1[r] = m.predict(xgb.DMatrix(x, base_margin=h0[r], nthread=30))
log('head14')
# 4 PyCaret settings of 14-12: xgb_pc = the best XGBoost setting per fold; the teacher = the winner per fold; pc_distill = regressor on the teacher
win, bx = {}, {}
for l in (FAST/'pc150/trials.jsonl').read_text().splitlines():
    k, _, v, fam, kw = json.loads(l); t = (v, kw['random_state'], fam)
    if k not in win or t > win[k][0]: win[k] = (t, fam, kw)
    if fam == 'xgb' and (k not in bx or v > bx[k][0]): bx[k] = (v, kw)
clip = lambda p: np.clip(p, -np.log(1e8-1), np.log(1e8-1))
def xpc(k): a = rows != k; m = xgb.XGBClassifier(tree_method='hist', n_jobs=7, **bx[k][1]).fit(X[a], y[a]); m.save_model(str(M/f'xgb_pc_fold{k}.json')); return k, m.predict_proba(X[~a])[:, 1]
def teacher(k):
    a = rows != k; fam, kw = win[k][1:]
    if fam == 'cat': from catboost import CatBoostClassifier; return k, clip(CatBoostClassifier(verbose=False, allow_writing_files=False, thread_count=7, border_count=128, **kw).fit(X[a], y[a]).predict(X[~a], prediction_type='RawFormulaVal'))
    return k, clip(xgb.XGBClassifier(tree_method='hist', n_jobs=7, **kw).fit(X[a], y[a]).predict(X[~a], output_margin=True).astype(float))
XP, TE, DI = (np.full(len(X), np.nan) for _ in range(3))
for k, v in th(5, (delayed(xpc)(k) for k in range(5))): XP[rows == k] = v
for k, v in th(5, (delayed(teacher)(k) for k in range(5))): TE[rows == k] = v
def dis(k): a = rows != k; m = xgb.XGBRegressor(n_estimators=500, learning_rate=.05, max_depth=5, min_child_weight=10, subsample=.85, colsample_bytree=.8, reg_lambda=5., tree_method='hist', n_jobs=7, random_state=100+k).fit(X[a], TE[a], verbose=False); m.save_model(str(M/f'pc_distill_fold{k}.json')); return k, m.predict(X[~a])
for k, v in th(5, (delayed(dis)(k) for k in range(5))): DI[rows == k] = v
log('PyCaret terms', [win[k][1] for k in range(5)])
# 5 out-of-fold v3 scores in three fold splits -> swap model A on the same inference code as the notebook (wisselmod)
def o3(r, k): f = S.folds(gk, 5, r); z = np.repeat(f, np.diff(st)) == k; return r, z, F.prior(rank[z], c['beta'])+np.mean([m.predict(d['X'][z], num_threads=3) for m in S.fit(d, np.flatnonzero(f != k), c, Q.SEEDS, 3)], 0)
V3 = np.full((3, len(X)), np.nan)
for r, z, v in th(10, (delayed(o3)(r, k) for r in range(3) for k in range(5))): V3[r, z] = v
assert np.isfinite(V3).all(); s3 = V3.mean(0); log('v3 out of fold')
sp = {}
for f in ('testcases15k_20261212/U/U_test.parquet', 'zoo_20261211/inputs_prodpool/dev_test.parquet'):
    for mid, mz, it, pr in pl.read_parquet(K1/f, columns=['molecule_id', 'ms2_mzs', 'ms2_normalized_intensities', 'precursor_mz']).filter(pl.col('molecule_id').is_in(list(d['mids']))).iter_rows(): sp.setdefault(mid, []).append((np.asarray(mz or [], float), np.asarray(it or [], float), float(pr)))
EV = WM.evidence(st, s3, smi, [sp.get(m, []) for m in d['mids']]); R, MM = WM.build(st, d['X'], d['names'], s3, d['libmax'], EV); lab = np.array([0 if y[a0] == 1 else 1 if y[q] == 1 else 2 for _, q, a0, _ in MM]); assert R.shape[1] == 358
PAR = {'objective': 'multiclass', 'num_class': 3, 'learning_rate': .03, 'num_leaves': 15, 'min_data_in_leaf': 40, 'feature_fraction': .7, 'bagging_fraction': .8, 'bagging_freq': 1, 'lambda_l2': 5, 'verbose': -1, 'num_threads': 30}
for r in range(3): lgb.train(dict(PAR, seed=7+r), lgb.Dataset(R, lab), 400).save_model(str(M/f'wissel_final_seed{7+r}.txt'))
log('swap model A', R.shape, np.bincount(lab).tolist())
# 6 by-product, for information only: out-of-fold score of the refitted v5 against the refitted v3
def z(x):
    o = np.zeros(len(x))
    for a, e in zip(st[:-1], st[1:]): v = x[a:e]; sd = v.std(); o[a:e] = (v-v.mean())/(sd if sd > 1e-9 else 1.)
    return o
v5 = h1+.15*z(DI)+.15*z(XP); L = d['libmax']
def rr(s, direct=True): o = F.final_order(st, s, L, F.SHIELD); o = R2.direct(o, st, hit, L) if direct else o; return np.array([next((1./(a+1) for a, q in enumerate(p[:25]) if y[q]), 0.) for p in o])
r3, r5 = rr(V3[0]), rr(v5); old = rr(np.load(H/'v4/v3_oof_scores.npy')[0]); rep = {'n': n, 'mrr': {'v3_old_cas9': float(old.mean()), 'v3_ep23': float(r3.mean()), 'v5_ep23': float(r5.mean())}, 'v5_ep23 - v3_ep23': Q.boot(gk, r5-r3), 'v5_ep23 - v3_old_cas9': Q.boot(gk, r5-old), 'U0': Q.boot(gk[d['set'] == 0], (r5-old)[d['set'] == 0]), 'R3DEV': Q.boot(gk[d['set'] == 1], (r5-old)[d['set'] == 1]),
     'names90': names90, 'teacher': {str(k): win[k][1:] for k in win}, 'xgb_pc': {str(k): bx[k][1] for k in bx}, 'checkpoint': json.loads((B.N/'enc/ep23.json').read_text()), 'features_sha256': {f.name: hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted((B.N/'enc').glob('ep23*.parquet'))}, 'V_scored': False,
     'models': {f.name: hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(M.iterdir())}, 'seconds': round(time.time()-T0)}
(C/'fit_v5x_report.json').write_text(json.dumps(rep, indent=1)); log({k: rep[k] for k in ('mrr', 'v5_ep23 - v3_ep23', 'v5_ep23 - v3_old_cas9', 'U0', 'R3DEV')}); log('models', len(rep['models']))
