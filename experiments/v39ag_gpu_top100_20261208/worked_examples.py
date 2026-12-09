"""V39ag worked examples: 15 per class and per outcome rubric, with every pipeline step (Claude, 8 December 2026).

Owner 08-12, received between 17:23:37Z and 17:36:48Z (commit 8ef9107 and date -u): "werk 15 voorbeelden met veel stappen uit per klasse en per rubricatie".

Out-of-fold: every R3 group (R3TRAIN + R3DEV) is scored by the fold models that never saw its identity. Folds, top-100
cut, fx expansion, kept columns, per-group z ensemble and the rank-1-lock fusion are the research notebook's (spec.json of
the A5000 run); the script first re-derives the OOF reads and compares them with report.json, so the examples show what
the models actually did. Inference only on the saved GPU-trained models; nothing is trained here.

Rubrics, fixed before any example was looked at (truth = the labelled candidate of the group):
  A improved   truth inside the top-100 cut, fused rank < incumbent rank
  B unchanged  truth inside the cut, fused rank = incumbent rank (incumbent rank 1 is locked, so it always lands here)
  C worsened   truth inside the cut, fused rank > incumbent rank
  D beyond cut truth in the pool, incumbent rank > 100: the reranker never sees it
  E not in pool no truth row in the group's pool: a recall miss upstream of all ranking
Selection inside each class x rubric: the first 15 groups in sha256('v39ag-worked|' + qgroup) order (all, if fewer).
Identities and candidates are pseudonymised (Q... / C... hashes). No pandas.
Usage: python3 worked_examples.py E5FULL_DIR MODELS_DIR OUT_DIR
"""
import hashlib, json, sys, time
from pathlib import Path

import numpy as np
import polars as pl

T0 = time.monotonic()
E5, MD, OUT = (Path(x) for x in sys.argv[1:4]); OUT.mkdir(parents=True, exist_ok=True)
spec = json.loads((MD / 'spec.json').read_text()); rep = json.loads((MD / 'report.json').read_text())
assert hashlib.sha256((MD / 'fx.py').read_bytes()).hexdigest() == spec['fx_sha256'], 'fx.py differs from the trained spec'
sys.path.insert(0, str(MD)); import fx  # noqa: E402  (the saved copy, sha-checked above)
import xgboost as xgb, catboost as cb, lightgbm as lgb  # noqa: E402

K, NFOLD, SALT = spec['k'], spec['nfold'], spec['salt']
BASE, S_INTER, KEEP, KEPT, ENS, W_RRF = spec['base'], spec['interaction_base'], spec['keep_idx'], spec['kept'], spec['ensemble'], spec['rrf_w']
W_CLASS = {'class1': 0.25, 'class2': 0.20, 'class3': 0.55}
RUBRICS = {'A': 'improved', 'B': 'unchanged', 'C': 'worsened', 'D': 'beyond the top-100 cut', 'E': 'not in the pool'}
N_EX, SEL_SALT, EPS = 15, 'v39ag-worked|', 1e-6
RAWF = [c for c in ('_e5', '_sP', '_sB', '_sS', '_sR4b', 'dmax', 'emax', 'top1cnt', 'n_hit07', 'fp_mlp', 'analog', 'pop_e1',
                    'mass_error_ppm', 'v2_int12w', 'cut_match_precision', 'logp', 'tpsa') if c in BASE]
FXTOP = [n for n, _ in rep['shadow']['top30'] if n in KEPT][:10]
log = lambda **kw: print(json.dumps(dict(kw, t=round(time.monotonic() - T0, 1)), default=str), flush=True)
pseud = lambda s, p: p + hashlib.sha256(str(s).encode()).hexdigest()[:8]

# 1. panels exactly as the research notebook loads them (cohorts R3TRAIN + R3DEV; incumbent order = baseline, ordinal)
files = sorted(E5.glob('r3_p0[0-7].parquet')); assert len(files) == 8, files
want = list(dict.fromkeys(['_group', 'key', 'cls', 'cohort', 'cand_key', 'label', 'baseline', 'n_cand', 'n_spectra'] + BASE
                          + ['pc_rank', 'parent_pop', 'pop', 'pc_pop', 'truth_pc_rank', 'truth_parent_pop', 'truth_pc_pop']))
frames = []
for f in files:
    have = pl.read_parquet_schema(f)
    d = pl.read_parquet(f, columns=[c for c in want if c in have]).filter(pl.col('cohort').is_in(['R3TRAIN', 'R3DEV']))
    frames.append(d.with_columns((pl.lit(f.stem + '_') + pl.col('_group').cast(pl.Utf8)).alias('qgroup')))
R3 = pl.concat(frames, how='vertical_relaxed')
R3 = R3.with_columns(pl.col('baseline').rank('ordinal', descending=True).over('qgroup').alias('brank')).sort(['qgroup', 'brank'])
R3 = R3.with_columns(pl.when(pl.col('pc_rank') > 0).then(pl.lit('PubChem'))
                       .when((pl.col('parent_pop') > 0) | ((pl.col('pop_e1') - (pl.col('parent_pop') - 1.0)).abs() < EPS)).then(pl.lit('expansion'))
                       .otherwise(pl.lit('catalogue')).alias('channel'))
R3K = R3.filter(pl.col('brank') <= K)
keys = sorted(R3K['key'].unique().to_list())
fold_of = {k: int(hashlib.sha256((SALT + k).encode()).hexdigest(), 16) % NFOLD for k in keys}
R3K = R3K.with_columns(pl.col('key').replace_strict(fold_of, return_dtype=pl.Int8).alias('fold'))
G3 = R3K.group_by('qgroup', maintain_order=True).agg(pl.len().alias('n'), pl.col('cls').first(), pl.col('key').first(), pl.col('fold').first(), pl.col('cohort').first())
S3 = G3['n'].to_numpy().astype(np.int64); ST3 = np.concatenate([[0], np.cumsum(S3)[:-1]])
Y3 = (R3K['label'].to_numpy() > 0).astype(np.int32); B3 = R3K['baseline'].to_numpy().astype(np.float64)
RF3 = R3K['fold'].to_numpy(); GC3 = G3['cls'].to_numpy()
log(stage='panels', rows=R3.height, cut_rows=R3K.height, groups=len(S3), identities=len(keys))

# 2. expansion with the trained spec, then out-of-fold predictions of every fold model (the submission notebook's load path)
Xb = np.nan_to_num(R3K.select(BASE).to_numpy().astype(np.float64), nan=0.0, posinf=0.0, neginf=0.0)
X3, FXN = fx.expand(Xb, S3, BASE, inter=S_INTER); assert FXN == spec['fx_names'], 'expanded names differ from the spec'
XK = np.ascontiguousarray(X3[:, KEEP]); del X3


def zgroup(s, sizes):
    out, p = np.empty(len(s)), 0
    for n in sizes:
        v = s[p:p + n].astype(np.float64); sd = v.std(); out[p:p + n] = (v - v.mean()) / (sd if sd > 1e-12 else 1.0); p += n
    return out


def rr25(score, y, sizes):
    out, p = np.zeros(len(sizes)), 0
    for j, n in enumerate(sizes):
        s, l = score[p:p + n], y[p:p + n]; p += n
        if l.max() > 0:
            o = np.argsort(-s, kind='mergesort')[:25]; h = np.flatnonzero(l[o] > 0)
            out[j] = 1.0 / (h[0] + 1) if len(h) else 0.0
    return out


def wcomp(rr, cls):
    r = {c: (round(float(rr[cls == c].mean()), 4) if (cls == c).any() else None) for c in W_CLASS}
    r['wcomp'] = round(sum(W_CLASS[c] * (r[c] or 0.0) for c in W_CLASS), 4); return r


def lock_rrf(model, inc, sizes, w):
    out, p = np.empty(len(model)), 0
    for n in sizes:
        b, m = inc[p:p + n], model[p:p + n]
        rb = np.argsort(np.argsort(-b, kind='mergesort'), kind='mergesort') + 1
        rm = np.argsort(np.argsort(-m, kind='mergesort'), kind='mergesort') + 1
        r = (-rm.astype(float)) if w is None else (1.0 / (3.0 + rb) + w / (3.0 + rm))
        r[rb == 1] = 1e9; out[p:p + n] = r; p += n
    return out


rowfold = RF3.astype(np.int64)
OOF, XGBM = {n: np.full(len(Y3), np.nan) for n in ENS}, {}
for name in ENS:
    for k in range(NFOLD):
        te = np.flatnonzero(rowfold == k)
        if name.startswith('xgb'):
            m = xgb.XGBRanker(); m.load_model(str(MD / f'{name}_f{k}.json')); m.set_params(device='cpu', n_jobs=16); p = m.predict(XK[te])
            if name == 'xgb_fx':
                XGBM[k] = m
        elif name.startswith('cb'):
            m = cb.CatBoostRanker(); m.load_model(str(MD / f'{name}_f{k}.cbm')); p = m.predict(XK[te], thread_count=16)
        else:
            p = lgb.Booster(model_file=str(MD / f'{name}_f{k}.txt')).predict(XK[te], num_threads=16)
        OOF[name][te] = p
    assert np.isfinite(OOF[name]).all(), name
Z = {n: zgroup(OOF[n], S3) for n in ENS}
ENSZ = np.mean([Z[n] for n in ENS], 0)
FUSED = lock_rrf(ENSZ, B3, S3, W_RRF)
check = {'incumbent': wcomp(rr25(B3, Y3, S3), GC3), 'ens': wcomp(rr25(ENSZ, Y3, S3), GC3), 'fused': wcomp(rr25(FUSED, Y3, S3), GC3)}
for n in ENS:
    check[n] = wcomp(rr25(OOF[n], Y3, S3), GC3)
ref = {'incumbent': rep['cv']['incumbent'], 'ens': rep['cv']['ens']['oof'], 'fused': rep['fusion']['grid'][str(W_RRF)]}
ref.update({n: rep['cv'][n]['oof'] for n in ENS})
diff = {n: round(abs(check[n]['wcomp'] - ref[n]['wcomp']), 4) for n in check}
log(stage='oof_reproduction', check=check, report=ref, abs_diff=diff)
assert max(diff.values()) <= 0.002, ('saved models do not reproduce the research OOF reads', diff)

# 3. rubric of every R3 group (all groups of the full pool, not only those with a truth inside the cut)
grp = {q: j for j, q in enumerate(G3['qgroup'].to_list())}
full_g = R3.group_by('qgroup', maintain_order=True).agg(
    pl.col('cls').first(), pl.col('cohort').first(), pl.len().alias('pool'),
    pl.col('brank').filter(pl.col('label') > 0).min().alias('truth_brank'))
rub, rank0, rank1 = {}, {}, {}
for q, cls, coh, pool, tb in full_g.iter_rows():
    if tb is None:
        rub[q] = 'E'; continue
    if tb > K:
        rub[q] = 'D'; rank0[q] = int(tb); continue
    j = grp[q]; a, n = ST3[j], S3[j]; y = Y3[a:a + n]
    o = np.argsort(-FUSED[a:a + n], kind='mergesort'); r1 = int(np.flatnonzero(y[o] > 0)[0]) + 1
    rank0[q], rank1[q] = int(tb), r1
    rub[q] = 'A' if r1 < tb else 'B' if r1 == tb else 'C'
rr = lambda r: (1.0 / r) if (r is not None and r <= 25) else 0.0
overview = {}
for cls in W_CLASS:
    qs = [q for q, c in zip(full_g['qgroup'].to_list(), full_g['cls'].to_list()) if c == cls]
    row = {}
    for r in RUBRICS:
        sel = [q for q in qs if rub[q] == r]
        d = [rr(rank1.get(q)) - rr(rank0.get(q)) for q in sel]
        row[r] = dict(groups=len(sel), share=round(len(sel) / max(len(qs), 1), 4), mean_rr_before=round(float(np.mean([rr(rank0.get(q)) for q in sel])), 4) if sel else None,
                      mean_rr_after=round(float(np.mean([rr(rank1.get(q, rank0.get(q))) if r in 'ABC' else rr(rank0.get(q)) for q in sel])), 4) if sel else None,
                      sum_rr_delta=round(float(np.sum(d)), 3) if r in 'ABC' else 0.0)
    overview[cls] = dict(groups=len(qs), rubrics=row)
log(stage='rubrics', overview=overview)

# 4. the worked examples
Rd = {q: g for (q,), g in R3.group_by(['qgroup'])}
RANKERS = {'xgb_fx': 'XGBoost', 'cb_fx': 'CatBoost', 'lgb_fx': 'LightGBM'}


def fmt(v):
    v = float(v)
    return f'{v:.0f}' if v == int(v) and abs(v) < 1e6 else f'{v:.3g}'


def example(q):
    g = Rd[q].sort('brank'); cls = g['cls'][0]; r = rub[q]; ex = dict(qid=pseud(q, 'Q'), cls=cls, rubric=r, rubric_name=RUBRICS[r], cohort=g['cohort'][0])
    ex['fold'] = fold_of.get(g['key'][0])
    ch = dict(g.group_by('channel').len().iter_rows())
    t = g.filter(pl.col('label') > 0)
    # step 1: query and pool
    s1 = dict(pool=g.height, n_cand=int(g['n_cand'][0]) if 'n_cand' in g.columns else None, n_spectra=int(g['n_spectra'][0]) if 'n_spectra' in g.columns else None,
              channels={c: int(ch.get(c, 0)) for c in ('catalogue', 'expansion', 'PubChem')})
    if cls == 'class3':
        tpr, tpp = g['truth_pc_rank'][0], g['truth_parent_pop'][0]
        if t.height:
            via = 'expansion' if abs(float(t['pop_e1'][0]) - (float(t['truth_parent_pop'][0]) - 1.0)) < EPS else 'PubChem'
        else:
            via = 'PubChem' if (tpr or 0) and tpr <= 300 else ('expansion' if (tpp or 0) > 0 else 'none')
        s1['truth_test_channel'] = via; s1['truth_pc_rank'] = int(tpr) if tpr is not None else None
        s1['panel_note'] = 'class-3 truth row is the catalogue record in the panel (pop_e1 already test-like; pop/parent_pop/pc_* not used by V39ag)'
    else:
        s1['truth_test_channel'] = 'catalogue'
    ex['step1_query_pool'] = s1
    # step 2: incumbent order
    top3 = g.head(3)
    s2 = dict(top3=[dict(cid=pseud(k, 'C'), channel=c, baseline=round(float(b), 4), truth=bool(l > 0)) for k, c, b, l in zip(top3['cand_key'], top3['channel'], top3['baseline'], top3['label'])])
    if t.height:
        s2.update(truth_rank=int(t['brank'][0]), truth_baseline=round(float(t['baseline'][0]), 4), gap_to_top1=round(float(t['baseline'][0] - g['baseline'][0]), 4))
    ex['step2_incumbent'] = s2
    # step 3: the top-100 cut
    ex['step3_cut'] = dict(kept=min(g.height, K), of=g.height, truth_inside=bool(t.height and t['brank'][0] <= K),
                           baseline_at_cut=round(float(g['baseline'][min(g.height, K) - 1]), 4))
    if not t.height:
        ex['step9_outcome'] = dict(rank_before=None, rank_after=None, rr_before=0.0, rr_after=0.0,
                                   note='no truth row in the pool: no ranking stage can recover it')
        return ex
    tb = int(t['brank'][0]); top1 = g.head(1)
    within = g.filter(pl.col('brank') <= K)
    ex['step4_raw_evidence'] = [dict(feature=f, truth=round(float(np.nan_to_num(t[f][0])), 4), top1=round(float(np.nan_to_num(top1[f][0])), 4),
                                     truth_rank_in_cut=int((np.nan_to_num(within[f].to_numpy().astype(np.float64)) > float(np.nan_to_num(t[f][0]))).sum()) + 1)
                                for f in RAWF]
    if tb > K:
        ex['step9_outcome'] = dict(rank_before=tb, rank_after=tb, rr_before=0.0, rr_after=0.0,
                                   note=f'incumbent rank {tb} > {K}: outside the rerank depth; the reranker cannot move it')
        return ex
    j = grp[q]; a, n = ST3[j], S3[j]; ti = a + tb - 1; ii = a
    assert Y3[ti] == 1
    ex['step5_expanded'] = [dict(feature=f, truth=round(float(XK[ti, KEPT.index(f)]), 4), top1=round(float(XK[ii, KEPT.index(f)]), 4)) for f in FXTOP]
    s6 = {}
    for name in ENS:
        zz = Z[name][a:a + n]; s6[RANKERS.get(name, name)] = dict(z_truth=round(float(zz[tb - 1]), 3), z_top1=round(float(zz[0]), 3),
                                                                    rank_truth=int((zz > zz[tb - 1]).sum()) + 1)
    ez = ENSZ[a:a + n]; s6['ensemble'] = dict(z_truth=round(float(ez[tb - 1]), 3), z_top1=round(float(ez[0]), 3), rank_truth=int((ez > ez[tb - 1]).sum()) + 1)
    ex['step6_rankers'] = s6
    m = XGBM[int(RF3[ti])]; bi = int(m.best_iteration)
    contrib = m.get_booster().predict(xgb.DMatrix(XK[[ti, ii]]), pred_contribs=True, iteration_range=(0, bi + 1))
    dlt = contrib[0, :-1] - contrib[1, :-1]; order = np.argsort(-np.abs(dlt))[:6]
    ex['step7_xgb_drivers'] = dict(fold_model=int(RF3[ti]), margin_truth_minus_top1=round(float(contrib[0].sum() - contrib[1].sum()), 3),
                                   top=[dict(feature=KEPT[i], delta=round(float(dlt[i]), 3), truth=round(float(XK[ti, i]), 4), top1=round(float(XK[ii, i]), 4)) for i in order])
    fo = np.argsort(-FUSED[a:a + n], kind='mergesort')
    ck = R3K['cand_key'][int(a):int(a + n)].to_list(); chn = R3K['channel'][int(a):int(a + n)].to_list()
    ex['step8_fusion'] = dict(lock='incumbent rank 1 stays rank 1', w_rrf=W_RRF, rule='below rank 1: ensemble order' if W_RRF is None else f'RRF 1/(3+r_inc) + {W_RRF}/(3+r_model)',
                              final_top3=[dict(cid=pseud(ck[i], 'C'), channel=chn[i], truth=bool(Y3[a + i]), incumbent_rank=int(i) + 1) for i in fo[:3]])
    r1 = rank1[q]
    ex['step9_outcome'] = dict(rank_before=tb, rank_after=r1, rr_before=round(rr(tb), 4), rr_after=round(rr(r1), 4))
    return ex


EX = []
for cls in W_CLASS:
    for r in RUBRICS:
        qs = sorted((q for q, c in zip(full_g['qgroup'].to_list(), full_g['cls'].to_list()) if c == cls and rub[q] == r),
                    key=lambda q: hashlib.sha256((SEL_SALT + q).encode()).hexdigest())[:N_EX]
        EX.extend(example(q) for q in qs)
res = dict(owner_request='werk 15 voorbeelden met veel stappen uit per klasse en per rubricatie (08-12-2026)', rubrics=RUBRICS,
           selection=f"first {N_EX} per class x rubric in sha256('{SEL_SALT}' + qgroup) order", k=K, rrf_w=W_RRF, ensemble=ENS,
           raw_features=RAWF, fx_top=FXTOP, oof_reproduction=dict(check=check, report=ref, abs_diff=diff), overview=overview,
           examples=EX, seconds=round(time.monotonic() - T0, 1))
(OUT / 'worked_examples.json').write_text(json.dumps(res, indent=1, default=str))
log(stage='done', examples=len(EX), per_cell={f'{c}|{r}': sum(1 for e in EX if e['cls'] == c and e['rubric'] == r) for c in W_CLASS for r in RUBRICS})
