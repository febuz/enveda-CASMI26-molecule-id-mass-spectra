"""V32 probes (Claude, 01-12; owner: P1+P2+P3 today; AUDIT 'Pre-registration V32', issue #15).
Same FRESHDEV pipeline as experiments/ideas_20261130/e5_weight_refit.py (S1d_v7 fp, prep_panel h1_pcp300, T2 parent dedupe, frozen rankers, add_m1).
  P1 = V26e weights, only M1 0.28 -> 0.42
  P2 = N2 ranker weights (0.25/0.10/0.15/0/0.25), M1 stays 0.28
  N2 = V27f (reference; scored 0.371)
  P3 = E5 weights fitted cross-fitted (same halves and grid as N2) with the class-2-heavy objective W_C2 = {class1 .25, class2 .55, class3 .20};
       the weights fitted on all of FRESHDEV go into the notebook.
Reported per config, paired against the V26e frozen weights: per-class mean deltas, dLB under W_COMP and under W_C2, bootstrap 90% (W_COMP).
The class-2 rule (pre-registered before any V32 score): predicted LB sign = sign(class-2 delta) if |class-2 delta| >= 0.003, else 0.
Usage (node2): cd runs/ideas && PYTHONPATH=../r3/src:../r3/code:. python3 e5_class2_probes.py --out v32"""
from __future__ import annotations
import argparse, hashlib, io, json, sys, tarfile, time
from pathlib import Path
import sitecustomize  # noqa: F401  node2 pandas blocker
import numpy as np
import polars as pl
import pyarrow.parquet as pq
import lightgbm as lgb
from s1_dump_eval import W_COMP, SEED, estimate_bit_priors
from r3_e5_retrain import s1d_v7
D = Path('/mnt/pmem1/casmi26/runs/s1v7/data'); V7 = Path('/home/knight2/casmi26/runs/fpnet_v7/out'); TRAIN = Path('/home/knight2/casmi26/data/train.parquet')
FROZEN = {'P': .40, 'B': .20, 'S': .15, 'R4b': .10, 'R4s': .15, 'pop': .15, 'm1': .28}
N2 = {'P': .25, 'B': .10, 'S': .15, 'R4b': 0., 'R4s': .25, 'pop': .15, 'm1': .42}
FIXED = {'P1_m1_042': {**FROZEN, 'm1': .42}, 'P2_n2_rankers_m1_028': {**N2, 'm1': .28}, 'N2_v27f_ref': N2}
GRID = {'P': (.25, .4, .55), 'B': (.1, .2, .3), 'S': (.05, .15, .25), 'R4b': (0., .1, .2), 'R4s': (.05, .15, .25), 'pop': (.05, .15, .3, .5), 'm1': (.14, .28, .42)}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--out', type=Path, required=True); ap.add_argument('--boot', type=int, default=4000); a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True); t0 = time.monotonic(); log = lambda **k: print(json.dumps({'t': round(time.monotonic()-t0), **k}, default=float), flush=True)
    W_C2 = {k: v for k, v in zip(sorted(W_COMP), (.25, .55, .20))}; assert set(W_C2) == set(W_COMP) and sorted(W_COMP) == ['class1', 'class2', 'class3'], W_COMP
    from analyze_v3 import with_gid
    from analyze_v4 import load
    import analyze_h2b as B
    from corrected_panels import fix_rk
    from hx00b_rk_leak import rr_of
    from score_v24_holdout import add_m1
    engine = lgb.Booster(model_file=str(D/'casmi26-fragment-ablation-and-audit/fragment_ablation/experimental_ranker.txt'))
    pop = pl.read_csv(D/'casmi26-own-prior-fast/out/own_pool_popularity.csv', columns=['inchikey14', 'pop'], schema_overrides={'inchikey14': pl.String, 'pop': pl.Float64}).drop_nulls().group_by('inchikey14').agg(pl.col('pop').max())
    ppop = dict(pl.read_parquet(D/'casmi26-own-prior-fast/out/own_pool_popularity.parquet', columns=['std_ik14', 'pop']).group_by('std_ik14').agg(pl.col('pop').max()).iter_rows())
    meta = next((D/'casmi26-quantized-np-library').rglob('meta.parquet')); km_arr = np.load(meta.parent/'kingdom_mask.npy').astype(np.uint8)
    km = {k: int(v) for k, v in zip(pl.read_parquet(meta, columns=['ik14'])['ik14'].to_list(), km_arr.tolist()) if int(v) & 15}
    gr = {}
    with tarfile.open('/mnt/pmem1/casmi26/data/panels_FRESHDEV.tar.gz', 'r:gz') as tf:
        mem = {m.name: m for m in tf.getmembers() if m.isfile()}
        for p in (0, 1):
            for row in pq.ParquetFile(io.BytesIO(tf.extractfile(mem[f'panels_FRESHDEV_p{p}/groups_eval{p}.parquet']).read())).read().to_pylist():
                gr[row['mid']] = [int(x) for x in row['rows']]
    dirs = sorted({p.parents[1] for p in Path('/mnt/pmem1/casmi26/runs/s1v7/panels').rglob('panels/*.parquet')})
    raw = with_gid(pl.concat([load(d, ['FRESHDEV']) for d in dirs], how='vertical_relaxed')).filter(pl.col('cond') == 'clean')
    fk = set(raw['key'].unique().to_list())
    excl = set(json.loads((D/'casmi26-v24-fpnet-v6-highres-gpu/out/fpnet_excluded_identities.json').read_text())) | set(json.loads((D/'casmi26-v24-fpnet-n128-inst-gpu/out/fpnet_excluded_identities.json').read_text()))
    pi = estimate_bit_priors(TRAIN, excl | fk, max_mols=25000)
    raw = raw.with_columns(pl.Series('fp_mlp', s1d_v7(raw, gr, TRAIN, V7, pi, log)))
    df = B.prep_panel(fix_rk(raw, engine), pop, ppop, mode='h1_pcp300')
    t2row = pl.col('t2').fill_null('').cast(pl.String) != ''
    base_c = df.filter(~t2row).select('gid', 'cand_key').unique().with_columns(pl.lit(True).alias('_pic'))
    df = df.join(base_c, left_on=['gid', 'parent_key'], right_on=['gid', 'cand_key'], how='left').with_columns(pl.col('_pic').fill_null(False)).filter(~(t2row & pl.col('_pic')))

    def bundle(root, name):
        d = next(q.parent for q in root.rglob('features.json') if q.parent.name == name)
        return json.loads((d/'features.json').read_text()), [lgb.Booster(model_file=str(m)) for m in sorted(d.glob('classmixed_ranker_seed*.txt'))]
    M = {'P': bundle(D/'casmi26-audit-v4-analysis', 'Rplusfp'), 'B': bundle(D/'casmi26-h2e-rkfix', 'E_bal'), 'S': bundle(D/'casmi26-h2e-rkfix', 'E_spec'),
         'R4b': bundle(D/'casmi26-h2g-regularized-ranker', 'R4_extratrees_bal'), 'R4s': bundle(D/'casmi26-h2g-regularized-ranker', 'R4_extratrees_spec')}
    z = lambda c: (pl.col(c)-pl.col(c).mean().over('gid'))/(pl.col(c).std(ddof=0).over('gid')+1e-9)
    df = df.with_columns([pl.Series('s'+k, np.mean([m.predict(df.select(f).to_numpy().astype(np.float32), num_threads=8) for m in ms], 0)) for k, (f, ms) in M.items()])
    df = df.with_columns([z('s'+k).alias('z'+k) for k in M]).select('gid', 'key', 'cls', 'label', 'cand_key', 'pop_e1', *['z'+k for k in M])
    half = {k: int(hashlib.sha256((k+'n2-half').encode()).digest()[0]) % 2 for k in df['key'].unique().to_list()}   # same halves as N2
    df = df.with_columns(pl.col('key').replace_strict(half).alias('_h'))
    log(stage='prepared', rows=df.height, ids=len(half))

    def rr(d, w):
        s = sum(w[k]*d['z'+k].to_numpy() for k in M) + w['pop']*d['pop_e1'].to_numpy()
        d = d.with_columns(pl.Series('E5', s)); return rr_of(d.with_columns(pl.Series('E5_M1', add_m1(d, 'E5', km, w['m1']))), pl.col('E5_M1'))

    def lb(r, wc):
        return sum(wc[c]*float(r.filter(pl.col('cls') == c)['rr'].mean()) for c in wc if r.filter(pl.col('cls') == c).height)

    def fit(d, wc):
        w = dict(FROZEN); best = lb(rr(d, w), wc)
        for _ in range(2):
            for k, vals in GRID.items():
                for v in vals:
                    c = {**w, k: v}; s = lb(rr(d, c), wc)
                    if s > best + 1e-9:
                        best, w = s, c
        return w, best

    fr = rr(df, FROZEN)

    def paired(c, name):
        J = fr.rename({'rr': 'b'}).join(c.rename({'rr': 'c'}), on=['key', 'cls'], how='full', coalesce=True).fill_null(0.)
        byc = {k: J.filter(pl.col('cls') == k).select((pl.col('c')-pl.col('b')).alias('d'))['d'].to_numpy() for k in W_COMP}
        pres = [k for k in W_COMP if len(byc[k])]; rng = np.random.default_rng(SEED)
        bt = np.asarray([sum(W_COMP[k]*rng.choice(byc[k], len(byc[k])).mean() for k in pres) for _ in range(a.boot)])
        rng2 = np.random.default_rng(SEED); b2 = np.asarray([rng2.choice(byc['class2'], len(byc['class2'])).mean() for _ in range(a.boot)])
        d2 = float(byc['class2'].mean())
        out = {'d_lb_wcomp': round(sum(W_COMP[k]*float(byc[k].mean()) for k in pres), 5), 'lo90': round(float(np.quantile(bt, .05)), 5), 'hi90': round(float(np.quantile(bt, .95)), 5),
               'd_lb_wc2': round(sum(W_C2[k]*float(byc[k].mean()) for k in pres), 5), 'd_class': {k: round(float(byc[k].mean()), 5) for k in pres},
               'class2_lo90': round(float(np.quantile(b2, .05)), 5), 'class2_hi90': round(float(np.quantile(b2, .95)), 5), 'n': {k: int(len(byc[k])) for k in pres},
               'rule_class2_sign': 0 if abs(d2) < 0.003 else int(np.sign(d2)), 'freshdev_wcomp_sign': int(np.sign(round(sum(W_COMP[k]*float(byc[k].mean()) for k in pres), 4)))}
        log(stage='config', name=name, **out); return out
    rep = {'what': 'V32 probes P1/P2/P3 on FRESHDEV, paired vs V26e frozen weights', 'frozen': FROZEN, 'w_comp': W_COMP, 'w_c2': W_C2, 'configs': {}}
    for name, w in FIXED.items():
        rep['configs'][name] = {'weights': w, **paired(rr(df, w), name)}
    parts, chosen = [], {}
    for h in (0, 1):
        w, s = fit(df.filter(pl.col('_h') == h), W_C2); chosen[f'fit_on_half{h}'] = {'weights': w, 'in_half_wc2': round(s, 5)}
        parts.append(rr(df.filter(pl.col('_h') != h), w)); log(stage='fit_c2', half=h, weights=w, wc2=s)
    rep['configs']['P3_class2_fit_crossfit'] = {'weights_by_half': chosen, **paired(pl.concat(parts), 'P3_crossfit')}
    w_all, s_all = fit(df, W_C2)
    rep['configs']['P3_class2_fit_all_insample'] = {'weights': w_all, 'wc2_in_sample': round(s_all, 5), **paired(rr(df, w_all), 'P3_all_insample')}
    rep['seconds'] = round(time.monotonic()-t0)
    (a.out/'v32_probes_report.json').write_text(json.dumps(rep, indent=1)); print(json.dumps(rep, indent=1))


if __name__ == '__main__':
    sys.exit(main())
