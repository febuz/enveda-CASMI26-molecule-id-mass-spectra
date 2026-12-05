"""R1/T4 analysis (pre-registered 23-11, AUDIT; chapters 88-89 T5/T4): rank-1 protection against new-source (expansion)
candidates and slot-preserving within-formula reordering, on T9 NP DEV panels, against E1. Kaggle CPU, no pandas.
Attribution: Claude (Opus 5.5), 23-11.
"""
from pathlib import Path
import argparse, hashlib, json, sys, time, importlib.util
assert importlib.util.find_spec('pandas') is None
import numpy as np
import polars as pl
import lightgbm as lgb
from analyze_v3 import with_gid
from analyze_v4 import load
from analyze_t9 import add_fp_gaps

THETAS = [.25, .5, 1., 2.]; W = {'class1': .25, 'class2': .20, 'class3': .55}


def rr(order_labels):
    for i, l in enumerate(order_labels[:25]):
        if l:
            return 1./(i+1)
    return 0.


def variants(g, fpcol):
    s = g['s']; lab = g['label']; exp = g['expansion']
    o = np.argsort(-s, kind='stable'); out = {'E1': rr(lab[o])}
    cat = np.flatnonzero(~exp); ex = np.flatnonzero(exp)
    ct = cat[np.argmax(s[cat])] if len(cat) else None; et = ex[np.argmax(s[ex])] if len(ex) else None
    def r1(theta):
        if ct is None or et is None or s[et] - s[ct] > theta:
            return o
        rest = [i for i in o if i != ct]; return np.array([ct]+rest)
    out['R1'] = rr(lab[r1(np.inf)])   # never let an expansion candidate take rank 1
    for t in THETAS:
        out[f'R1_{t}'] = rr(lab[r1(t)])
    def t4(order):
        if g['dmax_cat'] >= .9:
            return order
        top = list(order[:25]); rest = list(order[25:])
        fp = g[fpcol]; fr = {i: r for r, i in enumerate(np.argsort(-fp, kind='stable'))}; pr = {i: r for r, i in enumerate(top)}
        mass = np.round(g['mass'], 4); blocks = {}
        for pos, i in enumerate(top):
            if pos == 0:
                continue
            blocks.setdefault(mass[i], []).append(pos)
        new = top[:]
        for m, poss in blocks.items():
            if len(poss) < 2:
                continue
            mem = [top[p] for p in poss]; mem.sort(key=lambda i: -(1/(3+pr[i]) + .5/(3+fr[i])))
            for p, i in zip(poss, mem):
                new[p] = i
        return np.array(new+rest)
    out['T4'] = rr(lab[t4(o)])
    for t in THETAS:
        out[f'T4R1_{t}'] = rr(lab[t4(r1(t))])
    return out


def main():
    p = argparse.ArgumentParser()
    for n in ['rankers', 'pop', 'popfull', 'out']:
        p.add_argument('--'+n, type=Path, required=True)
    p.add_argument('--t9', type=Path, action='append', required=True)
    a = p.parse_args(); a.out.mkdir(parents=True, exist_ok=True); t0 = time.monotonic()
    rdir = next(q.parent for q in a.rankers.rglob('features.json') if q.parent.name == 'Rplusfp')
    feats = json.loads((rdir/'features.json').read_text()); models = [lgb.Booster(model_file=str(m)) for m in sorted(rdir.glob('classmixed_ranker_seed*.txt'))]
    pop = pl.read_csv(a.pop, columns=['inchikey14', 'pop'], schema_overrides={'inchikey14': pl.String, 'pop': pl.Float64}).drop_nulls().group_by('inchikey14').agg(pl.col('pop').max())
    ppop = pl.read_parquet(a.popfull, columns=['std_ik14', 'pop']).group_by('std_ik14').agg(pl.col('pop').max().alias('parent_pop'))
    t9 = with_gid(pl.concat([load(d, ['DEV']) for d in a.t9], how='vertical_relaxed')).filter(pl.col('cond') == 'clean')
    t9 = add_fp_gaps(t9).join(pop, left_on='cand_key', right_on='inchikey14', how='left', maintain_order='left').with_columns(pl.col('pop').fill_null(0.))
    t9 = t9.join(ppop, left_on='parent_key', right_on='std_ik14', how='left', maintain_order='left')
    t9 = t9.with_columns(pop_e1=pl.when(pl.col('expansion')).then(pl.col('parent_pop').fill_null(0.)-1.).otherwise(pl.col('pop')))
    rfp = np.mean([m.predict(t9.select(feats).to_numpy().astype(np.float32), num_threads=4) for m in models], axis=0)
    t9 = t9.with_columns(pl.Series('_rfp', rfp))
    t9 = t9.with_columns(s=(pl.col('_rfp')-pl.col('_rfp').mean().over('gid'))/(pl.col('_rfp').std(ddof=0).over('gid')+1e-9)+.15*pl.col('pop_e1'))
    fpcol = 'fp_ens' if 'fp_ens' in t9.columns else next(c for c in t9.columns if c.startswith('fp_') and not c.endswith('_gap'))
    rows = []
    for g in t9.partition_by('gid'):
        d = {'s': g['s'].to_numpy(), 'label': g['label'].to_numpy(), 'expansion': g['expansion'].to_numpy().astype(bool), 'mass': g['mass'].to_numpy(),
             fpcol: g[fpcol].to_numpy(), 'dmax_cat': float(g.filter(~pl.col('expansion'))['dmax'].max() or 0.)}
        rows.append({'key': g['key'][0], 'cls': g['cls'][0], **variants(d, fpcol)})
    R = pl.DataFrame(rows).group_by(['key', 'cls']).mean()   # identity level (mean over draws)
    half = R['key'].map_elements(lambda k: int(hashlib.sha256(k.encode()).hexdigest(), 16) % 2, return_dtype=pl.Int64); R = R.with_columns(half=half)
    def dlb(df, col):
        return sum(W[c]*(df.filter(pl.col('cls') == c)[col].mean() - df.filter(pl.col('cls') == c)['E1'].mean()) for c in W if df.filter(pl.col('cls') == c).height)
    # cross-fit theta for R1 and T4R1
    for fam in ('R1', 'T4R1'):
        parts = []
        for h in (0, 1):
            best = max(THETAS, key=lambda t: dlb(R.filter(pl.col('half') == h), f'{fam}_{t}'))
            parts.append(R.filter(pl.col('half') == 1-h).with_columns(pl.col(f'{fam}_{best}').alias(f'{fam}_cf')))
            print(json.dumps({'family': fam, 'chosen_on_half': h, 'theta': best}), flush=True)
        R = pl.concat(parts).sort('key') if fam == 'R1' else R.join(pl.concat(parts).select('key', f'{fam}_cf'), on='key', how='left')
    rng = np.random.default_rng(20261123); rep = {'population': 'T9 NP DEV clean (novel class real)', 'fp_col': fpcol, 'identities': R.height, 'variants': {}}
    for col in [c for c in R.columns if c not in ('key', 'cls', 'half')]:
        cls_d = {c: float(R.filter(pl.col('cls') == c)[col].mean() - R.filter(pl.col('cls') == c)['E1'].mean()) for c in W}
        boots = []
        byc = {c: R.filter(pl.col('cls') == c).select((pl.col(col)-pl.col('E1')).alias('d'))['d'].to_numpy() for c in W}
        for _ in range(2000):
            boots.append(sum(W[c]*rng.choice(byc[c], len(byc[c])).mean() for c in W if len(byc[c])))
        d = sum(W[c]*cls_d[c] for c in W)
        rep['variants'][col] = {'d_lb_vs_E1': d, 'd_class': cls_d, 'boot_lo90': float(np.quantile(boots, .10)), 'boot_lo95': float(np.quantile(boots, .05)),
                                'mrr_class': {c: float(R.filter(pl.col('cls') == c)[col].mean()) for c in W},
                                'adopt': bool(d >= .005 and np.quantile(boots, .10) > 0 and min(cls_d.values()) >= -.01)}
    rep['seconds'] = time.monotonic()-t0; rep['pandas_imported'] = 'pandas' in sys.modules
    (a.out/'t9_r1_analysis.json').write_text(json.dumps(rep, indent=1, default=float))
    for k, v in rep['variants'].items():
        print(json.dumps({k: {'d': round(v['d_lb_vs_E1'], 4), 'lo90': round(v['boot_lo90'], 4), 'cls': {c: round(x, 4) for c, x in v['d_class'].items()}, 'adopt': v['adopt']}}), flush=True)


if __name__ == '__main__':
    main()
