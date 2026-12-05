"""V38 BIO5 weight sweep (Claude, 02-12; AUDIT 394fc86): copy of v33_bio5_probe.py; arms bio5_w 0.36/0.42/0.56 (joint M1+M2+M3, as the driver), paired vs V26e and vs V33a (0.28).
Original doc: V33 BIO5 M2/M3 reading on FRESHDEV (Claude, 01-12; issue #15; AUDIT 'Pre-registration V33a'). Same pipeline as V32 probes
(experiments/v32_class2_probes_20261201/e5_class2_probes.py). Base = V26e weights (E5 .40/.20/.15/.10/.15, pop .15, M1 .28).
Arms (paired vs base): V33a = M2+M3 at bio5_w .28 (as the driver: bonus w*m2 + w*m3 on the top 150 by pre-BIO5 score); M2 only; M3 only.
M2/M3 scores use the driver's exact formulas on m2_enzyme_orthology.parquet / m3_molecule_alphafold.parquet (sha a898a78c / 76b8e632).
Also reports coverage: share of groups with any M2/M3 key in the top 150, top-1 coverage, truth coverage.
Usage (node2): cd runs/ideas && PYTHONPATH=../r3/src:../r3/code:. python3 v33_bio5_probe.py --out v33 --m234 v33/m234"""
from __future__ import annotations
import argparse, hashlib, io, json, math, sys, tarfile, time
from collections import defaultdict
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


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--out', type=Path, required=True); ap.add_argument('--m234', type=Path, required=True); ap.add_argument('--boot', type=int, default=4000); a = ap.parse_args()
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

    SH = {'m2_enzyme_orthology.parquet': 'a898a78c2e61c46c175ae6914d9251a10a76bb7ff6466b94d90a880f40509e9c', 'm3_molecule_alphafold.parquet': '76b8e63266525f6ab2cd75b508d400cbd38a0e9f1d4c4ee1c73e99576e62cb01'}
    for n, h in SH.items():
        assert hashlib.sha256((a.m234/n).read_bytes()).hexdigest() == h, n
    m2, m3 = {}, {}
    for r_ in pl.read_parquet(a.m234/'m2_enzyme_orthology.parquet').iter_rows(named=True):   # driver formula
        hub = bool(r_['is_hub_cofactor']); ne = int(r_['n_sprot_enzymes']); sec = 1.0 if r_['is_secondary_metab_ec'] else 0.0
        m2[r_['ik14']] = (math.tanh(0.30*math.log1p(ne) + 0.35*sec) if not hub else 0.10) * ((0.85 if ne > 0 else 0.55) if not hub else 0.15)
    for r_ in pl.read_parquet(a.m234/'m3_molecule_alphafold.parquet').iter_rows(named=True):
        sq = float(r_['max_global_plddt'])/100.0 * (0.5 + 0.5*float(r_['max_frac_plddt_very_high'])); pb = 0.0
        if r_['has_afill_pocket'] and r_['min_afill_local_rmsd'] is not None:
            pb = 0.35*math.exp(-max(float(r_['min_afill_local_rmsd']), 0.0))/(1.0 + 0.25*max(int(r_['min_afill_clash_count'] or 0), 0))
        m3[r_['ik14']] = min(max(sq*0.65 + pb, 0.0), 1.0) * (0.90 if r_['has_afill_pocket'] else 0.65)
    log(stage='m234', m2_keys=len(m2), m3_keys=len(m3))

    def bonus(d, score, w, use2, use3):   # driver: top 150 by pre-BIO5 score get w*m2 + w*m3
        sc = d[score].to_numpy().astype(np.float64); gids = d['gid'].to_list(); cks = d['cand_key'].to_list(); by = defaultdict(list); out = np.zeros(len(sc))
        for i, g in enumerate(gids):
            by[g].append(i)
        for _, idx in by.items():
            for i in sorted(idx, key=lambda i: (-sc[i], cks[i]))[:150]:
                out[i] = w*((m2.get(cks[i], 0.0) if use2 else 0.0) + (m3.get(cks[i], 0.0) if use3 else 0.0))
        return out

    def rr(d, w, use2=False, use3=False):
        s = sum(w[k]*d['z'+k].to_numpy() for k in M) + w['pop']*d['pop_e1'].to_numpy()
        d = d.with_columns(pl.Series('E5', s)); f = add_m1(d, 'E5', km, w['m1']) + bonus(d, 'E5', w['m1'], use2, use3)
        return rr_of(d.with_columns(pl.Series('E5_M1', f)), pl.col('E5_M1'))

    def coverage(d, w):
        s = sum(w[k]*d['z'+k].to_numpy() for k in M) + w['pop']*d['pop_e1'].to_numpy(); d = d.with_columns(pl.Series('E5', s))
        d = d.with_columns(pl.col('E5').rank('ordinal', descending=True).over('gid').alias('_r'), pl.col('cand_key').map_elements(lambda k: k in m2 or k in m3, return_dtype=pl.Boolean).alias('_c'))
        g = d.group_by('gid', 'cls').agg((pl.col('_c') & (pl.col('_r') <= 150)).any().alias('any150'), (pl.col('_c') & (pl.col('_r') == 1)).any().alias('top1'),
                                          (pl.col('_c') & (pl.col('label') == 1)).any().alias('truth'), (pl.col('_c') & (pl.col('_r') <= 150)).sum().alias('n150'))
        return {c: {'groups': g.filter(pl.col('cls') == c).height, 'any_key_top150': round(float(g.filter(pl.col('cls') == c)['any150'].mean()), 4),
                    'top1_has_key': round(float(g.filter(pl.col('cls') == c)['top1'].mean()), 4), 'truth_has_key': round(float(g.filter(pl.col('cls') == c)['truth'].mean()), 4),
                    'median_keys_top150': float(g.filter(pl.col('cls') == c)['n150'].median())} for c in sorted(set(g['cls'].to_list()))}

    fr = rr(df, FROZEN)

    def paired(c, name, base=None):
        J = (fr if base is None else base).rename({'rr': 'b'}).join(c.rename({'rr': 'c'}), on=['key', 'cls'], how='full', coalesce=True).fill_null(0.)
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
    rep = {'what': 'V33 BIO5 M2/M3 on FRESHDEV, paired vs V26e weights', 'frozen': FROZEN, 'w_comp': W_COMP, 'w_c2': W_C2, 'm2_keys': len(m2), 'm3_keys': len(m3),
           'coverage': coverage(df, FROZEN), 'configs': {}}
    log(stage='coverage', **rep['coverage'])
    v33 = rr(df, FROZEN, True, True); rep['configs']['V33a_m2_m3'] = paired(v33, 'V33a_m2_m3')
    for wb in (0.36, 0.42, 0.56):
        c = rr(df, {**FROZEN, 'm1': wb}, True, True)
        rep['configs'][f'bio5_w_{wb}'] = {'vs_v26e': paired(c, f'bio5_w_{wb}_vs_v26e'), 'vs_v33a': paired(c, f'bio5_w_{wb}_vs_v33a', base=v33)}
    rep['seconds'] = round(time.monotonic()-t0)
    (a.out/'v38_bio5_sweep_report.json').write_text(json.dumps(rep, indent=1)); print(json.dumps(rep, indent=1))


if __name__ == '__main__':
    sys.exit(main())
