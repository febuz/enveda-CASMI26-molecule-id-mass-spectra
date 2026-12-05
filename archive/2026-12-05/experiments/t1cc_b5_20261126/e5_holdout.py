"""E5 confirmation on HOLDOUT (Claude, 26-11; AUDIT 'Pre-registration: E5 confirmation on HOLDOUT'). No pandas, no CONFIRM-200, no test.
Panels: the production-faithful HOLDOUT panels of the T1-cc run (PCP300, T2 k80, novel-hide truth); B7 emulated; prep as the T2u/H1 suites
(fix_rk, analyze_h2b.prep_panel mode h1_pcp300). Arms, both + 0.15 pop_e1 + M1 (w 0.28):
  H2e = 0.40 z(PROD) + 0.30 z(E_bal) + 0.30 z(E_spec);  E5 = 0.40 z(PROD) + 0.20 z(E_bal) + 0.15 z(E_spec) + 0.10 z(R4_bal) + 0.15 z(R4_spec).
Rule: dLB(E5 - H2e) > 0, 5th percentile of a per-class bootstrap (4,000) > 0, class1 and class2 >= -0.005.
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


def main():
    ap = argparse.ArgumentParser()
    for n in ('rankers', 'h2e', 'h2g', 'engine', 'pop', 'popfull', 'qnp', 'out'):
        ap.add_argument('--'+n, type=Path, required=True)
    ap.add_argument('--panels', type=Path, action='append', required=True); ap.add_argument('--boot', type=int, default=4000); ap.add_argument('--split', default='HOLDOUT')
    a = ap.parse_args(); a.out.mkdir(parents=True, exist_ok=True); t0 = time.monotonic()
    log = lambda **k: print(json.dumps({'t': round(time.monotonic()-t0), **k}, default=float), flush=True)
    from analyze_v3 import with_gid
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
    M = {'P': bundle(a.rankers, 'Rplusfp'), 'B': bundle(a.h2e, 'E_bal'), 'S': bundle(a.h2e, 'E_spec'),
         'R4b': bundle(a.h2g, 'R4_extratrees_bal'), 'R4s': bundle(a.h2g, 'R4_extratrees_spec')}
    assert len(M['R4b'][1]) == 3 and len(M['R4s'][1]) == 3
    raw = with_gid(pl.concat([load(d, [a.split]) for d in a.panels], how='vertical_relaxed')).filter(pl.col('cond') == 'clean')
    df = B.prep_panel(fix_rk(raw, engine), pop, ppop, mode='h1_pcp300')
    t2row = pl.col('t2').fill_null('').cast(pl.String) != ''
    base_c = df.filter(~t2row).select('gid', 'cand_key').unique().with_columns(pl.lit(True).alias('_pic'))
    df = df.join(base_c, left_on=['gid', 'parent_key'], right_on=['gid', 'cand_key'], how='left').with_columns(pl.col('_pic').fill_null(False))
    df = df.filter(~(t2row & pl.col('_pic')))
    for k, (f, ms) in M.items():
        df = df.with_columns(pl.Series('s'+k, np.mean([m.predict(df.select(f).to_numpy().astype(np.float32), num_threads=4) for m in ms], 0)))
    z = lambda c: (pl.col(c)-pl.col(c).mean().over('gid'))/(pl.col(c).std(ddof=0).over('gid')+1e-9)
    p = .15*pl.col('pop_e1')
    df = df.with_columns((.40*z('sP')+.30*z('sB')+.30*z('sS')+p).alias('H2e'),
                         (.40*z('sP')+.20*z('sB')+.15*z('sS')+.10*z('sR4b')+.15*z('sR4s')+p).alias('E5'))
    df = df.with_columns(pl.Series('H2e_M1', add_m1(df, 'H2e', km, .28)), pl.Series('E5_M1', add_m1(df, 'E5', km, .28)))
    A, B_ = rr_of(df, pl.col('H2e_M1')), rr_of(df, pl.col('E5_M1'))
    J = A.rename({'rr': 'h'}).join(B_.rename({'rr': 'e'}), on=['key', 'cls'], how='full', coalesce=True).fill_null(0.)
    byc = {c: J.filter(pl.col('cls') == c).select((pl.col('e')-pl.col('h')).alias('d'))['d'].to_numpy() for c in W}
    rng = np.random.default_rng(20261126)
    bt = np.asarray([sum(W[c]*rng.choice(byc[c], len(byc[c])).mean() for c in W if len(byc[c])) for _ in range(a.boot)])
    dc = {c: (float(byc[c].mean()) if len(byc[c]) else 0.) for c in W}; d = sum(W[c]*dc[c] for c in W)
    PRESENT = [c for c in W if len(byc[c])]
    mrr = {nm: {c: float(t.filter(pl.col('cls') == c)['rr'].mean()) for c in PRESENT} for nm, t in (('H2e_M1', A), ('E5_M1', B_))}
    rep = {'population': {'split': a.split, 'groups': int(df['gid'].n_unique()), 'rows': df.height}, 'mrr': mrr,
           'lb': {nm: sum(W[c]*mrr[nm][c] for c in mrr[nm]) for nm in mrr}, 'classes_present': PRESENT, 'd_lb': d, 'd_class': dc,
           'lo90': float(np.quantile(bt, .05)), 'hi90': float(np.quantile(bt, .95)),
           'changed_queries': int(sum(int((np.abs(byc[c]) > 1e-12).sum()) for c in W)),
           'admit': bool(d > 0 and np.quantile(bt, .05) > 0 and (dc['class1'] >= -.005 or 'class1' not in PRESENT) and dc['class2'] >= -.005),
           'confirm200_opened': False, 'seconds': round(time.monotonic()-t0), 'pandas_imported': sys.modules.get('pandas') is not None}
    (a.out/f'e5_{a.split.lower()}.json').write_text(json.dumps(rep, indent=1, default=float)); log(stage='done', **{k: v for k, v in rep.items() if k != 'mrr'})


if __name__ == '__main__':
    sys.exit(main())
