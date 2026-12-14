#!/usr/bin/env python3
"""dj_slag v4: twelve iterations in a fixed order on U0 + R3DEV, out of fold (PREREG_DJ_SLAG_V4_20261214.md). 'run' = greedy stacking; 'nested' = the whole selection repeated inside five outer folds. V is never opened here."""
import hashlib, json, sys, time
from pathlib import Path
import numpy as np, lightgbm as lgb, xgboost as xgb
H = Path(__file__).resolve().parent; sys.path[:0] = [str(H), str(H.parent/'v3'), str(H.parent)]
import step1 as S, step2 as T, rerank as Q, djfeat as F, feat4 as N
from joblib import Parallel, delayed
T0 = time.time(); ORDER = ['doel', 'dekking', 'krimp', 'entropie', 'verklaard', 'buren', 'burensteun', 'eerste', 'samen', 'stemmen', 'gewicht', 'ensemble']; REPLACE = {'krimp': ['z_isdb', 'gap_isdb']}; SHAM = ['entropie', 'verklaard', 'buren', 'burensteun', 'eerste', 'samen', 'stemmen']; MORE = (17, 41, 83, 101, 137, 173, 211, 251, 293)
def log(*a): print(f'[{time.time()-T0:5.0f}s]', *a, flush=True)


def pool4():
    a, b = S.base('U0'), S.base('R3DEV'); keep = ~T.seen(b); ix = np.concatenate([np.arange(b['st'][m], b['st'][m+1]) for m in np.flatnonzero(keep)]); d = S.arm(T.pool(), 'N'); A, B = [np.load(H/f'blocks_{s}.npz') for s in ('U0', 'R3DEV')]
    d['blocks'] = {k: np.concatenate([A[k], B[k][ix]]) for k in N.NEW}; assert all(len(v) == len(d['rank']) for v in d['blocks'].values()); return d


def stack(d, acc, sham=None, seed=0):
    """Matrix of v3 plus the accepted feature blocks; `sham` = one block with its rows shuffled inside every list."""
    X, names, mono = [d['X']], list(d['names']), list(d['mono']); drop = [n for k in acc for n in REPLACE.get(k, [])]
    for k in acc:
        if k not in N.NEW: continue
        v = d['blocks'][k]
        if k == sham: g = np.random.default_rng(seed); v = v[np.concatenate([a+g.permutation(b-a) for a, b in zip(d['st'][:-1], d['st'][1:])])]
        X.append(v); names += N.NEW[k][0]; mono += N.NEW[k][1]
    X = np.concatenate(X, 1); i = [j for j, n in enumerate(names) if n not in drop]; e = {k: v for k, v in d.items() if k not in ('blocks', 'df')}; e.update(X=X[:, i].astype(np.float32), names=[names[j] for j in i], mono=[mono[j] for j in i], opt=[k for k in acc if k in ('doel', 'gewicht', 'ensemble')]); return e


def fit(d, mols, seeds=Q.SEEDS, th=4):
    o = d['opt']; c = S.V2
    if 'doel' in o: mols = [m for m in mols if d['libmax'][d['st'][m]] < F.SHIELD]
    i, g = Q.rows(d, mols); w = None; ms = []
    if 'gewicht' in o: mol = np.repeat(np.arange(len(d['mids'])), np.diff(d['st'])); w = np.where(d['set'][mol[i]] == 1, 2., 1.)
    init = F.prior(d['rank'][i], c['beta'])
    for s in (MORE if 'ensemble' in o and len(seeds) > 1 else seeds): ms.append(('l', lgb.train(dict(S.params(c, d['mono'], th), seed=s), lgb.Dataset(d['X'][i], label=d['y'][i], group=g, weight=w, feature_name=d['names'], init_score=init), num_boost_round=c['rounds'])))
    if 'ensemble' in o:
        gw = None if w is None else w[np.r_[0, np.cumsum(g)[:-1]]]
        for s in (seeds if len(seeds) > 1 else seeds[:1]):
            q = xgb.DMatrix(d['X'][i], label=d['y'][i], base_margin=init, weight=gw, feature_names=d['names']); q.set_group(g); ms.append(('x', xgb.train(dict(objective='rank:ndcg', eta=c['lr'], max_leaves=c['leaves'], max_depth=4, grow_policy='lossguide', tree_method='hist', min_child_weight=1., reg_lambda=c['l2'], colsample_bytree=c['ff'], subsample=c['bag'], lambdarank_pair_method='topk', lambdarank_num_pair_per_sample=30, monotone_constraints='('+','.join(map(str, d['mono']))+')', nthread=th, seed=s, verbosity=0), q, num_boost_round=c['rounds'])))
    return ms


def raw(ms, X, names, th=4):
    """Mean deviation per library, then the mean of the two libraries."""
    L = [m.predict(X, num_threads=th) for k, m in ms if k == 'l']; G = [m.predict(xgb.DMatrix(X, feature_names=names, nthread=th, base_margin=np.zeros(len(X)))) for k, m in ms if k == 'x']; p = [np.mean(v, 0) for v in (L, G) if v]; return np.mean(p, 0)


def rr_on(d, ms, mols, th=4):
    ix = np.concatenate([np.arange(d['st'][m], d['st'][m+1]) for m in mols]); s = F.prior(d['rank'][ix], S.V2['beta'])+raw(ms, d['X'][ix], d['names'], th); st = np.r_[0, np.cumsum([d['st'][m+1]-d['st'][m] for m in mols])]; y = d['y'][ix]
    return np.array([next((1./(k+1) for k, q in enumerate(p[:25]) if y[q]), 0.) for p in F.final_order(st, s, d['libmax'][ix], F.SHIELD)])


def one(d, tr, te, seeds, train=False): ms = fit(d, tr, seeds); return te, rr_on(d, ms, te), rr_on(d, ms, tr).mean() if train else np.nan


def decide(d, new, old, sham=None):
    x = new-old; r3 = d['set'] == 1; R = {'all': Q.boot(d['gk'], x), 'U0': Q.boot(d['gk'][~r3], x[~r3]), 'R3DEV': Q.boot(d['gk'][r3], x[r3]), **{c: round(float(x[d['cls'] == c].mean()), 5) for c in ('class1', 'class2', 'class3')}}
    t = {'1 gemiddeld minstens +0,0015': x.mean() >= .0015, '2 R3DEV minstens 0': x[r3].mean() >= 0, '3 U0 minstens -0,001': x[~r3].mean() >= -.001, '4 geen klasse onder -0,005': min(R[c] for c in ('class1', 'class2', 'class3')) >= -.005}
    if sham is not None: R['sham'] = round(float((sham-old).mean()), 5); t['5 beter dan de schijnversie'] = new.mean() > sham.mean()
    R['test'] = {k: bool(v) for k, v in t.items()}; R['keep'] = all(R['test'].values()); return R


def greedy(d, mols, par, reps, k, seeds, tag, shams=3, verbose=False):
    f = [S.folds(d['gk'], k, f'{tag}{r}' if tag else r) for r in range(reps)]; inn = np.zeros(len(d['mids']), bool); inn[mols] = True; view = {q: d[q][mols] for q in ('gk', 'set', 'cls')}
    def score(E):
        jobs = [(e, np.flatnonzero(inn & (f[r] != q)), np.flatnonzero(inn & (f[r] == q))) for e in E for r in range(reps) for q in range(k)]; it = iter(par(delayed(one)(e, a, b, seeds, verbose) for e, a, b in jobs)); out = []
        for _ in E:
            x, t = np.zeros(len(inn)), []
            for _ in range(reps*k): te, v, tm = next(it); x[te] += v/reps; t.append(tm)
            out.append((x[mols], float(np.mean(t))))
        return out
    (old, tro), = score([stack(d, [])]); acc, rep = [], [{'start': round(float(old.mean()), 5), 'train': round(tro, 5)}]
    for a in ORDER:
        E = [stack(d, acc+[a])]+([stack(d, acc+[a], a, s) for s in range(1, shams+1)] if a in SHAM and shams else []); R = score(E); R0 = decide(view, R[0][0], old, np.mean([r[0] for r in R[1:]], 0) if len(R) > 1 else None); R0.update(arm=a, mrr=round(float(R[0][0].mean()), 5), train=round(R[0][1], 5)); rep.append(R0)
        if verbose: log(a, 'mrr', R0['mrr'], 'verschil', R0['all']['delta'], R0['all']['ci95'], 'U0', R0['U0']['delta'], 'R3DEV', R0['R3DEV']['delta'], 'klassen', R0['class1'], R0['class2'], R0['class3'], 'schijn', R0.get('sham'), 'leren', R0['train'], 'BLIJFT' if R0['keep'] else 'valt af')
        if R0['keep']: acc, old = acc+[a], R[0][0]
    return acc, rep, old


def main():
    mode = sys.argv[1]; d = pool4(); n = np.arange(len(d['mids'])); log('molecules', len(n))
    with Parallel(n_jobs=24, max_nbytes='1M') as par:
        if mode == 'run': acc, rep, x = greedy(d, n, par, 3, 5, Q.SEEDS, '', 3, True); np.save(H/'v4_oof_rr.npy', x); (H/'iter12.json').write_text(json.dumps({'accepted': acc, 'steps': rep}, indent=1)); log('accepted', acc, 'mrr', round(float(x.mean()), 5)); return
        f = S.folds(d['gk'], 5, 'buiten'); x, b, picks = np.zeros(len(n)), np.zeros(len(n)), []
        for q in range(5):
            tr, te = np.flatnonzero(f != q), np.flatnonzero(f == q); acc, rep, _ = greedy(d, tr, par, 2, 4, (17,), f'binnen{q}', 1); picks.append(acc); R = par(delayed(one)(stack(d, a), tr, te, Q.SEEDS) for a in (acc, [])); x[te], b[te] = R[0][1], R[1][1]; log('outer fold', q, acc, round(float(x[te].mean()), 5), 'v3', round(float(b[te].mean()), 5))
        out = {'picks': picks, 'v4': round(float(x.mean()), 5), 'v3': round(float(b.mean()), 5), 'vs_v3': decide(d, x, b)}; (H/'nested12.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))


if __name__ == '__main__': main()
