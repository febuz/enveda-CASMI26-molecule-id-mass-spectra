"""R3 "H2h at scale" (Claude, 29-11; AUDIT pre-registration 'R3'): retrain the four E5 experts (E_bal, E_spec, R4_extratrees bal/spec)
on production-faithful panels of 1,241 fold-safe NP TRAIN identities (about 3x H2h's 425), keep PROD (Rplusfp) and the E5 blend weights
frozen, and read the change on FRESHDEV (primary; the LB-validated screen) and on R3DEV + R3HOLD (secondary, never used for fitting).
Fixed pools: the candidate sets are the V26e/T9 panels (PCP300 view via prep_panel mode h1_pcp300), so this is a score-type change.
fp feature = S1d_v7_Blend (the V26e line): 0.25*(Tan v7_tf + Tan v7_mlp) + 0.5*CSI log-odds v7 (scale-matched), the S1 scorer's definition
(imported from s1_dump_eval.py; bit priors from non-excluded train molecules). Base parity check: FRESHDEV base LB must equal the lever-lab
S1d_v7_Blend LB (reported).
Arms: BASE (frozen E5_M1) | A1_25 / A1_50 / A1 (experts retrained on 25/50/100% of the R3TRAIN identities; nested hash subsets) |
      A2 (A1 + PROD retrained with the same recipe as the experts; secondary, not gated).
Recipes unchanged: E_bal/E_spec = analyze_h2b.train_lgb (W_BAL, seeds 17/41/83); R4b/R4s = h2g R4_extratrees (fit_lgb, 250 rounds).
Gate (pre-registered): FRESHDEV dLB(A1 - BASE) >= +0.004, lo90 > 0, class2 >= -0.005; R3EVAL dLB > 0 (same sign). Train/val gap reported.
Usage (node2): python3 r3_e5_retrain.py --r3-panels DIR... --manifest M --out OUT (see run_r3_retrain.sh)"""
from __future__ import annotations
import argparse, hashlib, io, json, os, sys, tarfile, time
from collections import defaultdict
from pathlib import Path
import sitecustomize  # noqa: F401  (node2 pandas blocker on PYTHONPATH; raises ImportError for pandas)
assert sys.modules.get('pandas') is None   # s1_dump_eval registers None for pandas; any real module would be non-None
import lightgbm as lgb
import numpy as np
import polars as pl
import pyarrow.parquet as pq
import torch
from s1_dump_eval import (MLP, PeakTransformer, NBITS, W_COMP, SEED, ce_value, estimate_bit_priors, load_query_rows, peaks_top64)

R4 = dict(params=dict(objective='lambdarank', metric='ndcg', ndcg_eval_at=[1, 5, 25], learning_rate=0.03, num_leaves=12, max_depth=4, min_data_in_leaf=120,
                      lambda_l2=20.0, extra_trees=True, feature_fraction=0.55, bagging_fraction=0.75, bagging_freq=1, lambdarank_truncation_level=25,
                      verbose=-1, num_threads=8), rounds=250)


def train_lgb_safe(tr, feats, seed, weights):   # = analyze_h2b.train_lgb; only the group sizes are cast to Int64 (numpy 2 refuses uint64 in np.repeat)
    from analyze_v3 import PARAMS, ROUNDS
    tr = tr.sort(['gid', 'cand_key'], maintain_order=True)
    g = tr.group_by('gid', maintain_order=True).agg(pl.len().cast(pl.Int64).alias('n'), pl.col('cls').first())
    cnt = dict(g.group_by('cls').len().iter_rows()); tot = sum(cnt.values())
    gw = np.asarray([weights.get(c, 0.2) / (cnt[c] / tot) for c in g['cls'].to_list()], np.float32)
    ds = lgb.Dataset(tr.select(feats).to_numpy().astype(np.float32), label=tr['label'].cast(pl.Int32).to_numpy(), group=g['n'].to_numpy(), feature_name=feats, free_raw_data=False)
    ds.set_weight(np.repeat(gw, g['n'].to_numpy()))
    return lgb.train({**PARAMS, 'seed': seed, 'bagging_seed': seed, 'feature_fraction_seed': seed}, ds, num_boost_round=ROUNDS)


def fit_r4(tr, feats, seed, weights):   # = h2g_regularized_ranker.fit_lgb (copied verbatim, num_threads 8; group sizes cast to Int64)
    df = tr.sort(['gid', 'cand_key'])
    g = df.group_by('gid', maintain_order=True).agg(pl.len().cast(pl.Int64).alias('n'), pl.col('cls').first().alias('cls'))
    cnt = g['cls'].value_counts(); nc = dict(zip(cnt['cls'].to_list(), cnt['count'].to_list())); tot = g.height
    gw = np.array([weights.get(c, 0.0) * tot / max(nc.get(c, 1), 1) for c in g['cls'].to_list()], dtype=np.float64)
    ds = lgb.Dataset(df.select(feats).to_numpy().astype(np.float32), label=df['label'].to_numpy().astype(np.int32), group=g['n'].to_numpy(),
                     weight=np.repeat(gw, g['n'].to_numpy()), free_raw_data=True)
    return lgb.train({**R4['params'], 'seed': seed, 'bagging_seed': seed, 'feature_fraction_seed': seed}, ds, num_boost_round=R4['rounds'])


def s1d_v7(raw, group_rows, train_pq, v7_dir, pi_prior, log):
    """S1d_v7_Blend per panel row (s1_dump_eval definition, CPU)."""
    from rdkit import Chem, RDLogger
    from rdkit.Chem import rdFingerprintGenerator
    RDLogger.DisableLog('rdApp.*')
    cfg = json.loads((v7_dir/'fpnet_config.json').read_text()); ad = {x: i for i, x in enumerate(cfg['adducts'])}
    rows = sorted({r for rs in group_rows.values() for r in rs}); pos = {r: i for i, r in enumerate(rows)}; data = load_query_rows(train_pq, set(rows)); n = len(rows)
    M = np.zeros((n, 64), np.float32); V = np.zeros((n, 64), np.float32); P = np.zeros(n, np.float32); NPk = np.zeros(n, np.float32); X = np.zeros((n, int(cfg['meta_dim'])), np.float32)
    for i, rid in enumerate(rows):
        r = data[rid]; prec = float(r['precursor_mz']) if r['precursor_mz'] is not None else np.nan; P[i] = prec; ce = ce_value(r.get('collision_energy_ev'))
        pol = 1.0 if str(r['ionization_mode'] or '').lower() == 'positive' else -1.0
        pm, pv = peaks_top64(r['ms2_mzs'], r['ms2_normalized_intensities'], prec); k = min(len(pm), 64)
        if k:
            M[i, :k] = pm[:k]; V[i, :k] = pv[:k]; NPk[i] = float(k)
        X[i, :4] = [prec/1000.0, pol, 0.0 if not np.isfinite(ce) else ce/100.0, float(not np.isfinite(ce))]; X[i, 4+ad.get(r['adduct'], len(cfg['adducts']))] = 1.0

    def run(model):
        model.eval(); out = []
        with torch.inference_mode():
            for s in range(0, n, 256):
                e = min(s+256, n); out.append(torch.sigmoid(model(*(torch.from_numpy(x[s:e]) for x in (M, V, X, P))).float()).numpy())
        return np.concatenate(out, 0)
    mt = PeakTransformer(int(cfg['meta_dim']), **cfg['arch']['tf']); mt.load_state_dict(torch.load(v7_dir/'fpnet_tf.pt', map_location='cpu', weights_only=True))
    mm = MLP(int(cfg['meta_dim']), **cfg['arch']['mlp']); mm.load_state_dict(torch.load(v7_dir/'fpnet_mlp.pt', map_location='cpu', weights_only=True))
    pt, pmlp = run(mt), run(mm); log(stage='fp_inference', spectra=n)
    q = {}
    for mid, rs in group_rows.items():
        ix = [pos[r] for r in rs if V[pos[r]].max() > 0]
        if ix:
            w = np.log1p(np.maximum(NPk[ix], 1.0)).astype(np.float32); w /= w.sum()+1e-12
            q[mid] = ((pt[ix]*w[:, None]).sum(0).astype(np.float32), (pmlp[ix]*w[:, None]).sum(0).astype(np.float32))
    gen = rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=NBITS, includeChirality=False); fpc = {}

    def bits(s):
        if s not in fpc:
            m = Chem.MolFromSmiles(s) if s else None; fpc[s] = None if m is None else np.asarray(list(gen.GetFingerprint(m).GetOnBits()), np.int64)
        return fpc[s]
    lpi, l1pi = np.log(pi_prior), np.log(1.0-pi_prior); out = np.zeros(raw.height, np.float32)
    by = defaultdict(list)
    for i, m in enumerate(raw['mid'].to_list()):
        by[m].append(i)
    smis = raw['cand_smiles'].to_list()
    for mid, ix in by.items():
        if mid not in q:
            continue
        on = [bits(smis[i]) for i in ix]; ok = [j for j, b in enumerate(on) if b is not None]
        if not ok:
            continue
        C = np.zeros((len(ok), NBITS), np.float32)
        for r_, j in enumerate(ok):
            C[r_, on[j]] = 1.0
        cnt = C.sum(1); p_tf, p_ml = q[mid]
        tan = lambda p: (C@p)/(p.sum()+cnt-(C@p)+1e-6)
        t_tf, t_ml = tan(p_tf), tan(p_ml)
        pe = np.clip(0.5*(p_tf+p_ml), 1e-4, 1-1e-4); lp, l1p = np.log(pe), np.log(1-pe)
        llr = C@((lp-l1p)-(lpi-l1pi)) + float((l1p-l1pi).sum())
        ref = 0.5*(t_tf+t_ml); rm, rsd = float(ref.mean()), float(ref.std())+1e-6
        csi = np.clip(rm + rsd*(llr-float(llr.mean()))/(float(llr.std())+1e-6), 0.0, 1.0)
        val = 0.25*(t_tf+t_ml) + 0.5*csi
        for r_, j in enumerate(ok):
            out[ix[j]] = val[r_]
    return out


def main():
    ap = argparse.ArgumentParser()
    for n in ('rankers', 'h2e', 'h2g', 'engine', 'pop', 'popfull', 'qnp', 'train_pq', 'freshdev_tar', 'v6_dir', 'n128_dir', 'v7_dir', 'manifest', 'out'):
        ap.add_argument('--'+n, type=Path, required=True)
    ap.add_argument('--r3-panels', type=Path, action='append', required=True); ap.add_argument('--boot', type=int, default=4000)
    ap.add_argument('--mode', choices=['full', 'a2save'], default='full')   # a2save (V27g, 30-11): train + save A2 only; read A2 x {frozen, N2} weights
    a = ap.parse_args(); a.out.mkdir(parents=True, exist_ok=True); t0 = time.monotonic()
    log = lambda **k: print(json.dumps({'t': round(time.monotonic()-t0), **k}, default=float), flush=True)
    torch.set_num_threads(8)
    from analyze_v3 import with_gid, SEEDS
    from analyze_v4 import load
    import analyze_h2b as B
    from corrected_panels import fix_rk
    from hx00b_rk_leak import rr_of
    from score_v24_holdout import add_m1
    assert hashlib.sha256(a.engine.read_bytes()).hexdigest().startswith('e82e3775'); engine = lgb.Booster(model_file=str(a.engine))
    pop = pl.read_csv(a.pop, columns=['inchikey14', 'pop'], schema_overrides={'inchikey14': pl.String, 'pop': pl.Float64}).drop_nulls().group_by('inchikey14').agg(pl.col('pop').max())
    ppop = dict(pl.read_parquet(a.popfull, columns=['std_ik14', 'pop']).group_by('std_ik14').agg(pl.col('pop').max()).iter_rows())
    meta = next(a.qnp.rglob('meta.parquet')); km_arr = np.load(meta.parent/'kingdom_mask.npy').astype(np.uint8)
    km = {k: int(v) for k, v in zip(pl.read_parquet(meta, columns=['ik14'])['ik14'].to_list(), km_arr.tolist()) if int(v) & 15}
    man = pl.read_parquet(a.manifest); cohort = dict(man.select('key', 'cohort').iter_rows())

    # --- panels + group rows ---
    gr_F, gr_R = {}, {}
    with tarfile.open(a.freshdev_tar, 'r:gz') as tf:
        mem = {m.name: m for m in tf.getmembers() if m.isfile()}
        for p in (0, 1):
            for row in pq.ParquetFile(io.BytesIO(tf.extractfile(mem[f'panels_FRESHDEV_p{p}/groups_eval{p}.parquet']).read())).read().to_pylist():
                gr_F[row['mid']] = [int(x) for x in row['rows']]
    fd_dirs = sorted({p.parents[1] for p in Path('/mnt/pmem1/casmi26/runs/s1v7/panels').rglob('panels/*.parquet')})
    rawF = with_gid(pl.concat([load(d, ['FRESHDEV']) for d in fd_dirs], how='vertical_relaxed')).filter(pl.col('cond') == 'clean')
    for d in a.r3_panels:
        for g in d.glob('groups_*.parquet'):
            for row in pl.read_parquet(g).iter_rows(named=True):
                gr_R[row['mid']] = [int(x) for x in row['rows']]
    rawR = with_gid(pl.concat([load(d, ['R3']) for d in a.r3_panels], how='vertical_relaxed')).filter(pl.col('cond') == 'clean')
    rawR = rawR.with_columns(pl.col('key').replace_strict(cohort, default=None).alias('cohort'))
    assert rawR['cohort'].null_count() == 0
    fk = set(rawF['key'].unique().to_list()); rk = set(rawR['key'].unique().to_list()); assert not fk & rk, 'FRESHDEV and R3 identities overlap'
    ex7 = set(json.loads((a.v7_dir/'fpnet_excluded_identities.json').read_text())); assert (fk | rk) <= ex7, 'not fold-safe for v7'
    log(stage='panels', freshdev_rows=rawF.height, freshdev_ids=len(fk), r3_rows=rawR.height, r3_ids=len(rk),
        r3_by_cohort=rawR.group_by('cohort').agg(pl.col('key').n_unique()).to_dicts())

    excl = set(json.loads((a.v6_dir/'fpnet_excluded_identities.json').read_text())) | set(json.loads((a.n128_dir/'fpnet_excluded_identities.json').read_text()))
    pi = estimate_bit_priors(a.train_pq, excl | fk, max_mols=25000); log(stage='priors', mean=float(pi.mean()))
    rawF = rawF.with_columns(pl.Series('fp_mlp', s1d_v7(rawF, gr_F, a.train_pq, a.v7_dir, pi, log)))
    rawR = rawR.with_columns(pl.Series('fp_mlp', s1d_v7(rawR, gr_R, a.train_pq, a.v7_dir, pi, log)))

    def prep(raw):
        df = B.prep_panel(fix_rk(raw, engine), pop, ppop, mode='h1_pcp300')
        t2row = pl.col('t2').fill_null('').cast(pl.String) != ''
        base_c = df.filter(~t2row).select('gid', 'cand_key').unique().with_columns(pl.lit(True).alias('_pic'))
        df = df.join(base_c, left_on=['gid', 'parent_key'], right_on=['gid', 'cand_key'], how='left').with_columns(pl.col('_pic').fill_null(False))
        return df.filter(~(t2row & pl.col('_pic')))
    F, R = prep(rawF), prep(rawR); del rawF, rawR
    TR = R.filter((pl.col('cohort') == 'R3TRAIN') & pl.col('label').any().over('gid')); EV = R.filter(pl.col('cohort') != 'R3TRAIN')
    log(stage='prepared', F=F.height, TR=TR.height, TR_groups=TR['gid'].n_unique(), TR_ids=TR['key'].n_unique(), EV=EV.height,
        TR_cls=TR.group_by('cls').agg(pl.col('gid').n_unique()).to_dicts())

    def bundle(root, name):
        d = next(q.parent for q in root.rglob('features.json') if q.parent.name == name)
        return json.loads((d/'features.json').read_text()), [lgb.Booster(model_file=str(m)) for m in sorted(d.glob('classmixed_ranker_seed*.txt'))]
    FROZEN = {'P': bundle(a.rankers, 'Rplusfp'), 'B': bundle(a.h2e, 'E_bal'), 'S': bundle(a.h2e, 'E_spec'),
              'R4b': bundle(a.h2g, 'R4_extratrees_bal'), 'R4s': bundle(a.h2g, 'R4_extratrees_spec')}
    shared = set(F.columns) & set(TR.columns) & set(EV.columns)
    miss = {k: sorted(set(f) - shared) for k, (f, _) in FROZEN.items()}; assert not any(miss.values()), miss
    keys_tr = sorted(TR['key'].unique().to_list(), key=lambda k: hashlib.sha256((k+'r3-lc').encode()).digest())
    ARMS = {}

    def train_set(frac, with_p=False):
        ks = set(keys_tr[:int(round(frac*len(keys_tr)))]); tr = TR.filter(pl.col('key').is_in(list(ks)))
        new = {'B': (FROZEN['B'][0], [train_lgb_safe(tr, FROZEN['B'][0], s, B.W_BAL) for s in SEEDS]),
               'S': (FROZEN['S'][0], [train_lgb_safe(tr, FROZEN['S'][0], s, B.W_BAL) for s in SEEDS]),
               'R4b': (FROZEN['R4b'][0], [fit_r4(tr, FROZEN['R4b'][0], s, B.W_BAL) for s in SEEDS]),
               'R4s': (FROZEN['R4s'][0], [fit_r4(tr, FROZEN['R4s'][0], s, B.W_BAL) for s in SEEDS])}
        if with_p:
            new['P'] = (FROZEN['P'][0], [train_lgb_safe(tr, FROZEN['P'][0], s, B.W_BAL) for s in SEEDS])
        return {**FROZEN, **new}, len(ks)
    ARMS['BASE'] = FROZEN
    WF = {'P': .40, 'B': .20, 'S': .15, 'R4b': .10, 'R4s': .15, 'pop': .15, 'm1': .28}; WN2 = {'P': .25, 'B': .10, 'S': .15, 'R4b': 0., 'R4s': .25, 'pop': .15, 'm1': .42}
    if a.mode == 'full':
        for frac in (0.25, 0.5, 1.0):
            ARMS[f'A1_{int(frac*100)}'], n_ = train_set(frac); log(stage='trained', arm=f'A1_{int(frac*100)}', identities=n_)
    ARMS['A2'], _ = train_set(1.0, with_p=True); log(stage='trained', arm='A2')
    for arm_, keys_, sub_ in (('A1_100', ('B', 'S', 'R4b', 'R4s'), 'rankers'), ('A2', ('P', 'B', 'S', 'R4b', 'R4s'), 'rankers_a2')):
        if arm_ not in ARMS:
            continue
        for k in keys_:
            f, ms = ARMS[arm_][k]; d = a.out/sub_/k; d.mkdir(parents=True, exist_ok=True); (d/'features.json').write_text(json.dumps(f))
            for s, m in zip(SEEDS, ms):
                m.save_model(str(d/f'classmixed_ranker_seed{s}.txt'))

    z = lambda c: (pl.col(c)-pl.col(c).mean().over('gid'))/(pl.col(c).std(ddof=0).over('gid')+1e-9)

    def e5(df, M, w=None):
        w = w or WF
        df = df.with_columns([pl.Series('s'+k, np.mean([m.predict(df.select(f).to_numpy().astype(np.float32), num_threads=8) for m in ms], 0).astype(np.float32)) for k, (f, ms) in M.items()])
        df = df.with_columns((w['P']*z('sP')+w['B']*z('sB')+w['S']*z('sS')+w['R4b']*z('sR4b')+w['R4s']*z('sR4s')+w['pop']*pl.col('pop_e1')).alias('E5'))
        return rr_of(df.with_columns(pl.Series('E5_M1', add_m1(df, 'E5', km, w['m1']))), pl.col('E5_M1'))

    def boot(c_rr, b_rr):
        J = b_rr.rename({'rr': 'b'}).join(c_rr.rename({'rr': 'c'}), on=['key', 'cls'], how='full', coalesce=True).fill_null(0.0)
        byc = {c: J.filter(pl.col('cls') == c).select((pl.col('c')-pl.col('b')).alias('d'))['d'].to_numpy() for c in W_COMP}
        rng = np.random.default_rng(SEED); pres = [c for c in W_COMP if len(byc[c])]
        bt = np.asarray([sum(W_COMP[c]*rng.choice(byc[c], len(byc[c])).mean() for c in pres) for _ in range(a.boot)])
        dc = {c: (float(byc[c].mean()) if len(byc[c]) else 0.0) for c in W_COMP}
        lb = lambda col: sum(W_COMP[c]*float(J.filter(pl.col('cls') == c)[col].mean()) for c in pres)
        return {'lb_base': round(lb('b'), 5), 'lb': round(lb('c'), 5), 'd_lb': round(sum(W_COMP[c]*dc[c] for c in W_COMP), 5),
                'lo90': round(float(np.quantile(bt, .05)), 5), 'hi90': round(float(np.quantile(bt, .95)), 5), 'd_class': {k: round(v, 5) for k, v in dc.items()},
                'n': {c: int(len(byc[c])) for c in W_COMP}, 'wins': int(sum((byc[c] > 1e-12).sum() for c in pres)), 'losses': int(sum((byc[c] < -1e-12).sum() for c in pres))}
    rep = {'experiment': 'R3_H2h_at_scale', 'label': 'FRESHDEV primary screen + R3EVAL secondary; fixed pools; exploratory until gate', 'arms': {}}
    sets = {'FRESHDEV': F, 'R3EVAL': EV, 'R3DEV': EV.filter(pl.col('cohort') == 'R3DEV'), 'R3HOLD': EV.filter(pl.col('cohort') == 'R3HOLD'), 'R3TRAIN_insample': TR}
    if a.mode == 'a2save':   # V27g read: N2 = V27f config (frozen rankers + N2 weights); A2N2 = V27g config
        CFG = {'BASE': (FROZEN, WF), 'N2': (FROZEN, WN2), 'A2': (ARMS['A2'], WF), 'A2N2': (ARMS['A2'], WN2)}
        sets.pop('R3TRAIN_insample'); rr = {s: {c: e5(d, M, w) for c, (M, w) in CFG.items()} for s, d in sets.items()}
        rep['arms'] = {s: {'A2N2_vs_N2': boot(rr[s]['A2N2'], rr[s]['N2']), 'A2N2_vs_BASE': boot(rr[s]['A2N2'], rr[s]['BASE']),
                           'A2_vs_BASE': boot(rr[s]['A2'], rr[s]['BASE']), 'N2_vs_BASE': boot(rr[s]['N2'], rr[s]['BASE'])} for s in sets}
        for s in sets:
            log(stage='eval_a2', set=s, **{k: (v['lb'], v['d_lb'], v['lo90'], v['d_class'].get('class2')) for k, v in rep['arms'][s].items()})
        rep['seconds'] = round(time.monotonic()-t0); (a.out/'r3_a2save_report.json').write_text(json.dumps(rep, indent=1)); log(stage='done_a2save'); return 0
    rr = {s: {arm: e5(d, M) for arm, M in ARMS.items()} for s, d in sets.items()}
    for s in sets:
        rep['arms'][s] = {arm: boot(rr[s][arm], rr[s]['BASE']) for arm in ARMS if arm != 'BASE'}
        log(stage='eval', set=s, **{arm: (r['lb'], r['d_lb'], r['lo90'], r['d_class']['class2']) for arm, r in rep['arms'][s].items()})
    f1, e1 = rep['arms']['FRESHDEV']['A1_100'], rep['arms']['R3EVAL']['A1_100']
    rep['gate'] = {'freshdev_d_lb': f1['d_lb'], 'lo90': f1['lo90'], 'class2': f1['d_class']['class2'], 'r3eval_d_lb': e1['d_lb'],
                   'passed': bool(f1['d_lb'] >= .004 and f1['lo90'] > 0 and f1['d_class']['class2'] >= -.005 and e1['d_lb'] > 0)}
    tl = rep['arms']['R3TRAIN_insample']['A1_100']['lb']; vl = f1['lb']
    rep['train_val_gap_pct'] = {'A1_100_train_vs_FRESHDEV': round(100*(tl-vl)/abs(tl), 2), 'A1_100_train_vs_R3EVAL': round(100*(tl-e1['lb'])/abs(tl), 2)}
    rep['base_parity'] = {'FRESHDEV_BASE_lb': f1['lb_base'], 'note': 'must equal the lever-lab S1d_v7_Blend LB (s1v7 verdict)'}
    def pop_share(M):   # AUDIT 30-11 (advice): gain share of popularity-type features, frozen vs retrained experts
        out = {}
        for k in ('B', 'S', 'R4b', 'R4s'):
            f, ms = M[k]; g = np.sum([m.feature_importance('gain') for m in ms], 0); tot = float(g.sum()) or 1.
            out[k] = round(float(sum(v for n, v in zip(f, g) if 'pop' in n or n in ('coconut', 'pubchem', 'pc_rank', 'pc_rank2'))/tot), 4)
        return out
    rep['pop_feature_gain_share'] = {'BASE': pop_share(ARMS['BASE']), 'A1_100': pop_share(ARMS['A1_100'])}
    rep['seconds'] = round(time.monotonic()-t0); rep['pandas_imported'] = False; rep['confirm200_opened'] = False
    (a.out/'r3_report.json').write_text(json.dumps(rep, indent=1)); log(stage='done', gate=rep['gate'], gap=rep['train_val_gap_pct'])


if __name__ == '__main__':
    sys.exit(main())
