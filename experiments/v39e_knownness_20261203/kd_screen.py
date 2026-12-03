"""KD SCREEN (Claude 03-12, issue #15; AUDIT pre-registration bb23750/5cfea42, 07:49Z): arms KD1 0.30 z(lsyn), KD2 0.20 z(lsyn)+0.10 z(lpatent), KD3 0.30 z(lsyn)+0.10 z(lpatent), every list, paired vs K2 everywhere (= V39f); per lock stratum, test-reweighted L=297/400 with false-lock share f (gate at f=0.84, e(6)=1.267). Derived from V39e STRATIFIED PREDICTION: per-list effect of K2 / K2_lock split by the driver library lock, reweighted to the test lock share 297/400. Derived from V39e DIAGNOSTICS (not for selection; AUDIT follow-up to 04cb555): K2 again, K2 with the driver library lock (no term on lists whose V33a top-1 has dmax >= 0.7), presence-only arm 0.20 z(1[in PubChem]), lock shares. Derived from the V39e knownness screen (Claude, 02-12 23:37Z for 03-12; AUDIT pre-registration V39e, 705fd28): copy of v38_bio5_sweep.py. Base = exact V33a (E5 + pop + M1 + BIO5 M2/M3 at .28).
Arms (k = 3, fixed before any output), added after BIO5 within each candidate list: K1 0.10 z(ln(1+syn)); K2 0.20 z(ln(1+syn)); K3 0.10 z(ln(1+syn)) + 0.05 z(ln(1+patent)) + 0.05 x_wikidata.
Missing key = 0 counts (no indicator). Gate: lo90 > sigma*e(3) (e(3) = 0.846, ch.84 §2.1), class-2 delta >= -0.003; coverage-symmetry check reported first.
Usage (node2): same environment as v38, plus --d1 runs/L350F/d1_full_panels/features.parquet.
V38 doc:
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
    ap = argparse.ArgumentParser(); ap.add_argument('--out', type=Path, required=True); ap.add_argument('--m234', type=Path, required=True); ap.add_argument('--boot', type=int, default=4000); ap.add_argument('--d1', type=Path, required=True); a = ap.parse_args()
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
    df = df.with_columns([z('s'+k).alias('z'+k) for k in M]).select('gid', 'key', 'cls', 'label', 'cand_key', 'pop_e1', 'dmax', *(['pubchem'] if 'pubchem' in df.columns else []), *['z'+k for k in M])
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

    def rr(d, w, use2=False, use3=False, extra=None):
        s = sum(w[k]*d['z'+k].to_numpy() for k in M) + w['pop']*d['pop_e1'].to_numpy()
        d = d.with_columns(pl.Series('E5', s)); f = add_m1(d, 'E5', km, w['m1']) + bonus(d, 'E5', w['m1'], use2, use3)
        if extra is not None:
            f = f + extra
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
    d1 = pl.read_parquet(a.d1, columns=['ik14', 'syn', 'patent', 'x_wikidata']).group_by('ik14').agg(pl.col('syn').sum(), pl.col('patent').sum(), pl.col('x_wikidata').max())
    df = df.join(d1.rename({'ik14': 'cand_key'}), on='cand_key', how='left').with_columns(pl.col('cand_key').is_in(d1['ik14'].to_list()).alias('_in_d1'))
    df = df.with_columns(pl.col('syn').fill_null(0).cast(pl.Float64).log1p().alias('f_syn'), pl.col('patent').fill_null(0).cast(pl.Float64).log1p().alias('f_pat'),
                         pl.col('x_wikidata').fill_null(0).cast(pl.Float64).alias('f_wd'))
    cov = {'all_candidates': round(float(df['_in_d1'].mean()), 4), 'truths': round(float(df.filter(pl.col('label') == 1)['_in_d1'].mean()), 4)}
    if 'pubchem' in df.columns:
        pc = df.filter(pl.col('pubchem') == True)
        cov.update(pubchem_candidates=round(float(pc['_in_d1'].mean()), 4), pubchem_truths=round(float(pc.filter(pl.col('label') == 1)['_in_d1'].mean()), 4) if pc.filter(pl.col('label') == 1).height else None)
        cov['symmetry_gap_pp'] = round(100*((cov['pubchem_truths'] or 0) - cov['pubchem_candidates']), 2) if cov.get('pubchem_truths') is not None else None
    cov['symmetry_ok'] = cov.get('symmetry_gap_pp') is not None and cov['symmetry_gap_pp'] <= 10
    log(stage='d1_coverage', **cov)
    zf = lambda c: ((pl.col(c)-pl.col(c).mean().over('gid'))/(pl.col(c).std(ddof=0).over('gid')+1e-9)).fill_nan(0.)
    df = df.with_columns(zf('f_syn').alias('z_syn'), zf('f_pat').alias('z_pat'))
    zs, zp, wd = (df[c].to_numpy().astype(np.float64) for c in ('z_syn', 'z_pat', 'f_wd'))
    df = df.with_columns(pl.col('_in_d1').cast(pl.Float64).alias('_in_d1_f'))
    df = df.with_columns(zf('_in_d1_f').alias('z_pres'))
    zpres = df['z_pres'].to_numpy().astype(np.float64)
    # V33a base score per candidate (same formula as rr), to find each group's top-1 and its dmax (the driver's library_lock)
    sb = sum(FROZEN[k]*df['z'+k].to_numpy() for k in M) + FROZEN['pop']*df['pop_e1'].to_numpy()
    dfb = df.with_columns(pl.Series('E5', sb)); fb = add_m1(dfb, 'E5', km, FROZEN['m1']) + bonus(dfb, 'E5', FROZEN['m1'], True, True)
    dfb = dfb.with_columns(pl.Series('_fb', fb)).with_row_index('_i')
    top = dfb.sort(['gid', '_fb', 'cand_key'], descending=[False, True, False]).group_by('gid', maintain_order=True).first().select('gid', 'cls', pl.col('dmax').alias('top_dmax'), pl.col('label').alias('top_is_truth'))
    top = top.with_columns((pl.col('top_dmax') >= 0.7).alias('locked'))
    lockshare = {c: round(float(top.filter(pl.col('cls') == c)['locked'].mean()), 4) for c in sorted(set(top['cls'].to_list()))}
    log(stage='lock_share', **lockshare, top1_truth_when_locked=round(float(top.filter(pl.col('locked'))['top_is_truth'].mean() or 0), 4) if top.filter(pl.col('locked')).height else None)
    lk = df.select('gid').join(top.select('gid', 'locked'), on='gid', how='left')['locked'].fill_null(False).to_numpy()
    ARMS = {'KD1': 0.30*zs, 'KD2': 0.20*zs + 0.10*zp, 'KD3': 0.30*zs + 0.10*zp}
    BASE_EXTRA = 0.20*zs
    L_TEST = 297/400; F_GATE = 0.84; E6 = 1.267

    def rr_gid(d, w, extra=None):   # rr_of without the per-key mean: one row per gid (= one candidate list)
        s = sum(w[k]*d['z'+k].to_numpy() for k in M) + w['pop']*d['pop_e1'].to_numpy()
        d = d.with_columns(pl.Series('E5', s)); f = add_m1(d, 'E5', km, w['m1']) + bonus(d, 'E5', w['m1'], True, True)
        if extra is not None:
            f = f + extra
        r = (d.with_columns(_s=pl.Series('_s', f)).sort(['gid', '_s', 'cand_key'], descending=[False, True, False])
             .with_columns(_rank=pl.int_range(1, pl.len()+1).over('gid'))
             .group_by(['gid', 'key', 'cls']).agg(pl.when(pl.col('label')).then(pl.col('_rank')).otherwise(None).min().alias('rank')))
        return r.with_columns(rr=pl.when(pl.col('rank') <= 25).then(1/pl.col('rank')).otherwise(0.).fill_null(0.)).select('gid', 'key', 'cls', 'rr')

    base = rr_gid(df, FROZEN, BASE_EXTRA).join(top.select('gid', 'locked', 'top_is_truth'), on='gid', how='left').with_columns(pl.col('locked').fill_null(False))
    check = base.group_by(['key', 'cls']).agg(pl.col('rr').mean()).join(rr(df, FROZEN, True, True, BASE_EXTRA).rename({'rr': 'rr_ref'}), on=['key', 'cls'])
    parity = float((check['rr'] - check['rr_ref']).abs().max())
    log(stage='base_parity_vs_rr_of', max_abs=parity)
    rep = {'what': 'KD screen on FRESHDEV, paired vs K2 everywhere (= V39f), per lock stratum, test-reweighted',
           'preregistration': 'AUDIT bb23750 (07:49Z, time fix 5cfea42)', 'e6': E6, 'f_gate': F_GATE,
           'patent_positive_share': {'candidates': round(float((df['patent'].fill_null(0) > 0).mean()), 4), 'truths': round(float((df.filter(pl.col('label') == 1)['patent'].fill_null(0) > 0).mean()), 4)}, 'coverage': cov, 'w_comp': W_COMP, 'test_lock_share': L_TEST, 'base_parity_max_abs': parity, 'cells': {}, 'arms': {}}
    # units = (key, cls, locked): mean rr over that key's gids in the stratum
    def units(r):
        return r.group_by(['key', 'cls', 'locked']).agg(pl.col('rr').mean())
    B = units(base)
    pres = [c for c in sorted(W_COMP) if B.filter(pl.col('cls') == c).height]
    for c in pres:
        for s in (True, False):
            x = B.filter((pl.col('cls') == c) & (pl.col('locked') == s))
            g = base.filter((pl.col('cls') == c) & (pl.col('locked') == s))
            rep['cells'][f'{c}_{"locked" if s else "unlocked"}'] = {'units': x.height, 'lists': g.height, 'base_mrr': round(float(x['rr'].mean() or 0), 4),
                                                                     'top1_truth': round(float(g['top_is_truth'].cast(pl.Float64).mean() or 0), 4)}
    def wmix(cellmean, f=1.0, classes=None):   # W_COMP sum over classes of (L*f*locked + (1-L)*unlocked), unnormalized as in d_lb_wcomp
        return sum(W_COMP[c]*(L_TEST*f*cellmean[(c, True)] + (1-L_TEST)*cellmean[(c, False)]) for c in (classes or pres))
    bm = {(c, s): float(B.filter((pl.col('cls') == c) & (pl.col('locked') == s))['rr'].mean() or 0) for c in pres for s in (True, False)}
    rep['base_is'] = 'K2 everywhere'
    rep['base_freshdev_wcomp'] = round(sum(W_COMP[c]*float(B.filter(pl.col('cls') == c).group_by('key').agg(pl.col('rr').mean())['rr'].mean()) for c in pres), 4)
    rep['base_test_reweighted_wcomp'] = round(wmix(bm), 4)
    rng = np.random.default_rng(SEED)
    for name, extra in ARMS.items():
        A = units(rr_gid(df, FROZEN, extra).join(top.select('gid', 'locked'), on='gid', how='left').with_columns(pl.col('locked').fill_null(False)))
        J = B.rename({'rr': 'b'}).join(A.rename({'rr': 'a'}), on=['key', 'cls', 'locked'], how='full', coalesce=True).fill_null(0.).with_columns((pl.col('a')-pl.col('b')).alias('d'))
        dd = {(c, s): J.filter((pl.col('cls') == c) & (pl.col('locked') == s))['d'].to_numpy() for c in pres for s in (True, False)}
        point = {k: float(v.mean()) if len(v) else 0. for k, v in dd.items()}
        draws = [{k: (rng.choice(v, len(v)).mean() if len(v) else 0.) for k, v in dd.items()} for _ in range(a.boot)]
        bt = np.asarray([wmix(x, F_GATE) for x in draws]); bt1 = np.asarray([wmix(x, 1.0) for x in draws])
        bl = {s: np.asarray([sum(W_COMP[c]*(rng.choice(dd[(c, s)], len(dd[(c, s)])).mean() if len(dd[(c, s)]) else 0.) for c in pres) for _ in range(a.boot)]) for s in (True, False)}
        fd = sum(W_COMP[c]*float(J.filter(pl.col('cls') == c).group_by('key').agg(pl.col('d').mean())['d'].mean()) for c in pres)
        rep['arms'][name] = {'d_freshdev_wcomp_recomputed': round(fd, 5),
                             'd_cell': {f'{c}_{"locked" if s else "unlocked"}': round(point[(c, s)], 5) for c in pres for s in (True, False)},
                             'd_wcomp_locked_only': round(sum(W_COMP[c]*point[(c, True)] for c in pres), 5), 'locked_lo90': round(float(np.quantile(bl[True], .05)), 5), 'locked_hi90': round(float(np.quantile(bl[True], .95)), 5),
                             'd_wcomp_unlocked_only': round(sum(W_COMP[c]*point[(c, False)] for c in pres), 5), 'unlocked_lo90': round(float(np.quantile(bl[False], .05)), 5), 'unlocked_hi90': round(float(np.quantile(bl[False], .95)), 5),
                             'd_test_f1': round(wmix(point, 1.0), 5), 'd_test_f05': round(wmix(point, 0.5), 5), 'lo90_f1': round(float(np.quantile(bt1, .05)), 5),
                             'd_test_f084': round(wmix(point, F_GATE), 5), 'lo90': round(float(np.quantile(bt, .05)), 5), 'hi90': round(float(np.quantile(bt, .95)), 5),
                             'd_class2_test_f084': round(L_TEST*F_GATE*point[('class2', True)] + (1-L_TEST)*point[('class2', False)], 5) if 'class2' in pres else None}
        r = rep['arms'][name]; sig = (r['hi90'] - r['lo90'])/3.29; r['sigma'] = round(sig, 5); r['sigma_e6'] = round(sig*E6, 5)
        r['gate_lo90_above_sigma_e6'] = r['lo90'] > sig*E6; r['gate_class2'] = (r['d_class2_test_f084'] or 0.) >= -0.003
        log(stage='arm', name=name, **rep['arms'][name])
    best = max(rep['arms'], key=lambda k: rep['arms'][k]['d_test_f084']); g = rep['arms'][best]
    rep['decision'] = {'best_arm': best, 'screen_gate_pass': bool(g['gate_lo90_above_sigma_e6'] and g['gate_class2'] and cov['symmetry_ok']),
                       'lb_rule': 'build only if LB V39f - V39e >= +0.008', 'rf_vs_v39f_f084': round(0.9*(g['d_test_f084'] - g['sigma_e6']), 4)}
    log(stage='decision', **rep['decision'])
    rep['seconds'] = round(time.monotonic()-t0)
    (a.out/'kd_screen_report.json').write_text(json.dumps(rep, indent=1)); print(json.dumps(rep, indent=1))


if __name__ == '__main__':
    sys.exit(main())
