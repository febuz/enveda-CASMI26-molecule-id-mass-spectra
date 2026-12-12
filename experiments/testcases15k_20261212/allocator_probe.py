#!/usr/bin/env python3
"""Can early characteristics predict which molecules gain from an extra model? (owner idea 12-12: divide the run time by expected gain in MRR@25)

Extra model used as the example: the out-of-fold L2-tims score, blended as 0.5 E5 + 0.5 L2. It is the only extra scorer with honest out-of-fold
scores on set U. Gain of a molecule = reciprocal rank after the blend minus before it. A small model predicts that gain from what the notebook
knows after its first ranking (spectrum, pool, margins; no label). Every molecule is predicted by a model that did not see its fold.
Compared with: the same budget on randomly chosen molecules (= equal division), and the margin of the first ranking alone.
Shards 0-34 of set U only. Claude 0440f7, 12-12-2026."""
import argparse
import json
from pathlib import Path

import numpy as np
import polars as pl
import xgboost as xgb

import z4_train as z

N = Path(__file__).resolve().parent
Z = Path('/dev/shm/testcases15k/z4')
ap = argparse.ArgumentParser()
ap.add_argument('--shards', default='0-34')
ap.add_argument('--first', default='E5', choices=('E5', 'Z3'), help='the first ranking')
ap.add_argument('--out', default='/dev/shm/testcases15k/allocator')
a = ap.parse_args()
lo, _, hi = a.shards.partition('-')
shards = [s for s in range(int(lo), int(hi or lo) + 1) if (Z / f'shard_{s:02d}.json').is_file() and (Z / f'shard_{s:02d}_L2.npy').is_file()]
assert max(shards) < 35, 'shards 35-44 are reserved'


class A:
    cmd, z4, runs = 'probe', str(Z), '/dev/shm/testcases15k/runs/V39cp_v2_U'


labels = z.load_labels(str(N / 'U/U_labels.parquet'))
u, _ = z.open_blocks(A, shards, r3dev=False)
iE, iLib = z.A2.index('_e5'), z.A2.index('library')
zs = lambda v: (np.nan_to_num(v, nan=np.nanmin(v)) - np.nanmean(v)) / (np.nanstd(v) + 1e-9)
rows = []
for b in u:
    T = pl.read_parquet(f'/dev/shm/testcases15k/shardsU/{b.name}/test.parquet')
    spec = {}
    for m, pmz, ad, pol, mz, it in T.select('molecule_id', 'precursor_mz', 'adduct', 'ionization_mode', 'ms2_mzs', 'ms2_normalized_intensities').iter_rows():
        it = np.asarray(it, float)
        p = it / max(it.sum(), 1e-9)
        spec.setdefault(str(m), []).append((pmz, len(it), float(-(p * np.log(p + 1e-12)).sum()), float(p.max()) if len(p) else 0.0, ad == '[M+H]+', str(pol).lower().startswith('pos')))
    L = np.load(Z / f'{b.name}_L2.npy')
    for i, m in enumerate(b.mids):
        q, w = b.start[i], b.stop[i]
        t = z.truth_keys(b, i, labels)
        e5 = zs(np.asarray(b.X[q:w, iE], np.float64))
        base = e5 if a.first == 'E5' else zs(b.z3[q:w].astype(np.float64))
        l2 = zs(L[q:w, 0] / 0.1 + 2.0 * L[q:w, 1])
        rr = lambda v: z.rr_of([b.key[q + j] for j in np.argsort(-v, kind='stable')[:25]], t)
        s = np.sort(base)[::-1]
        pr = np.exp(2 * (s[:50] - s[0]))
        pr /= pr.sum()
        S = spec.get(m, [(np.nan, 0, 0.0, 0.0, False, False)])
        r = {'molecule_id': m, 'metric_key': b.metric[i], 'fold': int(b.fold[i]), 'rr_first': rr(base), 'rr_extra': rr(0.5 * base + 0.5 * l2)}
        # known after the first ranking, without a label
        r.update(f_margin12=s[0] - s[1], f_margin13=s[0] - s[min(2, len(s) - 1)], f_margin1_10=s[0] - s[min(9, len(s) - 1)], f_margin1_25=s[0] - s[min(24, len(s) - 1)], f_top=s[0],
                 f_entropy=float(-(pr * np.log(pr + 1e-12)).sum()), f_pool=np.log(w - q), f_library=float(np.nan_to_num(np.nanmax(b.X[q:w, iLib]), nan=-1.0)),
                 f_prec=float(np.nanmean([x[0] for x in S])), f_peaks=float(np.mean([x[1] for x in S])), f_spec_entropy=float(np.mean([x[2] for x in S])),
                 f_base_peak=float(np.mean([x[3] for x in S])), f_nspec=len(S), f_mh=float(np.mean([x[4] for x in S])), f_pos=float(np.mean([x[5] for x in S])))
        rows.append(r)
D = pl.DataFrame(rows)
F = [c for c in D.columns if c.startswith('f_')]
SPEC = ['f_prec', 'f_peaks', 'f_spec_entropy', 'f_base_peak', 'f_nspec', 'f_mh', 'f_pos']
g = (D['rr_extra'] - D['rr_first']).to_numpy()
fold = D['fold'].to_numpy()
P = dict(objective='reg:squarederror', eta=0.04, max_depth=3, min_child_weight=40, subsample=0.7, colsample_bytree=0.7, reg_lambda=10.0, nthread=8)


def oof(cols):
    X, p = D.select(cols).to_numpy().astype(np.float32), np.zeros(D.height)
    for k in range(5):
        tr, te = fold != k, fold == k
        ms = [xgb.train({**P, 'seed': s}, xgb.DMatrix(X[tr], label=g[tr]), num_boost_round=150) for s in (1, 2, 3)]
        p[te] = np.mean([m.predict(xgb.DMatrix(X[te])) for m in ms], axis=0)
    return p


order = {'alle vroege kenmerken': oof(F), 'alleen het spectrum': oof(SPEC), 'alleen kleine marge (zonder model)': -D['f_margin12'].to_numpy(), 'perfecte voorkennis': g}
res = {'shards': shards, 'molecules': D.height, 'first': a.first, 'mrr_first': round(float(D['rr_first'].mean()), 4), 'mrr_extra_for_all': round(float(D['rr_extra'].mean()), 4), 'gain_for_all': round(float(g.mean()), 4),
       'gains': int((g > 0).sum()), 'losses': int((g < 0).sum()), 'correlation': {}, 'budget': {}}
for name, p in order.items():
    res['correlation'][name] = round(float(np.corrcoef(p, g)[0, 1]), 3)
    o = np.argsort(-p, kind='stable')
    res['budget'][name] = {}
    for share in (0.1, 0.25, 0.5, 0.75):
        n = int(round(share * len(o)))
        pick = np.zeros(len(o), bool)
        pick[o[:n]] = True
        d = np.where(pick, g, 0.0)
        e = d - share * g          # against an equal division: every molecule gets the extra model with chance `share`
        res['budget'][name][f'{int(100 * share)}%'] = {'mrr': round(float(D['rr_first'].mean() + d.mean()), 4), 'gain': round(float(d.mean()), 4), 'equal_division': round(float(share * g.mean()), 4),
                                                        'better_than_equal': round(float(e.mean()), 4), 'ci95': z.boot(D['metric_key'].to_list(), e)}
Path(a.out).mkdir(parents=True, exist_ok=True)
D.with_columns(pl.Series('gain', g), *[pl.Series(f'p_{i}', p) for i, p in enumerate(order.values())]).write_parquet(Path(a.out) / f'allocator_{a.first}.parquet')
(Path(a.out) / f'allocator_{a.first}.json').write_text(json.dumps(res, indent=1, ensure_ascii=False) + '\n')
print(json.dumps({k: v for k, v in res.items() if k != 'budget'}, ensure_ascii=False))
for n, v in res['budget'].items():
    print(f'{n:36s}', ' | '.join(f"{s}: +{x['gain']:.4f} (gelijk verdeeld +{x['equal_division']:.4f}, verschil {x['better_than_equal']:+.4f} {x['ci95']})" for s, x in v.items()))
