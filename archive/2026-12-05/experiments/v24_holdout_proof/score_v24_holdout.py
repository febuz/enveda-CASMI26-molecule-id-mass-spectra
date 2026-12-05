"""V24 HOLDOUT proof scorer (Claude, 26-11; AUDIT 'Plan: independent HOLDOUT proof'). No pandas, no CONFIRM-200, no hidden test.

Arms on the same panels, paired per query:
  V23a_eq = H2e_ens_spec (0.40 PROD + 0.30 E_bal + 0.30 E_spec, z within query) + 0.15 pop_e1 + M1 (w = 0.28), on the panel WITHOUT T2 rows
            (and without novel truths delivered only by T2) - the production candidate set of V23a (catalogue + expansion + PCP300).
  V24_eq  = the same scoring on the full panel, T2 rows included (A3 left out: conservative).
Preparation: analyze_h2b.prep_panel(fix_rk(panel), mode='h1_pcp300'). That mode keeps PubChem rows with pc_rank2 in 1..300 and gives
expansion and T2 rows (and novel truths not from PubChem) the parent prior minus 1, exactly as the T2u and H1 suites did.

--validate: reproduce the multi-suite baselines on the existing panels before anything else is read (H2e: T2u 0.343617, H1 0.464620;
with M1 w=0.28: T2u 0.346738, H1 0.469093; m1h_multisuite_report.json). A mismatch above 1e-4 aborts.
"""
from __future__ import annotations
import argparse, json, math, sys, time
from collections import defaultdict
from pathlib import Path
assert sys.modules.get('pandas') is None
sys.modules['pandas'] = None
import lightgbm as lgb
import numpy as np
import polars as pl

W = {'class1': .25, 'class2': .20, 'class3': .55}
SEED = 20261126
EXPECT = {('T2u', 'H2e'): 0.343617, ('H1', 'H2e'): 0.464620, ('T2u', 'H2e_M1w28'): 0.346738, ('H1', 'H2e_M1w28'): 0.469093}


def add_m1(df, score, km, w):   # identical to h2g_blend_eval.add_m1 / the driver's M1 arithmetic
    sc = df[score].to_numpy().astype(np.float64); gids = df['gid'].to_list(); cks = df['cand_key'].to_list(); by = defaultdict(list)
    for i, g in enumerate(gids):
        by[g].append(i)
    out = sc.copy()
    for _, idx in by.items():
        order = sorted(idx, key=lambda i: (-sc[i], cks[i])); q = np.zeros(4)
        for rk, i in enumerate(order[:15], 1):
            m = km.get(cks[i], 0) & 15
            if m:
                for b in range(4):
                    if m & (1 << b):
                        q[b] += 1/math.log2(rk+1)
        if q.sum() > 0:
            q /= q.sum()
        for i in order[:150]:
            m = km.get(cks[i], 0); k4 = m & 15
            if k4:
                cv = np.array([1. if k4 & (1 << b) else 0. for b in range(4)]); cv /= max(cv.sum(), 1.)
                if q.sum() > 0:
                    r1, c1 = float(np.clip(2*float(q@cv)-.35, -1, 1)), (.75 if m & (32 | 64) else .50)
                else:
                    r1, c1 = .25, .40
                out[i] += w*r1*c1
    return out


def main():
    ap = argparse.ArgumentParser()
    for n in ('rankers', 'h2e', 'engine', 'pop', 'popfull', 'qnp', 'out'):
        ap.add_argument('--'+n, type=Path, required=True)
    ap.add_argument('--panels', type=Path, action='append', default=[]); ap.add_argument('--split', default='HOLDOUT')
    ap.add_argument('--t2u', type=Path, action='append', default=[]); ap.add_argument('--h1', type=Path, action='append', default=[])
    ap.add_argument('--validate', action='store_true'); ap.add_argument('--knob-delta', default=''); ap.add_argument('--boot', type=int, default=4000); ap.add_argument('--tag', default='default')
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
    meta = next(a.qnp.rglob('meta.parquet')); km_arr = np.load(meta.parent/'kingdom_mask.npy').astype(np.uint8)
    km = {k: int(v) for k, v in zip(pl.read_parquet(meta, columns=['ik14'])['ik14'].to_list(), km_arr.tolist()) if int(v) & 15}

    def bundle(d):
        return json.loads((d/'features.json').read_text()), [lgb.Booster(model_file=str(m)) for m in sorted(d.glob('classmixed_ranker_seed*.txt'))]
    fP, mP = bundle(next(q.parent for q in a.rankers.rglob('features.json') if q.parent.name == 'Rplusfp'))
    fB, mB = bundle(next(q.parent for q in a.h2e.rglob('features.json') if q.parent.name == 'E_bal'))
    fS, mS = bundle(next(q.parent for q in a.h2e.rglob('features.json') if q.parent.name == 'E_spec'))
    pr = lambda d, f, ms: np.mean([m.predict(d.select(f).to_numpy().astype(np.float32), num_threads=4) for m in ms], 0)
    z = lambda c: (pl.col(c)-pl.col(c).mean().over('gid'))/(pl.col(c).std(ddof=0).over('gid')+1e-9)

    DUMP = {}

    def score(d, name=None):
        d = d.with_columns(pl.Series('sP', pr(d, fP, mP)), pl.Series('sB', pr(d, fB, mB)), pl.Series('sS', pr(d, fS, mS)))
        d = d.with_columns((.40*z('sP')+.30*z('sB')+.30*z('sS')+.15*pl.col('pop_e1')).alias('H2e'))
        d = d.with_columns(pl.Series('H2e_M1w28', add_m1(d, 'H2e', km, .28)))
        if name is not None:   # scored per-candidate rows, so any knob can be rescored later without the harness
            keep = [c for c in ('gid', 'key', 'cls', 'catv', 'cand_key', 'label', 't2', 'expansion', 'parent_key', 'truth_src', 'pop_e1', 'parent_pop',
                                'sP', 'sB', 'sS', 'H2e', 'H2e_M1w28', 'mass_error_ppm', 'dmax', 'dmargin', 'analog', 'library', 'fp_mlp', 'fp_tf', 'fp_ens',
                                'pubchem', 'pc_pop', 'coconut', 'rk', 'fusion') if c in d.columns]
            DUMP[name] = d.select(keep)
        return {'H2e': rr_of(d, pl.col('H2e')), 'H2e_M1w28': rr_of(d, pl.col('H2e_M1w28'))}

    def lb(t):
        return sum(W[c]*float(t.filter(pl.col('cls') == c)['rr'].mean()) for c in W if t.filter(pl.col('cls') == c).height)

    def prep(dirs, split, mode):
        raw = with_gid(pl.concat([load(d, [split]) for d in dirs], how='vertical_relaxed')).filter(pl.col('cond') == 'clean')
        return B.prep_panel(fix_rk(raw, engine), pop, ppop, mode=mode)

    rep = {'confirm200_opened': False, 'hidden_test_opened': False, 'tag': a.tag}
    if a.validate:
        got = {}
        for suite, dirs, mode in (('T2u', a.t2u, 't2u'), ('H1', a.h1, 'h1_pcp300')):
            for m_ in ('t2u', 'h1_pcp300') if suite == 'T2u' else ('h1_pcp300',):
                try:
                    tabs = score(prep(dirs, 'DEV', m_))
                except Exception as e:   # T2u panels may lack the PubChem columns the h1 mode filters on
                    got[f'{suite}|{m_}|error'] = str(e)[:160]; continue
                for arm, t in tabs.items():
                    got[f'{suite}|{m_}|{arm}'] = lb(t)
        rep['validation'] = got
        req = [(f'T2u|t2u|{arm}', EXPECT[('T2u', arm)]) for arm in ('H2e', 'H2e_M1w28')] + [(f'H1|h1_pcp300|{arm}', EXPECT[('H1', arm)]) for arm in ('H2e', 'H2e_M1w28')]
        req += [(f'T2u|h1_pcp300|{arm}', EXPECT[('T2u', arm)]) for arm in ('H2e', 'H2e_M1w28') if f'T2u|h1_pcp300|{arm}' in got]
        ok = all(k in got and abs(got[k]-v) < 1e-4 for k, v in req)
        rep['h1_mode_reproduces_t2u'] = all(f'T2u|h1_pcp300|{arm}' in got for arm in ('H2e', 'H2e_M1w28'))
        rep['validation_ok'] = ok; log(stage='validation', ok=ok, **got)
        (a.out/f'v24_holdout_{a.tag}.json').write_text(json.dumps(rep, indent=1, default=float))
        assert ok, 'scorer does not reproduce the multi-suite baselines'
        if not a.panels:
            return
    df = prep(a.panels, a.split, 'h1_pcp300')
    t2row = pl.col('t2').fill_null('').cast(pl.String) != ''
    novel = (pl.col('catv') == 'novel') & pl.col('label')
    no_t2 = df.filter(~t2row & ~(novel & (pl.col('truth_src') == 't2')))
    keys = sorted(set(df['key'].to_list())); rep['population'] = {'split': a.split, 'identities': len(keys), 'groups': int(df['gid'].n_unique()),
        'rows_full': df.height, 'rows_noT2': no_t2.height, 't2_rows': int(df.filter(t2row).height)}
    log(stage='data', **rep['population'])
    # B7 emulation (zcode dump_t2_diag): drop T2 rows whose analog (parent_key) is itself a non-T2 candidate of the same query
    base_c = df.filter(~t2row).select('gid', 'cand_key').unique().with_columns(pl.lit(True).alias('_pic'))
    df = df.join(base_c, left_on=['gid', 'parent_key'], right_on=['gid', 'cand_key'], how='left').with_columns(pl.col('_pic').fill_null(False))
    t2x = df.filter(~(t2row & pl.col('_pic')))
    rep['population']['t2_rows_dropped_by_b7'] = int(df.filter(t2row & pl.col('_pic')).height)
    VARS = {'V24_eq': df, 'V24x_eq': t2x}
    is_exp_any = pl.col('expansion').fill_null(False) | t2row | ((pl.col('catv') == 'novel') & pl.col('label'))   # novel truth is generated in production
    for kd in [float(x) for x in (a.knob_delta or '').split(',') if x.strip()]:   # AUDIT 'HOLDOUT test of the expansion/T2 prior penalty'
        VARS[f'V24x_d{kd:g}'] = t2x.with_columns(pl.when(is_exp_any).then(pl.col('pop_e1')+(1.0-kd)).otherwise(pl.col('pop_e1')).alias('pop_e1'))
    A0 = score(no_t2, 'noT2'); rng = np.random.default_rng(SEED); rep['arms'] = {}
    ALL = {vn: score(vd, vn if vn in ('V24_eq', 'V24x_eq') else None) for vn, vd in VARS.items()}
    for nm, fr in DUMP.items():
        fr.write_parquet(a.out/f'rows_{a.tag}_{nm}.parquet')
    log(stage='rows_dumped', frames={nm: fr.height for nm, fr in DUMP.items()})
    A = {f'{arm}|{vn}': ALL[vn][arm] for vn in ALL for arm in ALL[vn]}
    A0 = {f'{arm}|{vn}': A0[arm] for vn in ALL for arm in A0}
    for arm in A:
        J = A0[arm].rename({'rr': 'V23a_eq'}).join(A[arm].rename({'rr': 'V24_eq'}), on=['key', 'cls'], how='full', coalesce=True).fill_null(0.)
        mrr = {c: {x: float(J.filter(pl.col('cls') == c)[x].mean()) for x in ('V23a_eq', 'V24_eq')} for c in W}
        byc = {c: J.filter(pl.col('cls') == c).select((pl.col('V24_eq')-pl.col('V23a_eq')).alias('d'))['d'].to_numpy() for c in W}
        boots = np.asarray([sum(W[c]*rng.choice(byc[c], len(byc[c])).mean() for c in W if len(byc[c])) for _ in range(a.boot)])
        dcls = {c: float(byc[c].mean()) if len(byc[c]) else 0. for c in W}; d = sum(W[c]*dcls[c] for c in W)
        rep['arms'][arm] = {'mrr': mrr, 'lb': {x: sum(W[c]*mrr[c][x] for c in W) for x in ('V23a_eq', 'V24_eq')}, 'd_lb': d, 'd_class': dcls,
                            'lo90': float(np.quantile(boots, .05)), 'hi90': float(np.quantile(boots, .95)), 'n': {c: int(len(byc[c])) for c in W},
                            'changed_queries': int(sum(int((np.abs(byc[c]) > 1e-12).sum()) for c in W))}
        log(stage='arm', arm=arm, d_lb=d, lo90=rep['arms'][arm]['lo90'], d_class=dcls)
    rep['knob_vs_V24x'] = {}
    for arm in ('H2e', 'H2e_M1w28'):
        for vn in [v for v in VARS if v.startswith('V24x_d')]:
            J = ALL['V24x_eq'][arm].rename({'rr': 'b'}).join(ALL[vn][arm].rename({'rr': 'x'}), on=['key', 'cls'], how='full', coalesce=True).fill_null(0.)
            byc = {c: J.filter(pl.col('cls') == c).select((pl.col('x')-pl.col('b')).alias('d'))['d'].to_numpy() for c in W}
            bt = np.asarray([sum(W[c]*rng.choice(byc[c], len(byc[c])).mean() for c in W if len(byc[c])) for _ in range(a.boot)])
            dc = {c: float(byc[c].mean()) if len(byc[c]) else 0. for c in W}
            rep['knob_vs_V24x'][f'{arm}|{vn}'] = {'d_lb': sum(W[c]*dc[c] for c in W), 'd_class': dc, 'lo90': float(np.quantile(bt, .05)), 'hi90': float(np.quantile(bt, .95))}
            log(stage='knob', arm=arm, variant=vn, **rep['knob_vs_V24x'][f'{arm}|{vn}'])
    rep['seconds'] = round(time.monotonic()-t0); rep['pandas_imported'] = sys.modules.get('pandas') is not None
    (a.out/f'v24_holdout_{a.tag}.json').write_text(json.dumps(rep, indent=1, default=float)); log(stage='done')


if __name__ == '__main__':
    sys.exit(main())
