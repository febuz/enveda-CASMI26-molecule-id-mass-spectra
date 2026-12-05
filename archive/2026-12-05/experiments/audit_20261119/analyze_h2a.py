"""H2a (pre-registered 23-11): retrain the class-mixed LambdaRank ranker on TRAIN panels that contain generated candidates
(broad expansion + T2) and novel truths (corrected: coconut 0, pop = pop(parent) - 1), group-weighted to the test class shares
(0.25/0.20/0.55). Variants: R+fp+novel (same features as production R+fp) and R+fp+prov (+ provenance and group features).
Evaluated on the T2u DEV panels (E1+T2 arm, corrected) against the production R+fp ranker; paired bootstrap; shortcut controls.
Attribution: Claude (Opus 5.5), 23-11. No pandas.
"""
from pathlib import Path
import argparse, json, sys, time, importlib.util
assert importlib.util.find_spec('pandas') is None
import numpy as np
import polars as pl
import lightgbm as lgb
from analyze_v3 import with_gid, PARAMS, ROUNDS, SEEDS
from analyze_v4 import load
from analyze_t9 import add_fp_gaps

W = {'class1': .25, 'class2': .20, 'class3': .55}
PROV = ['expansion_f', 't2_f', 'pop_e1', 'parent_pop', 'grp_cat_dmax', 'grp_cat_best_rfp_gap']


def prep(t, pop, ppop):
    t = add_fp_gaps(t).join(pop, left_on='cand_key', right_on='inchikey14', how='left', maintain_order='left').with_columns(pl.col('pop').fill_null(0.))
    t = t.with_columns(pl.col('parent_key').replace_strict(ppop, default=0., return_dtype=pl.Float64).alias('parent_pop'),
                       pl.col('truth_parent_key').replace_strict(ppop, default=0., return_dtype=pl.Float64).alias('truth_parent_pop'))
    nt = (pl.col('catv') == 'novel') & pl.col('label')
    t = t.with_columns(pl.when(nt).then(0.).otherwise(pl.col('coconut')).alias('coconut'),
                       pl.when(nt).then(pl.col('truth_parent_pop')-1.).when(pl.col('expansion')).then(pl.col('parent_pop')-1.).otherwise(pl.col('pop')).alias('pop_e1'),
                       pl.when(nt).then(1.).otherwise(pl.col('expansion').cast(pl.Float64)).alias('expansion_f'),   # a novel truth enters as a generated candidate
                       pl.when(nt & (pl.col('truth_src') == 't2')).then(1.).otherwise((pl.col('t2') != '').cast(pl.Float64)).alias('t2_f'))
    t = t.with_columns(pl.when(nt).then(pl.col('truth_parent_pop')).otherwise(pl.col('parent_pop')).fill_null(0.).alias('parent_pop'))   # a novel truth carries its generating parent, like any generated row
    t = t.with_columns(pl.col('dmax').filter(pl.col('expansion_f') == 0).max().over('gid').fill_null(0.).alias('grp_cat_dmax'))
    return t


def train(tr, feats, seed):
    tr = tr.sort('gid', maintain_order=True)
    g = tr.group_by('gid', maintain_order=True).agg(pl.len().alias('n'), pl.col('cls').first())
    share = g.group_by('cls').len(); cnt = dict(share.iter_rows()); tot = sum(cnt.values())
    gw = np.asarray([W.get(c, .2)/(cnt[c]/tot) for c in g['cls'].to_list()], np.float32)   # group weights -> class shares as in the test
    ds = lgb.Dataset(tr.select(feats).to_numpy().astype(np.float32), label=tr['label'].cast(pl.Int32).to_numpy(), group=g['n'].to_numpy(),
                     feature_name=feats, free_raw_data=False)
    ds.set_weight(np.repeat(gw, g['n'].to_numpy()))   # LightGBM ranking: per-row weights equal within a group
    return lgb.train({**PARAMS, 'seed': seed, 'bagging_seed': seed, 'feature_fraction_seed': seed}, ds, num_boost_round=ROUNDS)


def rr_of(t, score):
    r = (t.with_columns(_s=score).with_columns(_rank=pl.col('_s').rank('ordinal', descending=True).over('gid'))
           .group_by(['gid', 'key', 'cls']).agg(pl.when(pl.col('label')).then(pl.col('_rank')).otherwise(None).min().alias('rank')))
    r = r.with_columns(rr=pl.when(pl.col('rank') <= 25).then(1/pl.col('rank')).otherwise(0.).fill_null(0.))
    return r.group_by(['key', 'cls']).agg(pl.col('rr').mean())


def main():
    p = argparse.ArgumentParser()
    for n in ['rankers', 'pop', 'popfull', 'out']:
        p.add_argument('--'+n, type=Path, required=True)
    p.add_argument('--train', type=Path, action='append', required=True); p.add_argument('--eval', type=Path, action='append', required=True)
    a = p.parse_args(); a.out.mkdir(parents=True, exist_ok=True); t0 = time.monotonic()
    log = lambda **k: print(json.dumps({'t': round(time.monotonic()-t0), **k}, default=float), flush=True)
    rdir = next(q.parent for q in a.rankers.rglob('features.json') if q.parent.name == 'Rplusfp')
    base_feats = json.loads((rdir/'features.json').read_text()); prod = [lgb.Booster(model_file=str(m)) for m in sorted(rdir.glob('classmixed_ranker_seed*.txt'))]
    pop = pl.read_csv(a.pop, columns=['inchikey14', 'pop'], schema_overrides={'inchikey14': pl.String, 'pop': pl.Float64}).drop_nulls().group_by('inchikey14').agg(pl.col('pop').max())
    ppop = dict(pl.read_parquet(a.popfull, columns=['std_ik14', 'pop']).group_by('std_ik14').agg(pl.col('pop').max()).iter_rows())
    tr = prep(with_gid(pl.concat([load(d, ['TRAIN']) for d in a.train], how='vertical_relaxed')).filter(pl.col('cond') == 'clean'), pop, ppop)
    ev = prep(with_gid(pl.concat([load(d, ['DEV']) for d in a.eval], how='vertical_relaxed')).filter(pl.col('cond') == 'clean'), pop, ppop)
    overlap = set(tr['key'].unique().to_list()) & set(ev['key'].unique().to_list()); assert not overlap, f'train/eval overlap {len(overlap)}'
    tr = tr.filter(pl.col('label').any().over('gid'))
    rfp_prod = np.mean([m.predict(ev.select(base_feats).to_numpy().astype(np.float32), num_threads=4) for m in prod], 0)
    zs = lambda c: (pl.col(c)-pl.col(c).mean().over('gid'))/(pl.col(c).std(ddof=0).over('gid')+1e-9)
    ev = ev.with_columns(pl.Series('_prod', rfp_prod)).with_columns((pl.col('_prod')-pl.col('_prod').max().over('gid')).alias('grp_cat_best_rfp_gap'))
    tr_prod = np.mean([m.predict(tr.select(base_feats).to_numpy().astype(np.float32), num_threads=4) for m in prod], 0)
    tr = tr.with_columns(pl.Series('_prod', tr_prod)).with_columns((pl.col('_prod')-pl.col('_prod').max().over('gid')).alias('grp_cat_best_rfp_gap'))
    log(stage='data', train_rows=tr.height, train_groups=tr['gid'].n_unique(), eval_rows=ev.height, train_cls=dict(tr.group_by('cls').agg(pl.col('gid').n_unique()).iter_rows()))
    variants = {'R+fp+novel': [f for f in base_feats if f in tr.columns], 'R+fp+prov': [f for f in base_feats if f in tr.columns]+PROV}
    res = {'PROD': rr_of(ev, zs('_prod')+.15*pl.col('pop_e1'))}
    rep = {'variants': {}}
    for name, feats in variants.items():
        models = [train(tr, feats, s) for s in SEEDS]; sc = np.mean([m.predict(ev.select(feats).to_numpy().astype(np.float32), num_threads=4) for m in models], 0)
        ev = ev.with_columns(pl.Series('_'+name, sc)); res[name] = rr_of(ev, zs('_'+name)+.15*pl.col('pop_e1'))
        mdir = a.out/'rankers'/name.replace('+', 'plus'); mdir.mkdir(parents=True, exist_ok=True)
        for s, m in zip(SEEDS, models):
            m.save_model(str(mdir/f'classmixed_ranker_seed{s}.txt'))
        (mdir/'features.json').write_text(json.dumps(feats))
        g = np.mean([m.feature_importance('gain') for m in models], 0); rep['variants'][name] = {'gain_top12': dict(sorted(zip(feats, (g/g.sum()).round(4).tolist()), key=lambda x: -x[1])[:12])}
        if name == 'R+fp+prov':   # shortcut control: provenance features zeroed at evaluation
            Xb = ev.with_columns([pl.lit(0.).alias(c) for c in PROV if c not in ('pop_e1',)])
            scb = np.mean([m.predict(Xb.select(feats).to_numpy().astype(np.float32), num_threads=4) for m in models], 0)
            ev = ev.with_columns(pl.Series('_blank', scb)); res['R+fp+prov|blank'] = rr_of(ev, zs('_blank')+.15*pl.col('pop_e1'))
        log(stage='trained', variant=name)
    J = res['PROD'].rename({'rr': 'PROD'})
    for k, v in res.items():
        if k != 'PROD':
            J = J.join(v.rename({'rr': k}), on=['key', 'cls'], how='left')
    rng = np.random.default_rng(20261123)
    for k in [c for c in J.columns if c not in ('key', 'cls', 'PROD')]:
        byc = {c: J.filter(pl.col('cls') == c).select((pl.col(k)-pl.col('PROD')).alias('d'))['d'].to_numpy() for c in W}
        dcls = {c: float(v.mean()) if len(v) else 0. for c, v in byc.items()}; d = sum(W[c]*dcls[c] for c in W)
        boots = [sum(W[c]*rng.choice(byc[c], len(byc[c])).mean() for c in W if len(byc[c])) for _ in range(2000)]
        rep['variants'].setdefault(k, {}).update({'d_lb_vs_prod': d, 'd_class': dcls, 'boot_lo90': float(np.quantile(boots, .10)),
                                                   'mrr_class': {c: float(J.filter(pl.col('cls') == c)[k].mean() or 0) for c in W},
                                                   'adopt': bool(d >= .011 and np.quantile(boots, .10) > 0 and dcls['class1'] >= -.01 and dcls['class2'] >= -.01)})
    rep['prod_mrr_class'] = {c: float(J.filter(pl.col('cls') == c)['PROD'].mean() or 0) for c in W}
    rep['seconds'] = round(time.monotonic()-t0); rep['pandas_imported'] = 'pandas' in sys.modules
    (a.out/'h2a_analysis.json').write_text(json.dumps(rep, indent=1, default=float)); log(stage='done', **{k: v.get('d_lb_vs_prod') for k, v in rep['variants'].items()})


if __name__ == '__main__':
    main()
