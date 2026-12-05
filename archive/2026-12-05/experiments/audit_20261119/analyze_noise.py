"""Noise correction E1a/E1b vs baseline on harness v4 NP DEV (pre-registered 21-11). Frozen models only; HOLDOUT never read.

Scorers: V4 rule (fusion + gate dmax >= .7) and production R+fp+pop (frozen v4 rankers, z(R+fp) + .15*pop).
Decision per variant (R+fp+pop): clean min-proxy gain >= +0.011, perturbed min-proxy gain >= 0, no NP class loses > 0.01.
"""
from pathlib import Path
import argparse, json, sys, time, importlib.util
assert importlib.util.find_spec('pandas') is None
import numpy as np
import polars as pl
import lightgbm as lgb
from analyze_v3 import with_gid, rr_table, boot
from analyze_v4 import load, proxies, cellv, MIX


def prepare(panels, fp, feats, models, pop):
    ev = with_gid(load(panels, ['DEV']))
    assert set(ev['split'].unique().to_list()) == {'DEV'}
    f = pl.read_parquet(next(fp.rglob('fp_features_eval.parquet'))); cols = [c for c in f.columns if c.startswith('fp_')]
    ev = ev.join(f, on=['mid', 'cond', 'cand_key'], how='left').with_columns([pl.col(c).fill_null(0.) for c in cols])
    ev = ev.with_columns([(pl.col(c)-pl.col(c).max().over('gid')).alias(c+'_gap') for c in cols])
    ev = ev.join(pop, left_on='cand_key', right_on='inchikey14', how='left', maintain_order='left').with_columns(pl.col('pop').fill_null(0.))
    X = ev.select(feats).to_numpy().astype(np.float32)
    ev = ev.with_columns(pl.Series('rfp', np.mean([m.predict(X, num_threads=4) for m in models], axis=0)))
    ev = ev.with_columns(zrfp=(pl.col('rfp')-pl.col('rfp').mean().over('gid'))/(pl.col('rfp').std(ddof=0).over('gid')+1e-9))
    dmax = pl.col('dmax')
    return {'V4': rr_table(ev, pl.col('fusion')+pl.when(dmax >= .7).then(10.*(1.+dmax)).otherwise(0.)),
            'R+fp+pop': rr_table(ev, pl.col('zrfp')+.15*pl.col('pop'))}, ev.height


def main():
    p = argparse.ArgumentParser()
    for n in ['base', 'fp', 'rankers', 'pop', 'out']:
        p.add_argument('--'+n, type=Path, required=True)
    p.add_argument('--variant', action='append', default=[], help='NAME=DIR')
    a = p.parse_args(); a.out.mkdir(parents=True, exist_ok=True); t0 = time.monotonic()
    rdir = next(q.parent for q in a.rankers.rglob('features.json') if q.parent.name == 'Rplusfp')
    feats = json.loads((rdir/'features.json').read_text()); models = [lgb.Booster(model_file=str(m)) for m in sorted(rdir.glob('classmixed_ranker_seed*.txt'))]
    assert len(models) == 3
    pop = pl.read_csv(a.pop, columns=['inchikey14', 'pop'], schema_overrides={'inchikey14': pl.String, 'pop': pl.Float64}).drop_nulls().group_by('inchikey14').agg(pl.col('pop').max())
    base, nb = prepare(a.base, a.fp, feats, models, pop)
    rep = {'population': 'harness v4 NP DEV only', 'base_rows': nb, 'variants': {}}
    for spec in a.variant:
        name, d = spec.split('=', 1); var, nv = prepare(Path(d), a.fp, feats, models, pop); r = {'rows': nv, 'scorers': {}}
        for sc in ('V4', 'R+fp+pop'):
            pv = {c: proxies(var[sc], 'DEV', c) for c in ('clean', 'perturbed')}; pb = {c: proxies(base[sc], 'DEV', c) for c in ('clean', 'perturbed')}
            cells = {f'{cond}|{cls}': {'base': cellv(base[sc], 'DEV', ['NP'], cls, cond), 'variant': cellv(var[sc], 'DEV', ['NP'], cls, cond),
                                       'boot': boot(var[sc], base[sc], 'DEV', cls, ['NP'], cond)} for cond in ('clean', 'perturbed') for cls in ('class1', 'class2', 'class3')}
            # S1 = enveda-np-examples (timsTOF with energy series): the most test-like subset for purification effects
            s1 = {f'S1|{cond}|{cls}': {'base': cellv(base[sc], 'DEV', ['S1'], cls, cond), 'variant': cellv(var[sc], 'DEV', ['S1'], cls, cond),
                                       'boot': boot(var[sc], base[sc], 'DEV', cls, ['S1'], cond)} for cond in ('clean', 'perturbed') for cls in ('class2', 'class3')}
            cells.update(s1)
            s1_gain = {cond: np.mean([s1[f'S1|{cond}|{c}']['variant']-s1[f'S1|{cond}|{c}']['base'] for c in ('class2', 'class3')]) for cond in ('clean', 'perturbed')}
            gain = {c: min(pv[c][m]-pb[c][m] for m in MIX) for c in ('clean', 'perturbed')}
            worst = min(cells[f'clean|{k}']['variant']-cells[f'clean|{k}']['base'] for k in ('class1', 'class2', 'class3'))
            r['scorers'][sc] = {'proxies_variant': pv, 'proxies_base': pb, 'cells': cells, 'gain_min_proxy': gain, 'worst_np_class_clean': worst,
                                's1_gain_mean_class23': s1_gain,
                                'adopt': bool(sc == 'R+fp+pop' and gain['clean'] >= .011 and gain['perturbed'] >= 0 and worst >= -.01),
                                'adopt_qec_rule': bool(sc == 'R+fp+pop' and gain['clean'] >= -.005 and worst >= -.01 and max(s1_gain.values()) >= .011)}
        rep['variants'][name] = r
        print(json.dumps({name: {sc: {'gain': v['gain_min_proxy'], 'worst': v['worst_np_class_clean'], 'adopt': v['adopt']} for sc, v in r['scorers'].items()}}), flush=True)
    rep['seconds'] = time.monotonic()-t0; rep['pandas_imported'] = 'pandas' in sys.modules
    (a.out/'noise_report.json').write_text(json.dumps(rep, indent=1, default=float))


if __name__ == '__main__':
    main()
