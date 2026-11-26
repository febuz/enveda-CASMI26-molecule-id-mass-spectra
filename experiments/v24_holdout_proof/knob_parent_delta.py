"""Scoring knob on the Z5 panels (Claude, 26-11; AUDIT 'Pre-registration: parent-prior offset knob'). No pandas, DEV only, no CONFIRM.

Rescores the per-candidate Z5 diagnostic rows (zcode, reports/z5_t2p_20261126/z5_diag_rows.parquet: columns sP, sB, sS, pop_e1, t2,
expansion, label, cls, gid, key, cand_key) under H2e_ens_spec with a changed parent-prior offset:
    score = 0.40 z(sP) + 0.30 z(sB) + 0.30 z(sS) + 0.15 * pop'
    pop' = pop_e1 + (1 - delta_e) for expansion rows that are not T2, pop_e1 + (1 - delta_t) for T2 rows, pop_e1 otherwise
(pop_e1 already carries parent_pop - 1 for expansion/T2 rows, so delta = 1 reproduces the panel exactly).
Arms: 'joint' (delta_e = delta_t = d, the driver's single --parent-prior-delta) and 't2only' (delta_e = 1, delta_t = d; needs a driver change).
Grid d in {1.0 (base), 0.5, 0.0, -0.5, -1.0, 1.5, 2.0}. M1 is not applied here (no kingdom masks in the diag rows); the knob is read as a
delta against the same H2e baseline, which is what M1 adds on top of in production.
Selection: cross-fit over the two Z5 DEV halves (gid hash parity). For each half, pick the d with the best weighted dLB on the OTHER half
subject to class1 and class2 >= -0.005 there; report the out-of-half dLB of the picked d on each half and their mean (honest estimate).
Admission to V24 (pre-registered): cross-fitted dLB >= +0.006 (the DEV equivalent of +0.004 LB at mean transfer), both halves pick the same
d, cross-fitted class1 and class2 >= -0.005, bootstrap lo90 of the cross-fitted dLB > 0.
"""
from __future__ import annotations
import argparse, hashlib, json, sys, time
from pathlib import Path
assert sys.modules.get('pandas') is None
sys.modules['pandas'] = None
import numpy as np
import polars as pl

W = {'class1': .25, 'class2': .20, 'class3': .55}
GRID = [1.0, 0.5, 0.0, -0.5, -1.0, 1.5, 2.0]


def rr_table(df, col):
    d = df.with_columns(pl.col(col).rank('ordinal', descending=True).over('gid').alias('_r'))
    t = d.filter(pl.col('label')).group_by(['gid', 'key', 'cls']).agg(pl.col('_r').min())
    allq = df.select(['gid', 'key', 'cls']).unique()
    t = allq.join(t, on=['gid', 'key', 'cls'], how='left')
    return t.with_columns(pl.when(pl.col('_r').is_not_null() & (pl.col('_r') <= 25)).then(1.0/pl.col('_r')).otherwise(0.).alias('rr'))


def lb(t):
    return sum(W[c]*float(t.filter(pl.col('cls') == c)['rr'].mean()) for c in W if t.filter(pl.col('cls') == c).height)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--rows', type=Path, required=True); ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--boot', type=int, default=2000); a = ap.parse_args(); a.out.mkdir(parents=True, exist_ok=True); t0 = time.monotonic()
    df = pl.read_parquet(a.rows, columns=['gid', 'key', 'cls', 'catv', 'cand_key', 'label', 't2', 'expansion', 'pop_e1', 'sP', 'sB', 'sS', 'h2e'])
    z = lambda c: (pl.col(c)-pl.col(c).mean().over('gid'))/(pl.col(c).std(ddof=0).over('gid')+1e-9)
    is_t2 = pl.col('t2').cast(pl.String).fill_null('') != ''
    nov_truth = (pl.col('catv') == 'novel') & pl.col('label')   # production flags a generated novel truth; the panels do not
    is_t2 = is_t2 | (nov_truth & (pl.col('t2').cast(pl.String).fill_null('') != '')) 
    is_exp = (pl.col('expansion').fill_null(False) | nov_truth) & ~is_t2
    df = df.with_columns((.40*z('sP')+.30*z('sB')+.30*z('sS')).alias('core'), is_t2.alias('_t2'), is_exp.alias('_exp'))
    # parity: delta = 1 must reproduce zcode's stored h2e score up to a per-query constant
    chk = df.with_columns((pl.col('core')+.15*pl.col('pop_e1')).alias('s1'))
    par = float(chk.select(((pl.col('s1')-pl.col('h2e'))-(pl.col('s1')-pl.col('h2e')).mean().over('gid')).abs().max()).item())
    base_t = rr_table(chk, 's1'); base_ref = rr_table(chk, 'h2e')
    rep = {'rows': df.height, 'gids': int(df['gid'].n_unique()), 'parity_max_abs': par, 'lb_base_recomputed': lb(base_t), 'lb_base_stored': lb(base_ref)}
    print(json.dumps({'stage': 'parity', **rep}), flush=True)
    assert par < 1e-4 and abs(rep['lb_base_recomputed']-rep['lb_base_stored']) < 1e-6, 'knob scorer does not reproduce the stored H2e score'
    half = {g: int(hashlib.sha256(str(g).encode()).hexdigest(), 16) % 2 for g in df['gid'].unique().to_list()}
    df = df.with_columns(pl.col('gid').replace_strict(half, return_dtype=pl.Int8).alias('_half'))

    def arm_tab(de, dt):
        pop = pl.col('pop_e1') + pl.when(pl.col('_t2')).then(1.0-dt).when(pl.col('_exp')).then(1.0-de).otherwise(0.)
        return rr_table(df.with_columns((pl.col('core')+.15*pop).alias('s')), 's').join(df.select(['gid', '_half']).unique(), on='gid')

    base = arm_tab(1.0, 1.0).rename({'rr': 'b'})
    res = {}
    for arm in ('joint', 't2only'):
        for d in GRID:
            t = arm_tab(d if arm == 'joint' else 1.0, d).rename({'rr': 'x'}).join(base.select(['gid', 'key', 'cls', 'b']), on=['gid', 'key', 'cls'])
            per = {}
            for h in (0, 1, None):
                tt = t if h is None else t.filter(pl.col('_half') == h)
                dc = {c: float((tt.filter(pl.col('cls') == c)['x']-tt.filter(pl.col('cls') == c)['b']).mean()) for c in W}
                per['all' if h is None else f'h{h}'] = {'d_lb': sum(W[c]*dc[c] for c in W), 'd_class': dc}
            res[f'{arm}|{d}'] = {'table': t, **per}
    summ = {k: {kk: v[kk] for kk in ('all', 'h0', 'h1')} for k, v in res.items()}
    rep['grid'] = summ
    cross = {}
    for arm in ('joint', 't2only'):
        picks = {}
        for h, other in ((0, 1), (1, 0)):
            ok = [d for d in GRID if all(res[f'{arm}|{d}'][f'h{other}']['d_class'][c] >= -.005 for c in ('class1', 'class2'))]
            picks[h] = max(ok, key=lambda d: res[f'{arm}|{d}'][f'h{other}']['d_lb']) if ok else 1.0
        oos = {h: res[f'{arm}|{picks[h]}'][f'h{h}'] for h in (0, 1)}
        ttab = pl.concat([res[f'{arm}|{picks[h]}']['table'].filter(pl.col('_half') == h) for h in (0, 1)])
        rng = np.random.default_rng(20261126); byc = {c: (ttab.filter(pl.col('cls') == c)['x']-ttab.filter(pl.col('cls') == c)['b']).to_numpy() for c in W}
        boots = [sum(W[c]*rng.choice(byc[c], len(byc[c])).mean() for c in W) for _ in range(a.boot)]
        dlb = sum(W[c]*float(byc[c].mean()) for c in W); dcl = {c: float(byc[c].mean()) for c in W}
        admit = bool(picks[0] == picks[1] and dlb >= .006 and min(dcl['class1'], dcl['class2']) >= -.005 and np.quantile(boots, .05) > 0)
        cross[arm] = {'picks': picks, 'out_of_half': oos, 'crossfit_d_lb': dlb, 'crossfit_d_class': dcl,
                      'lo90': float(np.quantile(boots, .05)), 'hi90': float(np.quantile(boots, .95)), 'admit': admit}
        print(json.dumps({'stage': 'crossfit', 'arm': arm, 'picks': picks, 'd_lb': dlb, 'lo90': cross[arm]['lo90'], 'admit': admit}), flush=True)
    rep['crossfit'] = cross; rep['seconds'] = round(time.monotonic()-t0); rep['pandas_imported'] = sys.modules.get('pandas') is not None
    (a.out/'knob_parent_delta.json').write_text(json.dumps(rep, indent=1, default=float)); print(json.dumps({'stage': 'done', 'seconds': rep['seconds']}))


if __name__ == '__main__':
    main()
