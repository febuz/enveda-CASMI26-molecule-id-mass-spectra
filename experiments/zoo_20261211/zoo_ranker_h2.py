#!/usr/bin/env python3
"""Zoo ranker (Claude, 11-12-2026): derived unchanged from cat27_ranker_v21.py (PREREG_CAT27_V2_1.md, commit 2b7ccb9d) for
PREREG_ZOO_20261211.md. Changes only: --window (100 = v21, 0 = all candidates, owner decision 11-12), --device (cpu or cuda:N),
--arms, saved boosters (per fold and a final refit on all R3DEV per seed) and MLflow logging. Features, folds, leak rules, lock,
metric and bootstrap are v21 unchanged.

Original v21 docstring:
CAT27 v2.1 category ranker: PREREG_CAT27_V2_1.md (commit 2b7ccb9d, sha256 91d9f76a...), run once.

Arms A0, A0f, A1, A2, A3, A4, A5 (primary), A5t (secondary). R3DEV cross-fit over views.fold. The leak screen is computed on
R3TRAIN only. XGBoost rank:ndcg on GPU. The rank-1 lock follows the notebook. Bootstrap over identity key. No pandas.

Usage: cat27_ranker_v21.py --code DIR --out DIR --gpu 1 [--smoke]
"""
import argparse, hashlib, json, math, re, sys, time
from pathlib import Path
import numpy as np
import polars as pl

B = Path('/media/knight2/claude-data/knight1')
FRAMES = {'r3dev': B / 'finalist_replay_20261209/inputs', 'r3train': B / 'five_mart_20261210/frame_r3train'}
TAXO = B / 'casmi26_27cat_20261210/out/public'
LEAK = re.compile(r'expansion|coconut|(^|_)nat($|_)|pop|(^|_)pc_|(^|_)rep_')
ID_COLS = {'molecule_id', 'cand_key', 'cand_smiles', 'output_smiles', 'ci', 'label', 'rank_e5', 'fold', 'cls', 'key', 'g27', 'l2_id', 'l3_id', 'formula'}
PARAMS = dict(objective='rank:ndcg', eta=0.05, max_depth=6, min_child_weight=10, subsample=0.8, colsample_bytree=0.5, reg_lambda=5.0,
              tree_method='hist', lambdarank_pair_method='topk', lambdarank_num_pair_per_sample=25, ndcg_exp_gain=False, eval_metric='ndcg@25')
ROUNDS, SEEDS, WINDOW = 500, (20261210, 20261211, 20261212), 100
DEVICE, NTHREAD, TRAIN_WINDOW = 'cpu', 32, 100
T0 = time.time()


def log(**k):
    print(json.dumps({'t': round(time.time() - T0, 1), **k}), flush=True)


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def load(tag, smoke):
    fr = FRAMES[tag]
    lab = pl.read_parquet(fr / 'labels.parquet', columns=['molecule_id', 'cand_key', 'label', 'rank_e5'])
    views = pl.read_parquet(fr / 'views.parquet', columns=['_group', 'key', 'cls', 'fold', 'truth_in_pool']).rename({'_group': 'molecule_id'})
    views = views.filter(pl.col('fold').is_not_null())
    if smoke:
        views = views.sort('molecule_id').head(120)
    e5 = pl.read_parquet(fr / 'e5_dump.parquet').join(views.select('molecule_id'), on='molecule_id', how='semi')
    w = e5.join(lab, on=['molecule_id', 'cand_key'])
    win = TRAIN_WINDOW if tag == 'r3train' else WINDOW   # R3TRAIN only feeds the leak screen (and arm A5t)
    if win > 0:
        w = w.filter(pl.col('rank_e5') <= win)
    r0 = lab.filter(pl.col('label') > 0).group_by('molecule_id').agg(pl.col('rank_e5').min().alias('r0'))
    spec = pl.read_parquet(fr / 'dev_test.parquet').join(views.select('molecule_id'), on='molecule_id', how='semi')
    return w, views.join(r0, on='molecule_id', how='left'), spec


def consensus(w, workers):
    """Morgan-r2 and atom-pair Tanimoto of each window candidate to the softmax-weighted top-10 (self excluded) and max to top-3."""
    from rdkit import Chem, DataStructs, RDLogger
    from rdkit.Chem import rdFingerprintGenerator as G
    RDLogger.DisableLog('rdApp.*')
    mg, ap = G.GetMorganGenerator(radius=2, fpSize=2048), G.GetAtomPairGenerator(fpSize=2048)
    fps = {}
    for s in w['cand_smiles'].unique().to_list():
        m = Chem.MolFromSmiles(s) if s else None
        fps[s] = (mg.GetFingerprint(m), ap.GetFingerprint(m)) if m is not None else None
    out = []
    for (mid,), g in w.sort('rank_e5').group_by(['molecule_id'], maintain_order=True):
        sm = g['cand_smiles'].to_list(); z = g['_zv'].to_numpy(); p = np.exp(z - z.max()); p = p / p.sum()
        top = list(range(min(10, len(sm))))
        res = np.zeros((len(sm), 4), np.float32)
        for f in (0, 1):
            vec = [fps[s][f] if fps.get(s) else None for s in sm]
            ok = [i for i, v in enumerate(vec) if v is not None]
            M = np.zeros((len(top), len(sm)), np.float32)
            for a, i in enumerate(top):
                if vec[i] is None:
                    continue
                sims = DataStructs.BulkTanimotoSimilarity(vec[i], [vec[j] for j in ok])
                M[a, ok] = sims
            for j in range(len(sm)):
                ww = np.array([p[i] if i != j else 0.0 for i in top]); s_ = ww.sum()
                res[j, 2 * f] = float((ww * M[:, j]).sum() / s_) if s_ > 0 else 0.0
                t3 = [M[a, j] for a, i in enumerate(top[:3]) if i != j]
                res[j, 2 * f + 1] = max(t3) if t3 else 0.0
        out.append(pl.DataFrame({'molecule_id': [mid] * len(sm), 'cand_key': g['cand_key'].to_list(), 'X_cons_morgan_w10': res[:, 0],
                                 'X_cons_morgan_max3': res[:, 1], 'X_cons_ap_w10': res[:, 2], 'X_cons_ap_max3': res[:, 3]}))
    return pl.concat(out)


def block_b2(w, cats, weights, assigner):
    """Category, pool posterior, within-category, 27cat L2/L3 and consensus features (all prefixed X_)."""
    v, z = 'molecule_id', pl.col('_e5').cast(pl.Float64)
    w = w.join(cats, on='cand_smiles', how='left').with_columns(pl.col('g27').fill_null('other'))
    uniq = w['cand_smiles'].unique().to_list()
    A = assigner.assign(uniq)
    tx = pl.DataFrame({'cand_smiles': [r['smiles'] for r in A], 'l2_id': [r.get('l2_id') or 'none' for r in A],
                       'l3_id': [r.get('l3_id') or 'none' for r in A], 'X_cos_leaf': [float(r.get('cos_to_leaf_centroid') or 0.0) for r in A]})
    w = w.join(tx, on='cand_smiles', how='left')
    w = w.with_columns(((z - z.mean().over(v)) / (z.std().over(v) + 1e-9)).alias('_zv'))
    w = w.with_columns((pl.col('_zv') - pl.col('_zv').max().over(v)).exp().alias('_ex'))
    w = w.with_columns((pl.col('_ex') / pl.col('_ex').sum().over(v)).alias('_p'))
    exprs = []
    for lvl in ('g27', 'l2_id', 'l3_id'):
        grp = [v, lvl]; n = lvl.split('_')[0]
        exprs += [pl.col('_p').sum().over(grp).alias(f'X_pm_{n}'), (pl.col('_p').sum().over(grp) + 1e-6).log().alias(f'X_logpm_{n}'),
                  pl.len().over(grp).cast(pl.Float32).alias(f'X_n_{n}'), (pl.len().over(grp) / pl.len().over(v)).alias(f'X_share_{n}'),
                  pl.col('_zv').rank('ordinal', descending=True).over(grp).cast(pl.Float32).alias(f'X_rank_in_{n}'),
                  (pl.col('_zv') - pl.col('_zv').max().over(grp)).alias(f'X_gap_{n}'),
                  ((pl.col('_zv') - pl.col('_zv').mean().over(grp)) / (pl.col('_zv').std().over(grp).fill_null(0) + 1e-6)).alias(f'X_zin_{n}')]
    w = w.with_columns(exprs)
    w = w.with_columns(pl.col('X_pm_g27').rank('dense', descending=True).over(v).cast(pl.Float32).alias('X_cat_mass_rank'),
                       pl.col('g27').replace_strict(weights, default=0.0, return_dtype=pl.Float64).alias('X_w27'))
    w = w.with_columns((-(pl.col('rank_e5').cast(pl.Float64)).log() + 0.5 * pl.col('X_w27')).alias('X_zacht'))
    w = w.with_columns([(pl.col('g27') == c).cast(pl.Int8).alias(f'X_g27_{c}') for c in sorted(weights)])
    c = consensus(w.select(v, 'cand_key', 'cand_smiles', 'rank_e5', '_zv'), 0)
    return w.join(c, on=[v, 'cand_key'], how='left').drop('_ex', '_p')


def leak_screen(T, feats):
    """Mean within-view truth percentile per class on R3TRAIN; drop when class3 > 0.85 and class3 - class2 > 0.15 (either sign)."""
    pos = T.group_by('molecule_id').agg(pl.col('label').max().alias('h')).filter(pl.col('h') > 0).select('molecule_id')
    U = T.join(pos, on='molecule_id', how='semi')
    P = U.select('molecule_id', 'cls', 'label', *[(pl.col(f).cast(pl.Float64).fill_null(0).rank('average').over('molecule_id') / pl.len().over('molecule_id')).alias(f) for f in feats])
    M = P.filter(pl.col('label') > 0).group_by('cls').agg(*[pl.col(f).mean() for f in feats])
    get = {r['cls']: r for r in M.to_dicts()}
    drop = []
    for f in feats:
        c3, c2 = get.get('class3', {}).get(f), get.get('class2', {}).get(f)
        if c3 is None or c2 is None:
            continue
        if (c3 > 0.85 and c3 - c2 > 0.15) or ((1 - c3) > 0.85 and (1 - c3) - (1 - c2) > 0.15):
            drop.append({'feature': f, 'pct_class3': round(c3, 3), 'pct_class2': round(c2, 3)})
    return drop


def dmatrix(D, cols, aux=None):
    import xgboost as xgb
    D = D.sort('molecule_id', 'rank_e5')
    X = D.select(cols).to_numpy().astype(np.float32); y = D['label'].to_numpy().astype(np.float32)
    g = D.group_by('molecule_id', maintain_order=True).len()['len'].to_numpy(); gw = np.ones(len(g), np.float32)
    if aux is not None and aux.height:
        Xa = aux.select(cols).to_numpy().astype(np.float32); ya = aux['label'].to_numpy().astype(np.float32)
        ga = aux.group_by('_aux', maintain_order=True).len()['len'].to_numpy()
        X, y = np.vstack([X, Xa]), np.concatenate([y, ya]); g = np.concatenate([g, ga]); gw = np.concatenate([gw, np.full(len(ga), 0.5, np.float32)])
    d = xgb.DMatrix(X, label=y, missing=np.nan); d.set_group(g); d.set_weight(gw)
    return d, D


def aux_groups(D):
    """D1: per view with a truth in the window, truth + same-formula candidates and truth + same-G27 candidates."""
    t = D.filter(pl.col('label') > 0).select('molecule_id', pl.col('formula').alias('_tf'), pl.col('g27').alias('_tg'))
    J = D.join(t, on='molecule_id', how='inner')
    parts = []
    for col, ref, tag in (('formula', '_tf', 'f'), ('g27', '_tg', 'c')):
        S = J.filter((pl.col(col) == pl.col(ref)) | (pl.col('label') > 0))
        S = S.filter((pl.len().over('molecule_id') >= 2)).with_columns((pl.col('molecule_id').cast(pl.Utf8) + '|' + tag).alias('_aux'))
        parts.append(S.drop('_tf', '_tg'))
    return pl.concat(parts).sort('_aux', 'rank_e5') if parts else None


def fit_predict(Tr, Te, cols, gpu, use_aux, rounds, save=None):
    import xgboost as xgb
    Tr = Tr.join(Tr.group_by('molecule_id').agg(pl.col('label').max().alias('_h')).filter(pl.col('_h') > 0).select('molecule_id'), on='molecule_id', how='semi')
    dtr, Tr_s = dmatrix(Tr, cols, aux_groups(Tr) if use_aux else None)
    dte, Te_s = dmatrix(Te, cols)
    dtr_plain, _ = dmatrix(Tr, cols)
    ste, stra = np.zeros(Te_s.height), np.zeros(Tr_s.height)
    for sd in SEEDS:
        b = xgb.train({**PARAMS, 'device': DEVICE, 'nthread': NTHREAD, 'seed': sd}, dtr, num_boost_round=rounds)
        if save is not None:
            save.parent.mkdir(parents=True, exist_ok=True); b.save_model(str(save) + f'_seed{sd}.json')
        ste += b.predict(dte) / len(SEEDS); stra += b.predict(dtr_plain) / len(SEEDS)
    return Te_s.with_columns(pl.Series('score', ste)), Tr_s.with_columns(pl.Series('score', stra))


def view_mrr(S, locked, mixfilter):
    """S: window rows with molecule_id, rank_e5, label, score, cand_smiles. Returns molecule_id -> MRR@25 (truth outside window = 0)."""
    out = {}
    for (mid,), g in S.group_by(['molecule_id']):
        r = g['rank_e5'].to_numpy(); y = g['label'].to_numpy(); s = g['score'].to_numpy()
        keep = np.ones(len(r), bool)
        if mixfilter:
            keep = np.array([not (x and '.' in x) for x in g['cand_smiles'].to_list()])
        r, y, s = r[keep], y[keep], s[keep]
        if len(r) == 0 or y.max() <= 0:
            out[mid] = 0.0; continue
        order = np.lexsort((r, -s))
        if locked:
            first = int(np.argmin(r)); order = np.array([first] + [i for i in order if i != first])
        pos = int(np.where(y[order] > 0)[0][0]) + 1
        out[mid] = 1.0 / pos if pos <= 25 else 0.0
    return out


def boot(keys, delta, n=2000, seed=20261210):
    u, inv = np.unique(keys, return_inverse=True)
    s = np.bincount(inv, weights=delta, minlength=len(u)); c = np.bincount(inv, minlength=len(u)).astype(float)
    rng = np.random.default_rng(seed); est = []
    for _ in range(n):
        ww = np.bincount(rng.integers(0, len(u), len(u)), minlength=len(u)).astype(float)
        est.append((ww * s).sum() / (ww * c).sum())
    return [round(float(np.quantile(est, .025)), 4), round(float(np.quantile(est, .975)), 4)]


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--code', type=Path, required=True); ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--gpu', default='1'); ap.add_argument('--workers', type=int, default=48); ap.add_argument('--smoke', action='store_true')
    ap.add_argument('--window', type=int, default=100); ap.add_argument('--device', default='cpu'); ap.add_argument('--nthread', type=int, default=32)
    ap.add_argument('--arms', default='A1,A2,A3,A4,A5t'); ap.add_argument('--train-window', type=int, default=100); ap.add_argument('--mlflow', default=''); ap.add_argument('--tag', default='zoo')
    ap.add_argument('--inputs', type=Path, default=None, help='r3dev frame dir (H2: production pool); default finalist_replay inputs')
    ap.add_argument('--cats', type=Path, default=None, help='r3dev category table (H2); default cat27_handoff')
    a = ap.parse_args(); a.out.mkdir(parents=True, exist_ok=True)
    global WINDOW, DEVICE, NTHREAD, TRAIN_WINDOW
    WINDOW, DEVICE, NTHREAD, TRAIN_WINDOW = a.window, a.device, a.nthread, a.train_window
    sys.path.insert(0, str(a.code)); sys.path.insert(0, str(TAXO))
    if a.inputs is not None:
        FRAMES['r3dev'] = a.inputs
    import feature_factory_500 as FF
    from assign_27cat import Assigner
    weights = json.loads((a.code / 'cat27zacht_weights.json').read_text())['weights']
    assigner = Assigner(TAXO)
    rounds = 40 if a.smoke else ROUNDS
    res = {'prereg': 'PREREG_ZOO_20261211.md (derived from PREREG_CAT27_V2_1.md commit 2b7ccb9d)', 'code_sha256': sha(__file__),
           'smoke': a.smoke, 'params': PARAMS, 'rounds': rounds, 'seeds': SEEDS, 'window': WINDOW, 'train_window': TRAIN_WINDOW, 'device': DEVICE, 'tag': a.tag,
           'inputs_r3dev': str(FRAMES['r3dev']), 'cats_r3dev': str(a.cats) if a.cats else 'cat27_handoff'}
    frames = {}
    for tag in ('r3dev', 'r3train'):
        w, views, spec = load(tag, a.smoke)
        cats = pl.read_parquet(a.cats if (tag == 'r3dev' and a.cats is not None) else B / 'cat27_handoff' / f'cand_categories_{tag}.parquet').select(pl.col('smiles').alias('cand_smiles'), pl.col('cat27').alias('g27')).unique('cand_smiles')
        st = FF.struct_table(w['cand_smiles'].unique().drop_nulls().to_list(), a.workers)
        qt = FF.query_table(spec)
        F, catalog = FF.build(w.drop('label', 'rank_e5'), st, qt)
        F = F.join(w.select('molecule_id', 'cand_key', 'label', 'rank_e5', 'cand_smiles'), on=['molecule_id', 'cand_key'], how='left') if 'cand_smiles' not in F.columns else \
            F.join(w.select('molecule_id', 'cand_key', 'label', 'rank_e5'), on=['molecule_id', 'cand_key'], how='left')
        F = F.join(st.select('cand_smiles', 'formula'), on='cand_smiles', how='left')
        F = block_b2(F, cats, weights, assigner)
        F = F.join(views.select('molecule_id', 'key', 'cls', 'fold', 'truth_in_pool', 'r0'), on='molecule_id', how='left')
        frames[tag] = F
        log(stage='frame', tag=tag, rows=F.height, cols=F.width, views=F['molecule_id'].n_unique())
    D, T = frames['r3dev'], frames['r3train']
    e5_cols = [c for c in pl.read_parquet_schema(FRAMES['r3dev'] / 'e5_dump.parquet') if c not in ID_COLS]
    num = lambda df, c: c in df.columns and df[c].dtype.is_numeric()
    b0 = [c for c in e5_cols if num(D, c) and not LEAK.search(c)]
    b1 = [c['name'] for c in catalog if not LEAK.search(c['name'])]
    b2 = [c for c in D.columns if c.startswith('X_')]
    screened = leak_screen(T, b0 + b1 + b2)
    bad = {d['feature'] for d in screened}
    b0, b1, b2 = [c for c in b0 if c not in bad], [c for c in b1 if c not in bad], [c for c in b2 if c not in bad]
    res.update(n_b0=len(b0), n_b1=len(b1), n_b2=len(b2), leak_screen_dropped=screened, name_drop_regex=LEAK.pattern)
    log(stage='features', b0=len(b0), b1=len(b1), b2=len(b2), screened=len(screened))
    arms = {'A1': (b0, False, False), 'A2': (b0 + b1, False, False), 'A3': (b0 + b1 + b2, False, False), 'A4': (b0 + b1 + b2, True, False),
            'A5t': (b0 + b1 + b2, True, True)}
    want = [x.strip() for x in a.arms.split(',') if x.strip()]
    arms = {k: v for k, v in arms.items() if k in want}
    (a.out / 'features.json').write_text(json.dumps({'b0': b0, 'b1': b1, 'b2': b2, 'arms': {k: v[0] for k, v in arms.items()}}, indent=0))
    oof = {k: [] for k in arms}; ins = {k: [] for k in arms}
    for k in range(5):
        tr, te = D.filter(pl.col('fold') != k), D.filter(pl.col('fold') == k)
        for arm, (cols, aux, add_t) in arms.items():
            trn = pl.concat([tr, T.select(tr.columns)], how='vertical_relaxed') if add_t else tr
            pte, ptr = fit_predict(trn, te, cols, a.gpu, aux, rounds, save=a.out / 'models' / arm / f'fold{k}')
            oof[arm].append(pte.select('molecule_id', 'cand_key', 'score')); ins[arm].append(ptr.filter(pl.col('molecule_id').is_in(tr['molecule_id'].unique().to_list())).select('molecule_id', 'cand_key', 'score'))
            log(stage='fit', fold=k, arm=arm)
    if not a.smoke:
        for arm, (cols, aux, add_t) in arms.items():
            trn = pl.concat([D, T.select(D.columns)], how='vertical_relaxed') if add_t else D
            fit_predict(trn, D.head(1000), cols, a.gpu, aux, rounds, save=a.out / 'models' / arm / 'final')
            log(stage='final_refit', arm=arm)
    base = D.select('molecule_id', 'cand_key', 'cand_smiles', 'rank_e5', 'label')
    V = D.group_by('molecule_id').agg(pl.col('key').first(), pl.col('cls').first(), pl.col('truth_in_pool').first(), pl.col('fold').first())
    mrr = {'A0': view_mrr(base.with_columns((-pl.col('rank_e5').cast(pl.Float64)).alias('score')), True, False),
           'A0f': view_mrr(base.with_columns((-pl.col('rank_e5').cast(pl.Float64)).alias('score')), True, True)}
    gap = {}
    for arm in arms:
        S = base.join(pl.concat(oof[arm]), on=['molecule_id', 'cand_key'], how='left').with_columns(pl.col('score').fill_null(-1e9))
        mrr[arm] = view_mrr(S, True, arm == 'A5t')
        if arm == 'A4':
            mrr['A5'] = view_mrr(S, True, True)
        if arm == 'A2':
            mrr['A2f'] = view_mrr(S, True, True)
        mrr[arm + '_unlocked'] = view_mrr(S, False, arm == 'A5t')
        I = base.join(pl.concat(ins[arm]).group_by('molecule_id', 'cand_key').agg(pl.col('score').mean()), on=['molecule_id', 'cand_key'], how='inner')
        tr_m = np.mean(list(view_mrr(I, True, False).values())); te_m = np.mean(list(mrr[arm].values()))
        gap[arm] = {'train_mrr_in_fold': round(float(tr_m), 4), 'test_mrr_oof': round(float(te_m), 4), 'gap_pct': round(100 * (tr_m - te_m) / max(tr_m, 1e-9), 1)}
    res['train_val_gap'] = gap
    vids = V['molecule_id'].to_list(); keys = V['key'].to_numpy(); cls = V['cls'].to_numpy(); tip = V['truth_in_pool'].fill_null(False).to_numpy()
    pops = {'primary_cls23_in_pool': tip & np.isin(cls, ['class2', 'class3']), 'cls1_in_pool': tip & (cls == 'class1'), 'cls2_in_pool': tip & (cls == 'class2'),
            'cls3_in_pool': tip & (cls == 'class3'), 'all_views': np.ones(len(vids), bool)}
    arr = {arm: np.array([m.get(v, 0.0) for v in vids]) for arm, m in mrr.items()}
    table = {}
    for pop, mask in pops.items():
        if mask.sum() == 0:
            continue
        row = {'views': int(mask.sum()), 'keys': int(len(np.unique(keys[mask])))}
        for arm, x in arr.items():
            row[arm] = round(float(x[mask].mean()), 4)
            if arm != 'A0':
                d = x[mask] - arr['A0'][mask]; row[f'd_{arm}'] = round(float(d.mean()), 4); row[f'ci_{arm}'] = boot(keys[mask], d)
        for (hi, lo) in (('A1', 'A0'), ('A2', 'A1'), ('A3', 'A2'), ('A4', 'A3'), ('A5', 'A4'), ('A2', 'A0'), ('A5', 'A0')):
            if hi not in arr or lo not in arr:
                continue
            d = arr[hi][mask] - arr[lo][mask]; row[f'attr_{hi}_minus_{lo}'] = round(float(d.mean()), 4); row[f'attr_ci_{hi}_minus_{lo}'] = boot(keys[mask], d)
        table[pop] = row
    res['table'] = table
    p = table.get('primary_cls23_in_pool', {})
    res['decision'] = {}
    for arm in ('A5', 'A2', 'A2f'):
        if f'd_{arm}' not in p:
            continue
        cls_loss = {c: table[c][f'd_{arm}'] for c in ('cls1_in_pool', 'cls2_in_pool', 'cls3_in_pool') if c in table}
        res['decision'][arm] = {'delta_vs_A0': p.get(f'd_{arm}'), 'ci': p.get(f'ci_{arm}'), 'class_deltas': cls_loss,
                                'threshold_reached': bool(p[f'd_{arm}'] >= 0.030 and p[f'ci_{arm}'][0] > 0 and all(v >= -0.005 for v in cls_loss.values()))}
    res['inputs_sha256'] = {f'{t}/{f}': sha(FRAMES[t] / f) for t in FRAMES for f in ('e5_dump.parquet', 'labels.parquet', 'views.parquet')}
    res['seconds'] = round(time.time() - T0, 1)
    pl.DataFrame({'molecule_id': vids, 'key': keys, 'cls': cls, **{f'mrr_{k}': v for k, v in arr.items()}}).write_parquet(a.out / 'zoo_views.parquet')
    out_json = a.out / ('zoo_smoke.json' if a.smoke else 'zoo_results.json'); out_json.write_text(json.dumps(res, indent=1))
    if a.mlflow:
        try:
            import mlflow
            mlflow.set_tracking_uri(a.mlflow); mlflow.set_experiment('casmi26/zoo-xgb')
            with mlflow.start_run(run_name=f'{a.tag}-w{WINDOW}'):
                mlflow.set_tags({'prereg': 'PREREG_ZOO_20261211.md', 'code_sha16': res['code_sha256'][:16], 'window': WINDOW, 'device': DEVICE, 'smoke': a.smoke})
                mlflow.log_params({**{k: str(v) for k, v in PARAMS.items()}, 'rounds': rounds, 'seeds': str(SEEDS), 'arms': a.arms})
                for pop, row in table.items():
                    for k2, v2 in row.items():
                        if isinstance(v2, (int, float)):
                            mlflow.log_metric(f'{pop}.{k2}'.replace('/', '_'), float(v2))
                for arm, gg in gap.items():
                    mlflow.log_metric(f'gap_pct.{arm}', float(gg['gap_pct']))
                mlflow.log_artifact(str(out_json)); mlflow.log_artifact(str(a.out / 'features.json'))
        except Exception as e:
            log(stage='mlflow_error', error=str(e)[:200])
    log(stage='done', decision=res['decision'], gap=gap)


if __name__ == '__main__':
    main()
