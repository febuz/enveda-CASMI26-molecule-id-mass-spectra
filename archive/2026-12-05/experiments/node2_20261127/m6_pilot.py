"""M6 pilot (Claude, 28-11): does 3D geometry / MMFF energetics help rank candidates? A falsification test before any
multi-week M6 build. The competition data has no ion-mobility/CCS column, so M6 features depend on the structure only and
can act only as a prior next to the spectral score.

Data: runs/L350F/prefilter/topk.parquet (297 FRESHDEV queries; top-300 per query by v7 probability-Tanimoto; is_truth flag).
Only PubChem rows (src == 1) are used, mimicking the production pool.
Features per candidate (RDKit ETKDGv3, 8 conformers, seed 42, MMFF94s optimisation):
  e_min/heavy atom, e_spread (max-min over optimised conformers)/heavy atom, n_conf_ok, mmff_ok, radius of gyration,
  asphericity, NPR1, NPR2, top-5 sorted Coulomb-matrix eigenvalues of the minimum-energy conformer, heavy-atom count.
Evaluation: per query, features are z-scored within the query; a pointwise logistic model (numpy) with grouped 5-fold CV by query.
Arms: BASE = z(prefilter score); M6 = BASE + M6 features; M6_ONLY = M6 features only.
Metric: MRR@25 over all 297 queries (truth absent from the pool -> 0); paired bootstrap delta M6 - BASE.
Pre-registered gate (AUDIT 28-11): delta >= +0.005 and lo90 > 0, otherwise M6 is not built further.
Usage: python3 m6_pilot.py --workers 72"""
from __future__ import annotations
import argparse, json, sys, time
from multiprocessing import Pool
from pathlib import Path
import numpy as np
import polars as pl
assert 'pandas' not in sys.modules
T0 = time.monotonic()
NF = 15


def log(**k):
    print(json.dumps({'t': round(time.monotonic()-T0), **k}), flush=True)


def feats(smi):
    from rdkit import Chem, RDLogger
    from rdkit.Chem import AllChem, rdMolDescriptors as D
    RDLogger.DisableLog('rdApp.*')
    out = np.full(NF, np.nan, np.float32)
    try:
        m = Chem.MolFromSmiles(smi)
        if m is None:
            return out
        ha = m.GetNumHeavyAtoms(); out[14] = ha
        mh = Chem.AddHs(m); ps = AllChem.ETKDGv3(); ps.randomSeed = 42; ps.numThreads = 1
        cids = list(AllChem.EmbedMultipleConfs(mh, numConfs=8, params=ps))
        if not cids:
            return out
        res = AllChem.MMFFOptimizeMoleculeConfs(mh, numThreads=1, maxIters=500, mmffVariant='MMFF94s')
        es = np.array([e for (nc, e) in res if nc == 0 or e is not None], float)
        if len(es) == 0:
            out[3] = 0; return out
        best = int(np.argmin([e for (_, e) in res])); cid = cids[best]
        out[0] = es.min()/ha; out[1] = (es.max()-es.min())/ha; out[2] = len(es); out[3] = 1
        out[4] = D.CalcRadiusOfGyration(mh, confId=cid); out[5] = D.CalcAsphericity(mh, confId=cid)
        out[6] = D.CalcNPR1(mh, confId=cid); out[7] = D.CalcNPR2(mh, confId=cid)
        Z = np.array([a.GetAtomicNum() for a in mh.GetAtoms()], float); X = mh.GetConformer(cid).GetPositions()
        d = np.linalg.norm(X[:, None]-X[None], axis=-1); np.fill_diagonal(d, 1.)
        C = np.outer(Z, Z)/d; np.fill_diagonal(C, 0.5*Z**2.4)
        ev = np.sort(np.linalg.eigvalsh(C))[::-1][:5]; out[8:8+len(ev)] = ev
        out[13] = 0
    except Exception:
        pass
    return out


def zq(X, g):
    Z = np.zeros_like(X)
    for q in np.unique(g):
        i = g == q; mu = np.nanmean(X[i], 0); sd = np.nanstd(X[i], 0)+1e-6; Z[i] = np.nan_to_num((X[i]-mu)/sd)
    return Z


def fit_lr(X, y, l2=1.0, it=300, lr=0.5):
    w = np.zeros(X.shape[1]); b = 0.
    for _ in range(it):
        p = 1/(1+np.exp(-(X@w+b))); gw = X.T@(p-y)/len(y)+l2*w/len(y); gb = np.mean(p-y); w -= lr*gw; b -= lr*gb
    return w, b


def mrr_per_query(s, y, g, nq_total):
    r = {}
    for q in np.unique(g):
        i = np.flatnonzero(g == q)
        if y[i].sum() == 0:
            continue
        order = i[np.argsort(-s[i], kind='stable')]; rank = int(np.flatnonzero(y[order] == 1)[0])+1
        r[q] = 1/rank if rank <= 25 else 0.
    return r


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--root', type=Path, default=Path('/mnt/pmem1/casmi26/runs/L350F'))
    ap.add_argument('--workers', type=int, default=72); a = ap.parse_args()
    out = a.root/'m6_pilot'; out.mkdir(exist_ok=True)
    t = pl.read_parquet(a.root/'prefilter/topk.parquet').filter(pl.col('src') == 1)
    nq = pl.read_parquet(a.root/'prefilter/per_query.parquet').height
    smis = t['smiles'].unique().to_list(); log(stage='data', rows=t.height, unique=len(smis), queries_total=nq)
    with Pool(a.workers) as pool:
        F = pool.map(feats, smis, chunksize=64)
    fm = dict(zip(smis, F)); X6 = np.stack([fm[s] for s in t['smiles'].to_list()])
    log(stage='features', mmff_ok=float(np.nanmean(X6[:, 3])), embed_fail=float(np.mean(np.isnan(X6[:, 3]))))
    g = t['mid'].cast(pl.Utf8).to_numpy(); y = t['is_truth'].cast(pl.Int8).to_numpy().astype(float); s0 = t['score'].to_numpy()[:, None]
    arms = {'BASE': zq(s0, g), 'M6': np.c_[zq(s0, g), zq(X6, g)], 'M6_ONLY': zq(X6, g)}
    qs = np.unique(g); rng = np.random.default_rng(20261128); fold = dict(zip(qs, rng.permutation(len(qs)) % 5)); fq = np.array([fold[q] for q in g])
    per = {}
    for name, X in arms.items():
        s = np.zeros(len(y))
        for k in range(5):
            tr, te = fq != k, fq == k; w, b = fit_lr(X[tr], y[tr]); s[te] = X[te]@w+b
        per[name] = mrr_per_query(s, y, g, nq)
    allq = sorted(set().union(*[set(v) for v in per.values()]))
    vec = {n: np.array([per[n].get(q, 0.) for q in allq]) for n in per}
    res = {n: float(v.sum()/nq) for n, v in vec.items()}
    d = vec['M6']-vec['BASE']; boots = [rng.choice(d, len(d)).sum()/nq for _ in range(4000)]
    rep = {'queries_total': nq, 'queries_with_truth_in_pubchem_pool': len(allq), 'mrr25': res,
           'delta_m6_minus_base': float(d.sum()/nq), 'lo90': float(np.quantile(boots, .05)), 'hi90': float(np.quantile(boots, .95)),
           'gate': 'delta >= +0.005 and lo90 > 0', 'gate_passed': bool(d.sum()/nq >= .005 and np.quantile(boots, .05) > 0),
           'mmff_ok_rate': float(np.nanmean(X6[:, 3])), 'seconds': round(time.monotonic()-T0),
           'note': 'prefilter-level test on FRESHDEV PubChem pools; structure-only features act as a prior (no CCS in the data)'}
    (out/'report.json').write_text(json.dumps(rep, indent=1)); log(stage='done', **rep)


if __name__ == '__main__':
    main()
