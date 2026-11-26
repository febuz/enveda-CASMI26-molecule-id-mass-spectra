"""B7 (zcode, 26-11, AUDIT "B7"; also the exact re-analysis of Z4): T2 with or without the products of exact-mass analogs.

Panels: T2u (Z4) or Z5 (t2p), clean condition, corrected preparation as in Z4 (fix_rk on the raw panel, then
analyze_h2b.prep_panel in mode 't2u').
Arms, each prepared from the same corrected raw panel with its own rows, so the within-group features are recomputed per arm
(in Z4 the noT2 arm kept the within-group statistics of the full panel):
  noT2 : T2 rows out, and a novel truth out when only T2 delivers it
  T2   : all rows
  T2_x : all rows minus the T2 rows whose analog (parent_key) is an exact-mass candidate of the query
Rankers: PROD = z(sP) + .15 pop; H2e_ens_spec = .40 z(sP) + .30 z(sBal) + .30 z(sSpec) + .15 pop.
Paired on a full join over (key, cls); an identity whose truth is missing in an arm counts as 0 there. Weights .25/.20/.55.
Identity bootstrap 2000x, seed 20261126. The B7 rule is evaluated on the panels this job is pointed at and labelled with the
panel set. No pandas. Attribution: zcode (GLM 5.4), 26-11.
"""
from pathlib import Path
import argparse, json, sys, time, importlib.util
assert importlib.util.find_spec('pandas') is None
import numpy as np
import polars as pl
import lightgbm as lgb

W = {'class1': .25, 'class2': .20, 'class3': .55}
SEED = 20261126
ARMS = ('noT2', 'T2', 'T2_x')
RULE = {'d_lb_min': .005, 'class_floor': {'class1': -.008, 'class2': -.010, 'class3': -.0036}, 'class3_keep': .9}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--panels-tag', required=True, help='label of the panel set, e.g. t2u or t2p (goes into the report)')
    for n in ('rankers', 'h2e', 'engine', 'pop', 'popfull', 'out'):
        ap.add_argument('--'+n, type=Path, required=True)
    ap.add_argument('--panels', type=Path, action='append', required=True)
    ap.add_argument('--boot', type=int, default=2000)
    a = ap.parse_args(); a.out.mkdir(parents=True, exist_ok=True); t0 = time.monotonic()
    log = lambda **k: print(json.dumps({'t': round(time.monotonic()-t0), **k}, default=float), flush=True)
    from analyze_v3 import with_gid
    from analyze_v4 import load
    import analyze_h2b as B
    from corrected_panels import fix_rk
    from hx00b_rk_leak import rr_of
    engine = lgb.Booster(model_file=str(a.engine))
    pop = pl.read_csv(a.pop, columns=['inchikey14', 'pop'], schema_overrides={'inchikey14': pl.String, 'pop': pl.Float64}).drop_nulls().group_by('inchikey14').agg(pl.col('pop').max())
    ppop = dict(pl.read_parquet(a.popfull, columns=['std_ik14', 'pop']).group_by('std_ik14').agg(pl.col('pop').max()).iter_rows())

    def bundle(d):
        return json.loads((d/'features.json').read_text()), [lgb.Booster(model_file=str(m)) for m in sorted(d.glob('classmixed_ranker_seed*.txt'))]
    rdir = next(q.parent for q in a.rankers.rglob('features.json') if q.parent.name == 'Rplusfp'); base_feats, prod = bundle(rdir)
    h2e = {n: bundle(next(q.parent for q in a.h2e.rglob('features.json') if q.parent.name == n)) for n in ('E_bal', 'E_spec')}
    raw = with_gid(pl.concat([load(d, ['DEV']) for d in a.panels], how='vertical_relaxed')).filter(pl.col('cond') == 'clean')
    fixed = fix_rk(raw, engine)
    t2row = pl.col('t2').fill_null('').cast(pl.String) != ''
    novel = (pl.col('catv') == 'novel') & pl.col('label')
    base = fixed.filter(~t2row).select('gid', pl.col('cand_key').alias('parent_key')).unique().with_columns(pl.lit(True).alias('_pc'))
    fixed = fixed.join(base, on=['gid', 'parent_key'], how='left').with_columns(pl.col('_pc').fill_null(False))
    rows = {'noT2': fixed.filter(~t2row & ~(novel & (pl.col('truth_src') == 't2'))), 'T2': fixed, 'T2_x': fixed.filter(~(t2row & pl.col('_pc')))}
    rep = {'panels_tag': a.panels_tag, 'population': 'NP DEV panels, clean, corrected novel truth', 'rule_ranker': 'H2e_ens_spec', 'arms': {}, 'rows': {k: int(v.height) for k, v in rows.items()},
           'rule': {**RULE, 'definition': 'B7 (AUDIT): on the Z5 panels, under H2e_ens_spec: dLB(T2_x - noT2) >= +0.005 with lo90 > 0; class floors in weighted terms; class-3 gain of T2_x >= 0.9 x that of T2; (plus a smoke condition outside this job)'}}

    def pr(d, feats, ms):
        return np.mean([m.predict(d.select(feats).to_numpy().astype(np.float32), num_threads=4) for m in ms], 0)
    z = lambda c: (pl.col(c)-pl.col(c).mean().over('gid'))/(pl.col(c).std(ddof=0).over('gid')+1e-9)
    R, Y = {}, {}
    for arm in ARMS:
        d = B.prep_panel(rows[arm], pop, ppop, mode='t2u')
        d = d.with_columns(pl.Series('sP', pr(d, base_feats, prod)), pl.Series('sB', pr(d, *h2e['E_bal'])), pl.Series('sS', pr(d, *h2e['E_spec'])))
        p = .15*pl.col('pop_e1')
        R[arm] = {'PROD': rr_of(d, z('sP')+p), 'H2e_ens_spec': rr_of(d, .40*z('sP')+.30*z('sB')+.30*z('sS')+p)}
        t = d.filter(pl.col('label'))
        Y[arm] = {'class3_delivered_by_t2': int(t.filter(pl.col('catv') == 'novel', pl.col('truth_src') == 't2').group_by('key').len().height)}
        log(stage='arm', arm=arm, rows=d.height, **Y[arm])
    rng = np.random.default_rng(SEED)
    for rk in ('PROD', 'H2e_ens_spec'):
        J = R['noT2'][rk].rename({'rr': 'noT2'})
        for arm in ('T2', 'T2_x'):
            J = J.join(R[arm][rk].rename({'rr': arm}), on=['key', 'cls'], how='full', coalesce=True)
        J = J.fill_null(0.)
        mrr = {c: {arm: float(J.filter(pl.col('cls') == c)[arm].mean()) for arm in ARMS} for c in W}
        byc = {arm: {c: J.filter(pl.col('cls') == c).select((pl.col(arm)-pl.col('noT2')).alias('d'))['d'].to_numpy() for c in W} for arm in ('T2', 'T2_x')}
        for arm in ('T2', 'T2_x'):
            boots = [sum(W[c]*rng.choice(byc[arm][c], len(byc[arm][c])).mean() for c in W if len(byc[arm][c])) for _ in range(a.boot)]
            dcls = {c: float(byc[arm][c].mean()) if len(byc[arm][c]) else 0. for c in W}
            rep['arms'].setdefault(rk, {})[arm] = {'mrr': mrr, 'lb': {x: sum(W[c]*mrr[c][x] for c in W) for x in ARMS}, 'd_lb': sum(W[c]*dcls[c] for c in W), 'd_class': dcls,
                                                   'lo90': float(np.quantile(boots, .10)), 'hi90': float(np.quantile(boots, .90)), 'n': {c: int(len(byc[arm][c])) for c in W}}
            log(stage='result', ranker=rk, arm=arm, d_lb=rep['arms'][rk][arm]['d_lb'], lo90=rep['arms'][rk][arm]['lo90'], d_class=dcls)
    h = rep['arms']['H2e_ens_spec']
    x = h['T2_x']
    rep['rule']['values'] = {'d_lb': x['d_lb'], 'lo90': x['lo90'], 'd_class': x['d_class'], 'class3_keep_ratio': (x['d_class']['class3']/h['T2']['d_class']['class3']) if h['T2']['d_class']['class3'] > 0 else None}
    rep['rule']['panel_conditions_met'] = bool(x['d_lb'] >= RULE['d_lb_min'] and x['lo90'] > 0 and all(x['d_class'][c] >= RULE['class_floor'][c] for c in W)
                                               and (h['T2']['d_class']['class3'] <= 0 or x['d_class']['class3'] >= RULE['class3_keep']*h['T2']['d_class']['class3']))
    rep['rule']['is_b7_panel'] = a.panels_tag == 't2p'
    rep.update(seed=SEED, boot=a.boot, delivered_novel_truths=Y, seconds=round(time.monotonic()-t0), pandas_imported='pandas' in sys.modules)
    (a.out/'b7_t2x_h2e.json').write_text(json.dumps(rep, indent=1, default=float))
    log(stage='done', **{k: v for k, v in rep.items() if k != 'arms'})


if __name__ == '__main__':
    sys.exit(main())
