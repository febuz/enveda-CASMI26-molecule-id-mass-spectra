"""CAT27 v2 step 2b: GPU XGBoost category classifier (spectrum only), per-view inference on R3DEV / R3TRAIN, category
metrics against the pool / ranker baselines, report-only stacker and CASMI-class row. PREREG_CAT27_V2.md section 3.
Claude, 10-12-2026. Polars + numpy + scipy + sklearn + xgboost (no pandas).

Usage: cat27_fit_eval.py --work DIR --out DIR [--rounds 2000] [--gpu 0]"""
import argparse, hashlib, json, sys, time
from pathlib import Path
import numpy as np
import polars as pl
import scipy.sparse as sp
import xgboost as xgb
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import balanced_accuracy_score, f1_score
from sklearn.preprocessing import StandardScaler

FRAMES = {'r3dev': Path('/media/knight2/claude-data/knight1/finalist_replay_20261209/inputs'),
          'r3train': Path('/media/knight2/claude-data/knight1/five_mart_20261210/frame_r3train')}
CANDCATS = {'r3dev': Path('/media/knight2/claude-data/knight1/cat27_handoff/cand_categories_r3dev.parquet'),
            'r3train': Path('/media/knight2/claude-data/knight1/cat27_handoff/cand_categories_r3train.parquet')}
K, SEED, NBOOT = 27, 20261210, 2000
PARAMS = {'objective': 'multi:softprob', 'num_class': K, 'eta': 0.1, 'max_depth': 8, 'subsample': 0.8, 'colsample_bytree': 0.5,
          'min_child_weight': 5, 'tree_method': 'hist', 'device': 'cuda', 'eval_metric': 'mlogloss', 'seed': SEED}


def boot_mean(v, keys, n=NBOOT, seed=SEED):
    v = np.asarray(v, float); uk, inv = np.unique(np.asarray(keys), return_inverse=True)
    s = np.bincount(inv, weights=v, minlength=uk.size); c = np.bincount(inv, minlength=uk.size).astype(float)
    idx = np.random.default_rng(seed).integers(0, uk.size, size=(n, uk.size)); m = s[idx].sum(1) / c[idx].sum(1)
    lo, hi = np.quantile(m, [0.025, 0.975])
    return {'mean': round(float(v.mean()), 4), 'lo': round(float(lo), 4), 'hi': round(float(hi), 4), 'n_views': int(v.size), 'n_keys': int(uk.size)}


def ece(P, y, bins=15):
    conf = P.max(1); hit = (P.argmax(1) == y).astype(float); e = 0.0
    edges = np.linspace(0, 1, bins + 1)
    for lo, hi in zip(edges[:-1], edges[1:]):
        m = (conf > lo) & (conf <= hi)
        if m.any():
            e += m.mean() * abs(hit[m].mean() - conf[m].mean())
    return float(e)


def cat_metrics(P, y, keys):
    top1 = P.argmax(1) == y; top3 = (np.argsort(-P, 1)[:, :3] == y[:, None]).any(1)
    return {'top1': boot_mean(top1, keys), 'top3': boot_mean(top3, keys),
            'macro_f1': round(float(f1_score(y, P.argmax(1), average='macro')), 4),
            'balanced_accuracy': round(float(balanced_accuracy_score(y, P.argmax(1))), 4),
            'log_loss': round(float(-np.mean(np.log(np.clip(P[np.arange(len(y)), y], 1e-15, 1)))), 4), 'ece15': round(ece(P, y), 4)}


def hard_metrics(pred, y, keys):
    return {'top1': boot_mean(pred == y, keys), 'macro_f1': round(float(f1_score(y, pred, average='macro')), 4),
            'balanced_accuracy': round(float(balanced_accuracy_score(y, pred)), 4)}


def view_table(tag, cats_truth):
    """One row per view: key, class, fold, truth category, pool category features and library features."""
    d = FRAMES[tag]
    views = pl.read_parquet(d / 'views.parquet', columns=['_group', 'key', 'cls', 'fold'])
    acq = pl.read_parquet(d / 'acquisitions.parquet', columns=['molecule_id', 'normalized_smiles']).unique('molecule_id', keep='first')
    views = (views.join(acq, left_on='_group', right_on='molecule_id', how='left')
                  .join(cats_truth, left_on='normalized_smiles', right_on='smiles', how='left').rename({'cat27_id': 'tcat'}))
    dump = pl.read_parquet(d / 'e5_dump.parquet', columns=['molecule_id', 'cand_smiles', '_e5', 'prod', 'dmax', 'emax', 'dmargin', 'emargin'])
    cc = pl.read_parquet(CANDCATS[tag], columns=['smiles', 'cat27_id']).unique('smiles')
    dump = dump.join(cc, left_on='cand_smiles', right_on='smiles', how='left')
    assert dump['cat27_id'].null_count() == 0
    dump = dump.with_columns(pl.col('_e5').fill_nan(None).fill_null(-1e30), pl.col('prod').fill_nan(None).fill_null(-1e30))
    dump = dump.with_columns(pl.col('_e5').rank('ordinal', descending=True).over('molecule_id').alias('r'),
                             pl.col('prod').rank('ordinal', descending=True).over('molecule_id').alias('rp'))
    agg = dump.group_by('molecule_id').agg(
        pl.col('cat27_id').filter(pl.col('r') == 1).first().alias('e5_top1_cat'), pl.col('cat27_id').filter(pl.col('rp') == 1).first().alias('prod_top1_cat'),
        pl.col('dmax').filter(pl.col('r') == 1).first().alias('t_dmax'), pl.col('emax').filter(pl.col('r') == 1).first().alias('t_emax'),
        pl.col('dmargin').filter(pl.col('r') == 1).first().alias('t_dmargin'), pl.col('emargin').filter(pl.col('r') == 1).first().alias('t_emargin'),
        pl.col('dmax').max().alias('p_dmax'), pl.col('emax').max().alias('p_emax'), pl.len().log().alias('log_n'))
    pc = dump.group_by('molecule_id', 'cat27_id').agg(pl.len().alias('n'), (1.0 / pl.col('r')).sum().alias('mass'))
    tot = pc.group_by('molecule_id').agg(pl.col('n').sum().alias('nt'), pl.col('mass').sum().alias('mt'))
    pc = pc.join(tot, on='molecule_id').with_columns((pl.col('n') / pl.col('nt')).alias('frac'), (pl.col('mass') / pl.col('mt')).alias('mfrac'))
    v = views.join(agg, left_on='_group', right_on='molecule_id', how='left')
    ids = {m: i for i, m in enumerate(v['_group'].to_list())}
    F = np.zeros((v.height, K)); M = np.zeros((v.height, K))
    for m, c, f, mf in pc.select('molecule_id', 'cat27_id', 'frac', 'mfrac').iter_rows():
        if m in ids:
            F[ids[m], c] = f; M[ids[m], c] = mf
    return v, F, M


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--work', type=Path, required=True); ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--rounds', type=int, default=2000); ap.add_argument('--gpu', default='0')
    a = ap.parse_args(); a.out.mkdir(parents=True, exist_ok=True); t0 = time.time(); W = a.work
    pandas_by_libs = 'pandas' in sys.modules   # xgboost/sklearn import it themselves; this script never calls pandas
    PARAMS['device'] = f'cuda:{a.gpu}'
    X = sp.load_npz(W / 'X_train.npz').tocsr(); meta = pl.read_parquet(W / 'meta_train.parquet')
    y = meta['cat27_id'].to_numpy().astype(int); w = meta['weight'].to_numpy(); iv = meta['inner_val'].to_numpy(); gid = meta['inchikey14'].to_numpy()
    dtr = xgb.QuantileDMatrix(X[~iv], label=y[~iv], weight=w[~iv]); dva = xgb.QuantileDMatrix(X[iv], label=y[iv], weight=w[iv], ref=dtr)
    t1 = time.time()
    bst = xgb.train(PARAMS, dtr, num_boost_round=a.rounds, evals=[(dva, 'val')], early_stopping_rounds=50, verbose_eval=50)
    fit_s = time.time() - t1; best = bst.best_iteration; bst.save_model(a.out / 'cat27_spec_xgb.json')
    rng = np.random.default_rng(SEED)

    def spec_pred(Xs):
        return bst.predict(xgb.DMatrix(Xs), iteration_range=(0, best + 1))

    def per_identity(P, groups):
        lp = np.log(np.clip(P, 1e-9, 1)); u, inv = np.unique(groups, return_inverse=True)
        S = np.zeros((u.size, K)); np.add.at(S, inv, lp); S /= np.bincount(inv)[:, None]
        S = np.exp(S - S.max(1, keepdims=True)); return u, S / S.sum(1, keepdims=True), inv
    # train/val gap: spectrum level and identity level (inner train sample vs inner val)
    tr_idx = np.flatnonzero(~iv); tr_idx = rng.choice(tr_idx, size=min(300000, tr_idx.size), replace=False)
    gap = {}
    for name, idx in (('inner_train_sample', tr_idx), ('inner_val', np.flatnonzero(iv))):
        P = spec_pred(X[idx]); yy = y[idx]
        u, S, inv = per_identity(P, gid[idx]); yid = np.zeros(u.size, int); yid[inv] = yy
        gap[name] = {'spectra': int(idx.size), 'spectrum_top1': round(float((P.argmax(1) == yy).mean()), 4),
                     'spectrum_log_loss': round(float(-np.mean(np.log(np.clip(P[np.arange(len(yy)), yy], 1e-15, 1)))), 4),
                     'identities': int(u.size), 'identity_top1': round(float((S.argmax(1) == yid).mean()), 4),
                     'identity_macro_f1': round(float(f1_score(yid, S.argmax(1), average='macro')), 4)}
    gap['gap_identity_top1_pct'] = round(100 * (gap['inner_train_sample']['identity_top1'] - gap['inner_val']['identity_top1']) / max(gap['inner_train_sample']['identity_top1'], 1e-9), 1)

    cats_truth = pl.read_parquet(W / 'cand_categories_cat27v2.parquet', columns=['smiles', 'cat27_id']).unique('smiles')
    res = {'prereg': 'PREREG_CAT27_V2.md (commit 8bd1d2a7)', 'params': PARAMS, 'best_iteration': int(best), 'fit_seconds': round(fit_s, 1),
           'pandas_imported_by_libraries_only': pandas_by_libs, 'train_rows': int((~iv).sum()), 'inner_val_rows': int(iv.sum()), 'train_val_gap': gap, 'cohorts': {}}
    store = {}
    for tag in FRAMES:
        v, F, M = view_table(tag, cats_truth)
        Xe = sp.load_npz(W / f'X_{tag}.npz').tocsr(); me = pl.read_parquet(W / f'meta_{tag}.parquet')
        P = spec_pred(Xe); u, S, _ = per_identity(P, me['molecule_id'].to_numpy())
        pos = {m: i for i, m in enumerate(u)}; Ps = np.full((v.height, K), np.nan)
        for i, m in enumerate(v['_group'].to_list()):
            if m in pos:
                Ps[i] = S[pos[m]]
        store[tag] = (v, F, M, Ps)
    # majority category among training identities (prior of the classifier's world)
    maj = int(pl.read_parquet(W / 'meta_train.parquet').unique('inchikey14').group_by('cat27_id').len().sort('len', descending=True)['cat27_id'][0])
    # stacker (report only): fit on R3TRAIN primary, read on R3DEV primary
    def design(v, F, M, Ps, with_spec=True):
        oh = np.zeros((v.height, K)); e1 = v['e5_top1_cat'].fill_null(-1).to_numpy()
        oh[np.arange(v.height)[e1 >= 0], e1[e1 >= 0]] = 1
        parts = [F, M, oh] + ([np.log(np.clip(Ps, 1e-9, 1))] if with_spec else [])
        return np.hstack(parts)
    stk = {}
    for with_spec in (True, False):
        vt, Ft, Mt, Pt = store['r3train']; mt = (vt['fold'].is_not_null() & vt['tcat'].is_not_null() & (vt['tcat'] >= 0)).to_numpy() & ~np.isnan(Pt).any(1)
        sc = StandardScaler().fit(design(vt, Ft, Mt, Pt, with_spec)[mt])
        lr = LogisticRegression(C=1.0, max_iter=5000).fit(sc.transform(design(vt, Ft, Mt, Pt, with_spec)[mt]), vt['tcat'].to_numpy()[mt])
        stk[with_spec] = (sc, lr)
    # CASMI class row (report only)
    cls_cols = ['t_dmax', 't_emax', 't_dmargin', 't_emargin', 'p_dmax', 'p_emax', 'log_n']
    vt = store['r3train'][0].filter(pl.col('fold').is_not_null()); Xc = np.nan_to_num(vt.select(cls_cols).to_numpy().astype(float))
    csc = StandardScaler().fit(Xc); clr = LogisticRegression(C=1.0, max_iter=5000).fit(csc.transform(Xc), vt['cls'].to_numpy())

    for tag, (v, F, M, Ps) in store.items():
        prim = (v['fold'].is_not_null() & v['tcat'].is_not_null() & (v['tcat'] >= 0)).to_numpy() & ~np.isnan(Ps).any(1)
        out = {'views': v.height, 'primary_views': int(prim.sum()), 'missing_truth_category': int(v['tcat'].is_null().sum())}
        for cname, cm in (('all', prim), ('class1', prim & (v['cls'] == 'class1').to_numpy()), ('class23', prim & v['cls'].is_in(['class2', 'class3']).to_numpy())):
            yy = v['tcat'].to_numpy()[cm].astype(int); kk = v['key'].to_numpy()[cm]
            r = {'spec_xgb': cat_metrics(Ps[cm], yy, kk), 'majority_train_prior': hard_metrics(np.full(yy.size, maj), yy, kk),
                 'pool_majority': hard_metrics(F[cm].argmax(1), yy, kk), 'pool_rank_mass': hard_metrics(M[cm].argmax(1), yy, kk),
                 'e5_top1_category': hard_metrics(v['e5_top1_cat'].to_numpy()[cm].astype(int), yy, kk),
                 'prod_top1_category': hard_metrics(v['prod_top1_cat'].to_numpy()[cm].astype(int), yy, kk)}
            for with_spec in (True, False):
                sc, lr = stk[with_spec]; Pl = lr.predict_proba(sc.transform(design(v, F, M, Ps, with_spec)[cm]))
                Pk = np.full((cm.sum(), K), 1e-12); Pk[:, lr.classes_.astype(int)] = Pl; Pk /= Pk.sum(1, keepdims=True)
                r['stacker_' + ('with_spec' if with_spec else 'pool_only')] = cat_metrics(Pk, yy, kk)
                if with_spec:
                    hit_s = Pk.argmax(1) == yy
                else:
                    hit_p = Pk.argmax(1) == yy
            r['delta_stacker_spec_minus_pool_only_top1'] = boot_mean(hit_s.astype(float) - hit_p, kk)
            r['delta_stacker_spec_minus_e5_top1_category'] = boot_mean(hit_s.astype(float) - (v['e5_top1_cat'].to_numpy()[cm] == yy), kk)
            out[cname] = r
        # per-category recall of the spectrum model (primary, all classes)
        yy = v['tcat'].to_numpy()[prim].astype(int); pr = Ps[prim].argmax(1)
        out['spec_recall_by_category'] = {str(c): {'n': int((yy == c).sum()), 'recall': round(float((pr[yy == c] == c).mean()), 3)} for c in np.unique(yy)}
        vc = v.filter(pl.col('fold').is_not_null()); Xc = np.nan_to_num(vc.select(cls_cols).to_numpy().astype(float)); ytrue = vc['cls'].to_numpy()
        pc_ = clr.predict(csc.transform(Xc)); kk = vc['key'].to_numpy()
        maj_cls = vt['cls'].value_counts().sort('count', descending=True)['cls'][0]
        out['casmi_class_row'] = {'lr_library_features': {'acc': boot_mean(pc_ == ytrue, kk), 'macro_f1': round(float(f1_score(ytrue, pc_, average='macro')), 4)},
                                  'majority': {'acc': boot_mean(ytrue == maj_cls, kk)},
                                  'shield_rule_class1_vs_rest': {'acc': boot_mean((vc['t_dmax'].fill_null(0).to_numpy() >= 0.80) == (ytrue == 'class1'), kk)}}
        res['cohorts'][tag] = out
    res['seconds'] = round(time.time() - t0, 1)
    (a.out / 'cat27_classifier_results.json').write_text(json.dumps(res, indent=1, default=str))
    for tag, o in res['cohorts'].items():
        for cname in ('all', 'class23'):
            r = o[cname]
            print(f"{tag} {cname}: spec top1 {r['spec_xgb']['top1']['mean']} [{r['spec_xgb']['top1']['lo']},{r['spec_xgb']['top1']['hi']}] top3 {r['spec_xgb']['top3']['mean']} "
                  f"mF1 {r['spec_xgb']['macro_f1']} | pool-major {r['pool_majority']['top1']['mean']} rank-mass {r['pool_rank_mass']['top1']['mean']} "
                  f"e5top1 {r['e5_top1_category']['top1']['mean']} | stacker+spec {r['stacker_with_spec']['top1']['mean']} pool-only {r['stacker_pool_only']['top1']['mean']} "
                  f"d(spec) {r['delta_stacker_spec_minus_pool_only_top1']['mean']} [{r['delta_stacker_spec_minus_pool_only_top1']['lo']},{r['delta_stacker_spec_minus_pool_only_top1']['hi']}]")
        print(tag, 'CASMI class', o['casmi_class_row'])
    print('gap', gap, 'best_iter', best, 'fit_s', round(fit_s, 1))


if __name__ == '__main__':
    main()
