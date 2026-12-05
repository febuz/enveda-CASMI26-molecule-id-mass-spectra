"""Z4 (zcode, 26-11, AUDIT "Z4"): does T2 (query-conditioned derivatization, --t2-k 80) add value under the production
ranker of V22/V23 (H2e_ens_spec)?
Panels: T2u DEV (p0, p1), clean. Same corrected preparation as h2e_rkfix: fix_rk on the raw panel, then analyze_h2b.prep_panel
in mode 't2u' (novel truth: coconut 0, documentation = parent - 1).
Rankers: the files the V22/V23 notebooks mount. PROD = z(sP) + .15 pop; H2e_ens_spec = .40 z(sP) + .30 z(sBal) + .30 z(sSpec) + .15 pop.
Arms: noT2 = T2 rows removed and a novel truth dropped when only T2 delivered it; T2 = all rows. Paired on a full join
(an identity whose truth exists only in the T2 arm counts as 0 in noT2). Weights .25/.20/.55, identity bootstrap 2000x.
Pre-registered rule (to a commit run): under H2e_ens_spec dLB(T2 - noT2) >= +0.005, lo90 > 0, class1 and class2 >= -0.005.
Exploratory on reused panels; no CONFIRM. No pandas. Attribution: zcode (GLM 5.4), 26-11.
"""
from pathlib import Path
import argparse, json, sys, time, importlib.util
assert importlib.util.find_spec('pandas') is None
import numpy as np
import polars as pl
import lightgbm as lgb

W = {'class1': .25, 'class2': .20, 'class3': .55}
SEED = 20261126


def main():
    ap = argparse.ArgumentParser()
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
    for n, (feats, ms) in h2e.items():
        assert all(f in base_feats or f.startswith('st_') for f in feats), (n, [f for f in feats if f not in base_feats and not f.startswith('st_')])
    raw = with_gid(pl.concat([load(d, ['DEV']) for d in a.panels], how='vertical_relaxed')).filter(pl.col('cond') == 'clean')
    df = B.prep_panel(fix_rk(raw, engine), pop, ppop, mode='t2u')
    t2row = pl.col('t2').fill_null('').cast(pl.String) != ''
    novel = (pl.col('catv') == 'novel') & pl.col('label')
    noT2 = df.filter(~t2row & ~(novel & (pl.col('truth_src') == 't2')))
    log(stage='data', rows_t2=df.height, rows_not2=noT2.height, t2_rows=int(df.filter(t2row).height), groups=int(df['gid'].n_unique()),
        models={k: len(v[1]) for k, v in h2e.items()}, prod=len(prod))

    def pr(d, feats, ms):
        return np.mean([m.predict(d.select(feats).to_numpy().astype(np.float32), num_threads=4) for m in ms], 0)
    z = lambda c: (pl.col(c)-pl.col(c).mean().over('gid'))/(pl.col(c).std(ddof=0).over('gid')+1e-9)

    def arms(d):
        d = d.with_columns(pl.Series('sP', pr(d, base_feats, prod)), pl.Series('sB', pr(d, *h2e['E_bal'])), pl.Series('sS', pr(d, *h2e['E_spec'])))
        p = .15*pl.col('pop_e1')
        return {'PROD': rr_of(d, z('sP')+p), 'H2e_ens_spec': rr_of(d, .40*z('sP')+.30*z('sB')+.30*z('sS')+p)}
    A, A0 = arms(df), arms(noT2)
    rng = np.random.default_rng(SEED)
    rep = {'population': 'T2u DEV panels, clean, corrected novel truth (reused; exploratory)', 'rule_ranker': 'H2e_ens_spec', 'arms': {}}
    for k in A:
        J = A0[k].rename({'rr': 'noT2'}).join(A[k].rename({'rr': 'T2'}), on=['key', 'cls'], how='full', coalesce=True).fill_null(0.)
        mrr = {c: {arm: float(J.filter(pl.col('cls') == c)[arm].mean()) for arm in ('noT2', 'T2')} for c in W}
        byc = {c: J.filter(pl.col('cls') == c).select((pl.col('T2')-pl.col('noT2')).alias('d'))['d'].to_numpy() for c in W}
        boots = [sum(W[c]*rng.choice(byc[c], len(byc[c])).mean() for c in W if len(byc[c])) for _ in range(a.boot)]
        dcls = {c: float(byc[c].mean()) if len(byc[c]) else 0. for c in W}; d = sum(W[c]*dcls[c] for c in W)
        rep['arms'][k] = {'mrr': mrr, 'lb': {arm: sum(W[c]*mrr[c][arm] for c in W) for arm in ('noT2', 'T2')}, 'd_lb': d, 'd_class': dcls,
                          'lo90': float(np.quantile(boots, .10)), 'hi90': float(np.quantile(boots, .90)), 'n': {c: int(len(byc[c])) for c in W}}
        log(stage='arm', ranker=k, d_lb=d, lo90=rep['arms'][k]['lo90'], d_class=dcls)
    # coverage: novel truths by delivery route, and top-25 hits among those delivered only by T2
    nt = df.filter(novel).group_by('key').agg(pl.col('truth_src').first())
    src = dict(nt.group_by('truth_src').len().iter_rows())
    only = set(nt.filter(pl.col('truth_src') == 't2')['key'].to_list())
    hit = {k: {'t2_only_truths': len(only), 'in_top25_T2_arm': int(R.filter(pl.col('key').is_in(list(only)) & (pl.col('rr') > 0)).height),
               'in_top25_noT2_arm': int(R0.filter(pl.col('key').is_in(list(only)) & (pl.col('rr') > 0)).height)} for k, (R, R0) in {'PROD': (A['PROD'], A0['PROD']), 'H2e_ens_spec': (A['H2e_ens_spec'], A0['H2e_ens_spec'])}.items()}
    rep['coverage'] = {'novel_truths': nt.height, 'by_route': {str(k): v for k, v in src.items()}, 'top25_hits': hit}
    h = rep['arms']['H2e_ens_spec']
    rep['rule'] = {'d_lb': h['d_lb'], 'lo90': h['lo90'], 'd_class_class1': h['d_class']['class1'], 'd_class_class2': h['d_class']['class2'],
                   'proceed': bool(h['d_lb'] >= .005 and h['lo90'] > 0 and h['d_class']['class1'] >= -.005 and h['d_class']['class2'] >= -.005),
                   'definition': 'H2e_ens_spec: dLB(T2-noT2) >= +0.005, lo90 > 0, class1 and class2 >= -0.005 (AUDIT Z4)'}
    rep.update(seed=SEED, boot=a.boot, seconds=round(time.monotonic()-t0), pandas_imported='pandas' in sys.modules)
    (a.out/'z4_t2_h2e.json').write_text(json.dumps(rep, indent=1, default=float)); log(stage='done', **{k: v for k, v in rep.items() if k != 'arms'})
    log(stage='arms', **{k: {'d_lb': v['d_lb'], 'lo90': v['lo90'], 'd_class': v['d_class']} for k, v in rep['arms'].items()})


if __name__ == '__main__':
    sys.exit(main())
