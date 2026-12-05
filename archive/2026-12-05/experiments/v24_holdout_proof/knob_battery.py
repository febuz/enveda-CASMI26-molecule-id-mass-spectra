"""Scoring-knob battery, screening on the Z5 diagnostic rows (Claude, 26-11; AUDIT 'Pre-registration: scoring-knob battery for V24').
No pandas, DEV only. score = w_P z(sP) + (1-w_P)/2 (z(sB) + z(sS)) + w_pop * pop', pop' = pop_e1 + (1 - delta) on expansion and T2 rows.
Base (delta 1, w_pop 0.15, w_P 0.40) must reproduce zcode's stored h2e exactly. Cross-fit over the two gid-hash halves: each half's configuration
is chosen on the other half (class1 and class2 >= -0.005 there). Reports the cross-fit pick, the best single-knob moves, and the full grid.
Screening only; the decision is the joint HOLDOUT read.
"""
from __future__ import annotations
import argparse, hashlib, itertools, json, sys, time
from pathlib import Path
assert sys.modules.get('pandas') is None
sys.modules['pandas'] = None
import numpy as np
import polars as pl

W = {'class1': .25, 'class2': .20, 'class3': .55}
DELTA = [1.0, 2.0, 3.0, 4.0, 6.0]; WPOP = [0.10, 0.15, 0.20, 0.25, 0.30]; WP = [0.30, 0.40, 0.50]
BASE = (1.0, 0.15, 0.40)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--rows', type=Path, required=True); ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--boot', type=int, default=2000); a = ap.parse_args(); a.out.mkdir(parents=True, exist_ok=True); t0 = time.monotonic()
    df = pl.read_parquet(a.rows, columns=['gid', 'key', 'cls', 'catv', 'label', 't2', 'expansion', 'pop_e1', 'sP', 'sB', 'sS', 'h2e'])
    z = lambda c: (pl.col(c)-pl.col(c).mean().over('gid'))/(pl.col(c).std(ddof=0).over('gid')+1e-9)
    is_t2 = pl.col('t2').cast(pl.String).fill_null('') != ''
    df = df.with_columns(z('sP').alias('zP'), z('sB').alias('zB'), z('sS').alias('zS'), (pl.col('expansion').fill_null(False) | is_t2 | ((pl.col('catv') == 'novel') & pl.col('label'))).alias('_gen'))   # a novel truth only enters by generation: in production it carries the generated flag (panels leave it unflagged)
    half = {g: int(hashlib.sha256(str(g).encode()).hexdigest(), 16) % 2 for g in df['gid'].unique().to_list()}
    df = df.with_columns(pl.col('gid').replace_strict(half, return_dtype=pl.Int8).alias('_half'))
    keys = df.select(['gid', 'key', 'cls', '_half']).unique()

    def rr(cfg):
        d, wp_, wP = cfg
        s = wP*pl.col('zP') + (1-wP)/2*(pl.col('zB')+pl.col('zS')) + wp_*(pl.col('pop_e1') + pl.when(pl.col('_gen')).then(1.0-d).otherwise(0.))
        r = df.with_columns(s.alias('s')).with_columns(pl.col('s').rank('ordinal', descending=True).over('gid').alias('_r'))
        t = r.filter(pl.col('label')).group_by(['gid', 'key', 'cls']).agg(pl.col('_r').min())
        t = keys.join(t, on=['gid', 'key', 'cls'], how='left')
        return t.with_columns(pl.when(pl.col('_r').is_not_null() & (pl.col('_r') <= 25)).then(1.0/pl.col('_r')).otherwise(0.).alias('rr')).drop('_r')

    base = rr(BASE).rename({'rr': 'b'})
    stored = df.with_columns(pl.col('h2e').rank('ordinal', descending=True).over('gid').alias('_r')).filter(pl.col('label')).group_by(['gid', 'key', 'cls']).agg(pl.col('_r').min())
    stored = keys.join(stored, on=['gid', 'key', 'cls'], how='left').with_columns(pl.when(pl.col('_r').is_not_null() & (pl.col('_r') <= 25)).then(1.0/pl.col('_r')).otherwise(0.).alias('st'))
    par = base.join(stored.select(['gid', 'key', 'cls', 'st']), on=['gid', 'key', 'cls'])
    mismatch = int((par['b'] != par['st']).sum())
    rep = {'rows': df.height, 'gids': len(half), 'parity_mismatched_queries': mismatch}
    print(json.dumps({'stage': 'parity', **rep}), flush=True)
    assert mismatch == 0, 'battery base does not reproduce the stored H2e ranking'

    def summ(t, h=None):
        tt = t if h is None else t.filter(pl.col('_half') == h)
        dc = {c: float((tt.filter(pl.col('cls') == c)['x']-tt.filter(pl.col('cls') == c)['b']).mean()) for c in W}
        return {'d_lb': sum(W[c]*dc[c] for c in W), 'd_class': dc}
    grid = {}
    for cfg in itertools.product(DELTA, WPOP, WP):
        t = rr(cfg).rename({'rr': 'x'}).join(base.select(['gid', 'key', 'cls', 'b']), on=['gid', 'key', 'cls'])
        grid[cfg] = {'t': t, 'all': summ(t), 'h0': summ(t, 0), 'h1': summ(t, 1)}
    ok = lambda s: s['d_class']['class1'] >= -.005 and s['d_class']['class2'] >= -.005
    picks = {}
    for h, other in ((0, 1), (1, 0)):
        cands = [c for c in grid if ok(grid[c][f'h{other}'])]
        picks[h] = max(cands, key=lambda c: grid[c][f'h{other}']['d_lb'])
    tt = pl.concat([grid[picks[h]]['t'].filter(pl.col('_half') == h) for h in (0, 1)])
    rng = np.random.default_rng(20261126); byc = {c: (tt.filter(pl.col('cls') == c)['x']-tt.filter(pl.col('cls') == c)['b']).to_numpy() for c in W}
    boots = [sum(W[c]*rng.choice(byc[c], len(byc[c])).mean() for c in W) for _ in range(a.boot)]
    cross = {'picks': {str(h): list(picks[h]) for h in picks}, 'same_pick': picks[0] == picks[1],
             'crossfit_d_lb': sum(W[c]*float(byc[c].mean()) for c in W), 'crossfit_d_class': {c: float(byc[c].mean()) for c in W},
             'lo90': float(np.quantile(boots, .05)), 'hi90': float(np.quantile(boots, .95))}
    singles = {}
    for i, name in enumerate(('delta', 'w_pop', 'w_P')):
        cands = [c for c in grid if all(c[j] == BASE[j] for j in range(3) if j != i) and c != BASE and ok(grid[c]['all'])]
        if cands:
            best = max(cands, key=lambda c: grid[c]['all']['d_lb']); singles[name] = {'cfg': list(best), **grid[best]['all']}
    rep.update(crossfit=cross, best_single=singles,
               grid={f'd{c[0]:g}_wpop{c[1]:g}_wP{c[2]:g}': {k: grid[c][k] for k in ('all', 'h0', 'h1')} for c in grid},
               top10_all=sorted(({'cfg': list(c), **grid[c]['all']} for c in grid if ok(grid[c]['all'])), key=lambda r: -r['d_lb'])[:10],
               seconds=round(time.monotonic()-t0), pandas_imported=sys.modules.get('pandas') is not None)
    (a.out/'knob_battery.json').write_text(json.dumps(rep, indent=1, default=float))
    print(json.dumps({'stage': 'done', 'crossfit': cross, 'best_single': singles}, default=float), flush=True)


if __name__ == '__main__':
    main()
