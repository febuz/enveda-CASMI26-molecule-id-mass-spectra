"""DEV only: does the documentation prior (0.15*pop, V5 form) add on top of the v4 winner R+fp? HOLDOUT is never read.

Pre-registered 21-11 (docs/AUDIT_2026-11-19.rst, before any result): score z(R+fp) + 0.15*pop, exactly
casmi_final.final_score with w_pop 0.15. Adopt pop iff (a) clean DEV min-proxy gain >= 0 over the three MIX formulas,
(b) perturbed DEV min-proxy gain >= 0, (c) no NP class loses > 0.01 (clean). Sanity: V5 - V4 reproduces Codex's +0.033.
"""
from pathlib import Path
import argparse, json, sys, time, importlib.util
assert importlib.util.find_spec('pandas') is None
import numpy as np
import polars as pl
import lightgbm as lgb
from analyze_v3 import with_gid, rr_table, boot
from analyze_v4 import load, proxies, cellv, MIX


def main():
    p = argparse.ArgumentParser()
    for n in ['eval', 'fp', 'rankers', 'pop', 'out']:
        p.add_argument('--'+n, type=Path, required=True)
    a = p.parse_args(); a.out.mkdir(parents=True, exist_ok=True); t0 = time.monotonic()
    ev = with_gid(load(a.eval, ['DEV']))
    assert set(ev['split'].unique().to_list()) == {'DEV'}, 'HOLDOUT must not be read'
    f = pl.read_parquet(next(a.fp.rglob('fp_features_eval.parquet'))); cols = [c for c in f.columns if c.startswith('fp_')]
    ev = ev.join(f, on=['mid', 'cond', 'cand_key'], how='left').with_columns([pl.col(c).fill_null(0.) for c in cols])
    ev = ev.with_columns([(pl.col(c)-pl.col(c).max().over('gid')).alias(c+'_gap') for c in cols])
    rdir = next(q.parent for q in a.rankers.rglob('features.json') if q.parent.name == 'Rplusfp')
    feats = json.loads((rdir/'features.json').read_text())
    models = [lgb.Booster(model_file=str(m)) for m in sorted(rdir.glob('classmixed_ranker_seed*.txt'))]
    assert len(models) == 3
    ev = ev.with_columns(pl.Series('rfp', np.mean([m.predict(ev.select(feats).to_numpy().astype(np.float32), num_threads=4) for m in models], axis=0)))
    pt = pl.read_csv(a.pop, columns=['inchikey14', 'pop'], schema_overrides={'inchikey14': pl.String, 'pop': pl.Float64})
    pt = pt.drop_nulls().group_by('inchikey14').agg(pl.col('pop').max())   # same reduction as casmi_final
    ev = ev.join(pt, left_on='cand_key', right_on='inchikey14', how='left', maintain_order='left').with_columns(pl.col('pop').fill_null(0.))
    z = lambda c: (pl.col(c)-pl.col(c).mean().over('gid'))/(pl.col(c).std(ddof=0).over('gid')+1e-9)
    big = lambda cond, val: pl.when(cond).then(10.*(1.+val)).otherwise(0.)
    dmax = pl.col('dmax')
    cands = {'V4': pl.col('fusion')+big(dmax >= .7, dmax), 'V5': z('fusion')+.15*pl.col('pop')+big(dmax >= .7, dmax),
             'R+fp': pl.col('rfp'), 'R+fp+pop': z('rfp')+.15*pl.col('pop'),
             # V8 combination (owner 21-11 ~22:35: combine the LB-best base V6 = R+fp+V4 with the own prior); pre-registered before results
             'R+fp+V4': 1/(10+pl.col('rfp').rank('ordinal', descending=True).over('gid'))+big(dmax >= .7, dmax),   # == analyze_v4 R+fp+V4
             'R+fp+V4+pop': z('rfp')+.15*pl.col('pop')+big(dmax >= .7, dmax)}                                    # == casmi_final R+fp+V4, w_pop .15
    tables = {k: rr_table(ev, v) for k, v in cands.items()}
    rep = {'population': 'harness v4 NP DEV only', 'dev_identities': ev['key'].n_unique(), 'pop_coverage': float((ev['pop'] > 0).mean()), 'cells': {}, 'proxies': {}, 'boot': {}}
    for k, t in tables.items():
        rep['proxies'][k] = {c: proxies(t, 'DEV', c) for c in ('clean', 'perturbed')}
        for cond in ('clean', 'perturbed'):
            for cls in ('class1', 'class2', 'class3'):
                x = t.filter((pl.col('split') == 'DEV') & (pl.col('subset') == 'NP') & (pl.col('cls') == cls) & (pl.col('cond') == cond))
                rep['cells'][f'{k}|{cond}|NP|{cls}'] = {'mrr': float(x['rr'].mean()) if x.height else None, 'top1': float(x['top1'].mean()) if x.height else None, 'n': x.height}
    for new, ref in (('R+fp+pop', 'R+fp'), ('V5', 'V4'), ('R+fp+pop', 'V5'), ('R+fp+V4+pop', 'R+fp+V4'), ('R+fp+V4+pop', 'R+fp+pop')):
        for cond in ('clean', 'perturbed'):
            for cls in ('class1', 'class2', 'class3'):
                rep['boot'][f'{new}-{ref}|{cond}|NP|{cls}'] = boot(tables[new], tables[ref], 'DEV', cls, ['NP'], cond)
    gain = lambda cond: min(rep['proxies']['R+fp+pop'][cond][m]-rep['proxies']['R+fp'][cond][m] for m in MIX)
    worst = min(cellv(tables['R+fp+pop'], 'DEV', ['NP'], c, 'clean')-cellv(tables['R+fp'], 'DEV', ['NP'], c, 'clean') for c in ('class1', 'class2', 'class3'))
    rep['decision'] = {'gain_clean_min_proxy': gain('clean'), 'gain_perturbed_min_proxy': gain('perturbed'), 'worst_np_class_clean': worst}
    rep['decision']['adopt_pop'] = bool(rep['decision']['gain_clean_min_proxy'] >= 0 and rep['decision']['gain_perturbed_min_proxy'] >= 0 and worst >= -.01)
    g4 = lambda cond: min(rep['proxies']['R+fp+V4+pop'][cond][m]-rep['proxies']['R+fp+V4'][cond][m] for m in MIX)
    w4 = min(cellv(tables['R+fp+V4+pop'], 'DEV', ['NP'], c, 'clean')-cellv(tables['R+fp+V4'], 'DEV', ['NP'], c, 'clean') for c in ('class1', 'class2', 'class3'))
    d = rep['decision']; d.update(v4_gain_clean_min_proxy=g4('clean'), v4_gain_perturbed_min_proxy=g4('perturbed'), v4_worst_np_class_clean=w4)
    d['adopt_pop_on_rfp_v4'] = bool(g4('clean') >= 0 and g4('perturbed') >= 0 and w4 >= -.01)
    # pre-registered V8 choice: the LB-best base (R+fp+V4, V6 0.298) with the prior if its rule passes, else R+fp+pop if its rule passes, else none
    d['v8_choice'] = 'R+fp+V4+pop' if d['adopt_pop_on_rfp_v4'] else ('R+fp+pop' if d['adopt_pop'] else None)
    rep['seconds'] = time.monotonic()-t0; rep['pandas_imported'] = 'pandas' in sys.modules
    (a.out/'popdev_report.json').write_text(json.dumps(rep, indent=1)); print(json.dumps(rep['decision']), flush=True)


if __name__ == '__main__':
    main()
