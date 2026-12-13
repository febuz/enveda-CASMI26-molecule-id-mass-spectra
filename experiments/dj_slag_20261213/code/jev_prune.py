#!/usr/bin/env python3
"""dj_slag step 2: ten pruning rounds of the JEV rules with LightGBM on domain part S, then the summary scores for the open sets.

Fixed before the first result (13-12, 20:25Z):
- start: the r5 rules with a positive expected gain on S (g > 0) and on the 15,000 documented cases (h > 0);
- data: domain part S, its own top-25 lists (truth in the list), start score -ln(rank) as init_score, case weights = real rank distribution;
- round r holds out fold r % 5 (folds on the Murcko scaffold); 2,000 shadow columns = rules with the rows shuffled inside each molecule;
- a rule stays only if its gain beats the 99th percentile of the shadow gains (worse than a random answer = out);
- the rules after round 10 are used; U0, V and R3DEV play no part here. C1 and C2 are not read.
"""
import hashlib, json, multiprocessing as mp, os, sys, time
from pathlib import Path
import numpy as np, polars as pl, scipy.sparse as sp, lightgbm as lgb
OUT = Path(__file__).resolve().parent; K1 = Path('/media/knight2/claude-data/knight1'); J = K1 / 'jevsim_20261212'; D3 = J / 'dom3'
sys.path[:0] = [str(OUT), str(J)]
import jevmod as JM
T0, NT, ROUNDS, NSH, G, SHM = time.time(), 80, 10, 2000, {}, Path('/dev/shm/dj_slag_prune')
P = dict(objective='lambdarank', metric='None', learning_rate=.05, num_leaves=31, min_data_in_leaf=200, lambda_l2=20., feature_fraction=.3, bagging_fraction=.8, bagging_freq=1,
         lambdarank_truncation_level=25, num_threads=NT, verbosity=-1, max_bin=63, bin_construct_sample_cnt=50000, enable_bundle=False, is_enable_sparse=False, force_row_wise=True)
NB, NB_ROUND, CH = 400, 200, 100


def log(*a): print(f'[{time.time()-T0:6.0f}s]', *a, flush=True)


def parts_job(sm):
    import leer50k
    voc = np.load(D3 / 'r5_vocab.npz')['voc']; out = []
    for e in leer50k.envs(sm):
        e = np.asarray(e); j = np.minimum(np.searchsorted(voc, e), len(voc) - 1); out.append(np.unique(j[voc[j] == e]).astype(np.int32))
    return out


def parts_matrix(smiles, n_parts):
    with mp.get_context('spawn').Pool(64) as pool: got = [p for b in pool.map(parts_job, [smiles[i:i + 400] for i in range(0, len(smiles), 400)], chunksize=1) for p in b]
    return sp.csr_matrix((np.ones(sum(map(len, got)), np.float32), np.concatenate(got), np.r_[0, np.cumsum([len(p) for p in got])]), shape=(len(got), n_parts))


def fill_job(a):
    """Rule values of molecules a..a+CH of S into the shared matrix (forked worker)."""
    b = min(a + CH, G['n']); r = slice(a * 25, b * 25)
    G['D'][r] = G['R'].matrix(G['PS'][G['inv'][r]], np.repeat(np.arange(b - a), 25), G['S'][a:b]).toarray()


def build_job(q):
    """Rows of the molecules mols[q:q+CH] for columns cur, plus shadow columns shuffled inside each molecule."""
    m = G['mols'][q:q + CH]; D = G['D'][(m[:, None] * 25 + np.arange(25)).ravel()]; o = slice(q * 25, (q + len(m)) * 25); k = len(G['cur']); G['X'][o, :k] = D[:, G['cur']]
    if G['take'] is not None:
        for j, lo in enumerate(range(0, len(G['take']), 200)):
            t = G['take'][lo:lo + 200]; pm = (np.random.default_rng([G['seed'], q, j]).random((len(m), 25)).argsort(1) + np.arange(len(m))[:, None] * 25).ravel(); G['X'][o, k + lo:k + lo + len(t)] = D[pm][:, t]


def shared(name, shape):
    SHM.mkdir(exist_ok=True); f = SHM / f'{name}.dat'; f.unlink(missing_ok=True); return np.memmap(f, np.float32, 'w+', shape=shape)


def forked(fn, jobs):
    with mp.get_context('fork').Pool(64) as pool: pool.map(fn, list(jobs), chunksize=1)


def build(name, mols, cur, take=None, width=0, seed=0):
    G.update(mols=mols, cur=cur, take=take, seed=seed, X=shared(name, (len(mols) * 25, len(cur) + width))); forked(build_job, range(0, len(mols), CH)); return G['X']


def rr(score, n, tt, K=25):
    s = score.reshape(n, K); t = s[np.arange(n), tt][:, None]; pos = np.arange(K)[None]
    return 1. / (1 + ((s > t) | ((s == t) & (pos < tt[:, None]))).sum(1))


def main():
    reg = pl.read_parquet(D3 / 'r5_regels.parquet'); LW = np.load(D3 / 'r5_LW.npy'); z = np.load(D3 / 'r5_sig.npz'); cen = [z[f'c{b}'] for b in range(4)]; n_parts = len(np.load(D3 / 'r5_vocab.npz')['voc'])
    l = np.load(J / 'uit/r5/los.npz'); rid = np.flatnonzero((l['g'] > 0) & (l['h'] > 0) & (reg['deel'].to_numpy() < n_parts)); col = lambda c, k: reg[c].fill_null(-1).to_numpy().astype(np.int64)[k]
    mk = lambda k: JM.Rules(col('deel', k), col('deelB', k), col('sig', k), col('sig2', k), LW[k], n_parts); loss = np.array([s.startswith('verlies') for s in reg['soort'].to_list()]); con = reg['deelB'].fill_null(-1).to_numpy() >= 0
    log('rules at the start', len(rid), 'parts', n_parts)
    # open sets: parts, states, parity with the stored scores of the frozen 50 rules on U
    F = {n: pl.read_parquet(OUT / f'frame250_{n}.parquet') for n in ('U0', 'V', 'R3DEV')}
    TEST = {'U0': K1 / 'testcases15k_20261212/U/U_test.parquet', 'V': K1 / 'testcases15k_20261212/V/V_test.parquet', 'R3DEV': K1 / 'zoo_20261211/inputs_prodpool/dev_test.parquet'}
    sm = sorted({s for d in F.values() for s in d['cand_smiles'].to_list()}); ix = {s: i for i, s in enumerate(sm)}; PM = parts_matrix(sm, n_parts); log('open sets: SMILES', len(sm), 'parts per molecule', round(PM.nnz / len(sm), 1)); O = {}
    for n, d in F.items():
        mols = d['molecule_id'].unique(maintain_order=True).to_list(); mi = {m: i for i, m in enumerate(mols)}; O[n] = (PM[np.array([ix[s] for s in d['cand_smiles'].to_list()])], np.array([mi[m] for m in d['molecule_id'].to_list()]), JM.states(pl.read_parquet(TEST[n]), mols, cen, .2))
    g50 = np.array(json.load(open(J / 'uit/r5/C1.json'))['gekozen']); in50 = reg['deel'].to_numpy()[g50] < n_parts; X = mk(g50[in50]).matrix(*O['U0']).toarray(); k = pl.read_parquet(J / 'uit/r5/kenmerken50_U.parquet').rename({'case_id': 'molecule_id'})
    j = F['U0'].select('molecule_id', 'cand_key').with_row_index('i').join(k, on=['molecule_id', 'cand_key'], how='inner'); df = np.abs(X[j['i'].to_numpy()] - j.select([f'J{q:02d}' for q in range(1, 51)]).to_numpy()[:, in50]); bad = np.unique(np.flatnonzero((df > 1e-4).any(1))); j[bad].select('molecule_id', 'cand_key').write_parquet(OUT / 'parity_off.parquet'); log('parity with the 50 stored rules:', j.height, 'candidates, max difference', float(df.max()), 'cells off', int((df > 1e-4).sum()))
    assert (df > 1e-4).mean() < 1e-3, 'rule scores do not reproduce'
    # domain part S
    st = pl.read_parquet(D3 / 'stand.parquet').filter((pl.col('deel') == 'S') & (pl.col('rang') <= 25)).sort('iid'); top = pl.read_parquet(D3 / 'top.parquet').with_row_index('r').join(st.select('iid'), on='iid', how='semi').sort('iid', 'rang'); cnt = top.group_by('iid', maintain_order=True).len()['len'].to_numpy().astype(np.int64)
    full = np.flatnonzero(cnt == 25); ids = st['iid'].to_numpy()[full]; keep = np.repeat(cnt == 25, cnt); n = len(ids); tt = st['rang'].to_numpy()[full] - 1; o = np.load(D3 / 'r5_omg.npz'); rows = o['rij'][top['r'].to_numpy()[keep]]
    uq, inv = np.unique(rows, return_inverse=True); want = np.zeros(int(o['mol'].max()) + 1, bool); want[uq] = True; h = want[o['mol']] & (o['deel'] < n_parts); PS = sp.csr_matrix((np.ones(int(h.sum()), np.float32), (np.searchsorted(uq, o['mol'][h]), o['deel'][h])), shape=(len(uq), n_parts)); PS.data[:] = 1
    S = z['S_St'][np.searchsorted(z['S_ids'], ids)]; mol = np.repeat(np.arange(n), 25); log('S molecules with a full list', n, 'of', st.height, 'informative', int((tt > 0).sum()))
    D = shared('D', (n * 25, len(rid))); G.update(n=n, D=D, R=mk(rid), PS=PS, inv=inv, S=S); forked(fill_job, range(0, n, CH)); tot = D.sum(1, dtype=np.float64); log('S matrix', D.shape, 'share of values not zero', round(float((D[:20000] != 0).mean()), 3))
    y = np.zeros(n * 25, np.int8); y[np.arange(n) * 25 + tt] = 1; base = np.tile(-np.log(np.arange(25) + 1.), n)
    q = np.array(json.load(open(J / 'uit/r5/S.json'))['rangdeling'][:25]); f = np.bincount(tt, minlength=25); w = np.minimum((q / np.maximum(f, 1))[tt] * n, 5.); w /= w.mean()
    sk = pl.read_parquet(D3 / 'ids.parquet', columns=['iid', 'skelet', 'inchikey14']); sk = dict(zip(sk['iid'].to_list(), [a or b for a, b in zip(sk['skelet'].to_list(), sk['inchikey14'].to_list())])); fold = np.array([int(hashlib.sha256(('dj_slag|' + sk[i]).encode()).hexdigest()[:8], 16) % 5 for i in ids]); cr = fold[mol]
    m = lambda score, sel: round(float((rr(score, n, tt)[sel] * w[sel]).sum() / w[sel].sum()), 5); allm = np.ones(n, bool); lin = {a: m(base + a * tot, allm) for a in (.003, .01, .03)}; rep = {'start': len(rid), 'n': n, 'base': m(base, allm), 'plain_sum_of_all': lin, 'rounds': []}; log('base', rep['base'], 'plain sum', lin)
    rowsof = lambda ms: (ms[:, None] * 25 + np.arange(25)).ravel(); dev = {}
    def fit(X, ms, seed, nb=NB, extra=None):
        c = rowsof(ms); d = lgb.Dataset(np.asarray(X), label=y[c], group=np.full(len(ms), 25), weight=w[mol][c], init_score=base[c], free_raw_data=True); return lgb.train({**P, **dev, 'seed': seed, **(extra or {})}, d, num_boost_round=nb)
    # which device: 10% of the molecules, twenty trees
    cur = np.arange(len(rid)); part = np.arange(0, n, 10); X = build('bench', part, cur); sec = {}
    for nme, e in (('cpu', {}), ('gpu', {'device_type': 'gpu', 'gpu_use_dp': False, 'force_row_wise': False})):
        try: t = time.time(); fit(X, part, 1, 2, e); t1 = time.time(); fit(X, part, 1, 22, e); sec[nme] = round((time.time() - t1 - (t1 - t)) / 20, 3)
        except Exception as ex: sec[nme] = None; log(nme, 'error', str(ex)[:200])
    if sec.get('gpu') and sec['gpu'] < sec['cpu']: dev = {'device_type': 'gpu', 'gpu_use_dp': False, 'force_row_wise': False}
    rep['device'] = {'seconds_per_tree_on_10pct': sec, 'used': 'A5000 (OpenCL)' if dev else 'cpu'}; log('device', rep['device']); rng = np.random.default_rng(20261213)
    for r in range(1, ROUNDS + 1):
        t = time.time(); take = rng.choice(cur, min(NSH, len(cur)), replace=False); k = len(cur); ho, tr = np.flatnonzero(fold == r % 5), np.flatnonzero(fold != r % 5)
        X = build('train', tr, cur, take, len(take), 1000 + r); t1 = time.time(); b = fit(X, tr, 100 + r, NB_ROUND); t2 = time.time(); g = b.feature_importance('gain'); gj, gs = g[:k], g[k:]; thr = float(np.quantile(gs, .99)); stay = cur[gj > max(thr, 0)]
        s = np.full(n * 25, -1e9); X[:, k:] = 0; s[rowsof(tr)] = base[rowsof(tr)] + b.predict(np.asarray(X), num_threads=NT); Xh = build('held', ho, cur, None, len(take)); s[rowsof(ho)] = base[rowsof(ho)] + b.predict(np.asarray(Xh), num_threads=NT)
        rec = {'round': r, 'rules_in': k, 'used': int((gj > 0).sum()), 'shadow_p99': round(thr, 1), 'shadow_used': int((gs > 0).sum()), 'shadows': len(take), 'rules_stay': len(stay), 'base_heldout': m(base, fold == r % 5), 'mrr_train': m(s, fold != r % 5), 'mrr_heldout': m(s, fold == r % 5), 'seconds': [round(t1 - t), round(t2 - t1), round(time.time() - t2)]}; rep['rounds'].append(rec); log(json.dumps(rec)); (OUT / 'prune_report.json').write_text(json.dumps(rep, indent=1)); np.save(OUT / f'rules_after_round{r}.npy', rid[stay]); cur = stay
    # kept rules: five fold models (honest score on S) and three models on all of S for use
    allx = np.arange(n); oof = np.zeros(n * 25)
    for k5 in range(5): ho = np.flatnonzero(fold == k5); tr = np.flatnonzero(fold != k5); oof[rowsof(ho)] = fit(build('train', tr, cur), tr, 7).predict(np.asarray(build('held', ho, cur)), num_threads=NT)
    Xk = np.asarray(build('all', allx, cur))
    d = rr(base + oof, n, tt) - rr(base, n, tt); bs = np.random.default_rng(1).choice(n, (2000, n), p=w / w.sum()); ci = np.quantile([d[x].mean() for x in bs[:1000]], [.025, .975])
    models = [fit(Xk, allx, sd) for sd in (17, 41, 83)]; rep['final'] = {'rules': len(cur), 'mrr_oof': m(base + oof, allm), 'mrr_train': m(base + np.mean([b.predict(Xk, num_threads=NT) for b in models], 0), allm), 'gain_ci95': [round(float(x), 5) for x in ci], 'loss_rules': int(loss[rid[cur]].sum()), 'contrast_rules': int(con[rid[cur]].sum())}; log('final', rep['final'])
    kept = rid[cur]; np.save(OUT / 'kept_rules.npy', kept); [b.save_model(str(OUT / f'jev_model_seed{s}.txt')) for b, s in zip(models, (17, 41, 83))]; R = mk(kept)
    for nme, d0 in F.items():
        JX = R.matrix(*O[nme]); sc = np.mean([b.predict(JX, num_threads=NT) for b in models], 0); Z = JM.summary(JX, loss[kept], con[kept], sc); d0.with_columns([pl.Series(c, Z[:, i]) for i, c in enumerate(JM.SUMMARY)]).write_parquet(OUT / f'frame250j_{nme}.parquet')
        hit = d0['label'].to_numpy() == 1; rep.setdefault('coverage', {})[nme] = {'truth_with_rule_for': int((Z[hit, 4] > 0).sum()), 'truths': int(hit.sum()), 'rules_per_candidate': round(JX.nnz / JX.shape[0], 1)}
    (OUT / 'prune_report.json').write_text(json.dumps(rep, indent=1)); [f.unlink() for f in SHM.glob('*.dat')]; log('klaar', rep['coverage'])


if __name__ == '__main__': main()
