"""D1 linear test (Claude, 29-11): the first D1 evaluation showed that the plain linear rule z(fus) + 0.3*z(pop_v1) (LIN1, MRR 0.492)
beats LambdaRank learners (0.464/0.468) at 239 queries with truth. This test keeps the linear form and asks whether v2 signals add
on top of a cross-fitted prior weight. Same data as d1_eval.py (A2 dump, measured-mass windows, top-2000 by fusion per query).
Arms (weights chosen on one half of the queries, scored on the other half, both directions):
  LIN1 : z_fus + 0.3 z_pop_v1                                  (V26g rule, fixed)
  LINP : z_fus + w_p z_pop_v1, w_p in GRID                      (cross-fitted)
  LINV2: z_fus + w_p z_pop_v1 + w_s z_lsyn + w_t z_lpatent + w_w z_x_wikidata + w_c z_x_chebi (coordinate grid, cross-fitted)
Pre-registered gate (AUDIT 29-11): LINV2 - LINP >= +0.01 with paired lo90 > 0. LINP - LIN1 is reported (prior-weight tuning)."""
from __future__ import annotations
import itertools, json, sys
from pathlib import Path
import numpy as np
import polars as pl
assert 'pandas' not in sys.modules
R = Path('/mnt/pmem1/casmi26/runs/L350F'); OUT = R/'d1_eval'; NQ = 297
GRID_P = (0.1, 0.2, 0.3, 0.5, 0.8, 1.2, 1.8); GRID_X = (0.0, 0.1, 0.2, 0.4)


def main():
    c = pl.read_parquet(R/'a2_dump/candidates.parquet'); m = pl.read_parquet(OUT/'smiles_ik14.parquet'); f = pl.read_parquet(OUT/'features.parquet')
    d = c.join(m, on='smiles', how='left').join(f, on='ik14', how='left')
    cols = ['pop_v1', 'lsyn', 'lpatent', 'x_wikidata', 'x_chebi']
    d = d.with_columns([pl.col(x).cast(pl.Float64).fill_null(0.) for x in cols])
    d = d.with_columns(pl.col('fus').rank('ordinal', descending=True).over('mid').alias('_rf')).filter(pl.col('_rf') <= 2000).drop('_rf')
    d = d.with_columns([((pl.col(x)-pl.col(x).mean().over('mid'))/(pl.col(x).std(ddof=0).over('mid')+1e-9)).fill_nan(0.).alias('z_'+x) for x in ['fus'] + cols]).sort('mid')
    mids = np.array(sorted(d['mid'].unique().to_list())); rng = np.random.default_rng(20261129); half = dict(zip(mids, rng.permutation(len(mids)) % 2))
    g = d['mid'].to_numpy(); h = np.array([half[x] for x in g]); y = d['is_truth'].to_numpy()
    Z = {x: d['z_'+x].to_numpy() for x in ['fus'] + cols}
    starts = np.r_[0, np.flatnonzero(g[1:] != g[:-1]) + 1, len(g)]; qid = {g[starts[i]]: (starts[i], starts[i+1]) for i in range(len(starts)-1)}

    def rr(score, sel_mids):
        out = {}
        for q in sel_mids:
            a, b = qid[q]; s = score[a:b]; t = np.flatnonzero(y[a:b])
            if len(t):
                r = int((s > s[t[0]]).sum()) + 1; out[q] = 1/r if r <= 25 else 0.
        return out

    def comb(w):
        return Z['fus'] + sum(w[k]*Z[k] for k in w)

    def best(sel, space):
        return max(space, key=lambda w: sum(rr(comb(w), sel).values()))

    per = {'LIN1': rr(comb({'pop_v1': .3}), mids)}
    sp_p = [{'pop_v1': p} for p in GRID_P]
    sp_v2 = [{'pop_v1': p, 'lsyn': s, 'lpatent': t, 'x_wikidata': w, 'x_chebi': c_} for p, s, t, w, c_ in itertools.product(GRID_P, GRID_X, GRID_X, GRID_X, GRID_X)]
    chosen = {}
    for arm, space in (('LINP', sp_p), ('LINV2', sp_v2)):
        res = {}
        for k in (0, 1):
            tr = [q for q in mids if half[q] == k]; te = [q for q in mids if half[q] != k]; w = best(tr, space); chosen.setdefault(arm, []).append(w); res.update(rr(comb(w), te))
        per[arm] = res
    vec = {a: np.array([per[a].get(q, 0.) for q in mids]) for a in per}
    rep = {'queries_total': NQ, 'queries_with_truth': len(per['LIN1']), 'mrr25': {a: round(float(v.sum()/NQ), 4) for a, v in vec.items()}, 'weights_chosen': chosen}
    for a_, b_ in (('LINV2', 'LINP'), ('LINP', 'LIN1'), ('LINV2', 'LIN1')):
        dd = vec[a_]-vec[b_]; bs = [rng.choice(dd, len(dd)).sum()/NQ for _ in range(4000)]
        rep[f'{a_}-{b_}'] = {'delta': round(float(dd.sum()/NQ), 4), 'lo90': round(float(np.quantile(bs, .05)), 4), 'hi90': round(float(np.quantile(bs, .95)), 4)}
    rep['gate_passed'] = bool(rep['LINV2-LINP']['delta'] >= .01 and rep['LINV2-LINP']['lo90'] > 0)
    (OUT/'report_linear.json').write_text(json.dumps(rep, indent=1)); print(json.dumps(rep, indent=1))


if __name__ == '__main__':
    main()
