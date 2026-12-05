"""Class-gated router H2e/H2h (Claude, 26-11; AUDIT 'Pre-registration: class-gated router H2e/H2h'). No pandas, no CONFIRM-200.
Per query: use H2e if its top-1 is a catalogue row (not expansion, not T2, not PubChem; a novel label row counts as non-catalogue - the panel
flag fix) with z-margin over its top-2 >= theta, else use H2h. Both + 0.15 pop + M1 (w 0.28). theta chosen by cross-fit on DEV halves
(class1/class2 >= -0.005 there); one read on FRESHDEV (classes 2+3, LB weights) decides; HOLDOUT reported.
"""
from __future__ import annotations
import argparse, hashlib, json, sys, time
from pathlib import Path
assert sys.modules.get('pandas') is None
sys.modules['pandas'] = None
import lightgbm as lgb
import numpy as np
import polars as pl

W = {'class1': .25, 'class2': .20, 'class3': .55}
THETAS = [0.0, 0.25, 0.5, 1.0, 2.0]


def main():
    ap = argparse.ArgumentParser()
    for n in ('rankers', 'h2e', 'h2h', 'engine', 'pop', 'popfull', 'qnp', 'out'):
        ap.add_argument('--'+n, type=Path, required=True)
    for n in ('dev', 'holdout', 'freshdev'):
        ap.add_argument('--'+n, type=Path, action='append', required=True)
    ap.add_argument('--boot', type=int, default=4000)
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
    fP, mP = bundle(a.rankers, 'Rplusfp'); fB, mB = bundle(a.h2e, 'E_bal'); fS, mS = bundle(a.h2e, 'E_spec')
    gB, nB = bundle(a.h2h, 'E_bal'); gS, nS = bundle(a.h2h, 'E_spec')
    pr = lambda d, f, ms: np.mean([m.predict(d.select(f).to_numpy().astype(np.float32), num_threads=4) for m in ms], 0)
    z = lambda c: (pl.col(c)-pl.col(c).mean().over('gid'))/(pl.col(c).std(ddof=0).over('gid')+1e-9)

    def prep(dirs, split):
        raw = with_gid(pl.concat([load(d, [split]) for d in dirs], how='vertical_relaxed')).filter(pl.col('cond') == 'clean')
        df = B.prep_panel(fix_rk(raw, engine), pop, ppop, mode='h1_pcp300')
        t2row = pl.col('t2').fill_null('').cast(pl.String) != ''
        base_c = df.filter(~t2row).select('gid', 'cand_key').unique().with_columns(pl.lit(True).alias('_pic'))
        df = df.join(base_c, left_on=['gid', 'parent_key'], right_on=['gid', 'cand_key'], how='left').with_columns(pl.col('_pic').fill_null(False))
        df = df.filter(~(t2row & pl.col('_pic')))
        noncat = pl.col('expansion').fill_null(False) | t2row | pl.col('pubchem').fill_null(False) | ((pl.col('catv') == 'novel') & pl.col('label'))
        df = df.with_columns((~noncat).alias('_cat'))
        df = df.with_columns(pl.Series('sP', pr(df, fP, mP)), pl.Series('sB', pr(df, fB, mB)), pl.Series('sS', pr(df, fS, mS)),
                             pl.Series('hB', pr(df, gB, nB)), pl.Series('hS', pr(df, gS, nS)))
        p = .15*pl.col('pop_e1')
        df = df.with_columns((.40*z('sP')+.30*z('sB')+.30*z('sS')+p).alias('H2e'), (.40*z('sP')+.30*z('hB')+.30*z('hS')+p).alias('H2h'))
        df = df.with_columns(pl.Series('H2e_M1', add_m1(df, 'H2e', km, .28)), pl.Series('H2h_M1', add_m1(df, 'H2h', km, .28)))
        # router signal per query from H2e: top-1 catalogue flag and z-margin top1-top2
        r = df.with_columns(((pl.col('H2e_M1')-pl.col('H2e_M1').mean().over('gid'))/(pl.col('H2e_M1').std(ddof=0).over('gid')+1e-9)).alias('_z'))
        r = r.sort(['gid', '_z', 'cand_key'], descending=[False, True, False])
        g = r.group_by('gid', maintain_order=True).agg(pl.col('_cat').first().alias('top_cat'), (pl.col('_z').first()-pl.col('_z').slice(1, 1).first()).fill_null(99.).alias('margin'))
        half = {x: int(hashlib.sha256(str(x).encode()).hexdigest(), 16) % 2 for x in g['gid'].to_list()}
        return df.join(g, on='gid').with_columns(pl.col('gid').replace_strict(half, return_dtype=pl.Int8).alias('_half'))

    def routed(df, th):
        use_e = pl.col('top_cat') & (pl.col('margin') >= th)
        return df.with_columns(pl.when(use_e).then(pl.col('H2e_M1')).otherwise(pl.col('H2h_M1')).alias('R'))

    def cmp(df, col, half=None):
        d = df if half is None else df.filter(pl.col('_half') == half)
        A, X = rr_of(d, pl.col('H2e_M1')), rr_of(d, pl.col(col))
        J = A.rename({'rr': 'e'}).join(X.rename({'rr': 'x'}), on=['key', 'cls'], how='full', coalesce=True).fill_null(0.)
        byc = {c: J.filter(pl.col('cls') == c).select((pl.col('x')-pl.col('e')).alias('d'))['d'].to_numpy() for c in W}
        dc = {c: (float(byc[c].mean()) if len(byc[c]) else 0.) for c in W}
        return {'d_lb': sum(W[c]*dc[c] for c in W), 'd_class': dc, 'byc': byc}
    ok = lambda s: s['d_class']['class1'] >= -.005 and s['d_class']['class2'] >= -.005
    D = prep(a.dev, 'DEV'); log(stage='dev_ready', gids=int(D['gid'].n_unique()))
    grid = {th: {h: cmp(routed(D, th), 'R', h) for h in (0, 1)} for th in THETAS}
    picks = {}
    for h, other in ((0, 1), (1, 0)):
        c = [th for th in THETAS if ok(grid[th][other])]
        picks[h] = max(c, key=lambda th: grid[th][other]['d_lb']) if c else None
    full = {th: cmp(routed(D, th), 'R') for th in THETAS}
    full_ok = [th for th in THETAS if ok(full[th])]
    chosen = picks[0] if picks[0] == picks[1] and picks[0] is not None else (max(full_ok, key=lambda th: full[th]['d_lb']) if full_ok else None)
    rep = {'dev': {'grid': {str(th): {k: full[th][k] for k in ('d_lb', 'd_class')} for th in THETAS}, 'picks': {str(h): picks[h] for h in picks},
                   'crossfit_d_lb': float(np.mean([grid[picks[h]][h]['d_lb'] for h in (0, 1) if picks[h] is not None])) if any(picks.values()) else None,
                   'chosen_theta': chosen, 'h2h_alone': {k: cmp(D, 'H2h_M1')[k] for k in ('d_lb', 'd_class')}}}
    log(stage='dev', **{k: v for k, v in rep['dev'].items() if k != 'grid'})
    rng = np.random.default_rng(20261126)
    for nm, dirs, split in (('FRESHDEV', a.freshdev, 'FRESHDEV'), ('HOLDOUT', a.holdout, 'HOLDOUT')):
        if chosen is None:
            break
        X = prep(dirs, split); res = cmp(routed(X, chosen), 'R'); byc = res['byc']
        bt = np.asarray([sum(W[c]*rng.choice(byc[c], len(byc[c])).mean() for c in W if len(byc[c])) for _ in range(a.boot)])
        g = X.select(['gid', 'top_cat', 'margin']).unique()
        rep[nm] = {'theta': chosen, 'd_lb': res['d_lb'], 'd_class': res['d_class'], 'lo90': float(np.quantile(bt, .05)), 'hi90': float(np.quantile(bt, .95)),
                   'routed_to_h2h_share': float((~(g['top_cat'] & (g['margin'] >= chosen))).mean()),
                   'h2h_alone': {k: cmp(X, 'H2h_M1')[k] for k in ('d_lb', 'd_class')}}
        log(stage='read', split=nm, **rep[nm])
    f = rep.get('FRESHDEV')
    rep['admit'] = bool(f and f['d_lb'] >= .005 and f['lo90'] > 0 and f['d_class']['class2'] >= -.005)
    rep['seconds'] = round(time.monotonic()-t0); rep['pandas_imported'] = sys.modules.get('pandas') is not None; rep['confirm200_opened'] = False
    (a.out/'h2h_router_report.json').write_text(json.dumps(rep, indent=1, default=float)); log(stage='done', admit=rep['admit'])


if __name__ == '__main__':
    sys.exit(main())
