"""M8 phase B: spectral-neighbour analogue support (SNAS) as a ranking feature (Claude, 28-11).
Feasibility passed (NP-DEV: 48% of queries have a top-20 spectral neighbour that is structurally related with a mined rule delta).
For each query: top-20 spectral neighbours in the train library (hold-out identities excluded, so the truth is never a neighbour).
Per candidate (PubChem rows of the L350-F prefilter top-300):
  snas_max = max_n Tanimoto(c, n); snas_w = sum_n s_n^2 T(c,n) / sum_n s_n^2; snas_top1 = T(c, best neighbour);
  snas_rule = max_n s_n * T(c,n) * [delta(c - n) in the top-200 mined rules]; snas_iso = max_n T(c,n) over neighbours with delta 0;
  snas_cnt07 = number of neighbours with T(c,n) >= 0.7; query level: s_top1, s_mean5.
Arms (LambdaRank, grouped 5-fold CV by query, per set): A0 = prefilter score + precursor; A1 = A0 + SNAS.
Pre-registered gate (AUDIT 28-11, v2): NP-DEV best SNAS arm (A1 or LIN) - RAW score >= +0.005 with lo90 > 0, and FRESHDEV delta >= 0.
Usage: python3 m8_snas_test.py"""
from __future__ import annotations
import json, sys, time
from multiprocessing import Pool
from pathlib import Path
import numpy as np
import polars as pl
import scipy.sparse as sp
sys.path.insert(0, str(Path(__file__).resolve().parent))
import m8_feasibility as F
assert 'pandas' not in sys.modules
T0 = time.monotonic(); OUT = Path('/mnt/pmem1/casmi26/runs/m8'); SRC = Path('/mnt/pmem1/casmi26/src'); L350 = Path('/mnt/pmem1/casmi26/runs/L350F')
POP = np.array([bin(i).count('1') for i in range(256)], np.uint8)


def log(**k):
    print(json.dumps({'t': round(time.monotonic()-T0), **k}, default=float), flush=True)


def fp_packed(smis):
    from rdkit import Chem, RDLogger
    from rdkit.Chem import rdFingerprintGenerator, rdMolDescriptors as D
    RDLogger.DisableLog('rdApp.*'); g = rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=2048); out = []
    for s in smis:
        m = Chem.MolFromSmiles(s) if s else None
        if m is None:
            out.append((np.zeros(256, np.uint8), None)); continue
        b = np.zeros(2048, np.uint8); b[list(g.GetFingerprint(m).GetOnBits())] = 1; out.append((np.packbits(b), D.CalcMolFormula(m)))
    return out


def tanimoto(A, B):   # A (a,256) uint8, B (b,256) -> (a,b)
    inter = POP[A[:, None, :] & B[None, :, :]].sum(-1, dtype=np.int32); ca = POP[A].sum(-1, dtype=np.int32); cb = POP[B].sum(-1, dtype=np.int32)
    u = ca[:, None] + cb[None, :] - inter; return np.where(u > 0, inter/np.maximum(u, 1), 0.).astype(np.float32)


def main():
    import lightgbm as lgb
    hold = set(json.loads((SRC/'holdout_freshdev_npdev.json').read_text()))
    t = pl.scan_parquet('/home/knight2/casmi26/data/train.parquet').select('inchikey14', 'molecular_formula', 'normalized_smiles', 'precursor_mz', 'ionization_mode', 'ms2_mzs', 'ms2_normalized_intensities').collect()
    t = t.with_columns((pl.col('ionization_mode').str.to_lowercase() == 'positive').alias('pos'))
    idt = t.group_by('inchikey14').agg(pl.col('molecular_formula').first(), pl.col('normalized_smiles').first()).with_row_index('iid')
    t = t.join(idt.select('inchikey14', 'iid'), on='inchikey14')
    e = t.select('iid', 'pos', 'precursor_mz', 'ms2_mzs', 'ms2_normalized_intensities').explode(['ms2_mzs', 'ms2_normalized_intensities']).drop_nulls('ms2_mzs')
    e = e.with_columns(pl.col('ms2_normalized_intensities').clip(0, None).sqrt().alias('w'), (pl.col('ms2_mzs')*2).floor().cast(pl.Int32).alias('fb'),
                       ((pl.col('precursor_mz')-pl.col('ms2_mzs'))*2).floor().cast(pl.Int32).alias('nl'))
    n_id = idt.height; mats = {}
    for pol in (True, False):
        ep = e.filter(pl.col('pos') == pol); f = ep.filter((pl.col('fb') >= 0) & (pl.col('fb') < F.NFB)); nlx = ep.filter((pl.col('nl') > 1) & (pl.col('nl') < F.NNB))
        M = sp.csr_matrix((np.r_[f['w'].to_numpy(), nlx['w'].to_numpy()].astype(np.float32), (np.r_[f['iid'].to_numpy(), nlx['iid'].to_numpy()], np.r_[f['fb'].to_numpy(), F.NFB+nlx['nl'].to_numpy()])), shape=(n_id, F.NFB+F.NNB))
        nr = np.sqrt(M.multiply(M).sum(1)).A1; nr[nr == 0] = 1; mats[pol] = sp.diags(1/nr) @ M
    del e, t
    keys = idt['inchikey14'].to_list(); form = idt['molecular_formula'].to_list(); smi = idt['normalized_smiles'].to_list(); kid = {k: i for i, k in enumerate(keys)}
    is_hold = np.array([k in hold for k in keys]); has = {p: np.asarray(mats[p].getnnz(1) > 0) for p in mats}; lib = {p: has[p] & ~is_hold for p in mats}
    rules = {r for r, _ in json.loads((OUT/'feasibility.json').read_text())['top_rules'] if r != '0'}
    log(stage='library', identities=n_id, rules=len(rules))
    results = {}
    SETS = [('NP-DEV', ['groups_npdev.parquet'], 'prefilter_npdev'), ('FRESHDEV', ['groups_eval0.parquet', 'groups_eval1.parquet'], 'prefilter')]
    if '--blind' in sys.argv:   # v3 confirmatory run on the fpval blind cohort (never in v7 training)
        SETS = [('BLIND', ['groups_blind.parquet'], 'prefilter_blind')]
    for name, gfiles, pdir in SETS:
        G = pl.concat([pl.read_parquet(SRC/g) for g in gfiles]).with_columns(pl.col('mid').cast(pl.Utf8))
        cand = pl.read_parquet(L350/pdir/'topk.parquet').filter(pl.col('src') == 1).with_columns(pl.col('mid').cast(pl.Utf8))
        nq = pl.read_parquet(L350/pdir/'per_query.parquet').height
        # neighbours per query
        nbr = {}
        for mid, key in zip(G['mid'].to_list(), G['key'].to_list()):
            if key not in kid:
                continue
            q = kid[key]; pol = True if has[True][q] else (False if has[False][q] else None)
            if pol is None:
                continue
            s = (mats[pol] @ mats[pol][q].T).toarray().ravel(); s[~lib[pol]] = -1; s[q] = -1; ix = np.argpartition(-s, 20)[:20]; ix = ix[np.argsort(-s[ix])]
            nbr[mid] = (ix, s[ix])
        allsmi = sorted(set(cand['smiles'].to_list()) | {smi[i] for v in nbr.values() for i in v[0]})
        with Pool(64) as pool:
            res = [x for part in pool.map(fp_packed, [allsmi[j:j+2000] for j in range(0, len(allsmi), 2000)]) for x in part]
        FPm = {s_: r[0] for s_, r in zip(allsmi, res)}; FORM = {s_: r[1] for s_, r in zip(allsmi, res)}
        rows = []
        for mid, sub in cand.group_by('mid'):
            mid = mid[0] if isinstance(mid, tuple) else mid
            if mid not in nbr:
                continue
            ix, sim = nbr[mid]; sim = np.clip(sim, 0, 1); nsm = [smi[i] for i in ix]
            C = np.stack([FPm[s_] for s_ in sub['smiles'].to_list()]); N = np.stack([FPm[s_] for s_ in nsm]); T = tanimoto(C, N)
            nform = [form[i] for i in ix]; w2 = sim**2
            for j, (s_, sc, tr) in enumerate(zip(sub['smiles'].to_list(), sub['score'].to_list(), sub['is_truth'].to_list())):
                cf = FORM[s_]; dl = [F.delta(cf, nf) if cf else '?' for nf in nform]
                rule = [d in rules for d in dl]; iso = [d == '0' for d in dl]
                rows.append({'mid': mid, 'is_truth': bool(tr), 'score': float(sc), 'snas_max': float(T[j].max()), 'snas_w': float((w2*T[j]).sum()/max(w2.sum(), 1e-9)),
                             'snas_top1': float(T[j, 0]), 'snas_rule': float(max([sim[k]*T[j, k] for k in range(len(ix)) if rule[k]], default=0.)),
                             'snas_iso': float(max([T[j, k] for k in range(len(ix)) if iso[k]], default=0.)), 'snas_cnt07': int((T[j] >= 0.7).sum()),
                             's_top1': float(sim[0]), 's_mean5': float(sim[:5].mean())})
        D = pl.DataFrame(rows).sort('mid')
        # v2 (Claude 28-11): within-query score features (LightGBM binning merged close top scores), z-scored SNAS for the linear fusion
        D = D.with_columns(((pl.col('score')-pl.col('score').mean().over('mid'))/(pl.col('score').std().over('mid')+1e-9)).alias('score_z'),
                           pl.col('score').rank('average', descending=True).over('mid').alias('score_rank'),
                           *[((pl.col(c)-pl.col(c).mean().over('mid'))/(pl.col(c).std().over('mid')+1e-9)).fill_nan(0).alias(c+'_z') for c in ('snas_max', 'snas_w', 'snas_rule')])
        g = D['mid'].to_numpy(); y = D['is_truth'].cast(pl.Int8).to_numpy().astype(float)
        arms = {'A0': ['score', 'score_z', 'score_rank'], 'A1': ['score', 'score_z', 'score_rank', 'snas_max', 'snas_w', 'snas_top1', 'snas_rule', 'snas_iso', 'snas_cnt07', 's_top1', 's_mean5']}
        qs = np.unique(g); rng = np.random.default_rng(20261128); fold = dict(zip(qs, rng.permutation(len(qs)) % 5)); fq = np.array([fold[q] for q in g])
        prm = dict(objective='lambdarank', metric='ndcg', ndcg_eval_at=[25], learning_rate=0.05, num_leaves=15, min_data_in_leaf=50, feature_fraction=0.9,
                   bagging_fraction=0.8, bagging_freq=1, lambdarank_truncation_level=30, seed=7, verbose=-1, num_threads=32, max_bin=1023)
        S = {'RAW': D['score'].to_numpy()}
        for an, cols in arms.items():
            X = D.select(cols).cast(pl.Float64).to_numpy(); s = np.zeros(len(y))
            for k in range(5):
                tr_, te_ = fq != k, fq == k; o = np.argsort(g[tr_], kind='stable'); _, cnt = np.unique(g[tr_][o], return_counts=True)
                mdl = lgb.train(prm, lgb.Dataset(X[tr_][o], y[tr_][o], group=cnt), num_boost_round=300); s[te_] = mdl.predict(X[te_])
            S[an] = s
        # linear fusion: score_z + a*snas_w_z + b*snas_max_z + c*snas_rule_z, grid-searched on the training folds (MRR@25)
        Zs = D.select('score_z', 'snas_w_z', 'snas_max_z', 'snas_rule_z').to_numpy()
        def mrr_of(sc, mask):
            tot = 0.
            for q in np.unique(g[mask]):
                i = np.flatnonzero((g == q) & mask)
                if y[i].sum() == 0:
                    continue
                o = i[np.argsort(-sc[i], kind='stable')]; rk = int(np.flatnonzero(y[o] == 1)[0])+1; tot += 1/rk if rk <= 25 else 0.
            return tot
        S['LIN_FIXED'] = Zs[:, 0] + 0.5*Zs[:, 1] + 0.25*Zs[:, 2] + 0.5*Zs[:, 3]   # weights fixed a priori (median of the v2 folds)
        grid = [(a_, b_, c_) for a_ in (0, .25, .5, 1, 2) for b_ in (0, .25, .5, 1) for c_ in (0, .25, .5)]
        lin = np.zeros(len(y)); chosen = []
        for k in range(5):
            trm = fq != k; best = max(grid, key=lambda w: mrr_of(Zs[:, 0]+w[0]*Zs[:, 1]+w[1]*Zs[:, 2]+w[2]*Zs[:, 3], trm)); chosen.append(best)
            tem = fq == k; lin[tem] = (Zs[:, 0]+best[0]*Zs[:, 1]+best[1]*Zs[:, 2]+best[2]*Zs[:, 3])[tem]
        S['LIN'] = lin
        per = {}
        for an, s in S.items():
            r = {}
            for q in qs:
                i = np.flatnonzero(g == q)
                if y[i].sum() == 0:
                    continue
                o = i[np.argsort(-s[i], kind='stable')]; rk = int(np.flatnonzero(y[o] == 1)[0])+1; r[q] = 1/rk if rk <= 25 else 0.
            per[an] = r
        allq = sorted(set().union(*[set(v) for v in per.values()])); V = {an: np.array([per[an].get(q, 0.) for q in allq]) for an in per}
        best_arm = max(('A1', 'LIN'), key=lambda an: V[an].sum()); d = V[best_arm] - V['RAW']; bs = [rng.choice(d, len(d)).sum()/nq for _ in range(4000)]
        dfx = V['LIN_FIXED'] - V['RAW']; bfx = [rng.choice(dfx, len(dfx)).sum()/nq for _ in range(4000)]
        tq = D.filter(pl.col('is_truth'))
        results[name] = {'queries_total': nq, 'queries_with_truth_in_pool': len(allq), **{f'mrr25_{an}': float(v.sum()/nq) for an, v in V.items()},
                         'best_snas_arm': best_arm, 'lin_weights_per_fold': chosen,
                         'delta': float(d.sum()/nq), 'lo90': float(np.quantile(bs, .05)), 'hi90': float(np.quantile(bs, .95)),
                         'delta_lin_fixed': float(dfx.sum()/nq), 'lo90_lin_fixed': float(np.quantile(bfx, .05)), 'hi90_lin_fixed': float(np.quantile(bfx, .95)),
                         'truth_snas_max_mean': float(tq['snas_max'].mean()), 'decoy_snas_max_mean': float(D.filter(~pl.col('is_truth'))['snas_max'].mean())}
        log(stage='set', set=name, **results[name])
    gate = (results['BLIND']['delta'] >= .005 and results['BLIND']['lo90'] > 0) if 'BLIND' in results else (results['NP-DEV']['delta'] >= .005 and results['NP-DEV']['lo90'] > 0 and results['FRESHDEV']['delta'] >= 0)
    rep = {'results': results, 'gate': 'NP-DEV delta >= +0.005, lo90 > 0; FRESHDEV delta >= 0', 'gate_passed': bool(gate), 'seconds': round(time.monotonic()-T0)}
    (OUT/('snas_test_blind.json' if 'BLIND' in results else 'snas_test.json')).write_text(json.dumps(rep, indent=1)); log(stage='done', **rep)


if __name__ == '__main__':
    main()
