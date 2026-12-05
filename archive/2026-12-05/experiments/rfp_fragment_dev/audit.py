"""Frozen 2x2 R+fp, popularity, and fragment experiment on NP DEV only."""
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
from analyze_v3 import boot, rr_table, with_gid
from analyze_v4 import MIX, load, proxies


def main():
    p = argparse.ArgumentParser()
    for name in ('eval', 'fp', 'rankers', 'pop', 'out'):
        p.add_argument('--' + name, type=Path, required=True)
    a = p.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    t0 = time.monotonic()
    ev = with_gid(load(a.eval, ['DEV']).filter(pl.col('subset') == 'NP'))
    assert set(ev['split'].unique().to_list()) == {'DEV'}
    assert set(ev['subset'].unique().to_list()) == {'NP'}
    f = pl.read_parquet(next(a.fp.rglob('fp_features_eval.parquet')))
    fpcols = [c for c in f.columns if c.startswith('fp_')]
    ev = ev.join(f, on=['mid', 'cond', 'cand_key'], how='left')
    ev = ev.with_columns([pl.col(c).fill_null(0.) for c in fpcols])
    ev = ev.with_columns([(pl.col(c) - pl.col(c).max().over('gid')).alias(c + '_gap') for c in fpcols])
    rdir = next(q.parent for q in a.rankers.rglob('features.json') if q.parent.name == 'Rplusfp')
    feats = json.loads((rdir / 'features.json').read_text())
    models = [lgb.Booster(model_file=str(m)) for m in sorted(rdir.glob('classmixed_ranker_seed*.txt'))]
    assert len(models) == 3
    scores = np.mean([m.predict(ev.select(feats).to_numpy().astype(np.float32), num_threads=4)
                      for m in models], axis=0)
    ev = ev.with_columns(pl.Series('rfp', scores))
    pt = pl.read_csv(a.pop, columns=['inchikey14', 'pop'],
                     schema_overrides={'inchikey14': pl.String, 'pop': pl.Float64})
    pt = pt.drop_nulls().group_by('inchikey14').agg(pl.col('pop').max())
    ev = ev.join(pt, left_on='cand_key', right_on='inchikey14', how='left', maintain_order='left')
    ev = ev.with_columns(pl.col('pop').fill_null(0.))
    z = lambda c: (pl.col(c) - pl.col(c).mean().over('gid')) / (pl.col(c).std(ddof=0).over('gid') + 1e-9)
    ev = ev.with_columns(eligible=(pl.col('dmax').max().over('gid') < .70))
    ev = ev.with_columns(frag=pl.when(pl.col('eligible'))
                         .then(.25 * z('v2_int12w').clip(-2., 2.)).otherwise(0.))
    base = z('rfp')
    arms = {'R+fp': base, 'R+fp+frag': base + pl.col('frag'),
            'R+fp+pop': base + .15 * pl.col('pop'),
            'R+fp+pop+frag': base + .15 * pl.col('pop') + pl.col('frag')}
    tables = {name: rr_table(ev, score) for name, score in arms.items()}
    assert ev['key'].n_unique() == 300
    rep = {'population': 'v4 NP DEV, 300 identities; no HOLDOUT read',
           'intervention': 'max dmax < 0.70; +0.25*clip(z(v2_int12w),-2,2)',
           'candidate_rows': ev.height, 'dev_identities': ev['key'].n_unique(),
           'eligible_views': ev.filter(pl.col('eligible')).select('gid').n_unique(),
           'pop_coverage': float((ev['pop'] > 0).mean()),
           'metrics': {}, 'proxies': {}, 'paired': {}, 'fingerprint_rmse': None}
    for name, table in tables.items():
        rep['proxies'][name] = {cond: proxies(table, 'DEV', cond) for cond in ('clean', 'perturbed')}
        for cond in ('clean', 'perturbed'):
            for cls in ('class1', 'class2', 'class3'):
                x = table.filter((pl.col('cls') == cls) & (pl.col('cond') == cond))
                rep['metrics'][f'{name}|{cond}|{cls}'] = {
                    'n': x.height, 'mrr': float(x['rr'].mean()),
                    'top1': float(x['top1'].mean()),
                    'recall25': float((x['rr'] > 0).mean())}
    for newer, older in (('R+fp+frag', 'R+fp'), ('R+fp+pop', 'R+fp'),
                         ('R+fp+pop+frag', 'R+fp+pop'),
                         ('R+fp+pop+frag', 'R+fp+frag')):
        for cond in ('clean', 'perturbed'):
            for cls in ('class1', 'class2', 'class3'):
                rep['paired'][f'{newer}-{older}|{cond}|{cls}'] = boot(
                    tables[newer], tables[older], 'DEV', cls, ['NP'], cond)
    rep['decision'] = {
        'frag_on_pop_min_clean_proxy_gain': min(
            rep['proxies']['R+fp+pop+frag']['clean'][mix] -
            rep['proxies']['R+fp+pop']['clean'][mix] for mix in MIX),
        'frag_on_pop_min_perturbed_proxy_gain': min(
            rep['proxies']['R+fp+pop+frag']['perturbed'][mix] -
            rep['proxies']['R+fp+pop']['perturbed'][mix] for mix in MIX),
        'frag_on_pop_class1_clean_delta':
            rep['paired']['R+fp+pop+frag-R+fp+pop|clean|class1']['delta']}
    rep['seconds'] = time.monotonic() - t0
    rep['pandas_imported'] = 'pandas' in sys.modules
    (a.out / 'rfp_fragment_dev_report.json').write_text(json.dumps(rep, indent=2))
    print(json.dumps(rep['decision']), flush=True)


if __name__ == '__main__':
    main()
