#!/usr/bin/env python3
"""ONE reading of set V for the place-1 swap model on top of dj_slag v3 (PREREG_DJ_SLAG_WISSEL_20261214.md). Claude, 14-12-2026.
Train: swap model on all U0 + R3DEV (v3 out-of-fold scores, the same features as wissel3.py incl. evidence), 3 seeds.
V: final v3 boosters (dj_slag_v3i_seed*.txt, as step3.py), evidence from V_test spectra, arm A = shield respected, arm B = swap under the shield too."""
import json, sys, hashlib
from pathlib import Path
import numpy as np, polars as pl, lightgbm as lgb
from concurrent.futures import ProcessPoolExecutor
W = Path(__file__).resolve().parent; H = Path('/media/knight2/claude-data/knight1/experimenten_20261213/dj_slag_20261213'); sys.path[:0] = [str(W), str(H/'v4'), str(H/'v3'), str(H)]
import step1 as S, step2 as T, djfeat as F, rerank as Q, bewijs as BW
K = 5; PAR = {'objective': 'multiclass', 'num_class': 3, 'learning_rate': 0.03, 'num_leaves': 15, 'min_data_in_leaf': 40, 'feature_fraction': 0.7, 'bagging_fraction': 0.8, 'bagging_freq': 1, 'lambda_l2': 5, 'verbose': -1, 'num_threads': 16}
def evidence(d, s, smi, spec):
    st, mids = d['st'], list(d['mids']); rows = []
    for m, (p, q) in enumerate(zip(st[:-1], st[1:])): rows += sorted({int(p)} | set(int(x) for x in p+np.argsort(-s[p:q], kind='stable')[:10]))
    rows = np.array(rows); U = sorted(set(smi[rows]))
    with ProcessPoolExecutor(48) as ex: G = dict(zip(U, ex.map(BW.groups, U, chunksize=100)))
    nL, nI = len(BW.LOSS), len(BW.IONS); SUP = np.zeros((len(mids), nL+nI))
    for m, mid in enumerate(mids):
        for mz, it, pr in spec.get(mid, []):
            if not len(mz): continue
            it = it/it.max()
            for j, (_, L, _) in enumerate(BW.LOSS):
                t0 = pr-L; k = np.abs(mz-t0) <= BW.tol(t0)
                if k.any(): SUP[m, j] = max(SUP[m, j], it[k].max())
            for j, (_, I, _) in enumerate(BW.IONS):
                k = np.abs(mz-I) <= BW.tol(I)
                if k.any(): SUP[m, nL+j] = max(SUP[m, nL+j], it[k].max())
    mol = np.searchsorted(st, rows, side='right')-1; g = np.array([G[smi[r]] for r in rows], float); sup = SUP[mol]; per = sup*g
    EV = np.c_[per[:, :nL].sum(1), (sup[:, :nL]*(1-g[:, :nL])).sum(1), per[:, nL:].sum(1), (sup[:, nL:]*(1-g[:, nL:])).sum(1), per]
    return {int(r): EV[i] for i, r in enumerate(rows)}
def spectra(f, mids):
    sp = {}; t = pl.read_parquet(f, columns=['molecule_id', 'ms2_mzs', 'ms2_normalized_intensities', 'precursor_mz']).filter(pl.col('molecule_id').is_in(list(mids)))
    for mid, mz, it, pr in t.iter_rows(): sp.setdefault(mid, []).append((np.asarray(mz or [], float), np.asarray(it or [], float), float(pr)))
    return sp
def build(d, s, EV):
    st, X, names = d['st'], d['X'], d['names']; pick = [j for j, c in enumerate(names) if any(k in c for k in ('bi', 'jepa', 'jev_model', 'isdb', 'e5', 'fp_mlp', 'baseline'))]; R, M = [], []
    for m, (a, b) in enumerate(zip(st[:-1], st[1:])):
        v = s[a:b]; order = np.r_[a, a+1+np.argsort(-v[1:], kind='stable')]; pos = {q: i+1 for i, q in enumerate(order)}; ch = [q for q in a+np.argsort(-v, kind='stable') if q != a][:K]
        zr = {j: np.argsort(np.argsort(-X[a:b, j], kind='stable'), kind='stable') for j in pick}
        for q in ch:
            R.append(np.r_[X[q]-X[a], X[q], X[a], s[q]-s[a], s[q]-v.max(), pos[q], ch.index(q), d['libmax'][a], b-a, [zr[j][q-a] for j in pick], [zr[j][0] for j in pick], EV[q]-EV[a], EV[q], EV[a]])
            M.append((m, q, a, pos[q]))
    return np.asarray(R, np.float32), np.asarray(M)
def decide(d, s, P, M, schild):
    st, y = d['st'], d['y'] == 1; rr = lambda o: next((1./(k+1) for k, q in enumerate(o[:25]) if y[q]), 0.); base, new = np.zeros(len(d['mids'])), np.zeros(len(d['mids'])); mol = M[:, 0]
    for m, (a, b) in enumerate(zip(st[:-1], st[1:])):
        v = s[a:b]; sh = d['libmax'][a] >= F.SHIELD; order = list(range(a, b)) if sh else list(np.r_[a, a+1+np.argsort(-v[1:], kind='stable')]); base[m] = rr(order); new[m] = base[m]
        i = np.flatnonzero(mol == m)
        if not len(i) or (sh and not schild): continue
        lock = list(np.r_[a, a+1+np.argsort(-v[1:], kind='stable')]); g = P[i, 1]*(1-1/M[i, 3]) - 0.5*P[i, 0]; j = i[np.argmax(g)]
        if g.max() > 0: q = int(M[j, 1]); new[m] = rr([q] + [x for x in lock if x != q])
        elif sh and schild: new[m] = base[m]
    return base, new
if __name__ == '__main__':
    print('sha256', hashlib.sha256(Path(__file__).read_bytes()).hexdigest(), flush=True)
    d = S.arm(T.pool(), 'N'); s = np.load(H/'v4/v3_oof_scores.npy').mean(0); y = d['y'] == 1
    a, b = S.base('U0'), S.base('R3DEV'); keep = ~T.seen(b); ix = np.concatenate([np.arange(b['st'][m], b['st'][m+1]) for m in np.flatnonzero(keep)])
    smi = np.array(a['df']['cand_smiles'].to_list() + list(np.array(b['df']['cand_smiles'].to_list(), dtype=object)[ix]), dtype=object)
    sp = spectra('/media/knight2/claude-data/knight1/testcases15k_20261212/U/U_test.parquet', d['mids']); sp.update(spectra('/media/knight2/claude-data/knight1/zoo_20261211/inputs_prodpool/dev_test.parquet', d['mids']))
    EV = evidence(d, s, smi, sp); R, M = build(d, s, EV); lab = np.array([0 if y[a0] else 1 if y[q] else 2 for _, q, a0, _ in M])
    models = [lgb.train(dict(PAR, seed=7+r), lgb.Dataset(R, lab), 400) for r in range(3)]; [m.save_model(str(W/f'wissel_final_seed{7+r}.txt')) for r, m in enumerate(models)]
    # ---- V, read once ----
    bv = S.base('V'); v = S.arm(bv, 'N'); ms = [lgb.Booster(model_file=str(H/f'v3/dj_slag_v3i_seed{x}.txt')) for x in Q.SEEDS]
    sV = F.prior(v['rank'], 1.)+np.mean([m.predict(v['X'], num_threads=16) for m in ms], 0)
    smiV = np.array(bv['df']['cand_smiles'].to_list(), dtype=object); assert len(smiV) == len(sV)
    EVv = evidence(v, sV, smiV, spectra('/media/knight2/claude-data/knight1/testcases15k_20261212/V/V_test.parquet', v['mids'])); Rv, Mv = build(v, sV, EVv)
    Pv = np.mean([m.predict(Rv) for m in models], 0)
    base, A = decide(v, sV, Pv, Mv, False); _, Bs = decide(v, sV, Pv, Mv, True); gk = v['gk']
    out = {'n': len(v['mids']), 'v3_V': round(float(base.mean()), 5), 'v3_V_rapport': json.load(open(H/'v3/v3i_report.json')).get('V'),
           'A_schild_blijft': {'mrr': round(float(A.mean()), 5), **Q.boot(gk, A-base)}, 'B_ook_onder_schild': {'mrr': round(float(Bs.mean()), 5), **Q.boot(gk, Bs-base)},
           'afgeschermd_V': int((v['libmax'][v['st'][:-1]] >= F.SHIELD).sum())}
    print(json.dumps(out, indent=1)); (W/'wissel_V_report.json').write_text(json.dumps(out, indent=1))
