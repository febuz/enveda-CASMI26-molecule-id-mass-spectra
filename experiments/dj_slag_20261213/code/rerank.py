#!/usr/bin/env python3
"""dj_slag step 3: the reranker after the E5 inclusions (see PREREG_DJ_SLAG_20261213.md). CPU."""
import hashlib, json, sys, time
from pathlib import Path
import numpy as np, polars as pl, lightgbm as lgb
OUT = Path(__file__).resolve().parent; sys.path.insert(0, str(OUT))
import djfeat as F
T0, SEEDS, ROUNDS = time.time(), (17, 41, 83), 300
SMOKE, NOJEV = 'smoke' in sys.argv, 'nojev' in sys.argv   # smoke: U0 only, 20 trees, no test set is opened


def log(*a): print(f'[{time.time()-T0:6.0f}s]', *a, flush=True)


def params(leaves, mono): return dict(objective='lambdarank', metric='None', learning_rate=.03, num_leaves=leaves, max_depth=4, min_data_in_leaf=200, lambda_l2=20., feature_fraction=.7, bagging_fraction=.8, bagging_freq=1,
                                      lambdarank_truncation_level=30, num_threads=24, verbosity=-1, deterministic=True, force_row_wise=True, **({'monotone_constraints': mono} if mono else {}))


def load(n, top=F.TOP, jev=True):
    jev = jev and not NOJEV; d = F.order(pl.read_parquet(OUT / (f'frame250j_{n}.parquet' if jev else f'frame250_{n}.parquet'))).group_by('molecule_id', maintain_order=True).head(top); X, names, mono, st, rank, libmax = F.build(d, jev)
    first = d[st[:-1].tolist()]; return dict(X=X, names=names, mono=mono, st=st, rank=rank, libmax=libmax, y=d['label'].to_numpy().astype(int), gk=first['group_key'].to_numpy(), cls=first['cov_class'].to_numpy(), mids=first['molecule_id'].to_list())


def rows(d, mols):
    i, g = [], []
    for m in mols:
        a, b = d['st'][m], d['st'][m+1]
        if b-a > 2 and d['y'][a+1:b].sum() > 0: i.append(np.arange(a+1, b)); g.append(b-a-1)
    return np.concatenate(i), g


def fit(d, mols, beta, leaves, mono=True):
    i, g = rows(d, mols); p = params(leaves, d['mono'] if mono else None)
    return [lgb.train(dict(p, seed=s), lgb.Dataset(d['X'][i], label=d['y'][i], group=g, feature_name=d['names'], init_score=F.prior(d['rank'][i], beta)), num_boost_round=ROUNDS) for s in SEEDS]


def score(ms, d, beta): return F.prior(d['rank'], beta) + np.mean([m.predict(d['X'], num_threads=24) for m in ms], 0)


def rr(d, s, shield): return np.array([next((1./(k+1) for k, q in enumerate(p[:25]) if d['y'][q]), 0.) for p in F.final_order(d['st'], s, d['libmax'], shield)])


def oof(d, beta, leaves, mono=True):
    fold = np.array([int.from_bytes(hashlib.sha256(str(g).encode()).digest()[:4], 'big') % 5 for g in d['gk']]); s = np.zeros(len(d['y'])); mol = np.repeat(np.arange(len(fold)), np.diff(d['st']))
    for k in range(5): v = score(fit(d, np.flatnonzero(fold != k), beta, leaves, mono), d, beta); s[fold[mol] == k] = v[fold[mol] == k]
    return s


def boot(gk, x):
    u, inv = np.unique(gk, return_inverse=True); r = np.random.default_rng(20261213).integers(0, len(u), (10000, len(u))); c, s = np.bincount(inv), np.bincount(inv, weights=x); q = np.quantile(s[r].sum(1)/c[r].sum(1), [.025, .975])
    return {'delta': round(float(x.mean()), 5), 'ci95': [round(float(v), 5) for v in q], 'wins': int((x > 1e-12).sum()), 'losses': int((x < -1e-12).sum())}


def v39dj():
    """Reciprocal ranks of V39dj per molecule with its frozen models."""
    sys.path.insert(0, str(OUT.parent / 'lgbm_all_20261213')); import rank_all as R, lgbm_all_features as G; o = {}
    ms = [lgb.Booster(model_file=str(OUT.parent / f'lgbm_all_20261213/lgbm_all_U0_seed{s}.txt')) for s in SEEDS]
    for n in ('V', 'R3DEV'): d = R.load(n); x = R.rr_of(d, G.lock1_order(d['st'], d['z_e5'], R.predict(ms, d, 'full'), None, d['shield'])); o[n] = dict(zip(d['df']['molecule_id'].to_numpy()[d['st'][:-1]].tolist(), x))
    return o


def main():
    U = load('U0'); n = len(U['st'])-1; base = rr(U, -U['rank'].astype(float), 0.); log('U0', n, 'features', len(U['names']), 'E5', round(base.mean(), 5)); grid = {}
    if SMOKE:
        globals()['ROUNDS'] = 20; x = rr(U, oof(U, 1., 7), F.SHIELD); log('SMOKE', len(x), 'molecules run through; no result is reported'); return
    for beta in (.5, 1., 2.):
        for leaves in (7, 15): x = rr(U, oof(U, beta, leaves), F.SHIELD); grid[(beta, leaves)] = float(x.mean()); log('U0 out of fold: beta', beta, 'leaves', leaves, round(x.mean(), 5), boot(U['gk'], x-base))
    best = max(grid.values()); beta, leaves = max((k for k, v in grid.items() if v >= best-.0005), key=lambda k: (k[0], -k[1])); ms = fit(U, np.arange(n), beta, leaves); tr = rr(U, score(ms, U, beta), F.SHIELD).mean(); rep = {'grid': {f'beta {a}, leaves {b}': round(v, 5) for (a, b), v in grid.items()}, 'chosen': {'beta': beta, 'leaves': leaves}, 'U0': {'e5': round(float(base.mean()), 5), 'oof': round(grid[(beta, leaves)], 5), 'train': round(float(tr), 5), 'gap_pct': round(100*(tr-grid[(beta, leaves)])/grid[(beta, leaves)], 2)}}; log('chosen', rep['chosen'], rep['U0'])
    for m, s in zip(ms, SEEDS): m.save_model(str(OUT / f"dj_slag{'_nojev' if NOJEV else ''}_seed{s}.txt"))
    gain = np.sum([m.feature_importance('gain') for m in ms], 0); rep['importance'] = sorted(([a, round(float(b), 4)] for a, b in zip(U['names'], gain/gain.sum())), key=lambda t: -t[1])
    old = v39dj(); D = {k: load(k) for k in ('V', 'R3DEV')}; rep['sets'] = {}
    for k, d in D.items():
        e = rr(d, -d['rank'].astype(float), 0.); x = rr(d, score(ms, d, beta), F.SHIELD); o = np.array([old[k][m] for m in d['mids']]); q = rep['sets'][k] = {'n': len(e), 'e5': round(float(e.mean()), 5), 'v39dj': round(float(o.mean()), 5), 'dj_slag': round(float(x.mean()), 5), 'shielded': int((d['libmax'][d['st'][:-1]] >= F.SHIELD).sum()), 'vs_e5': boot(d['gk'], x-e), 'vs_v39dj': boot(d['gk'], x-o), 'v39dj_vs_e5': boot(d['gk'], o-e)}
        ov = pl.read_parquet(OUT / f'jev_overlap_{k}.parquet').filter(pl.col('jev_part').is_not_null())['molecule_id'].to_list(); no = ~np.isin(d['mids'], ov); q['without_jev_overlap'] = {'n': int(no.sum()), 'vs_e5': boot(d['gk'][no], (x-e)[no]), 'vs_v39dj': boot(d['gk'][no], (x-o)[no])}
        dj = lambda sel: {str(c): round(float((x-o)[sel & (d['cls'] == c)].mean()), 5) for c in sorted(set(d['cls'].tolist()), key=str) if c is not None}; q['per_class_vs_v39dj'], q['per_class_vs_v39dj_no_overlap'] = dj(np.ones(len(x), bool)), dj(no)
        q['per_class'] = {str(c): {'n': int((d['cls'] == c).sum()), 'e5': round(float(e[d['cls'] == c].mean()), 4), 'v39dj': round(float(o[d['cls'] == c].mean()), 4), 'dj_slag': round(float(x[d['cls'] == c].mean()), 4), **boot(d['gk'][d['cls'] == c], (x-e)[d['cls'] == c])} for c in sorted(set(d['cls'].tolist()), key=str) if c is not None}; log(k, json.dumps(q))
    v, r = rep['sets']['V'], rep['sets']['R3DEV']; rr_, vv = r['without_jev_overlap'], v['without_jev_overlap']
    rep['test'] = {'1 winst tegen E5 op V en R3DEV': min(v['vs_e5']['delta'], r['vs_e5']['delta'], rr_['vs_e5']['delta']) > 0, '2 geen klasse van R3DEV onder -0,005 tegen V39dj': min([*r['per_class_vs_v39dj'].values(), *r['per_class_vs_v39dj_no_overlap'].values()]) >= -.005,
                   '3 gemiddeld minstens V39dj': min(v['vs_v39dj']['delta'] + r['vs_v39dj']['delta'], vv['vs_v39dj']['delta'] + rr_['vs_v39dj']['delta']) >= 0}; rep['passed'] = all(rep['test'].values()); log('TOETS', rep['test'], 'geslaagd', rep['passed']); TAG = '_nojev' if NOJEV else ''; (OUT / f'rerank_report{TAG}.json').write_text(json.dumps(rep, indent=1))
    rep['explain'] = {}   # explanation only, after the test is written
    for tag, kw, mono, sh in (('zonder JEV-samenvatting', {'jev': False}, True, F.SHIELD), ('zonder monotone voorwaarden', {}, False, F.SHIELD), ('schild 0,80', {}, True, .80), ('lijst 100', {'top': 100}, True, F.SHIELD)):
        u = load('U0', **kw); z = rr(u, oof(u, beta, leaves, mono), sh); m2 = fit(u, np.arange(n), beta, leaves, mono); rep['explain'][tag] = {'U0_oof': round(float(z.mean()), 5)}
        for k in ('V', 'R3DEV'): d = load(k, **kw); rep['explain'][tag][k] = round(float(rr(d, score(m2, d, beta), sh).mean()), 5)
        log(tag, rep['explain'][tag])
    (OUT / f'rerank_report{TAG}.json').write_text(json.dumps(rep, indent=1)); log('klaar')


if __name__ == '__main__': main()
