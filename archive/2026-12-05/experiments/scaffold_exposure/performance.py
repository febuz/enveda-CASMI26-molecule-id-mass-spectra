"""Exploratory DEV-only scaffold stratification of frozen V4 and R+fp+pop."""
from pathlib import Path
import argparse
import importlib.util
import json
import sys
import time

assert importlib.util.find_spec('pandas') is None
import lightgbm as lgb
import numpy as np
import polars as pl
from analyze_v3 import rr_table, with_gid
from analyze_v4 import load


def metric(x):
    if not x.height:
        return None
    return {'n': x.height, 'mrr': float(x['rr'].mean()),
            'top1': float(x['top1'].mean()),
            'recall25': float((x['rr'] > 0).mean())}


def main():
    p = argparse.ArgumentParser()
    for name in ('eval', 'fp', 'rankers', 'pop', 'scaffold', 'scaffold-report', 'out'):
        p.add_argument('--' + name, type=Path, required=True)
    a = p.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    t0 = time.monotonic()
    ev = with_gid(load(a.eval, ['DEV']).filter(pl.col('subset') == 'NP'))
    assert set(ev['split'].unique().to_list()) == {'DEV'}
    assert ev['key'].n_unique() == 300
    f = pl.read_parquet(next(a.fp.rglob('fp_features_eval.parquet')))
    fpcols = [c for c in f.columns if c.startswith('fp_')]
    ev = ev.join(f, on=['mid', 'cond', 'cand_key'], how='left')
    ev = ev.with_columns([pl.col(c).fill_null(0.) for c in fpcols])
    ev = ev.with_columns([(pl.col(c) - pl.col(c).max().over('gid')).alias(c + '_gap') for c in fpcols])
    rdir = next(q.parent for q in a.rankers.rglob('features.json') if q.parent.name == 'Rplusfp')
    feats = json.loads((rdir / 'features.json').read_text())
    models = [lgb.Booster(model_file=str(m)) for m in sorted(rdir.glob('classmixed_ranker_seed*.txt'))]
    assert len(models) == 3
    ev = ev.with_columns(pl.Series('rfp', np.mean(
        [m.predict(ev.select(feats).to_numpy().astype(np.float32), num_threads=4)
         for m in models], axis=0)))
    pt = pl.read_csv(a.pop, columns=['inchikey14', 'pop'],
                     schema_overrides={'inchikey14': pl.String, 'pop': pl.Float64})
    pt = pt.drop_nulls().group_by('inchikey14').agg(pl.col('pop').max())
    ev = ev.join(pt, left_on='cand_key', right_on='inchikey14', how='left', maintain_order='left')
    ev = ev.with_columns(pl.col('pop').fill_null(0.))
    z = (pl.col('rfp') - pl.col('rfp').mean().over('gid')) / (
        pl.col('rfp').std(ddof=0).over('gid') + 1e-9)
    arms = {
        'V4': pl.col('fusion') + pl.when(pl.col('dmax') >= .7)
              .then(10. * (1. + pl.col('dmax'))).otherwise(0.),
        'R+fp+pop': z + .15 * pl.col('pop')
    }
    scaff = pl.read_parquet(a.scaffold, columns=['key', 'acyclic', 'scaffold_seen_in_ranker_train'])
    exposure = json.loads(a.scaffold_report.read_text())
    assert exposure['ranker_train_identities'] == 1117, 'requires corrected exposure v2'
    assert scaff.height == 300 and scaff['key'].n_unique() == 300
    rows = []
    for name, score in arms.items():
        table = rr_table(ev, score).join(scaff, on='key', how='inner')
        assert table['key'].n_unique() == 300
        table = table.with_columns(
            stratum=pl.when(pl.col('acyclic')).then(pl.lit('acyclic'))
            .when(pl.col('scaffold_seen_in_ranker_train')).then(pl.lit('seen_ring_scaffold'))
            .otherwise(pl.lit('unseen_ring_scaffold')))
        rows.append(table.with_columns(model=pl.lit(name)))
    both = pl.concat(rows, how='vertical')
    both.write_parquet(a.out / 'scaffold_per_identity_scores.parquet')
    rep = {'scope': 'NP DEV only; exploratory scaffold stratification; no HOLDOUT',
           'ranker_train_identities': exposure['ranker_train_identities'],
           'population_identities': 300, 'groups': {},
           'seconds': time.monotonic() - t0, 'pandas_imported': 'pandas' in sys.modules}
    for group in ('seen_ring_scaffold', 'unseen_ring_scaffold', 'acyclic'):
        for cond in ('clean', 'perturbed'):
            for cls in ('class1', 'class2', 'class3'):
                rows = {}
                paired = {}
                for model in arms:
                    x = both.filter((pl.col('stratum') == group) &
                                    (pl.col('cond') == cond) &
                                    (pl.col('cls') == cls) &
                                    (pl.col('model') == model))
                    rows[model] = metric(x)
                    paired[model] = x.select('key', 'rr', 'top1')
                if rows['V4'] is not None:
                    rows['delta_mrr'] = rows['R+fp+pop']['mrr'] - rows['V4']['mrr']
                    rows['delta_top1'] = rows['R+fp+pop']['top1'] - rows['V4']['top1']
                    joined = paired['R+fp+pop'].join(
                        paired['V4'].rename({'rr': 'rr0', 'top1': 'top10'}), on='key')
                    assert joined.height == rows['V4']['n']
                    draw = np.random.default_rng(20261121).integers(
                        0, joined.height, (4000, joined.height))
                    for metric_name, old_name in (('rr', 'rr0'), ('top1', 'top10')):
                        delta = (joined[metric_name] - joined[old_name]).to_numpy()
                        ci = np.quantile(delta[draw].mean(axis=1), [.025, .975])
                        rows[f'delta_{"mrr" if metric_name == "rr" else "top1"}_ci95'] = ci.tolist()
                rep['groups'][f'{group}|{cond}|{cls}'] = rows
    (a.out / 'scaffold_performance_report.json').write_text(json.dumps(rep, indent=2))
    print(json.dumps({k: v for k, v in rep['groups'].items()
                      if 'clean|class3' in k}), flush=True)


if __name__ == '__main__':
    main()
