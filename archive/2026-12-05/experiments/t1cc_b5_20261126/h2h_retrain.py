"""H2h (Claude, 26-11; AUDIT 'Pre-registration: H2h'): the H2e experts retrained on production-faithful TRAIN panels.
TRAIN panels: NP TRAIN split, PCP300 PubChem + T2 k80 + novel-hide truth (T1-cc worker, SPLIT=TRAIN), B7 emulated, prep mode h1_pcp300 (fix_rk).
Same recipe as h2e_rkfix.py: experts E_bal (all features) and E_spec (minus coconut, rk, fusion and their st_ derivatives), the feature lists
taken from the H2e bundles (E_bal/E_spec features.json) intersected with the panel columns, analyze_h2b.train_lgb with W_BAL, the 3 SEEDS.
Arms on DEV and HOLDOUT (prepared exactly as the TRAIN panels), both + 0.15 pop_e1 + M1 (w 0.28):
  H2e = 0.40 z(PROD) + 0.30 z(E_bal) + 0.30 z(E_spec)   vs   H2h = 0.40 z(PROD) + 0.30 z(E_bal') + 0.30 z(E_spec')
Rule (HOLDOUT): dLB >= +0.005, 5th percentile of a per-class bootstrap (4,000) > 0, class1 and class2 >= -0.005. Train/val gap reported.
"""
from __future__ import annotations
import argparse, json, sys, time
from pathlib import Path
assert sys.modules.get('pandas') is None
sys.modules['pandas'] = None
import lightgbm as lgb
import numpy as np
import polars as pl

W = {'class1': .25, 'class2': .20, 'class3': .55}
RKF = ('rk', 'fusion', 'st_rk_z', 'st_rk_gap', 'st_fusion_z', 'st_fusion_gap')


def main():
    ap = argparse.ArgumentParser()
    for n in ('rankers', 'h2e', 'engine', 'pop', 'popfull', 'qnp', 'out'):
        ap.add_argument('--'+n, type=Path, required=True)
    for n in ('train', 'dev', 'holdout'):
        ap.add_argument('--'+n, type=Path, action='append', required=True)
    ap.add_argument('--boot', type=int, default=4000)
    a = ap.parse_args(); a.out.mkdir(parents=True, exist_ok=True); t0 = time.monotonic()
    log = lambda **k: print(json.dumps({'t': round(time.monotonic()-t0), **k}, default=float), flush=True)
    from analyze_v3 import with_gid, SEEDS
    from analyze_v4 import load
    import analyze_h2b as B
    from corrected_panels import fix_rk
    from hx00b_rk_leak import rr_of
    from score_v24_holdout import add_m1
    engine = lgb.Booster(model_file=str(a.engine))
    pop = pl.read_csv(a.pop, columns=['inchikey14', 'pop'], schema_overrides={'inchikey14': pl.String, 'pop': pl.Float64}).drop_nulls().group_by('inchikey14').agg(pl.col('pop').max())
    ppop = dict(pl.read_parquet(a.popfull, columns=['std_ik14', 'pop']).group_by('std_ik14').agg(pl.col('pop').max()).iter_rows())
    meta = next(a.qnp.rglob('meta.parquet')); km_arr = np.load(meta.parent/'kingdom_mask.npy').astype(np.uint8)
    km = {k: int(v) for k, v in zip(pl.read_parquet(meta, columns=['ik14'])['ik14'].to_list(), km_arr.tolist()) if int(v) & 15}

    def bundle(root, name):
        d = next(q.parent for q in root.rglob('features.json') if q.parent.name == name)
        return json.loads((d/'features.json').read_text()), [lgb.Booster(model_file=str(m)) for m in sorted(d.glob('classmixed_ranker_seed*.txt'))]
    fP, mP = bundle(a.rankers, 'Rplusfp'); fB, mB = bundle(a.h2e, 'E_bal'); fS, mS = bundle(a.h2e, 'E_spec')

    def prep(dirs, split):
        raw = with_gid(pl.concat([load(d, [split]) for d in dirs], how='vertical_relaxed')).filter(pl.col('cond') == 'clean')
        df = B.prep_panel(fix_rk(raw, engine), pop, ppop, mode='h1_pcp300')
        t2row = pl.col('t2').fill_null('').cast(pl.String) != ''
        base_c = df.filter(~t2row).select('gid', 'cand_key').unique().with_columns(pl.lit(True).alias('_pic'))
        df = df.join(base_c, left_on=['gid', 'parent_key'], right_on=['gid', 'cand_key'], how='left').with_columns(pl.col('_pic').fill_null(False))
        return df.filter(~(t2row & pl.col('_pic')))
    tr = prep(a.train, 'TRAIN').filter(pl.col('label').any().over('gid'))
    D, H = prep(a.dev, 'DEV'), prep(a.holdout, 'HOLDOUT')
    ov = set(tr['key'].unique().to_list()) & (set(D['key'].unique().to_list()) | set(H['key'].unique().to_list()))
    assert not ov, f'{len(ov)} TRAIN identities also in DEV/HOLDOUT'
    shared = set(tr.columns) & set(D.columns) & set(H.columns)
    F = {'E_bal': [f for f in fB if f in shared], 'E_spec': [f for f in fS if f in shared]}
    rep = {'train': {'rows': tr.height, 'groups': int(tr['gid'].n_unique()), 'identities': int(tr['key'].n_unique())},
           'features': {k: {'n': len(v), 'missing_vs_h2e': sorted(set(fB if k == 'E_bal' else fS) - set(v))} for k, v in F.items()}}
    log(stage='data', **rep['train'], features={k: len(v) for k, v in F.items()})
    M = {k: [B.train_lgb(tr, f, s, B.W_BAL) for s in SEEDS] for k, f in F.items()}
    for k, ms in M.items():
        d = a.out/'rankers'/k; d.mkdir(parents=True, exist_ok=True); (d/'features.json').write_text(json.dumps(F[k]))
        for s, m in zip(SEEDS, ms):
            m.save_model(str(d/f'classmixed_ranker_seed{s}.txt'))
    pr = lambda d, f, ms: np.mean([m.predict(d.select(f).to_numpy().astype(np.float32), num_threads=4) for m in ms], 0)
    z = lambda c: (pl.col(c)-pl.col(c).mean().over('gid'))/(pl.col(c).std(ddof=0).over('gid')+1e-9)

    def arms(d):
        d = d.with_columns(pl.Series('sP', pr(d, fP, mP)), pl.Series('sB', pr(d, fB, mB)), pl.Series('sS', pr(d, fS, mS)),
                           pl.Series('hB', pr(d, F['E_bal'], M['E_bal'])), pl.Series('hS', pr(d, F['E_spec'], M['E_spec'])))
        p = .15*pl.col('pop_e1')
        d = d.with_columns((.40*z('sP')+.30*z('sB')+.30*z('sS')+p).alias('H2e'), (.40*z('sP')+.30*z('hB')+.30*z('hS')+p).alias('H2h'))
        d = d.with_columns(pl.Series('H2e_M1', add_m1(d, 'H2e', km, .28)), pl.Series('H2h_M1', add_m1(d, 'H2h', km, .28)))
        return rr_of(d, pl.col('H2e_M1')), rr_of(d, pl.col('H2h_M1'))
    lbs = {}
    for nm, d in (('TRAIN', tr), ('DEV', D), ('HOLDOUT', H)):
        A, Bh = arms(d)
        J = A.rename({'rr': 'e'}).join(Bh.rename({'rr': 'h'}), on=['key', 'cls'], how='full', coalesce=True).fill_null(0.)
        byc = {c: J.filter(pl.col('cls') == c).select((pl.col('h')-pl.col('e')).alias('d'))['d'].to_numpy() for c in W}
        rng = np.random.default_rng(20261126)
        bt = np.asarray([sum(W[c]*rng.choice(byc[c], len(byc[c])).mean() for c in W if len(byc[c])) for _ in range(a.boot)])
        dc = {c: float(byc[c].mean()) if len(byc[c]) else 0. for c in W}
        lb = {x: sum(W[c]*float(J.filter(pl.col('cls') == c)[x].mean()) for c in W if J.filter(pl.col('cls') == c).height) for x in ('e', 'h')}
        lbs[nm] = lb
        rep[nm] = {'lb_H2e': lb['e'], 'lb_H2h': lb['h'], 'd_lb': sum(W[c]*dc[c] for c in W), 'd_class': dc,
                   'lo90': float(np.quantile(bt, .05)), 'hi90': float(np.quantile(bt, .95))}
        log(stage='eval', split=nm, **rep[nm])
    h = rep['HOLDOUT']
    rep['admit'] = bool(h['d_lb'] >= .005 and h['lo90'] > 0 and h['d_class']['class1'] >= -.005 and h['d_class']['class2'] >= -.005)
    rep['train_val_gap_pct'] = {'H2h_vs_DEV': 100*(lbs['TRAIN']['h']-lbs['DEV']['h'])/abs(lbs['TRAIN']['h']), 'H2h_vs_HOLDOUT': 100*(lbs['TRAIN']['h']-lbs['HOLDOUT']['h'])/abs(lbs['TRAIN']['h']),
                                'H2e_vs_DEV': 100*(lbs['TRAIN']['e']-lbs['DEV']['e'])/abs(lbs['TRAIN']['e'])}
    rep['seconds'] = round(time.monotonic()-t0); rep['pandas_imported'] = sys.modules.get('pandas') is not None; rep['confirm200_opened'] = False
    (a.out/'h2h_report.json').write_text(json.dumps(rep, indent=1, default=float)); log(stage='done', admit=rep['admit'], gap=rep['train_val_gap_pct'])


if __name__ == '__main__':
    sys.exit(main())
