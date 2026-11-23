"""PPD (pre-registered 23-11): parent-prior delta for generated candidates (broad expansion + T2) in the corrected novel-truth
treatment, on T2u panels; delta chosen on one identity half and applied to the other (cross-fitted), against delta = 1.0.
Attribution: Claude (Opus 5.5), 23-11. No pandas.
"""
from pathlib import Path
import argparse, hashlib, json, sys, time, importlib.util
assert importlib.util.find_spec('pandas') is None
import numpy as np
import polars as pl
import lightgbm as lgb
from analyze_v3 import with_gid
from analyze_v4 import load
from analyze_t9 import add_fp_gaps
from analyze_t2u import rr_frame, W

GRID = [0., .5, 1., 2.]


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
    novel_truth = (pl.col('catv') == 'novel') & pl.col('label')
    t = t.with_columns(pl.when(novel_truth).then(0.).otherwise(pl.col('coconut')).alias('coconut'))
    res = {}
    for d in GRID:
        x = t.with_columns(pop_e1=pl.when(novel_truth).then(pl.col('truth_parent_pop')-d).when(pl.col('expansion')).then(pl.col('parent_pop')-d).otherwise(pl.col('pop')))
        res[d] = rr_frame(x, feats, models).rename({'rr': f'rr_{d}'})
    R = res[GRID[0]]
    for d in GRID[1:]:
        R = R.join(res[d], on=['key', 'cls'])
    R = R.with_columns(pl.col('key').map_elements(lambda k: int(hashlib.sha256(k.encode()).hexdigest(), 16) % 2, return_dtype=pl.Int64).alias('half'))
    dlb = lambda df, c: sum(W[k]*(df.filter(pl.col('cls') == k)[c].mean() - df.filter(pl.col('cls') == k)['rr_1.0'].mean()) for k in W if df.filter(pl.col('cls') == k).height)
    parts, chosen = [], {}
    for h in (0, 1):
        best = max(GRID, key=lambda d: dlb(R.filter(pl.col('half') == h), f'rr_{d}')); chosen[f'half{h}'] = best
        parts.append(R.filter(pl.col('half') == 1-h).with_columns(pl.col(f'rr_{best}').alias('rr_cf')))
    C = pl.concat(parts); rng = np.random.default_rng(20261123)
    byc = {k: C.filter(pl.col('cls') == k).select((pl.col('rr_cf')-pl.col('rr_1.0')).alias('d'))['d'].to_numpy() for k in W}
    boots = [sum(W[k]*rng.choice(byc[k], len(byc[k])).mean() for k in W if len(byc[k])) for _ in range(2000)]
    dcls = {k: float(byc[k].mean()) if len(byc[k]) else 0. for k in W}; d_cf = sum(W[k]*dcls[k] for k in W)
    rep = {'grid_dlb_vs_1': {str(d): float(dlb(R, f'rr_{d}')) for d in GRID}, 'grid_class_mrr': {str(d): {k: float(R.filter(pl.col('cls') == k)[f'rr_{d}'].mean() or 0) for k in W} for d in GRID},
           'chosen': chosen, 'crossfit': {'d_lb': d_cf, 'd_class': dcls, 'boot_lo90': float(np.quantile(boots, .10))},
           'adopt': bool(d_cf >= .005 and np.quantile(boots, .10) > 0 and dcls['class1'] >= -.01 and dcls['class2'] >= -.01),
           'seconds': round(time.monotonic()-t0), 'pandas_imported': 'pandas' in sys.modules}
    (a.out/'ppd_analysis.json').write_text(json.dumps(rep, indent=1, default=float)); print(json.dumps(rep, default=float), flush=True)


if __name__ == '__main__':
    main()
