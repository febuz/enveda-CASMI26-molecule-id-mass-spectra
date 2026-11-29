"""Pool test of the listwise FPNet fine-tune (Claude 29-11; AUDIT pre-registration #2).
Pools: the PubChem rows (src == 1) of the L350-F prefilter top-300 for FRESHDEV (297), NP-DEV (324) and BLIND (2,000 fpval), the
same pools as interaction_test.py. MRR@25 counts all queries in the denominator; paired bootstrap over queries.
Arms against RAW (v7 probability-Tanimoto):
  LW_COS  : fine-tuned FPNet (runs/fpnet_v7_lwft), cosine(p, bits), the scoring the model was trained for
  LW_PTAN : fine-tuned FPNet with probability-Tanimoto (control)
  LR_A2-A0: LambdaRank on (RAW, z, rank) vs the same plus (LW_COS, z, rank), 5-fold by query
Spectrum control: p of each query is replaced by p of the query in the same set with the nearest truth mass (another identity);
reported as the LW_COS - RAW delta with swapped p. If it keeps more than 50% of the real delta, the gain is not spectral.
Gate (pre-registered): delta >= +0.005 with lo90 > 0 on two of the three sets, no set below -0.005, spectrum control passed.
Usage: python3 lwft_pool_test.py"""
from __future__ import annotations
import argparse, json, os, sys
from multiprocessing import Pool
from pathlib import Path
import numpy as np
import polars as pl
sys.path.insert(0, '/mnt/pmem1/casmi26/src')
import q350_test as Q
from interaction_test import SETS, L, SRC, boot, mrr_vec
assert 'pandas' not in sys.modules
MODELS = {'v7': Path('/home/knight2/casmi26/runs/fpnet_v7/out'), 'lw': Path(os.environ.get('LW_DIR', '/home/knight2/casmi26/runs/fpnet_v7_lwft/out'))}


def main():
    import lightgbm as lgb
    from rdkit import Chem, RDLogger
    from rdkit.Chem.Descriptors import ExactMolWt
    RDLogger.DisableLog('rdApp.*')
    rng = np.random.default_rng(20261129); res = {}
    pools = {n: pl.read_parquet(L / pd / 'topk.parquet').filter(pl.col('src') == 1).with_columns(pl.col('mid').cast(pl.Utf8)) for n, _, pd in SETS}
    allsmi = sorted(set().union(*[set(p['smiles'].to_list()) for p in pools.values()]))
    with Pool(48, initializer=Q._winit) as pool:
        bits = dict(zip(allsmi, [x for part in pool.map(Q.onbits, [allsmi[i:i + 2000] for i in range(0, len(allsmi), 2000)]) for x in part]))
    for name, gfiles, pdir in SETS:
        P = pools[name]; nq = pl.read_parquet(L / pdir / 'per_query.parquet').height; probs, tmass = {}, {}
        for mk, md in MODELS.items():
            qa = argparse.Namespace(v6=md, train=Path('/home/knight2/casmi26/data/train.parquet'), fpnet_src=SRC, groups=[SRC / g for g in gfiles])
            out = Q.query_fps(qa); probs[mk] = {mid: p for mid, (_, _, p) in out.items()}
            if not tmass:
                for mid, (_, tsmi, _) in out.items():
                    m = Chem.MolFromSmiles(tsmi); tmass[mid] = ExactMolWt(m) if m is not None else np.nan
        P = P.filter(pl.col('mid').is_in(list(probs['v7']))).sort('mid', 'rank')
        g = P['mid'].to_numpy(); y = P['is_truth'].cast(pl.Int8).to_numpy().astype(float); sm = P['smiles'].to_list(); qs = np.unique(g)
        # swapped p: nearest truth mass among the other queries of the set
        qm = np.array([tmass.get(q, np.nan) for q in qs]); swap = {}
        for i, q in enumerate(qs):
            d = np.abs(qm - qm[i]); d[i] = np.inf; d[np.isnan(d)] = np.inf; swap[q] = qs[int(np.argmin(d))]
        def score(pm, kind, sw=False):
            out = np.zeros(len(sm))
            for j, (q, s_) in enumerate(zip(g, sm)):
                b = np.asarray(bits[s_], np.int64); p = pm[swap[q] if sw else q]; inter = p[b].sum() if len(b) else 0.
                out[j] = inter / (p.sum() + len(b) - inter + 1e-6) if kind == 'ptan' else inter / (np.linalg.norm(p) * np.sqrt(max(len(b), 1)) + 1e-6)
            return out
        S = {'RAW': score(probs['v7'], 'ptan'), 'LW_COS': score(probs['lw'], 'cos'), 'LW_PTAN': score(probs['lw'], 'ptan'),
             'RAW_SW': score(probs['v7'], 'ptan', True), 'LW_COS_SW': score(probs['lw'], 'cos', True)}
        def zr(v):
            z = np.zeros(len(v)); rk = np.zeros(len(v))
            for q in qs:
                i = np.flatnonzero(g == q); x = v[i]; z[i] = (x - x.mean()) / (x.std() + 1e-9); rk[i] = np.argsort(np.argsort(-x)) + 1
            return z, rk
        zR, rR = zr(S['RAW']); zL, rL = zr(S['LW_COS'])
        fold = dict(zip(qs, rng.permutation(len(qs)) % 5)); fq = np.array([fold[q] for q in g])
        prm = dict(objective='lambdarank', metric='ndcg', ndcg_eval_at=[25], learning_rate=.05, num_leaves=15, min_data_in_leaf=50,
                   bagging_fraction=.8, bagging_freq=1, seed=7, verbose=-1, num_threads=16, max_bin=1023, lambdarank_truncation_level=30)
        for an, X in (('LR_A0', np.c_[S['RAW'], zR, rR]), ('LR_A2', np.c_[S['RAW'], zR, rR, S['LW_COS'], zL, rL])):
            s = np.zeros(len(sm))
            for k in range(5):
                tr = fq != k; o = np.argsort(g[tr], kind='stable'); _, cnt = np.unique(g[tr][o], return_counts=True)
                s[fq == k] = lgb.train(prm, lgb.Dataset(X[tr][o], y[tr][o], group=cnt), num_boost_round=300).predict(X[fq == k])
            S[an] = s
        V = {an: mrr_vec(s, y, g, qs) for an, s in S.items()}
        d_real = boot(V['LW_COS'] - V['RAW'], nq, rng); d_sw = boot(V['LW_COS_SW'] - V['RAW_SW'], nq, rng)
        res[name] = {'queries': nq, 'mrr25': {an: float(v.sum() / nq) for an, v in V.items()},
                     'LW_COS_minus_RAW': d_real, 'LW_PTAN_minus_RAW': boot(V['LW_PTAN'] - V['RAW'], nq, rng), 'LR_A2_minus_A0': boot(V['LR_A2'] - V['LR_A0'], nq, rng),
                     'swapped_LW_COS_minus_RAW': d_sw, 'swapped_share': float(d_sw['delta'] / d_real['delta']) if abs(d_real['delta']) > 1e-9 else None}
        print(json.dumps({name: res[name]}), flush=True)
    def gate(arm):
        good = sum(res[s][arm]['delta'] >= .005 and res[s][arm]['lo90'] > 0 for s in res) >= 2; bad = any(res[s][arm]['delta'] < -.005 for s in res)
        return bool(good and not bad)
    spectral = all((res[s]['swapped_share'] is None) or res[s]['swapped_share'] <= .5 for s in res if res[s]['LW_COS_minus_RAW']['delta'] > 0)
    dec = {'LW_COS': gate('LW_COS_minus_RAW') and spectral, 'LR_A2': gate('LR_A2_minus_A0') and spectral, 'spectral_control_passed': spectral}
    (L / os.environ.get('LW_POOL_OUT', 'lwft_pool_test.json')).write_text(json.dumps({'results': res, 'gate': dec}, indent=1)); print(json.dumps({'gate': dec}), flush=True)


if __name__ == '__main__':
    main()
