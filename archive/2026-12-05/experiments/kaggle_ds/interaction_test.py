"""Interaction / robustness test before deleting closed-track artefacts (Claude, 28-11; owner: "test of er via interactie-effecten
toegevoegde voorspelwaarde of robuustheid is; indien nee, verwijder ze").
Pools: PubChem rows (src==1) of the L350-F prefilter top-300 for FRESHDEV (297), NP-DEV (324) and BLIND (2,000 fpval).
Arms, each against RAW = v7 probability-Tanimoto, paired bootstrap over queries, MRR@25 with all queries in the denominator:
  ENS_v8   : mean of v7 and v8 bit probabilities (v8 = TF 24 epochs)          [model interaction]
  ENS_v7mb : mean of v7 and v7ext-mb bit probabilities                         [model interaction]
  L350_LIN : z(v7 score) + w * gen_reachable, w grid-searched on the training folds (5-fold by query)   [L350 as a feature]
  L350_LR  : LambdaRank on (score, score_z, score_rank) +/- gen_reachable (reported as A1 - A0)
gen_reachable = the PubChem candidate occurs in the RAW L350-F gen1/gen2 output (NP parents x 43 transforms; the layer's dedup had removed
PubChem overlaps, so the raw parts are used); LambdaRank also gets gen_step==1 and log(1+routes).
Decision rule (pre-registered, AUDIT 28-11): keep an artefact only if one of its arms gives delta >= +0.005 with lo90 > 0 on
FRESHDEV or NP-DEV (BLIND too for L350) and no set below -0.005. Otherwise it is deleted.
Usage: python3 interaction_test.py"""
from __future__ import annotations
import argparse, json, sys
from multiprocessing import Pool
from pathlib import Path
import numpy as np
import polars as pl
sys.path.insert(0, '/mnt/pmem1/casmi26/src')
import q350_test as Q
assert 'pandas' not in sys.modules
SRC = Path('/mnt/pmem1/casmi26/src'); L = Path('/mnt/pmem1/casmi26/runs/L350F'); RUNS = Path('/home/knight2/casmi26/runs')
MODELS = {'v7': RUNS / 'fpnet_v7/out', 'v8': RUNS / 'fpnet_v8/out', 'v7mb': RUNS / 'fpnet_v7ext_mb/out'}
SETS = [('FRESHDEV', ['groups_eval0.parquet', 'groups_eval1.parquet'], 'prefilter'), ('NP-DEV', ['groups_npdev.parquet'], 'prefilter_npdev'),
        ('BLIND', ['groups_blind.parquet'], 'prefilter_blind')]


def mrr_vec(s, y, g, qs):
    out = np.zeros(len(qs))
    for k, q in enumerate(qs):
        i = np.flatnonzero(g == q)
        if y[i].sum() == 0:
            continue
        o = i[np.argsort(-s[i], kind='stable')]; rk = int(np.flatnonzero(y[o] == 1)[0]) + 1; out[k] = 1 / rk if rk <= 25 else 0.
    return out


def boot(d, nq, rng):
    b = [rng.choice(d, len(d)).sum() / nq for _ in range(4000)]
    return {'delta': float(d.sum() / nq), 'lo90': float(np.quantile(b, .05)), 'hi90': float(np.quantile(b, .95))}


def main():
    import lightgbm as lgb
    rng = np.random.default_rng(20261128)
    gen_all = None; res = {}
    pools = {n: pl.read_parquet(L / pd / 'topk.parquet').filter(pl.col('src') == 1).with_columns(pl.col('mid').cast(pl.Utf8)) for n, _, pd in SETS}
    allsmi = sorted(set().union(*[set(p['smiles'].to_list()) for p in pools.values()]))
    # raw gen1/gen2 output (before the dedup step, which removed structures already in PubChem): reachability, step, number of routes
    import glob as _g
    parts = sorted(_g.glob(str(L / 'gen1/part_*.parquet'))) + sorted(_g.glob(str(L / 'gen2/part_*.parquet')))
    pool_df = pl.DataFrame({'smiles': allsmi})   # eager semi-join per part (the streaming scan over 3,058 parts segfaulted)
    from concurrent.futures import ThreadPoolExecutor
    def _one(f):
        return pl.read_parquet(f, columns=['smiles', 'step']).join(pool_df, on='smiles', how='semi')
    with ThreadPoolExecutor(16) as ex:
        hits = [h for h in ex.map(_one, parts) if h.height]
    gen = (pl.concat(hits) if hits else pl.DataFrame({'smiles': [], 'step': []}, schema={'smiles': pl.Utf8, 'step': pl.Int8})).group_by('smiles').agg(
        pl.col('step').min().alias('gstep'), pl.len().alias('groutes'))
    gen_step = dict(zip(gen['smiles'].to_list(), gen['gstep'].to_list())); gen_routes = dict(zip(gen['smiles'].to_list(), gen['groutes'].to_list()))
    gen_set = set(gen_step); print(json.dumps({'stage': 'gen_lookup', 'pool_smiles': len(allsmi), 'gen_reachable': len(gen_set)}), flush=True)
    with Pool(48, initializer=Q._winit) as pool:
        bits = dict(zip(allsmi, [x for part in pool.map(Q.onbits, [allsmi[i:i + 2000] for i in range(0, len(allsmi), 2000)]) for x in part]))
    for name, gfiles, pdir in SETS:
        P = pools[name]; nq = pl.read_parquet(L / pdir / 'per_query.parquet').height
        probs = {}
        for mk, md in MODELS.items():
            qa = argparse.Namespace(v6=md, train=Path('/home/knight2/casmi26/data/train.parquet'), fpnet_src=SRC, groups=[SRC / g for g in gfiles])
            probs[mk] = {mid: p for mid, (_, _, p) in Q.query_fps(qa).items()}
        P = P.filter(pl.col('mid').is_in(list(probs['v7']))).sort('mid', 'rank')
        g = P['mid'].to_numpy(); y = P['is_truth'].cast(pl.Int8).to_numpy().astype(float); sm = P['smiles'].to_list(); qs = np.unique(g)
        def ptan(pm):
            out = np.zeros(len(sm))
            for j, (q, s_) in enumerate(zip(g, sm)):
                b = np.asarray(bits[s_], np.int64); p = pm[q]; inter = p[b].sum() if len(b) else 0.; out[j] = inter / (p.sum() + len(b) - inter + 1e-6)
            return out
        S = {'RAW': ptan(probs['v7']), 'ENS_v8': ptan({q: (probs['v7'][q] + probs['v8'][q]) / 2 for q in qs}),
             'ENS_v7mb': ptan({q: (probs['v7'][q] + probs['v7mb'][q]) / 2 for q in qs})}
        gr = np.array([s_ in gen_set for s_ in sm], float)
        g1 = np.array([gen_step.get(s_, 9) == 1 for s_ in sm], float); gn = np.log1p(np.array([gen_routes.get(s_, 0) for s_ in sm], float))
        z = np.zeros(len(sm)); rk = np.zeros(len(sm))
        for q in qs:
            i = np.flatnonzero(g == q); v = S['RAW'][i]; z[i] = (v - v.mean()) / (v.std() + 1e-9); rk[i] = np.argsort(np.argsort(-v)) + 1
        fold = dict(zip(qs, rng.permutation(len(qs)) % 5)); fq = np.array([fold[q] for q in g])
        lin = np.zeros(len(sm))
        for k in range(5):
            tr = fq != k
            best = max((0., .1, .25, .5, 1., 2.), key=lambda w: mrr_vec(z + w * gr, y, np.where(tr, g, '__'), qs[np.isin(qs, g[tr])]).sum())
            lin[fq == k] = (z + best * gr)[fq == k]
        S['L350_LIN'] = lin
        prm = dict(objective='lambdarank', metric='ndcg', ndcg_eval_at=[25], learning_rate=.05, num_leaves=15, min_data_in_leaf=50,
                   bagging_fraction=.8, bagging_freq=1, seed=7, verbose=-1, num_threads=16, max_bin=1023, lambdarank_truncation_level=30)
        for an, X in (('LR_A0', np.c_[S['RAW'], z, rk]), ('LR_A1', np.c_[S['RAW'], z, rk, gr, g1, gn])):
            s = np.zeros(len(sm))
            for k in range(5):
                tr = fq != k; o = np.argsort(g[tr], kind='stable'); _, cnt = np.unique(g[tr][o], return_counts=True)
                s[fq == k] = lgb.train(prm, lgb.Dataset(X[tr][o], y[tr][o], group=cnt), num_boost_round=300).predict(X[fq == k])
            S[an] = s
        V = {an: mrr_vec(s, y, g, qs) for an, s in S.items()}
        res[name] = {'queries': nq, 'gen_reachable_share_pool': float(gr.mean()), 'gen_reachable_share_truth': float(gr[y == 1].mean()) if y.sum() else None,
                     'mrr25': {an: float(v.sum() / nq) for an, v in V.items()},
                     'ENS_v8_minus_RAW': boot(V['ENS_v8'] - V['RAW'], nq, rng), 'ENS_v7mb_minus_RAW': boot(V['ENS_v7mb'] - V['RAW'], nq, rng),
                     'L350_LIN_minus_RAW': boot(V['L350_LIN'] - V['RAW'], nq, rng), 'L350_LR_A1_minus_A0': boot(V['LR_A1'] - V['LR_A0'], nq, rng)}
        print(json.dumps({name: res[name]}), flush=True)
    def keep(arm, sets):
        good = any(res[s][arm]['delta'] >= .005 and res[s][arm]['lo90'] > 0 for s in sets); bad = any(res[s][arm]['delta'] < -.005 for s in res)
        return bool(good and not bad)
    decision = {'v8': keep('ENS_v8_minus_RAW', ('FRESHDEV', 'NP-DEV')), 'v7ext_mb': keep('ENS_v7mb_minus_RAW', ('FRESHDEV', 'NP-DEV')),
                'L350': keep('L350_LIN_minus_RAW', ('FRESHDEV', 'NP-DEV', 'BLIND')) or keep('L350_LR_A1_minus_A0', ('FRESHDEV', 'NP-DEV', 'BLIND'))}
    (L / 'interaction_test.json').write_text(json.dumps({'results': res, 'keep': decision}, indent=1)); print(json.dumps({'keep': decision}), flush=True)


if __name__ == '__main__':
    main()
