"""T2u analysis (pre-registered 23-11, AUDIT): E1+T2 vs E1 on the same T2u panels (NP DEV, clean), paired per identity.
Two treatments of the class-3 truth row: 'raw' (as T9: the catalogue row keeps its own documentation prior and COCONUT flag)
and 'corr' (a novel compound has no own documentation: coconut 0, pop = pop(generating parent) - 1, like any expansion row).
The E1 arm drops the T2 rows and, in class-3 groups, the truth when only T2 regenerated it. Kaggle CPU, no pandas.
Attribution: Claude (Opus 5.5), 23-11.
"""
from pathlib import Path
import argparse, json, sys, time, importlib.util
assert importlib.util.find_spec('pandas') is None
import numpy as np
import polars as pl
import lightgbm as lgb
from analyze_v3 import with_gid
from analyze_v4 import load
from analyze_t9 import add_fp_gaps

W = {'class1': .25, 'class2': .20, 'class3': .55}


def rr_frame(df, feats, models):
    rfp = np.mean([m.predict(df.select(feats).to_numpy().astype(np.float32), num_threads=4) for m in models], axis=0)
    df = df.with_columns(pl.Series('_rfp', rfp))
    df = df.with_columns(_s=(pl.col('_rfp')-pl.col('_rfp').mean().over('gid'))/(pl.col('_rfp').std(ddof=0).over('gid')+1e-9)+.15*pl.col('pop_e1'))
    r = (df.with_columns(_rank=pl.col('_s').rank('ordinal', descending=True).over('gid'))
           .group_by(['gid', 'key', 'cls']).agg(pl.when(pl.col('label')).then(pl.col('_rank')).otherwise(None).min().alias('rank')))
    r = r.with_columns(rr=pl.when(pl.col('rank') <= 25).then(1/pl.col('rank')).otherwise(0.).fill_null(0.))
    return r.group_by(['key', 'cls']).agg(pl.col('rr').mean())


def main():
    p = argparse.ArgumentParser()
    for n in ['rankers', 'pop', 'popfull', 'out']:
        p.add_argument('--'+n, type=Path, required=True)
    p.add_argument('--panels', type=Path, action='append', required=True)
    a = p.parse_args(); a.out.mkdir(parents=True, exist_ok=True); t0 = time.monotonic()
    rdir = next(q.parent for q in a.rankers.rglob('features.json') if q.parent.name == 'Rplusfp')
    feats = json.loads((rdir/'features.json').read_text()); models = [lgb.Booster(model_file=str(m)) for m in sorted(rdir.glob('classmixed_ranker_seed*.txt'))]
    pop = pl.read_csv(a.pop, columns=['inchikey14', 'pop'], schema_overrides={'inchikey14': pl.String, 'pop': pl.Float64}).drop_nulls().group_by('inchikey14').agg(pl.col('pop').max())
    ppop = dict(pl.read_parquet(a.popfull, columns=['std_ik14', 'pop']).group_by('std_ik14').agg(pl.col('pop').max()).iter_rows())
    t = with_gid(pl.concat([load(d, ['DEV']) for d in a.panels], how='vertical_relaxed')).filter(pl.col('cond') == 'clean')
    t = add_fp_gaps(t).join(pop, left_on='cand_key', right_on='inchikey14', how='left', maintain_order='left').with_columns(pl.col('pop').fill_null(0.))
    t = t.with_columns(pl.col('parent_key').replace_strict(ppop, default=0., return_dtype=pl.Float64).alias('parent_pop'),
                       pl.col('truth_parent_key').replace_strict(ppop, default=0., return_dtype=pl.Float64).alias('truth_parent_pop'))
    t = t.with_columns(pop_e1=pl.when(pl.col('expansion')).then(pl.col('parent_pop')-1.).otherwise(pl.col('pop')))
    novel_truth = (pl.col('catv') == 'novel') & pl.col('label')
    arms = {}
    for treat in ('raw', 'corr'):
        x = t if treat == 'raw' else t.with_columns(pl.when(novel_truth).then(0.).otherwise(pl.col('coconut')).alias('coconut'),
                                                    pl.when(novel_truth).then(pl.col('truth_parent_pop')-1.).otherwise(pl.col('pop_e1')).alias('pop_e1'))
        e1 = x.filter((pl.col('t2') == '') & ~(novel_truth & (pl.col('truth_src') == 't2')))
        arms[('E1', treat)] = rr_frame(e1, feats, models); arms[('E1T2', treat)] = rr_frame(x, feats, models)
    rng = np.random.default_rng(20261123); rep = {'population': 'T2u NP DEV panels, clean', 'rows': t.height,
                                                  't2_rows': int((t['t2'] != '').sum()), 'novel_truth_src': dict(t.filter(novel_truth).group_by('truth_src').len().iter_rows())}
    for treat in ('raw', 'corr'):
        j = arms[('E1T2', treat)].join(arms[('E1', treat)], on=['key', 'cls'], suffix='_e1')
        cls = {c: (float(j.filter(pl.col('cls') == c)['rr'].mean() or 0.), float(j.filter(pl.col('cls') == c)['rr_e1'].mean() or 0.)) for c in W}
        d = {c: v[0]-v[1] for c, v in cls.items()}; dlb = sum(W[c]*d[c] for c in W)
        byc = {c: j.filter(pl.col('cls') == c).select((pl.col('rr')-pl.col('rr_e1')).alias('d'))['d'].to_numpy() for c in W}
        boots = [sum(W[c]*rng.choice(byc[c], len(byc[c])).mean() for c in W if len(byc[c])) for _ in range(2000)]
        lo90 = float(np.quantile(boots, .10))
        rep[treat] = {'mrr_E1T2': {c: v[0] for c, v in cls.items()}, 'mrr_E1': {c: v[1] for c, v in cls.items()}, 'd_class': d, 'd_lb': dlb, 'boot_lo90': lo90,
                      'adopt': bool(dlb >= .011 and d['class1'] >= -.01 and d['class2'] >= -.01 and lo90 > 0)}
    rep['decision_treatment'] = 'corr'   # pre-registered intent: the realistic treatment decides; raw reported for continuity with T9
    rep['seconds'] = round(time.monotonic()-t0); rep['pandas_imported'] = 'pandas' in sys.modules
    (a.out/'t2u_analysis.json').write_text(json.dumps(rep, indent=1, default=float)); print(json.dumps(rep, default=float), flush=True)


if __name__ == '__main__':
    main()
