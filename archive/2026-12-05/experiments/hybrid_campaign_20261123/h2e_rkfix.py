"""H2e (24-11, Claude): the H2b recipe retrained and evaluated with rk/fusion free of the truth-row COCONUT leak (HX-00 v2).

Same TRAIN panels (t2u-train p0..p2), same prep (analyze_h2b.prep_panel incl. st_* within-group features), same balanced
weights 0.25/0.35/0.40, same 3 seeds, same blend form as V16/V17 - the only change is fix_rk() on TRAIN and DEV before prep.
Experts: E_bal (all features), E_nococo (minus coconut), E_spec (minus coconut, rk, fusion and their st_ derivatives).
Arms vs PROD (rk-corrected eval): H2b_ens_all3 (old V16/V17 models), H2e_ens_all3 = .40 zP + .30 zBal + .30 zNc,
H2e_ens_spec = .40 zP + .30 zBal + .30 zSpec, H2e_spec; all + .15 pop_e1. Suites: T2u DEV and H1-PCP300 DEV (corrected).
Pre-registered rule (AUDIT, before results): an arm is eligible if on BOTH suites dLB vs PROD >= +0.011, lo90 > 0, class1 and
class2 >= -0.01; to replace the V16/V17 ranker it must also be >= H2b_ens_all3 (point) on both suites.
Kaggle CPU, no pandas. Attribution: Claude (Opus 5.5).
"""
from pathlib import Path
import argparse, json, sys, time, importlib.util
assert importlib.util.find_spec('pandas') is None
import numpy as np
import polars as pl
import lightgbm as lgb

RKF = ('rk', 'fusion', 'st_rk_z', 'st_rk_gap', 'st_fusion_z', 'st_fusion_gap')


def main():
    ap = argparse.ArgumentParser()
    for n in ('rankers', 'h2b', 'engine', 'pop', 'popfull', 'out'):
        ap.add_argument('--'+n, type=Path, required=True)
    for n in ('train', 't2u', 'h1'):
        ap.add_argument('--'+n, type=Path, action='append', required=True)
    a = ap.parse_args(); a.out.mkdir(parents=True, exist_ok=True); t0 = time.monotonic()
    log = lambda **k: print(json.dumps({'t': round(time.monotonic()-t0), **k}, default=float), flush=True)
    from analyze_v3 import with_gid, SEEDS
    from analyze_v4 import load
    import analyze_h2b as B
    from corrected_panels import fix_rk
    from hx00b_rk_leak import rr_of, compare
    engine = lgb.Booster(model_file=str(a.engine))
    pop = pl.read_csv(a.pop, columns=['inchikey14', 'pop'], schema_overrides={'inchikey14': pl.String, 'pop': pl.Float64}).drop_nulls().group_by('inchikey14').agg(pl.col('pop').max())
    ppop = dict(pl.read_parquet(a.popfull, columns=['std_ik14', 'pop']).group_by('std_ik14').agg(pl.col('pop').max()).iter_rows())
    bundle = lambda d: (json.loads((d/'features.json').read_text()), [lgb.Booster(model_file=str(m)) for m in sorted(d.glob('classmixed_ranker_seed*.txt'))])
    rdir = next(q.parent for q in a.rankers.rglob('features.json') if q.parent.name == 'Rplusfp'); base_feats, prod = bundle(rdir)
    old = {n: bundle(next(q.parent for q in a.h2b.rglob('features.json') if q.parent.name == n)) for n in ('H2b_bal', 'H2b_nococo')}
    get = lambda dirs, split: with_gid(pl.concat([load(d, [split]) for d in dirs], how='vertical_relaxed')).filter(pl.col('cond') == 'clean')
    tr = B.prep_panel(fix_rk(get(a.train, 'TRAIN'), engine), pop, ppop, mode='t2u')
    tr = tr.filter(pl.col('label').any().over('gid'))
    ev = {'T2u': B.prep_panel(fix_rk(get(a.t2u, 'DEV'), engine), pop, ppop, mode='t2u'),
          'H1_PCP300': B.prep_panel(fix_rk(get(a.h1, 'DEV'), engine), pop, ppop, mode='h1_pcp300')}
    for k, v in ev.items():
        assert not set(tr['key'].unique().to_list()) & set(v['key'].unique().to_list()), f'train/{k} identity overlap'
    shared = set(tr.columns) & set(ev['T2u'].columns) & set(ev['H1_PCP300'].columns)
    st = sorted(c for c in shared if c.startswith('st_'))
    F = {'E_bal': [f for f in base_feats if f in shared]+st}
    F['E_nococo'] = [f for f in F['E_bal'] if f != 'coconut']; F['E_spec'] = [f for f in F['E_nococo'] if f not in RKF]
    log(stage='data', train_rows=tr.height, train_groups=tr['gid'].n_unique(), n_feats={k: len(v) for k, v in F.items()})
    M = {k: [B.train_lgb(tr, f, s, B.W_BAL) for s in SEEDS] for k, f in F.items()}
    for k, ms in M.items():
        d = a.out/'rankers'/k; d.mkdir(parents=True, exist_ok=True); (d/'features.json').write_text(json.dumps(F[k]))
        for s, m in zip(SEEDS, ms):
            m.save_model(str(d/f'classmixed_ranker_seed{s}.txt'))
    log(stage='trained')
    pr = lambda df, feats, ms: np.mean([m.predict(df.select(feats).to_numpy().astype(np.float32), num_threads=4) for m in ms], 0)
    z = lambda c: (pl.col(c)-pl.col(c).mean().over('gid'))/(pl.col(c).std(ddof=0).over('gid')+1e-9)
    rep = {'features': F, 'suites': {}}
    for name, df in ev.items():
        df = df.with_columns(pl.Series('sP', pr(df, base_feats, prod)), pl.Series('oB', pr(df, *old['H2b_bal'])), pl.Series('oN', pr(df, *old['H2b_nococo'])),
                             *[pl.Series('s_'+k, pr(df, F[k], M[k])) for k in M])
        p = .15*pl.col('pop_e1')
        arms = {'PROD': rr_of(df, z('sP')+p), 'H2b_ens_all3': rr_of(df, .40*z('sP')+.30*z('oB')+.30*z('oN')+p),
                'H2e_ens_all3': rr_of(df, .40*z('sP')+.30*z('s_E_bal')+.30*z('s_E_nococo')+p),
                'H2e_ens_spec': rr_of(df, .40*z('sP')+.30*z('s_E_bal')+.30*z('s_E_spec')+p),
                'H2e_spec': rr_of(df, z('s_E_spec')+p), 'H2e_nococo': rr_of(df, z('s_E_nococo')+p)}
        rep['suites'][name] = compare(arms)
        rep['suites'][name]['vs_H2b_ens_all3'] = compare({k: v for k, v in arms.items() if k != 'PROD'}, ref='H2b_ens_all3')['vs_H2b_ens_all3']
        log(stage='eval', suite=name, lb=rep['suites'][name]['lb'])
    S = rep['suites']; rep['eligible'] = {}
    for k in ('H2e_ens_all3', 'H2e_ens_spec', 'H2e_spec', 'H2e_nococo'):
        ok = all(S[s]['vs_PROD'][k]['d_lb'] >= .011 and S[s]['vs_PROD'][k]['lo90'] > 0 and S[s]['vs_PROD'][k]['d_class']['class1'] >= -.01
                 and S[s]['vs_PROD'][k]['d_class']['class2'] >= -.01 for s in S)
        rep['eligible'][k] = {'vs_PROD': bool(ok), 'replaces_V16_ranker': bool(ok and all(S[s]['vs_H2b_ens_all3'][k]['d_lb'] >= 0 for s in S))}
    rep['seconds'] = round(time.monotonic()-t0); rep['pandas_imported'] = 'pandas' in sys.modules
    (a.out/'h2e_report.json').write_text(json.dumps(rep, indent=1, default=float)); log(stage='done', eligible=rep['eligible'])


if __name__ == '__main__':
    main()
