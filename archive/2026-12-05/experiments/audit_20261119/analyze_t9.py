"""T9 phase 2 analysis (pre-registered 22-11, AUDIT): NP expansion with a real novel condition, NP DEV, clean.

Variants (frozen R+fp rankers, own prior): E0 naive (expansion pop 0, coconut 0); E1 PRIMARY parent prior
(expansion pop = pop(parent) - 1.0); E2 = E1 + coconut flag 1 for expansion products (diagnostic).
Baseline for classes 1/2: the existing v4 DEV panels (catalogue only) scored as R+fp+own-pop; class 3 counts 0 there.
Mapping: dLB = 0.25 dm1 + 0.20 dm2 + 0.55 MRR_novel. Decision E1: dLB >= +0.011 and class 1/2 each >= -0.02.
"""
from pathlib import Path
import argparse, json, sys, time, importlib.util
assert importlib.util.find_spec('pandas') is None
import numpy as np
import polars as pl
import lightgbm as lgb
from analyze_v3 import with_gid, rr_table, boot
from analyze_v4 import load, cellv


def score_frame(ev, feats, models, pop_col, flip_coconut=False):
    X = ev.with_columns(pl.when(pl.col('expansion')).then(1.).otherwise(pl.col('coconut')).alias('coconut')) if flip_coconut else ev
    rfp = np.mean([m.predict(X.select(feats).to_numpy().astype(np.float32), num_threads=4) for m in models], axis=0)
    ev = ev.with_columns(pl.Series('_rfp', rfp))
    z = (pl.col('_rfp')-pl.col('_rfp').mean().over('gid'))/(pl.col('_rfp').std(ddof=0).over('gid')+1e-9)
    return rr_table(ev, z+.15*pl.col(pop_col))


def add_fp_gaps(ev):
    cols = [c for c in ev.columns if c.startswith('fp_') and not c.endswith('_gap')]
    return ev.with_columns([(pl.col(c)-pl.col(c).max().over('gid')).alias(c+'_gap') for c in cols])


def main():
    p = argparse.ArgumentParser()
    for n in ['base', 'fp', 'rankers', 'pop', 'popfull', 'out']:
        p.add_argument('--'+n, type=Path, required=True)
    p.add_argument('--t9', type=Path, action='append', required=True)
    a = p.parse_args(); a.out.mkdir(parents=True, exist_ok=True); t0 = time.monotonic()
    rdir = next(q.parent for q in a.rankers.rglob('features.json') if q.parent.name == 'Rplusfp')
    feats = json.loads((rdir/'features.json').read_text()); models = [lgb.Booster(model_file=str(m)) for m in sorted(rdir.glob('classmixed_ranker_seed*.txt'))]
    assert len(models) == 3
    pop = pl.read_csv(a.pop, columns=['inchikey14', 'pop'], schema_overrides={'inchikey14': pl.String, 'pop': pl.Float64}).drop_nulls().group_by('inchikey14').agg(pl.col('pop').max())
    ppop = pl.read_parquet(a.popfull, columns=['std_ik14', 'pop']).group_by('std_ik14').agg(pl.col('pop').max().alias('parent_pop'))
    # T9 panels (all splits are DEV by construction)
    t9 = with_gid(pl.concat([load(d, ['DEV']) for d in a.t9], how='vertical_relaxed'))
    t9 = add_fp_gaps(t9).join(pop, left_on='cand_key', right_on='inchikey14', how='left', maintain_order='left').with_columns(pl.col('pop').fill_null(0.))
    t9 = t9.join(ppop, left_on='parent_key', right_on='std_ik14', how='left', maintain_order='left')
    t9 = t9.with_columns(pop_e1=pl.when(pl.col('expansion')).then(pl.col('parent_pop').fill_null(0.)-1.).otherwise(pl.col('pop')))
    gate = t9.group_by('gid').agg(pl.col('dmax').filter(~pl.col('expansion')).max().fill_null(0.).alias('_catmax'))   # E1c (pre-registered 22-11)
    t9c = t9.join(gate, on='gid', how='left').filter(~(pl.col('expansion') & (pl.col('_catmax') >= .5))).drop('_catmax')
    tabs = {'E0': score_frame(t9, feats, models, 'pop'), 'E1': score_frame(t9, feats, models, 'pop_e1'), 'E1c': score_frame(t9c, feats, models, 'pop_e1'),
            'E2': score_frame(t9, feats, models, 'pop_e1', flip_coconut=True)}
    # baseline: v4 DEV panels, catalogue only, R+fp+own-pop
    base = with_gid(load(a.base, ['DEV'])); base = base.filter(pl.col('subset') == 'NP')
    f = pl.read_parquet(next(a.fp.rglob('fp_features_eval.parquet'))); fcols = [c for c in f.columns if c.startswith('fp_')]
    base = base.join(f, on=['mid', 'cond', 'cand_key'], how='left').with_columns([pl.col(c).fill_null(0.) for c in fcols])
    base = add_fp_gaps(base).join(pop, left_on='cand_key', right_on='inchikey14', how='left', maintain_order='left').with_columns(pl.col('pop').fill_null(0.))
    base = base.with_columns(pl.lit(False).alias('expansion'))
    tb = score_frame(base, feats, models, 'pop')
    rep = {'population': 'NP DEV, clean; T9 panels vs v4 catalogue-only panels', 't9_rows': t9.height, 'base_rows': base.height, 'variants': {}}
    nov = t9.filter(pl.col('catv') == 'novel').group_by('key').agg(pl.col('exp_truth').first())
    rep['novel_identities'] = nov.height; rep['novel_truth_regenerated_share'] = float(nov['exp_truth'].mean()) if nov.height else None
    base_m = {c: cellv(tb, 'DEV', ['NP'], c, 'clean') for c in ('class1', 'class2')}
    for name, tt in tabs.items():
        m = {c: cellv(tt, 'DEV', ['NP'], c, 'clean') for c in ('class1', 'class2', 'class3')}
        d1, d2 = m['class1']-base_m['class1'], m['class2']-base_m['class2']
        dlb = .25*d1+.20*d2+.55*m['class3']
        rep['variants'][name] = {'mrr': m, 'base_mrr': base_m, 'd_class1': d1, 'd_class2': d2, 'mrr_novel': m['class3'], 'd_lb_mapped': dlb,
                                 'boot_class1': boot(tt, tb, 'DEV', 'class1', ['NP'], 'clean'), 'boot_class2': boot(tt, tb, 'DEV', 'class2', ['NP'], 'clean'),
                                 'novel_top1': float(tt.filter((pl.col('cls') == 'class3') & (pl.col('cond') == 'clean'))['top1'].mean())}
    e1 = rep['variants']['E1']
    rep['decision_E1'] = bool(e1['d_lb_mapped'] >= .011 and e1['d_class1'] >= -.02 and e1['d_class2'] >= -.02)
    ec = rep['variants']['E1c']; rep['decision_E1c'] = bool(ec['d_lb_mapped'] >= .011 and ec['d_class1'] >= -.02 and ec['d_class2'] >= -.02)
    rep['seconds'] = time.monotonic()-t0; rep['pandas_imported'] = 'pandas' in sys.modules
    (a.out/'t9_analysis.json').write_text(json.dumps(rep, indent=1, default=float)); print(json.dumps({k: v for k, v in rep.items() if k != 'variants'}), flush=True)
    for k, v in rep['variants'].items():
        print(json.dumps({k: {x: v[x] for x in ('mrr', 'd_class1', 'd_class2', 'mrr_novel', 'd_lb_mapped', 'novel_top1')}}, default=float), flush=True)


if __name__ == '__main__':
    main()
