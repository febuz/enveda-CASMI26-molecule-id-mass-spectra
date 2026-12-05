"""T1-cc B5 analysis (Claude, 26-11; AUDIT 'T1-cc B5 test' + 'panels' amendment). No pandas, no CONFIRM-200, no hidden test.

Base = V24x_eq: H2e_ens_spec + 0.15 pop + M1 (w 0.28) on the production-faithful panels with T2 and the B7 emulation (drop T2 rows whose analog
is a non-T2 candidate of the query). Arm: base + w * z_q(S), S in {S_cc (decision score), S_raw (reported)}, z within the query over the
candidates that carry a T1 score; unscored candidates unchanged. w in {0.05, 0.1, 0.2, 0.3, 0.5}.
DEV: cross-fit over the gid-hash halves (each half's w chosen on the other, class1/class2 >= -0.005 there); report both halves' picks.
HOLDOUT (decision): the DEV-chosen w (both halves must agree, else the w with the best full-DEV dLB subject to the class floors);
admit if dLB >= +0.005, the 5th percentile of a per-class bootstrap (4,000) > 0, class1 and class2 >= -0.005. Train/val gap reported.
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
WS = [0.05, 0.1, 0.2, 0.3, 0.5]


def main():
    ap = argparse.ArgumentParser()
    for n in ('rankers', 'h2e', 'engine', 'pop', 'popfull', 'qnp', 'scores'):
        ap.add_argument('--'+n, type=Path, default=None)
    ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--dev', type=Path, action='append', default=[]); ap.add_argument('--holdout', type=Path, action='append', default=[])
    ap.add_argument('--dump-split', default=None, help='prepare one split (DEV or HOLDOUT) from --dev/--holdout panels and write rows_<split>.parquet, then stop')
    ap.add_argument('--rows', type=Path, action='append', default=[], help='analysis from prepared rows files (rows_DEV.parquet, rows_HOLDOUT.parquet)')
    ap.add_argument('--boot', type=int, default=4000)
    a = ap.parse_args(); a.out.mkdir(parents=True, exist_ok=True); t0 = time.monotonic()
    log = lambda **k: print(json.dumps({'t': round(time.monotonic()-t0), **k}, default=float), flush=True)
    KEEP = ['gid', 'key', 'cls', 'label', '_half', 'base', 's_raw', 's_cc', 'z_s_raw', 'z_s_cc']
    if a.rows:
        R = {pl.read_parquet(f).get_column('split')[0]: pl.read_parquet(f) for f in a.rows}
        return analyze(a, R['DEV'], R['HOLDOUT'], log, t0)
    from analyze_v3 import with_gid
    from analyze_v4 import load
    import analyze_h2b as B
    from corrected_panels import fix_rk
    from score_v24_holdout import add_m1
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
    T = pl.read_parquet(next(a.scores.rglob('t1cc_scores.parquet')))

    def prep(dirs, split):
        raw = with_gid(pl.concat([load(d, [split]) for d in dirs], how='vertical_relaxed')).filter(pl.col('cond') == 'clean')
        df = B.prep_panel(fix_rk(raw, engine), pop, ppop, mode='h1_pcp300')
        t2row = pl.col('t2').fill_null('').cast(pl.String) != ''
        base_c = df.filter(~t2row).select('gid', 'cand_key').unique().with_columns(pl.lit(True).alias('_pic'))
        df = df.join(base_c, left_on=['gid', 'parent_key'], right_on=['gid', 'cand_key'], how='left').with_columns(pl.col('_pic').fill_null(False))
        df = df.filter(~(t2row & pl.col('_pic')))   # B7 emulation (T2_x)
        df = df.with_columns(pl.Series('sP', pr(df, fP, mP)), pl.Series('sB', pr(df, fB, mB)), pl.Series('sS', pr(df, fS, mS)))
        df = df.with_columns((.40*z('sP')+.30*z('sB')+.30*z('sS')+.15*pl.col('pop_e1')).alias('H2e'))
        df = df.with_columns(pl.Series('base', add_m1(df, 'H2e', km, .28)))
        df = df.join(T.select(['mid', 'cand_key', 's_raw', 's_cc']), on=['mid', 'cand_key'], how='left')
        for c in ('s_raw', 's_cc'):
            has = pl.col(c).is_not_null()
            mu = pl.col(c).mean().over('gid'); sd = pl.col(c).std(ddof=0).over('gid')
            df = df.with_columns(pl.when(has).then((pl.col(c)-mu)/(sd+1e-9)).otherwise(0.).fill_nan(0.).alias(f'z_{c}'))
        half = {g: int(hashlib.sha256(str(g).encode()).hexdigest(), 16) % 2 for g in df['gid'].unique().to_list()}
        return df.with_columns(pl.col('gid').replace_strict(half, return_dtype=pl.Int8).alias('_half'))

    if a.dump_split:
        dirs = a.dev if a.dump_split == 'DEV' else a.holdout
        d = prep(dirs, a.dump_split).with_columns(pl.lit(a.dump_split).alias('split'))
        d.select(KEEP + ['split']).write_parquet(a.out/f'rows_{a.dump_split}.parquet')
        log(stage='dumped', split=a.dump_split, rows=d.height, gids=int(d['gid'].n_unique()), with_s_cc=int(d['s_cc'].is_not_null().sum()),
            truth_with_s_cc=int(d.filter(pl.col('label'))['s_cc'].is_not_null().sum()), truths=int(d['label'].sum()))
        return
    return analyze(a, prep(a.dev, 'DEV'), prep(a.holdout, 'HOLDOUT'), log, t0)


def analyze(a, D, H, log, t0):
    def rr(df, col):
        r = df.with_columns(pl.col(col).rank('ordinal', descending=True).over('gid').alias('_r'))
        t = r.filter(pl.col('label')).group_by(['gid', 'key', 'cls', '_half']).agg(pl.col('_r').min())
        t = df.select(['gid', 'key', 'cls', '_half']).unique().join(t, on=['gid', 'key', 'cls', '_half'], how='left')
        return t.with_columns(pl.when(pl.col('_r').is_not_null() & (pl.col('_r') <= 25)).then(1.0/pl.col('_r')).otherwise(0.).alias('rr')).drop('_r')

    def cmp(df, col, h=None):
        b = rr(df, 'base').rename({'rr': 'b'}); x = rr(df, col).rename({'rr': 'x'}).join(b, on=['gid', 'key', 'cls', '_half'])
        if h is not None:
            x = x.filter(pl.col('_half') == h)
        dc = {c: float((x.filter(pl.col('cls') == c)['x']-x.filter(pl.col('cls') == c)['b']).mean()) for c in W}
        return {'d_lb': sum(W[c]*dc[c] for c in W), 'd_class': dc, 'tab': x}
    ok = lambda s: s['d_class']['class1'] >= -.005 and s['d_class']['class2'] >= -.005
    rep = {'confirm200_opened': False, 'hidden_test_opened': False}
    rep['coverage'] = {nm: {'rows': d.height, 'gids': int(d['gid'].n_unique()), 'rows_with_s_cc': int(d['s_cc'].is_not_null().sum()),
                            'truth_rows_with_s_cc': int(d.filter(pl.col('label'))['s_cc'].is_not_null().sum()), 'truth_rows': int(d['label'].sum())} for nm, d in (('DEV', D), ('HOLDOUT', H))}
    log(stage='coverage', **rep['coverage'])
    rep['dev'] = {}; rep['holdout'] = {}
    for sc in ('s_cc', 's_raw'):
        for w in WS:
            D = D.with_columns((pl.col('base')+w*pl.col(f'z_{sc}')).alias(f'a_{sc}_{w}')); H = H.with_columns((pl.col('base')+w*pl.col(f'z_{sc}')).alias(f'a_{sc}_{w}'))
        g = {w: {h: cmp(D, f'a_{sc}_{w}', h) for h in (0, 1, None)} for w in WS}
        picks = {}
        for h, other in ((0, 1), (1, 0)):
            cands = [w for w in WS if ok(g[w][other])]
            picks[h] = max(cands, key=lambda w: g[w][other]['d_lb']) if cands else None
        full_ok = [w for w in WS if ok(g[w][None])]
        chosen = picks[0] if picks[0] == picks[1] and picks[0] is not None else (max(full_ok, key=lambda w: g[w][None]['d_lb']) if full_ok else None)
        cf = [g[picks[h]][h] for h in (0, 1) if picks[h] is not None]
        rep['dev'][sc] = {'grid': {str(w): {k: g[w][None][k] for k in ('d_lb', 'd_class')} for w in WS}, 'picks': {str(h): picks[h] for h in picks},
                          'crossfit_d_lb': float(np.mean([c['d_lb'] for c in cf])) if cf else None, 'chosen_w': chosen}
        if chosen is not None:
            res = cmp(H, f'a_{sc}_{chosen}'); x = res['tab']; rng = np.random.default_rng(20261126)
            byc = {c: (x.filter(pl.col('cls') == c)['x']-x.filter(pl.col('cls') == c)['b']).to_numpy() for c in W}
            bt = np.asarray([sum(W[c]*rng.choice(byc[c], len(byc[c])).mean() for c in W if len(byc[c])) for _ in range(a.boot)])
            lo = float(np.quantile(bt, .05))
            dev_full = g[chosen][None]['d_lb']
            rep['holdout'][sc] = {'w': chosen, 'd_lb': res['d_lb'], 'd_class': res['d_class'], 'lo90': lo, 'hi90': float(np.quantile(bt, .95)),
                                  'admit': bool(sc == 's_cc' and res['d_lb'] >= .005 and lo > 0 and ok(res)),
                                  'dev_vs_holdout_gap_pct': 100*(dev_full-res['d_lb'])/abs(dev_full) if dev_full else None}
        log(stage='score', score=sc, dev=rep['dev'][sc], holdout=rep['holdout'].get(sc))
    rep['seconds'] = round(time.monotonic()-t0); rep['pandas_imported'] = sys.modules.get('pandas') is not None
    (a.out/'t1cc_b5_report.json').write_text(json.dumps(rep, indent=1, default=float)); log(stage='done')


if __name__ == '__main__':
    sys.exit(main())
