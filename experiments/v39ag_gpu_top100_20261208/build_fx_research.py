#!/usr/bin/env python3
"""Build the V39ag-FX research notebook (Claude, 8 December 2026). GPU only (Kaggle T4); no driver, no submission.

What it does, on the e5full panels (develuse/casmi26-e5full-foldsafe):
1. top-K groups (K=100) by the panel incumbent `baseline`; truth coverage at K per class;
2. 5-fold identity CV over R3TRAIN+R3DEV (`key` = identity; one identity never spans two folds); FRESHDEV untouched;
3. panel data research: within/between variance per feature, truth shift within groups, identity x draw stability;
4. feature expansion fx.py (no divisions): within, powers 2-4, group moments M2-M4, gaps, lag, ranks, pair and
   triple products of centred top features (chosen on fold-0 training rows);
5. shadow pruning (matched-distribution permuted copies, XGBoost GPU, 90th percentile of shadow total gain);
6. CV with inner early-stopping fold: XGBoost rank:ndcg (topk pairs, truncation K), CatBoost YetiRank (GPU),
   LightGBM lambdarank (GPU, truncation K; skipped, not run on CPU, if the GPU build is absent); train/val/gap per fold;
7. ensemble (per-group z mean) and incumbent fusion (rank-1 lock + RRF weight chosen on OOF);
8. FRESHDEV read with the fold models; saves models + spec + report to /kaggle/working/v39ag_fx.
Usage: python3 build_fx_research.py --exclude a,b,c --degenerate d,e   (features left out of BASE)
"""
import argparse, hashlib, json
from pathlib import Path

HERE = Path(__file__).resolve().parent
SLUG = 'casmi26-v39ag-fx-research'
DATASET = 'develuse/casmi26-e5full-foldsafe'


def md(s):
    return {'cell_type': 'markdown', 'metadata': {}, 'source': s.strip('\n').splitlines(True)}


def code(s):
    return {'cell_type': 'code', 'execution_count': None, 'metadata': {}, 'outputs': [], 'source': s.strip('\n').splitlines(True)}


def cells(exclude, degenerate, fx_src, class3_fix=False, tag='v39ag'):
    fx_sha = hashlib.sha256(fx_src.encode()).hexdigest()
    C = []
    C.append(md('''
# V39ag-FX research: top-100 learning-to-rank with expanded features (GPU only)
Owner 08-12-2026: continue the line from V39af (next letter V39ag); rank 100, not 25; no CPU variants; fix the missing
features; feature expansion with higher-order moments and multiplications (no divisions), triple interactions and panel
data research. This notebook trains and reads on the e5full panels only. It makes no submission; the V39ag submission
notebook loads the models it saves. Pre-registration: experiments/v39ag_gpu_top100_20261208/PREREG_V39AG.md.
''' + ('''
**V39ah (class-3 fix):** the ported features pop, parent_pop and pc_pop are corrected on class-3 truth rows before any
use. Those rows are the truth's catalogue record in the panels; at test time a novel truth arrives through PubChem or
expansion. The channel comes from pop_e1, which HX-00 already set test-like (PREREG addendum 17:23 UTC, commit 8ef9107).
''' if class3_fix else '')))
    C.append(code(f'''
import hashlib, json, os, subprocess, sys, time
from itertools import combinations
from pathlib import Path
import numpy as np
import polars as pl
T0 = time.monotonic()
K = 100                                  # rerank depth (owner); the output stays 25 (MRR@25)
NFOLD, SALT, SEED = 5, 'casmi26-v39ag-cv5|', 20261208
W_CLASS = {{'class1': 0.25, 'class2': 0.20, 'class3': 0.55}}
META = {{'_group', 'key', 'cls', 'mid', 'catv', 'cond', 'cohort', 'cand_key', 'label', 'draw', 'n_cand', 'n_spectra', 'baseline'}}
TOK = ('truth_', 'inchikey', 'cand_key', 'cohort', 'label')
EXCLUDE = {sorted(exclude)!r}            # panel features the test-time dump cannot compute identically
DEGENERATE = {sorted(degenerate)!r}      # constant in the production dump while they vary in the panels
N_INTER = 16                             # base features for pair and triple products
CLASS3_FIX = {class3_fix!r}                    # V39ah: test-like pop / parent_pop / pc_pop on class-3 truth rows
MIN_KEEP, MAX_KEEP, SHADOW_PCT = 48, 600, 90.0
E5 = next(p.parent for p in Path('/kaggle/input').rglob('r3_p00.parquet'))
OUT = Path('/kaggle/working/v39ag_fx'); OUT.mkdir(parents=True, exist_ok=True)
REPORT = {{'k': K, 'nfold': NFOLD, 'salt': SALT, 'exclude': EXCLUDE, 'degenerate': DEGENERATE, 'n_inter': N_INTER, 'class3_fix': CLASS3_FIX, 'tag': {tag!r}}}
def log(**kw):
    kw['t'] = round(time.monotonic() - T0, 1); print(json.dumps(kw, default=str), flush=True)
'''))
    C.append(code('''
smi = subprocess.run(['nvidia-smi', '--query-gpu=name,memory.total', '--format=csv,noheader'], capture_output=True, text=True)
assert smi.returncode == 0 and smi.stdout.strip(), 'V39ag runs on GPU only (owner 08-12: no CPU variants)'
import xgboost as xgb, catboost as cb, lightgbm as lgb
REPORT['env'] = dict(gpu=smi.stdout.strip(), xgboost=xgb.__version__, catboost=cb.__version__, lightgbm=lgb.__version__, polars=pl.__version__)
log(stage='env', **REPORT['env'])
'''))
    C.append(md('## 1. Panels: load, incumbent order, top-100 cut'))
    C.append(code('''
r3 = sorted(E5.glob('r3_p0[0-7].parquet')); fr = sorted(E5.glob('FRESHDEV_panels_FRESHDEV_p[0-1].parquet'))
assert len(r3) == 8 and len(fr) == 2, (r3, fr)
ALLF = [c for c in pl.read_parquet_schema(r3[0]) if c not in META and not any(t in c.lower() for t in TOK)]
BASE = [c for c in ALLF if c not in EXCLUDE and c not in DEGENERATE]
REPORT['features'] = dict(panel=len(ALLF), base=len(BASE), base_list=BASE)

FIXCOLS = ['truth_pc_pop', 'truth_parent_pop'] if CLASS3_FIX else []
REPORT['class3_fix_counts'] = {}

def class3_fix(d, name):
    """Class-3 truth rows: pop -> 0; the pop_e1 channel (set test-like by HX-00) picks parent_pop or pc_pop."""
    e = 1e-6
    c3t = (pl.col('cls') == 'class3') & (pl.col('label') > 0)
    via_exp = c3t & ((pl.col('pop_e1') - (pl.col('truth_parent_pop') - 1.0)).abs() < e)
    via_pc = c3t & ~via_exp & ((pl.col('pop_e1') - pl.col('truth_pc_pop')).abs() < e)
    def unexplained(src_pc):
        return ~(((pl.col('pop_e1') - pl.col('pop')).abs() < e) | ((pl.col('pop_e1') - (pl.col('parent_pop') - 1.0)).abs() < e)
                 | (src_pc & ((pl.col('pop_e1') - pl.col('pc_pop')).abs() < e)))
    n = d.select(c3t.sum().alias('c3_truths'), via_exp.sum().alias('via_expansion'), via_pc.sum().alias('via_pubchem'),
                 unexplained(pl.col('pc_rank') > 0).sum().alias('unexplained_before')).row(0, named=True)
    assert n['c3_truths'] == n['via_expansion'] + n['via_pubchem'], ('class-3 truth without a pop_e1 channel', name, n)
    d = d.with_columns(pl.when(c3t).then(0.0).otherwise(pl.col('pop')).alias('pop'),
                       pl.when(via_exp).then(pl.col('truth_parent_pop')).when(c3t).then(0.0).otherwise(pl.col('parent_pop')).alias('parent_pop'),
                       pl.when(via_pc).then(pl.col('truth_pc_pop')).when(c3t).then(0.0).otherwise(pl.col('pc_pop')).alias('pc_pop'))
    n['unexplained_after'] = int(d.select(unexplained((pl.col('pc_rank') > 0) | via_pc).sum()).item())
    assert n['unexplained_after'] == 0, ('pop_e1 source test still fires after the class-3 fix', name, n)
    REPORT['class3_fix_counts'][name] = {k: int(v) for k, v in n.items()}
    return d.drop(FIXCOLS)

def load(files, cohorts):
    out = []
    for f in files:
        d = pl.read_parquet(f, columns=['_group', 'key', 'cls', 'cohort', 'cand_key', 'label', 'baseline'] + ALLF + FIXCOLS)
        if CLASS3_FIX:
            d = class3_fix(d, f.stem)
        d = d.filter(pl.col('cohort').is_in(cohorts))
        out.append(d.with_columns((pl.lit(f.stem + '_') + pl.col('_group').cast(pl.Utf8)).alias('qgroup')))
    d = pl.concat(out, how='vertical_relaxed')
    d = d.with_columns(pl.col('baseline').rank('ordinal', descending=True).over('qgroup').alias('brank'))
    return d.sort(['qgroup', 'brank'])

R3 = load(r3, ['R3TRAIN', 'R3DEV']); FH = load(fr, ['FRESHDEV'])

def coverage(d):
    g = d.group_by('qgroup').agg(pl.col('cls').first(), pl.col('brank').filter(pl.col('label') > 0).min().alias('tr'))
    res = {}
    for c in sorted(g['cls'].unique().to_list()):
        t = g.filter(pl.col('cls') == c)['tr'].to_numpy().astype(float)
        res[c] = dict(groups=len(t), r1=float(np.mean(t <= 1)), r25=float(np.mean(t <= 25)), r100=float(np.mean(t <= K)), any=float(np.mean(np.isfinite(t))))
    return res

REPORT['coverage'] = dict(r3=coverage(R3), freshdev=coverage(FH))
R3K = R3.filter(pl.col('brank') <= K); FHK = FH.filter(pl.col('brank') <= K)
del R3, FH
log(stage='panels', r3_rows=R3K.height, fresh_rows=FHK.height, base=len(BASE), coverage=REPORT['coverage'], class3_fix=REPORT['class3_fix_counts'])
'''))
    C.append(md('## 2. Identity folds (one identity never spans two folds; FRESHDEV stays out)'))
    C.append(code('''
keys = sorted(R3K['key'].unique().to_list())
fold_of = {k: int(hashlib.sha256((SALT + k).encode()).hexdigest(), 16) % NFOLD for k in keys}
R3K = R3K.with_columns(pl.col('key').replace_strict(fold_of, return_dtype=pl.Int8).alias('fold'))
FHK = FHK.with_columns(pl.lit(-1, dtype=pl.Int8).alias('fold'))
assert R3K.group_by('key').agg(pl.col('fold').n_unique().alias('nf'))['nf'].max() == 1
fresh_keys = set(FHK['key'].unique().to_list())
REPORT['folds'] = dict(identities=len(keys), per_fold=[sum(1 for k in keys if fold_of[k] == f) for f in range(NFOLD)],
                       r3_fresh_identity_overlap=len(set(keys) & fresh_keys), fresh_identities=len(fresh_keys))
log(stage='folds', **REPORT['folds'])

def gframe(d):
    return d.group_by('qgroup', maintain_order=True).agg(pl.len().alias('n'), pl.col('cls').first(), pl.col('key').first(), pl.col('fold').first())

G3, GF = gframe(R3K), gframe(FHK)
S3, SF = G3['n'].to_numpy().astype(np.int64), GF['n'].to_numpy().astype(np.int64)
Q3, QF = np.repeat(np.arange(len(S3)), S3), np.repeat(np.arange(len(SF)), SF)
Y3, YF = (R3K['label'].to_numpy() > 0).astype(np.int32), (FHK['label'].to_numpy() > 0).astype(np.int32)
B3, BF = R3K['baseline'].to_numpy().astype(np.float64), FHK['baseline'].to_numpy().astype(np.float64)
RF3 = R3K['fold'].to_numpy(); GC3, GCF = G3['cls'].to_numpy(), GF['cls'].to_numpy(); GFOLD = G3['fold'].to_numpy()
'''))
    C.append(md('## 3. Panel data research (descriptive; ratios here are report statistics, not model features)'))
    C.append(code('''
Xb = np.nan_to_num(R3K.select(BASE).to_numpy().astype(np.float64), nan=0.0, posinf=0.0, neginf=0.0)
st = np.concatenate([[0], np.cumsum(S3)[:-1]])
Wb = Xb - (np.add.reduceat(Xb, st, 0) / S3[:, None])[Q3]
ss_w, ss_t = (Wb ** 2).sum(0), ((Xb - Xb.mean(0)) ** 2).sum(0)
pos = Y3 > 0
sd_w = np.sqrt(ss_w / len(Xb))
shift = Wb[pos].mean(0)
eff = np.where(sd_w > 0, shift / np.where(sd_w > 0, sd_w, 1.0), 0.0)
REPORT['panel_research'] = dict(
    within_share={f: round(float(a / b), 4) if b > 0 else None for f, a, b in zip(BASE, ss_w, ss_t)},
    truth_within_effect_top20=[(BASE[i], round(float(eff[i]), 3)) for i in np.argsort(-np.abs(eff))[:20]],
    zero_within_variance=[f for f, a in zip(BASE, ss_w) if a == 0.0])
log(stage='panel_within_between', top=REPORT['panel_research']['truth_within_effect_top20'][:8], zero_within=REPORT['panel_research']['zero_within_variance'])
'''))
    C.append(code('''
# identity x draw panel: the same identity recurs in several draws (groups); how stable are features and the truth rank?
pd_ = R3K.select(['key', 'cand_key', 'qgroup'] + BASE)
per = pd_.group_by(['key', 'cand_key']).agg([pl.len().alias('n_obs')] + [pl.col(c).cast(pl.Float64).std().alias(c) for c in BASE])
per = per.filter(pl.col('n_obs') > 1)
sd_all = pd_.select([pl.col(c).cast(pl.Float64).std() for c in BASE]).row(0)
instab = {c: (round(float(per[c].mean() / s), 4) if s and s > 0 else None) for c, s in zip(BASE, sd_all)}
tr = R3K.filter(pl.col('label') > 0).group_by(['key', 'qgroup']).agg(pl.col('brank').min())
trs = tr.group_by('key').agg(pl.col('brank').std().alias('sd'), pl.col('brank').mean().alias('mu'), pl.len().alias('draws')).filter(pl.col('draws') > 1)
REPORT['panel_research'].update(identity_draw_pairs=per.height, draw_instability=instab,
                                truth_rank_sd_within_identity=float(trs['sd'].mean()) if trs.height else None, identities_multi_draw=trs.height)
log(stage='panel_identity_draw', pairs=per.height, truth_rank_sd=REPORT['panel_research']['truth_rank_sd_within_identity'],
    most_unstable=sorted([(v, c) for c, v in instab.items() if v is not None])[-6:])
del pd_, per
'''))
    C.append(md('## 4. Feature expansion (fx.py, no divisions)'))
    C.append(code(f'''
FX_SRC = {fx_src!r}
assert hashlib.sha256(FX_SRC.encode()).hexdigest() == {fx_sha!r}
Path('/kaggle/working/fx.py').write_text(FX_SRC)
sys.path.insert(0, '/kaggle/working')
import fx
print(fx.self_test())
REPORT['fx_sha256'] = {fx_sha!r}
'''))
    C.append(code('''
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

def boot(a, b, cls, n=4000, seed=SEED):
    rng, d = np.random.default_rng(seed), np.zeros(n)
    for c, w in W_CLASS.items():
        i = np.flatnonzero(cls == c)
        if len(i):
            d += w * (a - b)[i][rng.integers(0, len(i), (n, len(i)))].mean(1)
    return dict(mean=round(float(d.mean()), 4), lo95=round(float(np.percentile(d, 2.5)), 4), hi95=round(float(np.percentile(d, 97.5)), 4), p_gt0=round(float((d > 0).mean()), 4))

def zgroup(s, sizes):
    out, p = np.empty(len(s)), 0
    for n in sizes:
        v = s[p:p + n].astype(np.float64); sd = v.std(); out[p:p + n] = (v - v.mean()) / (sd if sd > 1e-12 else 1.0); p += n
    return out

def sizes_of(q):
    return np.unique(q, return_counts=True)[1]

def fit_xgb(Xt, yt, qt, Xv, yv, qv):
    m = xgb.XGBRanker(objective='rank:ndcg', tree_method='hist', device='cuda', lambdarank_pair_method='topk',
                      lambdarank_num_pair_per_sample=K, n_estimators=2000, learning_rate=0.05, max_depth=6, min_child_weight=1.0,
                      subsample=0.8, colsample_bytree=0.8, reg_lambda=2.0, max_bin=128, eval_metric='map@25',
                      early_stopping_rounds=100, random_state=SEED)
    m.fit(Xt, yt, qid=qt, eval_set=[(Xv, yv)], eval_qid=[qv], verbose=False)
    return m

def fit_cb(Xt, yt, qt, Xv, yv, qv):
    m = cb.CatBoostRanker(loss_function='YetiRank', task_type='GPU', devices='0', iterations=2000, learning_rate=0.06, depth=6,
                          l2_leaf_reg=3.0, border_count=128, eval_metric='NDCG:top=25', od_type='Iter', od_wait=100,
                          random_seed=SEED, verbose=0, use_best_model=True)
    m.fit(cb.Pool(Xt, yt, group_id=qt), eval_set=cb.Pool(Xv, yv, group_id=qv))
    return m

def fit_lgb(Xt, yt, qt, Xv, yv, qv):
    m = lgb.LGBMRanker(objective='lambdarank', device_type='gpu', lambdarank_truncation_level=K, metric='map', n_estimators=2000,
                       learning_rate=0.05, num_leaves=63, max_depth=7, min_child_samples=40, subsample=0.8, subsample_freq=1,
                       colsample_bytree=0.8, reg_lambda=2.0, max_bin=63, random_state=SEED, verbose=-1)
    m.fit(Xt, yt, group=sizes_of(qt), eval_set=[(Xv, yv)], eval_group=[sizes_of(qv)], eval_at=[25],
          callbacks=[lgb.early_stopping(100, first_metric_only=True, verbose=False)])
    return m

def best_iter(m):
    for a in ('best_iteration', 'best_iteration_'):
        v = getattr(m, a, None)
        if v is not None:
            return int(v)
    return int(m.get_best_iteration())

F0_TR = (RF3 != 0) & (RF3 != 1); F0_VA = RF3 == 1      # fold-0 split used for choosing S and for shadow pruning
'''))
    C.append(code('''
# interaction base S: the N_INTER most important BASE features of an XGBoost GPU fit on fold-0 training rows only
m0 = fit_xgb(Xb[F0_TR].astype(np.float32), Y3[F0_TR], Q3[F0_TR], Xb[F0_VA].astype(np.float32), Y3[F0_VA], Q3[F0_VA])
g0 = m0.get_booster().get_score(importance_type='total_gain')
imp0 = np.array([g0.get(f'f{i}', 0.0) for i in range(len(BASE))])
S_INTER = [BASE[i] for i in np.argsort(-imp0)[:N_INTER] if imp0[i] > 0]
REPORT['interaction_base'] = S_INTER
log(stage='interaction_base', S=S_INTER, best_iter=best_iter(m0))
'''))
    C.append(code('''
X3, FXN = fx.expand(Xb, S3, BASE, inter=S_INTER)
XbF = np.nan_to_num(FHK.select(BASE).to_numpy().astype(np.float64), nan=0.0, posinf=0.0, neginf=0.0)
XF, FXN_F = fx.expand(XbF, SF, BASE, inter=S_INTER)
assert FXN == FXN_F
REPORT['fx'] = dict(n_expanded=len(FXN), blocks=list(fx.BLOCKS), pairs=sum(c.startswith('pair__') for c in FXN), triples=sum(c.startswith('triple__') for c in FXN))
log(stage='expand', **REPORT['fx'], gb=round(X3.nbytes / 2**30, 2))
'''))
    C.append(md('## 5. Shadow pruning (permuted copies with matched marginals, fold-0 training rows)'))
    C.append(code('''
rng = np.random.default_rng(SEED)
def shadow(X):
    Z = np.empty_like(X)
    for j in range(X.shape[1]):
        Z[:, j] = X[rng.permutation(len(X)), j]
    return Z
Xt, Xv = X3[F0_TR], X3[F0_VA]
ms = fit_xgb(np.hstack([Xt, shadow(Xt)]), Y3[F0_TR], Q3[F0_TR], np.hstack([Xv, shadow(Xv)]), Y3[F0_VA], Q3[F0_VA])
gs = ms.get_booster().get_score(importance_type='total_gain'); n = len(FXN)
imp_r = np.array([gs.get(f'f{i}', 0.0) for i in range(n)]); imp_s = np.array([gs.get(f'f{i}', 0.0) for i in range(n, 2 * n)])
thr = float(np.percentile(imp_s, SHADOW_PCT))
keep = [i for i in np.argsort(-imp_r) if imp_r[i] > thr][:MAX_KEEP]
if len(keep) < MIN_KEEP:
    keep = list(np.argsort(-imp_r)[:MIN_KEEP])
KEEP = sorted(int(i) for i in keep); KEPT = [FXN[i] for i in KEEP]
blocks_kept = {}
for c in KEPT:
    blocks_kept[c.split('__')[0]] = blocks_kept.get(c.split('__')[0], 0) + 1
REPORT['shadow'] = dict(threshold=thr, kept=len(KEPT), of=n, blocks_kept=blocks_kept, top30=[(FXN[i], round(float(imp_r[i]), 1)) for i in np.argsort(-imp_r)[:30]])
log(stage='shadow', kept=len(KEPT), of=n, blocks=blocks_kept)
del Xt, Xv, ms
'''))
    C.append(md('## 6. Identity CV, XGBoost GPU: BASE (raw parity features) vs FX (expanded, pruned)'))
    C.append(code('''
def cv(fit, X, name):
    oof, models, folds = np.full(len(Y3), np.nan), [], []
    for k in range(NFOLD):
        es = (k + 1) % NFOLD
        tr, va, te = (RF3 != k) & (RF3 != es), RF3 == es, RF3 == k
        m = fit(X[tr], Y3[tr], Q3[tr], X[va], Y3[va], Q3[va])
        oof[te] = m.predict(X[te]); models.append(m)
        sub = tr & np.isin(Q3, np.flatnonzero(GFOLD != k)[::3])           # every third training group, for the train read
        rt = rr25(m.predict(X[sub]), Y3[sub], sizes_of(Q3[sub])).mean(); rv = rr25(oof[te], Y3[te], sizes_of(Q3[te])).mean()
        folds.append(dict(fold=k, best_iter=best_iter(m), train_mrr25=round(float(rt), 4), val_mrr25=round(float(rv), 4),
                          gap_pct=round(float(100 * (rt - rv) / rt), 2) if rt > 0 else None))
        log(stage='cv', model=name, **folds[-1])
    rr = rr25(oof, Y3, S3)
    res = dict(folds=folds, oof=wcomp(rr, GC3), gap_pct_mean=round(float(np.mean([f['gap_pct'] for f in folds])), 2))
    return oof, models, res, rr

RR_BASE = rr25(B3, Y3, S3); REPORT['cv'] = {'incumbent': wcomp(RR_BASE, GC3)}
XB3 = Xb.astype(np.float32); XK3 = X3[:, KEEP]
OOF, MODELS, RR = {}, {}, {}
OOF['xgb_base'], MODELS['xgb_base'], REPORT['cv']['xgb_base'], RR['xgb_base'] = cv(fit_xgb, XB3, 'xgb_base')
OOF['xgb_fx'], MODELS['xgb_fx'], REPORT['cv']['xgb_fx'], RR['xgb_fx'] = cv(fit_xgb, XK3, 'xgb_fx')
REPORT['cv']['boot_fx_vs_base'] = boot(RR['xgb_fx'], RR['xgb_base'], GC3)
REPORT['cv']['boot_fx_vs_incumbent'] = boot(RR['xgb_fx'], RR_BASE, GC3)
log(stage='cv_xgb', incumbent=REPORT['cv']['incumbent'], base=REPORT['cv']['xgb_base']['oof'], fx=REPORT['cv']['xgb_fx']['oof'], boot=REPORT['cv']['boot_fx_vs_base'])
'''))
    C.append(md('## 7. CatBoost YetiRank (GPU) and LightGBM lambdarank (GPU) on FX'))
    C.append(code('''
OOF['cb_fx'], MODELS['cb_fx'], REPORT['cv']['cb_fx'], RR['cb_fx'] = cv(fit_cb, XK3, 'cb_fx')
log(stage='cv_cb', oof=REPORT['cv']['cb_fx']['oof'])
'''))
    C.append(code('''
try:
    OOF['lgb_fx'], MODELS['lgb_fx'], REPORT['cv']['lgb_fx'], RR['lgb_fx'] = cv(fit_lgb, XK3, 'lgb_fx')
    log(stage='cv_lgb', oof=REPORT['cv']['lgb_fx']['oof'])
except Exception as e:                                                   # no CPU fallback (owner): record and go on
    REPORT['cv']['lgb_fx'] = dict(skipped=f'{type(e).__name__}: {str(e)[:200]}')
    log(stage='cv_lgb_skipped', reason=REPORT['cv']['lgb_fx']['skipped'])
'''))
    C.append(md('## 8. Ensemble (per-group z mean) and incumbent fusion: rank-1 lock + RRF, weight chosen on OOF'))
    C.append(code('''
def lock_rrf(model, inc, sizes, w):
    out, p = np.empty(len(model)), 0
    for n in sizes:
        b, m = inc[p:p + n], model[p:p + n]
        rb = np.argsort(np.argsort(-b, kind='mergesort'), kind='mergesort') + 1
        rm = np.argsort(np.argsort(-m, kind='mergesort'), kind='mergesort') + 1
        r = (-rm.astype(float)) if w is None else (1.0 / (3.0 + rb) + w / (3.0 + rm))
        r[rb == 1] = 1e9; out[p:p + n] = r; p += n
    return out

ENS = [k for k in ('xgb_fx', 'cb_fx', 'lgb_fx') if k in OOF]
OOF['ens'] = np.mean([zgroup(OOF[k], S3) for k in ENS], 0); RR['ens'] = rr25(OOF['ens'], Y3, S3)
REPORT['cv']['ens'] = dict(members=ENS, oof=wcomp(RR['ens'], GC3), boot_vs_incumbent=boot(RR['ens'], RR_BASE, GC3))
grid = {}
for w in (0.5, 0.75, 1.0, 1.5, 2.0, 3.0, None):
    grid[str(w)] = wcomp(rr25(lock_rrf(OOF['ens'], B3, S3, w), Y3, S3), GC3)
W_RRF = max((0.5, 0.75, 1.0, 1.5, 2.0, 3.0, None), key=lambda w: grid[str(w)]['wcomp'])
REPORT['fusion'] = dict(grid=grid, chosen=W_RRF)
log(stage='fusion', ens=REPORT['cv']['ens']['oof'], chosen=W_RRF, grid=grid)
'''))
    C.append(md('## 9. FRESHDEV read (untouched): fold models averaged per ranker'))
    C.append(code('''
XBF, XKF = XbF.astype(np.float32), XF[:, KEEP]
def fold_avg(name, X):
    return np.mean([zgroup(m.predict(X), SF) for m in MODELS[name]], 0)
PF = {'xgb_base': fold_avg('xgb_base', XBF)}
for k in ENS:
    PF[k] = fold_avg(k, XKF)
PF['ens'] = np.mean([PF[k] for k in ENS], 0)
PF['fused'] = lock_rrf(PF['ens'], BF, SF, W_RRF)
rrF = {k: rr25(v, YF, SF) for k, v in PF.items()}; rrF['incumbent'] = rr25(BF, YF, SF)
REPORT['freshdev'] = {k: wcomp(v, GCF) for k, v in rrF.items()}
REPORT['freshdev']['boot_fused_vs_incumbent'] = boot(rrF['fused'], rrF['incumbent'], GCF)
REPORT['freshdev']['boot_ens_vs_xgb_base'] = boot(rrF['ens'], rrF['xgb_base'], GCF)
log(stage='freshdev', **{k: v for k, v in REPORT['freshdev'].items()})
'''))
    C.append(md('## 10. Save models, spec and report (input of the V39ag submission notebook)'))
    C.append(code('''
for name in ['xgb_base'] + ENS:
    for k, m in enumerate(MODELS[name]):
        if name.startswith('xgb'):
            m.save_model(str(OUT / f'{name}_f{k}.json'))
        elif name.startswith('cb'):
            m.save_model(str(OUT / f'{name}_f{k}.cbm'))
        else:
            m.booster_.save_model(str(OUT / f'{name}_f{k}.txt'))
spec = dict(k=K, base=BASE, exclude=EXCLUDE, degenerate=DEGENERATE, interaction_base=S_INTER, fx_names=FXN, keep_idx=KEEP, kept=KEPT,
            ensemble=ENS, rrf_w=W_RRF, fx_sha256=REPORT['fx_sha256'], incumbent_cut='baseline (panel and dump: _e5 + M1-only BIO5)',
            nfold=NFOLD, salt=SALT)
(OUT / 'spec.json').write_text(json.dumps(spec, indent=1))
REPORT['seconds'] = round(time.monotonic() - T0, 1)
(OUT / 'report.json').write_text(json.dumps(REPORT, indent=1, default=str))
(OUT / 'fx.py').write_text(FX_SRC)
log(stage='saved', files=sorted(p.name for p in OUT.iterdir()), seconds=REPORT['seconds'])
'''))
    C.append(md('''
## Limits
* Panels are a reconstruction (`production_panel_parity: false`); the test-time features must be computed with the same
  definitions (V39ag driver dump, per-feature parity check) before any submission uses these models.
* FRESHDEV has no class1 rows; its wcomp counts class2/class3 only.
* The visible competition test is a train-copy placeholder: it says nothing about quality.
'''))
    return C


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--exclude', default='')
    ap.add_argument('--degenerate', default='emargin,dmargin,st_emax_gap,st_dmax_gap')
    ap.add_argument('--out', default='')
    ap.add_argument('--class3-fix', action='store_true', help='V39ah: correct pop / parent_pop / pc_pop on class-3 truth rows')
    ap.add_argument('--tag', default='v39ag')
    a = ap.parse_args()
    ex = [x for x in a.exclude.split(',') if x]; dg = [x for x in a.degenerate.split(',') if x]
    fx_src = (HERE / 'fx.py').read_text()
    nb = {'cells': cells(ex, dg, fx_src, a.class3_fix, a.tag), 'metadata': {'kernelspec': {'display_name': 'Python 3', 'language': 'python', 'name': 'python3'},
          'language_info': {'name': 'python'}}, 'nbformat': 4, 'nbformat_minor': 5}
    out = Path(a.out) if a.out else HERE / 'kaggle' / f'casmi26-{a.tag}-fx-research'; out.mkdir(parents=True, exist_ok=True)
    b = (json.dumps(nb, indent=1) + '\n').encode(); (out / 'notebook.ipynb').write_bytes(b)
    meta = dict(id=f'develuse/{a.tag}-fx-research', title=f'{a.tag[0].upper()}{a.tag[1:]} FX research', code_file='notebook.ipynb', language='python', kernel_type='notebook',
                is_private=True, enable_gpu=True, enable_tpu=False, enable_internet=False, dataset_sources=[DATASET],
                competition_sources=[], kernel_sources=[], model_sources=[])
    (out / 'kernel-metadata.json').write_text(json.dumps(meta, indent=2) + '\n')
    n_code = sum(c['cell_type'] == 'code' for c in nb['cells'])
    print(json.dumps(dict(status='BUILT', notebook_sha256=hashlib.sha256(b).hexdigest(), cells=len(nb['cells']), code_cells=n_code,
                          exclude=ex, degenerate=dg, class3_fix=a.class3_fix, tag=a.tag)))


if __name__ == '__main__':
    main()
