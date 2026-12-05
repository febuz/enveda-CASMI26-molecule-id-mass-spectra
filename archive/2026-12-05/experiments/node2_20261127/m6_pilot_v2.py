"""M6 pilot v2 (Claude, 28-11; owner: "het klopt wel, maar de mapping die je eerder gebruikte blijkt onvolledig").
v1 tested 3D only as a linear prior. v2 fills the four gaps:
  1. a ranker that learns interactions with the spectrum (LightGBM LambdaRank) using the spectral match score plus query-level
     spectral context (precursor, polarity, adduct, CE, peaks, spectral entropy, intensity distribution, v7 predicted bit-sum);
  2. a 2D control (RDKit 2D descriptor set), so the 3D-specific contribution is measured as (2D+3D) - 2D;
  3. a richer 3D description: 20 ETKDGv3 conformers, MMFF94s, Boltzmann statistics (298 K), energy/HA, energy spread,
     conformer entropy, shape (Rg, asphericity, NPR1/2, PMI), Coulomb-matrix eigen spectrum (top 32),
     RDF/MoRSE/WHIM 3D descriptor sets on the minimum-energy conformer;
  4. the hard energy filter and the constitutional-isomer regime (candidates with the truth's formula) tested directly.
Data: FRESHDEV (297 queries), PubChem rows of the L350-F prefilter top-300 (runs/L350F/prefilter/topk.parquet).
Arms (grouped 5-fold CV by query, fixed params): A0 = score + context; A2D = A0 + 2D; A3D = A0 + 3D; A23 = A0 + 2D + 3D.
Pre-registered gate (AUDIT 28-11 16:25Z): A23 - A2D >= +0.005 and paired lo90 > 0 on the full pool or the isomer subset;
hard filter: at the within-query 75th energy percentile the truth retention must exceed the pool retention by >= 0.10.
Usage: python3 m6_pilot_v2.py --workers 72"""
from __future__ import annotations
import argparse, json, sys, time
from multiprocessing import Pool
from pathlib import Path
import numpy as np
import polars as pl
assert 'pandas' not in sys.modules
T0 = time.monotonic(); KT = 0.0019872 * 298.15   # kcal/mol


def log(**k):
    print(json.dumps({'t': round(time.monotonic()-T0), **k}, default=float), flush=True)


def feats(smi):
    from rdkit import Chem, RDLogger
    from rdkit.Chem import AllChem, Descriptors, rdMolDescriptors as D
    RDLogger.DisableLog('rdApp.*')
    out = {'smiles': smi, 'ok3d': 0}
    m = Chem.MolFromSmiles(smi)
    if m is None:
        return out
    try:
        d2 = Descriptors.CalcMolDescriptors(m); out.update({'d2_'+k: float(v) for k, v in d2.items() if isinstance(v, (int, float))})
        out['formula'] = D.CalcMolFormula(m)
    except Exception:
        pass
    try:
        ha = m.GetNumHeavyAtoms(); mh = Chem.AddHs(m); ps = AllChem.ETKDGv3(); ps.randomSeed = 42; ps.numThreads = 1
        cids = list(AllChem.EmbedMultipleConfs(mh, numConfs=20, params=ps))
        if not cids:
            return out
        res = AllChem.MMFFOptimizeMoleculeConfs(mh, numThreads=1, maxIters=1000, mmffVariant='MMFF94s')
        E = np.array([e for (_, e) in res], float)
        if not np.isfinite(E).any():
            return out
        b = int(np.nanargmin(E)); cid = cids[b]; rel = E - np.nanmin(E); w = np.exp(-rel/KT); w /= w.sum()
        rg = np.array([D.CalcRadiusOfGyration(mh, confId=c) for c in cids])
        out.update({'ok3d': 1, 'e_min_ha': E[b]/ha, 'e_spread_ha': (np.nanmax(E)-np.nanmin(E))/ha, 'n_conf': len(cids),
                    'conf_entropy': float(-(w*np.log(w+1e-12)).sum()), 'n_conf_1kcal': int((rel < 1).sum()),
                    'rg_min': rg[b], 'rg_boltz': float((w*rg).sum()), 'rg_std': float(rg.std()),
                    'asph': D.CalcAsphericity(mh, confId=cid), 'npr1': D.CalcNPR1(mh, confId=cid), 'npr2': D.CalcNPR2(mh, confId=cid),
                    'pmi1': D.CalcPMI1(mh, confId=cid), 'pmi3': D.CalcPMI3(mh, confId=cid), 'ecc': D.CalcEccentricity(mh, confId=cid),
                    'spherocity': D.CalcSpherocityIndex(mh, confId=cid)})
        Z = np.array([a.GetAtomicNum() for a in mh.GetAtoms()], float); X = mh.GetConformer(cid).GetPositions()
        dd = np.linalg.norm(X[:, None]-X[None], axis=-1); np.fill_diagonal(dd, 1.); dd = np.maximum(dd, 0.1)
        C = np.outer(Z, Z)/dd; np.fill_diagonal(C, 0.5*Z**2.4); ev = np.sort(np.linalg.eigvalsh(C))[::-1][:32]
        out.update({f'cm{i}': float(v) for i, v in enumerate(np.r_[ev, np.zeros(32-len(ev))])})
        for name, fn in (('rdf', D.CalcRDF), ('morse', D.CalcMORSE), ('whim', D.CalcWHIM)):
            vals = fn(mh, confId=cid); out.update({f'{name}{i}': float(v) for i, v in enumerate(vals)})
    except Exception:
        pass
    return out


def qctx(job):
    rows = job
    from math import log as _l
    f = {}
    mz = np.concatenate([np.asarray(r['ms2_mzs'], float) for r in rows]) if rows else np.zeros(0)
    it = np.concatenate([np.asarray(r['ms2_normalized_intensities'], float) for r in rows]) if rows else np.zeros(0)
    p = float(np.mean([r['precursor_mz'] for r in rows])); it = it/max(it.sum(), 1e-9)
    f.update({'q_prec': p, 'q_nspec': len(rows), 'q_npeak': len(mz)/max(len(rows), 1), 'q_pos': float(np.mean([str(r['ionization_mode']).lower() == 'positive' for r in rows])),
              'q_ce': float(np.nanmean([np.nanmean(r['collision_energy_ev']) if r['collision_energy_ev'] is not None and len(r['collision_energy_ev']) else np.nan for r in rows])),
              'q_entropy': float(-(it*np.log(it+1e-12)).sum()), 'q_top3': float(np.sort(it)[-3:].sum()) if len(it) else 0.,
              'q_lowfrac': float(it[mz < 0.33*p].sum()), 'q_highfrac': float(it[mz > 0.66*p].sum()), 'q_adduct_h': float(np.mean(['[M+H]+' == r['adduct'] for r in rows]))})
    return f


def groups_mrr(s, y, g, nq, mask=None):
    r = {}
    for q in np.unique(g):
        i = np.flatnonzero((g == q) & (mask if mask is not None else True))
        if len(i) == 0 or y[i].sum() == 0:
            continue
        order = i[np.argsort(-s[i], kind='stable')]; rank = int(np.flatnonzero(y[order] == 1)[0])+1
        r[q] = 1/rank if rank <= 25 else 0.
    return r


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--root', type=Path, default=Path('/mnt/pmem1/casmi26/runs/L350F'))
    ap.add_argument('--workers', type=int, default=72); a = ap.parse_args()
    import lightgbm as lgb
    out = a.root/'m6_pilot_v2'; out.mkdir(exist_ok=True)
    t = pl.read_parquet(a.root/'prefilter/topk.parquet').filter(pl.col('src') == 1).with_columns(pl.col('mid').cast(pl.Utf8))
    nq = pl.read_parquet(a.root/'prefilter/per_query.parquet').height
    fcache = out/'features.parquet'
    if fcache.exists():
        F = pl.read_parquet(fcache)
    else:
        smis = t['smiles'].unique().to_list(); log(stage='features_start', unique=len(smis))
        with Pool(a.workers) as pool:
            F = pl.DataFrame(pool.map(feats, smis, chunksize=32), infer_schema_length=None)
        F.write_parquet(fcache)
    log(stage='features', rows=F.height, ok3d=float(F['ok3d'].mean()), cols=F.width)
    # query context from the FRESHDEV spectra
    G = pl.concat([pl.read_parquet(f'/mnt/pmem1/casmi26/src/groups_eval{i}.parquet') for i in (0, 1)]).with_columns(pl.col('mid').cast(pl.Utf8))
    import pyarrow.parquet as pq
    tr = pq.read_table('/home/knight2/casmi26/data/train.parquet', columns=['ms2_mzs', 'ms2_normalized_intensities', 'precursor_mz', 'ionization_mode', 'adduct', 'collision_energy_ev'])
    ctx = []
    for mid, rows in zip(G['mid'].to_list(), G['rows'].to_list()):
        rr = tr.take(list(rows)).to_pylist(); c = qctx(rr); c['mid'] = mid; ctx.append(c)
    Q = pl.DataFrame(ctx)
    d = t.join(F, on='smiles', how='left').join(Q, on='mid', how='left').sort('mid', 'rank')
    tf = d.join(t.filter(pl.col('is_truth')).select('mid', 'smiles').join(F.select('smiles', 'formula'), on='smiles').rename({'formula': 'truth_formula'}).drop('smiles'), on='mid', how='left')
    iso = (tf['formula'] == tf['truth_formula']).fill_null(False).to_numpy()
    g = d['mid'].to_numpy(); y = d['is_truth'].cast(pl.Int8).to_numpy().astype(float)
    c0 = ['score'] + [c for c in Q.columns if c != 'mid']
    c2 = [c for c in d.columns if c.startswith('d2_')]
    c3 = ['ok3d', 'e_min_ha', 'e_spread_ha', 'n_conf', 'conf_entropy', 'n_conf_1kcal', 'rg_min', 'rg_boltz', 'rg_std', 'asph', 'npr1', 'npr2', 'pmi1', 'pmi3', 'ecc', 'spherocity'] + \
         [c for c in d.columns if c.startswith(('cm', 'rdf', 'morse', 'whim'))]
    arms = {'A0': c0, 'A2D': c0+c2, 'A3D': c0+c3, 'A23': c0+c2+c3}
    qs = np.unique(g); rng = np.random.default_rng(20261128); fold = dict(zip(qs, rng.permutation(len(qs)) % 5)); fq = np.array([fold[q] for q in g])
    params = dict(objective='lambdarank', metric='ndcg', ndcg_eval_at=[25], learning_rate=0.05, num_leaves=15, min_data_in_leaf=50,
                  feature_fraction=0.8, bagging_fraction=0.8, bagging_freq=1, lambdarank_truncation_level=30, seed=7, verbose=-1, num_threads=32)
    S = {}
    for name, cols in arms.items():
        X = d.select(cols).cast(pl.Float64).to_numpy(); s = np.zeros(len(y))
        for k in range(5):
            trm, tem = fq != k, fq == k
            order = np.argsort(g[trm], kind='stable'); Xt, yt, gt = X[trm][order], y[trm][order], g[trm][order]
            _, cnt = np.unique(gt, return_counts=True)
            mdl = lgb.train(params, lgb.Dataset(Xt, yt, group=cnt), num_boost_round=300); s[tem] = mdl.predict(X[tem])
        S[name] = s; log(stage='arm', arm=name, n_features=len(cols))
    res = {}
    for scope, mask in (('full', None), ('isomer', iso)):
        per = {n: groups_mrr(S[n], y, g, nq, mask) for n in S}; allq = sorted(set().union(*[set(v) for v in per.values()]))
        vec = {n: np.array([per[n].get(q, 0.) for q in allq]) for n in per}
        denom = nq if scope == 'full' else max(len(allq), 1)
        res[scope] = {'queries': len(allq), 'mrr25': {n: float(v.sum()/denom) for n, v in vec.items()}}
        for a_, b_ in (('A23', 'A2D'), ('A3D', 'A0'), ('A2D', 'A0')):
            dlt = vec[a_]-vec[b_]; bs = [rng.choice(dlt, len(dlt)).sum()/denom for _ in range(4000)]
            res[scope][f'{a_}-{b_}'] = {'delta': float(dlt.sum()/denom), 'lo90': float(np.quantile(bs, .05)), 'hi90': float(np.quantile(bs, .95))}
    # hard energy filter: within-query percentile of e_min_ha; retention of truths vs pool
    e = d['e_min_ha'].to_numpy(); hf = {}
    for qp in (50, 75, 90):
        keep = np.zeros(len(e), bool)
        for q in qs:
            i = np.flatnonzero(g == q); ei = e[i]; thr = np.nanpercentile(ei, qp) if np.isfinite(ei).any() else np.inf; keep[i] = ~(ei > thr)
        ti = y == 1; hf[f'p{qp}'] = {'truth_retained': float(keep[ti].mean()), 'pool_retained': float(keep.mean())}
    # isomer energy percentile of the truth within its same-formula set (0.5 = random; claim predicts << 0.5)
    pct = []
    for q in qs:
        i = np.flatnonzero((g == q) & iso & np.isfinite(e))
        if y[i].sum() == 1 and len(i) >= 3:
            pct.append(float((e[i] < e[i][y[i] == 1][0]).mean()))
    gate = any(res[s_]['A23-A2D']['delta'] >= .005 and res[s_]['A23-A2D']['lo90'] > 0 for s_ in ('full', 'isomer'))
    hard_ok = hf['p75']['truth_retained'] - hf['p75']['pool_retained'] >= .10
    rep = {'results': res, 'hard_filter': hf, 'truth_energy_percentile_within_isomers': {'n': len(pct), 'mean': float(np.mean(pct)) if pct else None},
           'gate_3d_beyond_2d_passed': bool(gate), 'gate_hard_filter_passed': bool(hard_ok), 'seconds': round(time.monotonic()-T0)}
    (out/'report.json').write_text(json.dumps(rep, indent=1)); log(stage='done', **rep)


if __name__ == '__main__':
    main()
