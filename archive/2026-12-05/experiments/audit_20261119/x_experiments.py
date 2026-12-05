"""Pre-registered experiments X2 (UNIQ assignment), X4 (kNN-channel correlation + averaging) and X5 (margin-gated rank-1
lock, cross-fitted on DEV halves) on harness v4 NP DEV panels (AUDIT 22-11; chapter 80). Runs on Colab or Kaggle; no pandas.
Attribution: Claude (Opus 5.5), 22-11; reuses analyze_v3/analyze_v4 helpers unchanged.
"""
from pathlib import Path
import argparse, json, sys, time, hashlib, importlib.util
assert importlib.util.find_spec('pandas') is None
import numpy as np
import polars as pl
import lightgbm as lgb
from scipy.optimize import linear_sum_assignment
from analyze_v3 import with_gid, rr_table, boot
from analyze_v4 import load, proxies, cellv, MIX

RULE = .011


def prepare(panels, fp, rankers, pop):
    ev = with_gid(load(panels, ['DEV'])).filter(pl.col('subset') == 'NP')
    f = pl.read_parquet(next(fp.rglob('fp_features_eval.parquet'))); cols = [c for c in f.columns if c.startswith('fp_')]
    ev = ev.join(f, on=['mid', 'cond', 'cand_key'], how='left').with_columns([pl.col(c).fill_null(0.) for c in cols])
    ev = ev.with_columns([(pl.col(c)-pl.col(c).max().over('gid')).alias(c+'_gap') for c in cols])
    ev = ev.join(pop, left_on='cand_key', right_on='inchikey14', how='left', maintain_order='left').with_columns(pl.col('pop').fill_null(0.))
    rdir = next(q.parent for q in rankers.rglob('features.json') if q.parent.name == 'Rplusfp')
    feats = json.loads((rdir/'features.json').read_text()); models = [lgb.Booster(model_file=str(m)) for m in sorted(rdir.glob('classmixed_ranker_seed*.txt'))]
    ev = ev.with_columns(pl.Series('rfp', np.mean([m.predict(ev.select(feats).to_numpy().astype(np.float32), num_threads=4) for m in models], axis=0)))
    z = lambda c: (pl.col(c)-pl.col(c).mean().over('gid'))/(pl.col(c).std(ddof=0).over('gid')+1e-9)
    fpc = 'fp_ens' if 'fp_ens' in ev.columns else ('fp_mlp' if 'fp_mlp' in ev.columns else cols[0])
    ev = ev.with_columns(z_rfp=z('rfp'), z_fusion=z('fusion'), z_dmax=z('dmax'), z_emax=z('emax'), z_fp=z(fpc), z_analog=z('analog'), z_pop=z('pop'))
    return ev.with_columns(v9=pl.col('z_rfp')+.15*pl.col('pop')), fpc


def summarize(t, base):
    pv = {c: proxies(t, 'DEV', c) for c in ('clean', 'perturbed')}; pb = {c: proxies(base, 'DEV', c) for c in ('clean', 'perturbed')}
    gain = {c: min(pv[c][m]-pb[c][m] for m in MIX) for c in ('clean', 'perturbed')}
    cls = {k: cellv(t, 'DEV', ['NP'], k, 'clean')-cellv(base, 'DEV', ['NP'], k, 'clean') for k in ('class1', 'class2', 'class3')}
    return {'gain_min_proxy': gain, 'class_delta_clean': cls, 'boot_class2': boot(t, base, 'DEV', 'class2', ['NP'], 'clean'),
            'adopt': bool(gain['clean'] >= RULE and gain['perturbed'] >= 0 and min(cls.values()) >= -.01)}


def x4(ev):
    ch = ['z_rfp', 'z_fusion', 'z_dmax', 'z_emax', 'z_fp', 'z_analog', 'z_pop']
    sub = ev.filter(pl.col('cond') == 'clean').select(ch).drop_nans().to_numpy()
    rk = np.apply_along_axis(lambda x: np.argsort(np.argsort(x)), 0, sub).astype(float); rho = np.corrcoef(rk.T)
    corr = {f'{a}~{b}': round(float(rho[i, j]), 3) for i, a in enumerate(ch) for j, b in enumerate(ch) if i < j}
    indep = [c for i, c in enumerate(ch[1:], 1) if abs(rho[0, i]) < .5]
    base = rr_table(ev, pl.col('v9'))
    A = rr_table(ev, pl.sum_horizontal([pl.col(c) for c in ch])/len(ch))
    B = rr_table(ev, (pl.col('z_rfp')+pl.sum_horizontal([pl.col(c) for c in indep] or [pl.lit(0.)]))/(1+len(indep)))
    return {'spearman': corr, 'independent_channels': indep, 'A_all_equal': summarize(A, base), 'B_rfp_plus_independent': summarize(B, base)}


def x5(ev):
    keys = sorted(ev['key'].unique().to_list()); half = {k: int(hashlib.sha256(k.encode()).hexdigest(), 16) % 2 for k in keys}
    ev = ev.with_columns(pl.col('key').replace_strict(half, default=0).alias('half'))
    r1 = pl.col('z_rfp').rank('ordinal', descending=True).over('gid')
    top2 = ev.group_by('gid').agg((pl.col('z_rfp').sort(descending=True).head(2).first()-pl.col('z_rfp').sort(descending=True).head(2).last()).alias('margin'))
    ev = ev.join(top2, on='gid', how='left')
    def score(d):   # lock rank 1 of R+fp when margin >= d, otherwise the V9 ordering
        return pl.when((pl.col('margin') >= d) & (r1 == 1)).then(1e6).otherwise(pl.col('v9'))
    grid = [.25, .5, .75, 1., 1.5]; chosen = {}; parts = []
    for h in (0, 1):
        tr = ev.filter(pl.col('half') == h); best = max(grid, key=lambda d: np.mean(list(proxies(rr_table(tr, score(d)), 'DEV', 'clean').values())))
        chosen[f'chosen_on_half{h}'] = best; parts.append(rr_table(ev.filter(pl.col('half') == 1-h), score(best)))
    cross = pl.concat(parts); base = rr_table(ev, pl.col('v9'))
    return {**chosen, **summarize(cross, base)}


def x2(ev, draws=20, seed=20261122):
    rng = np.random.default_rng(seed); clean = ev.filter(pl.col('cond') == 'clean')
    lists = {}
    for (gid,), g in clean.sort('v9', descending=True).group_by(['gid'], maintain_order=True):
        g = g.head(25); lists[gid] = (g['key'][0], g['cls'][0], g['cand_key'].to_list(), g['v9'].to_numpy(), g['label'].to_list())
    by_key = {}
    for gid, (k, c, *_ ) in lists.items():
        by_key.setdefault(k, {})[c] = gid
    W = {'class1': .25, 'class2': .20, 'class3': .55}; deltas = []
    for _ in range(draws):
        pick = []
        for k, m in by_key.items():
            cs = list(m); p = np.array([W[c] for c in cs]); pick.append(m[cs[rng.choice(len(cs), p=p/p.sum())]])
        cand = sorted({x for g in pick for x in lists[g][2]}); col = {x: i for i, x in enumerate(cand)}
        cost = np.full((len(pick), len(cand)), 1e3)
        for i, g in enumerate(pick):
            s = lists[g][3]; pr = np.exp(s-s.max()); pr /= pr.sum()
            for x, q in zip(lists[g][2], pr):
                cost[i, col[x]] = -np.log(q+1e-12)
        rows, cols_ = linear_sum_assignment(cost); assign = {pick[r]: cand[c] for r, c in zip(rows, cols_)}
        before = after = 0.
        for g in pick:
            keys, lab = lists[g][2], lists[g][4]; rk0 = next((i+1 for i, l in enumerate(lab) if l), None)
            before += 1/rk0 if rk0 else 0.
            new = [assign[g]]+[x for x in keys if x != assign[g]] if assign.get(g) in keys else keys
            rk1 = next((i+1 for i, x in enumerate(new) if lab[keys.index(x)]), None); after += 1/rk1 if rk1 else 0.
        deltas.append((after-before)/len(pick))
    return {'draws': draws, 'mean_mrr_delta': float(np.mean(deltas)), 'p05': float(np.quantile(deltas, .05)), 'p95': float(np.quantile(deltas, .95)),
            'adopt': bool(np.mean(deltas) >= RULE)}


def main():
    ap = argparse.ArgumentParser()
    for n in ('panels', 'fp', 'rankers', 'pop', 'out'):
        ap.add_argument('--'+n, type=Path, required=True)
    a = ap.parse_args(); a.out.mkdir(parents=True, exist_ok=True); t0 = time.monotonic()
    pop = pl.read_csv(a.pop, columns=['inchikey14', 'pop'], schema_overrides={'inchikey14': pl.String, 'pop': pl.Float64}).drop_nulls().group_by('inchikey14').agg(pl.col('pop').max())
    ev, fpc = prepare(a.panels, a.fp, a.rankers, pop)
    rep = {'population': 'harness v4 NP DEV', 'fp_channel': fpc, 'rows': ev.height, 'X4': x4(ev), 'X5': x5(ev), 'X2': x2(ev),
           'seconds': round(time.monotonic()-t0), 'pandas_imported': 'pandas' in sys.modules, 'attribution': 'Claude (Opus 5.5), pre-registered 22-11'}
    (a.out/'x_experiments.json').write_text(json.dumps(rep, indent=1, default=float)); print(json.dumps({k: (v.get('adopt') if isinstance(v, dict) else v) for k, v in rep.items()}, default=float))


if __name__ == '__main__':
    main()
