#!/usr/bin/env python3
"""dj_slag v3 step 2 (PREREG_DJ_SLAG_V3_20261213.md, amendment 1): learning set U0 + R3DEV. 'arms': P, N and the sham; 'optuna': nested search with the one-standard-error rule. V is never opened here."""
import hashlib, json, sys, time
from pathlib import Path
import numpy as np, polars as pl, lightgbm as lgb
H = Path(__file__).resolve().parent; sys.path[:0] = [str(H), str(H.parent)]
import step1 as S; import rerank as Q, djfeat as F
from joblib import Parallel, delayed
T0 = time.time(); JOBS = 20
def log(*a): print(f'[{time.time()-T0:5.0f}s]', *a, flush=True)


def seen(d):
    """R3DEV molecules whose answer the UltraMS head or the JEV domain saw."""
    import hashlib; B = H.parents[2]; tr = set(pl.read_parquet(B/'casmi26_fgn/data/train.parquet', columns=['inchikey14'])['inchikey14'].unique().to_list()); ex = set(pl.read_parquet(B/'experimenten_20261212/rainbow/uitsluit.parquet')['inchikey14'].to_list())
    h = lambda k: int.from_bytes(hashlib.sha256((k+'fpval').encode()).digest()[:8], 'big') % 100; t = dict(d['df'].filter(pl.col('label') == 1).select('molecule_id', 'cand_key').iter_rows()); jev = set(pl.read_parquet(H.parent/'jev_overlap_R3DEV.parquet').filter(pl.col('jev_part').is_not_null())['molecule_id'].to_list())
    return np.array([(m in t and t[m] in tr and t[m] not in ex and h(t[m]) >= 3) or m in jev for m in d['mids']])


def pool():
    a, b = S.base('U0'), S.base('R3DEV'); assert a['names'] == b['names']; keep = ~seen(b); log('R3DEV', len(keep), 'seen and left out', int((~keep).sum()))
    ix = np.concatenate([np.arange(b['st'][m], b['st'][m+1]) for m in np.flatnonzero(keep)]); n = np.r_[np.diff(a['st']), np.diff(b['st'])[keep]]
    c = {k: np.concatenate([a[k], b[k][ix]]) for k in ('X', 'rank', 'libmax', 'y', 'isdb')}; c.update(names=a['names'], mono=a['mono'], st=np.r_[0, np.cumsum(n)], gk=np.r_[np.array([f'U{g}' for g in a['gk']]), np.array([f'R{g}' for g in b['gk'][keep]])], set=np.r_[np.zeros(len(a['mids']), int), np.ones(int(keep.sum()), int)], cls=np.r_[a['cls'], b['cls'][keep]], mids=a['mids']+[m for m, k in zip(b['mids'], keep) if k])
    kl = dict(zip(a['df']['molecule_id'].to_list(), a['df']['cand_key'].to_list())); ta = set(a['df'].filter(pl.col('label') == 1)['cand_key'].to_list()); tb = set(b['df'].filter(pl.col('label') == 1)['cand_key'].to_list()); log('same answer in U0 and R3DEV', len(ta & tb)); return c


def v2_rr(d):
    """v2 on the pool: out of fold on U0 (trained on U0 only), frozen v2 models on R3DEV."""
    u = S.base('U0'); r = np.mean([S.oof(u, S.V2, 5, q)[0] for q in range(1)], 0) if False else None
    ms = [lgb.Booster(model_file=str(H.parent/f'dj_slag_v2_seed{s}.txt')) for s in Q.SEEDS]; x = np.zeros(len(d['mids'])); i = np.flatnonzero(d['set'] == 1); x[i] = S.rr_on(d, ms, S.V2, i, 24)
    res = Parallel(n_jobs=3)(delayed(S.oof)(u, S.V2, 5, q) for q in range(3)); x[d['set'] == 0] = np.mean([q[0] for q in res], 0); return x


def show(d, x, ref): return {'all': Q.boot(d['gk'], x-ref), **{n: {'mrr': round(float(x[m].mean()), 5), **Q.boot(d['gk'][m], (x-ref)[m])} for n, m in (('U0', d['set'] == 0), ('R3DEV', d['set'] == 1), *((str(c), d['cls'] == c) for c in ('class1', 'class2', 'class3')))}}


def space(t): return dict(beta=t.suggest_float('beta', .5, 2.), leaves=t.suggest_int('leaves', 3, 15), min_leaf=t.suggest_int('min_leaf', 50, 500, log=True), l2=t.suggest_float('l2', 1., 100., log=True), lr=t.suggest_float('lr', .01, .08, log=True), rounds=t.suggest_int('rounds', 50, 500), ff=t.suggest_float('ff', .4, 1.), bag=t.suggest_float('bag', .5, 1.))


def one(d, mols, f, q, c): tr, te = mols[f != q], mols[f == q]; return te, S.rr_on(d, S.fit(d, tr, c, (17,), 2), c, te, 2)


def search(d, mols, trials, rep, par):
    """Returns the simplest configuration within one paired standard error of the best, and the best itself. Batches of five trials (constant liar)."""
    import optuna; optuna.logging.set_verbosity(optuna.logging.ERROR); st = optuna.create_study(direction='maximize', sampler=optuna.samplers.TPESampler(seed=20261213, multivariate=True, constant_liar=True)); f = S.folds(d['gk'][mols], 4, f'binnen{rep}'); rows = []
    st.enqueue_trial({k: v for k, v in S.V2.items()})
    for _ in range(trials//5):
        ts = [st.ask() for _ in range(5)]; cs = [space(t) for t in ts]; r = par(delayed(one)(d, mols, f, q, c) for c in cs for q in range(4)); it = iter(r)
        for t, c in zip(ts, cs):
            x = np.zeros(len(d['mids']))
            for _ in range(4): te, v = next(it); x[te] = v
            x = x[mols]; st.tell(t, float(x.mean())); rows.append((c, x))
    b = max(range(len(rows)), key=lambda i: rows[i][1].mean()); ok = [i for i, (c, x) in enumerate(rows) if rows[b][1].mean()-x.mean() <= (rows[b][1]-x).std()/np.sqrt(len(x))+1e-12]; s = min(ok, key=lambda i: rows[i][0]['leaves']*rows[i][0]['rounds']*rows[i][0]['lr'])
    return rows[s][0], {'best': round(float(rows[b][1].mean()), 5), 'chosen': round(float(rows[s][1].mean()), 5), 'v2_setting': round(float(rows[0][1].mean()), 5), 'within_1se': len(ok), 'trials': len(rows), 'chosen_config': rows[s][0], 'best_config': rows[b][0]}


def main():
    d = pool(); ref = v2_rr(d); log('v2 on the pool', round(float(ref.mean()), 5)); rep = {'n': len(ref), 'n_U0': int((d['set'] == 0).sum()), 'n_R3DEV': int((d['set'] == 1).sum())}
    np.save(H/'v2_pool_rr.npy', ref); jobs = [('base', 0), ('N', 0)]+[('S', s) for s in range(1, 6)]; arms = {j: S.arm(d, *j) for j in jobs}; res = iter(Parallel(n_jobs=JOBS, max_nbytes='1M')(delayed(S.oof)(arms[j], S.V2, 5, r) for j in jobs for r in range(3))); m, tr = {}, {}
    for j in jobs: x = [next(res) for _ in range(3)]; m[j] = np.mean([q[0] for q in x], 0); tr[j] = float(np.mean([q[1] for q in x]))
    P, N, s = m[('base', 0)], m[('N', 0)], np.mean([m[('S', q)] for q in range(1, 6)], 0); r3 = d['set'] == 1
    rep.update(mrr={'v2': round(float(ref.mean()), 5), 'P': round(float(P.mean()), 5), 'N': round(float(N.mean()), 5), 'S': round(float(s.mean()), 5)}, train={'P': round(tr[('base', 0)], 5), 'N': round(tr[('N', 0)], 5)}, P_vs_v2=show(d, P, ref), N_vs_P=show(d, N, P), N_vs_S=show(d, N, s), N_vs_v2=show(d, N, ref), S_vs_P=show(d, s, P)); rep['isdb_in'] = bool(N[r3].mean() > P[r3].mean() and N[r3].mean() > s[r3].mean())
    cov = [(np.isfinite(d['isdb'][a:b]), d['isdb'][a:b], d['y'][a:b]) for a, b, q in zip(d['st'][:-1], d['st'][1:], r3) if q]; hit = [(1./(1+(v[k] > v[y == 1][0]).sum()), np.mean(1./np.arange(1, k.sum()+1)), 1./(1+k[:np.flatnonzero(y == 1)[0]].sum())) for k, v, y in cov if (y == 1).any() and k[y == 1][0] and k.sum() > 1]; rep['isdb_alone_R3DEV'] = dict(zip(('mrr_within_covered', 'chance', 'e5_same_candidates'), np.round(np.mean(hit, 0), 4).tolist()), n=len(hit))
    (H/'step2_arms.json').write_text(json.dumps(rep, indent=1)); print(json.dumps(rep, indent=1)); log('arms done; isdb_in', rep['isdb_in'])


def opt():
    a = json.loads((H/'step2_arms.json').read_text()); use = a['isdb_in'] and 'noisdb' not in sys.argv; out = 'step2_optuna_noisdb.json' if 'noisdb' in sys.argv else 'step2_optuna.json'; d = pool(); d = S.arm(d, 'N') if use else d; ref = np.load(H/'v2_pool_rr.npy'); f = S.folds(d['gk'], 5, 'buiten'); x, xv, rep, tr = np.zeros(len(f)), np.zeros(len(f)), {'isdb': use, 'outer': []}, []
    with Parallel(n_jobs=JOBS, max_nbytes='1M') as par:
        for q in range(5):
            mols, te = np.flatnonzero(f != q), np.flatnonzero(f == q); c, r = search(d, mols, 40, q, par); fits = par(delayed(S.fit)(d, mols, k, (s,), 2) for k in (c, S.V2) for s in Q.SEEDS); A, B = [z[0] for z in fits[:3]], [z[0] for z in fits[3:]]; x[te], xv[te] = S.rr_on(d, A, c, te, 24), S.rr_on(d, B, S.V2, te, 24); tr.append([S.rr_on(d, A, c, mols, 24).mean(), S.rr_on(d, B, S.V2, mols, 24).mean()]); r['outer_test'] = {'optuna': round(float(x[te].mean()), 5), 'v2_setting': round(float(xv[te].mean()), 5)}; rep['outer'].append(r); log('outer fold', q, json.dumps(r))
        c, r = search(d, np.arange(len(f)), 40, 'eind', par); rep['final_search'] = r
    t = np.mean(tr, 0); rep.update(nested={'optuna': round(float(x.mean()), 5), 'v2_setting': round(float(xv.mean()), 5), 'optuna_vs_setting': show(d, x, xv), 'optuna_vs_v2': show(d, x, ref), 'setting_vs_v2': show(d, xv, ref)}, train={'optuna': round(float(t[0]), 5), 'v2_setting': round(float(t[1]), 5)}); gap = (t[0]-x.mean(), t[1]-xv.mean()); rep['gap'] = [round(float(g), 5) for g in gap]
    rep['use_optuna'] = bool(x.mean() > xv.mean() and gap[0] <= gap[1]+.01); rep['config'] = c if rep['use_optuna'] else S.V2; (H/out).write_text(json.dumps(rep, indent=1)); print(json.dumps(rep, indent=1)); log('optuna done; used', rep['use_optuna'])


if __name__ == '__main__': main() if sys.argv[1] == 'arms' else opt()
