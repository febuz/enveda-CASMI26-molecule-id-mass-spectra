#!/usr/bin/env python3
"""5mart phase 3: E6 ranker = XGBoost LambdaRank (GPU) on E5 columns + the notebook feature factory (Claude, 10-12-2026).

Inputs: replay-style frames per cohort (prepare_inputs_cohort.py: e5_dump, dev_test, labels, views with cv5 fold).
Rules (case500_execution_protocol.json, advisor 10-12):
* simulation artefacts out: features matching --drop-regex (expansion|coconut|nat) are excluded from base and new sets;
* tuning (Optuna TPE) uses R3TRAIN views only (inner CV over the cv5 folds); R3DEV is reported once;
* the final cross-fit runs over all R3 views by cv5 metric14 fold, so every case gets an out-of-fold score;
* the deploy model is fit on all R3 views with the chosen configuration (for the notebook; in-sample for R3 by design);
* blend = alpha * z(E6) + (1 - alpha) * z(E5) within the query; alpha is tuned with the other parameters;
* acceptance numbers: paired identity bootstrap (95%) of blend - E5 on DEV, per-class deltas, train/val gap.
Labels enter only as training targets and evaluation. No pandas.

Usage: e6_crossfit.py --frame R3TRAIN=DIR --frame R3DEV=DIR --out DIR [--trials 20] [--device cuda]
"""
import argparse, json, re, sys, time
from pathlib import Path

import numpy as np
import polars as pl

sys.path.insert(0, str(Path(__file__).resolve().parent))
T0 = time.monotonic()


def log(**k):
    print(json.dumps({'t': round(time.monotonic() - T0, 1), **k}), flush=True)


def load(frames, workers):
    import feature_factory_500 as ff
    parts, cat = [], None
    for cohort, d in frames:
        d = Path(d); e5 = pl.read_parquet(d / 'e5_dump.parquet'); spec = pl.read_parquet(d / 'dev_test.parquet')
        st = ff.struct_table(e5['cand_smiles'].unique().drop_nulls().to_list(), workers); qt = ff.query_table(spec)
        F, cat = ff.build(e5, st, qt)
        lab = pl.read_parquet(d / 'labels.parquet').select('molecule_id', 'cand_key', 'label')
        views = pl.read_parquet(d / 'views.parquet').select(pl.col('_group').alias('molecule_id'), 'fold', 'cls', 'key')
        F = F.join(lab, on=['molecule_id', 'cand_key'], how='left').with_columns(pl.col('label').fill_null(0)).join(views, on='molecule_id', how='left')
        parts.append(F.with_columns(pl.lit(cohort).alias('cohort'))); log(stage='frame', cohort=cohort, rows=F.height, views=F['molecule_id'].n_unique())
    D = pl.concat(parts, how='diagonal_relaxed').filter(pl.col('fold').is_not_null()).sort('molecule_id')
    return D, cat


def groups_of(q):
    idx = np.flatnonzero(np.r_[True, q[1:] != q[:-1], True]); return idx[:-1], idx[1:]


def zq(s, starts, ends):
    """per-query z-score, vectorised (segments [starts[i], ends[i]) are contiguous and cover the array)."""
    s = np.asarray(s, dtype=np.float64); n = ends - starts
    m = np.add.reduceat(s, starts) / n; v = np.add.reduceat(s * s, starts) / n - m * m
    return (s - np.repeat(m, n)) / (np.sqrt(np.maximum(np.repeat(v, n), 0.0)) + 1e-9)


def rr_per_query(s, y, starts, ends):
    """reciprocal rank (<=25, else 0) of the best-scored truth per query, vectorised; rank = 1 + #(score > truth score)."""
    s = np.asarray(s, dtype=np.float64); n = ends - starts
    t = np.maximum.reduceat(np.where(np.asarray(y) > 0, s, -np.inf), starts)
    r = 1 + np.add.reduceat((s > np.repeat(t, n)).astype(np.int64), starts)
    return np.where(np.isfinite(t) & (r <= 25), 1.0 / r, 0.0)


def fit_predict(Xtr, ytr, qtr, Xte, params, device):
    import xgboost as xgb
    dtr = xgb.DMatrix(Xtr, label=ytr, qid=qtr); dte = xgb.DMatrix(Xte)
    p = {'objective': 'rank:ndcg', 'eval_metric': 'ndcg@25', 'lambdarank_pair_method': 'topk', 'lambdarank_num_pair_per_sample': 25,
         'tree_method': 'hist', 'device': device, 'max_depth': params['max_depth'], 'eta': params['eta'], 'subsample': params['subsample'],
         'colsample_bytree': params['colsample_bytree'], 'min_child_weight': params['min_child_weight'], 'lambda': params['lambda'], 'seed': 20261210}
    bst = xgb.train(p, dtr, num_boost_round=params['n_rounds'])
    return bst.predict(dte), bst.predict(dtr), bst


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--frame', action='append', required=True); ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--trials', type=int, default=20); ap.add_argument('--device', default='cuda'); ap.add_argument('--workers', type=int, default=24)
    ap.add_argument('--drop-regex', default=r'expansion|coconut|_nat\b|_nat_|_x_nat|sq_nat'); a = ap.parse_args(); a.out.mkdir(parents=True, exist_ok=True)
    frames = [f.split('=', 1) for f in a.frame]; DROP = re.compile(a.drop_regex)
    D, cat = load(frames, a.workers)
    new = [c['name'] for c in cat if not DROP.search(c['name'])]
    skip = {'molecule_id', 'cand_key', 'cand_smiles', 'output_smiles', 'ci', 'label', 'fold', 'cls', 'key', 'cohort'} | {c['name'] for c in cat}
    base = [c for c in D.columns if c not in skip and D[c].dtype.is_numeric() and not DROP.search(c)]
    feats = base + new; log(stage='features', base=len(base), new=len(new), rows=D.height)
    X = D.select([pl.col(c).cast(pl.Float32) for c in feats]).to_numpy(); y = D['label'].to_numpy().astype(np.float32)
    q = D['molecule_id'].to_numpy(); fold = D['fold'].to_numpy(); coh = D['cohort'].to_numpy(); e5 = D['_e5'].to_numpy().astype(np.float64)
    qcodes = np.unique(q, return_inverse=True)[1]; starts, ends = groups_of(qcodes)
    vq = q[starts]; vfold = fold[starts]; vcoh = coh[starts]; vcls = D['cls'].to_numpy()[starts]; vkey = D['key'].to_numpy()[starts]
    z5 = zq(e5, starts, ends); rr_e5 = rr_per_query(e5, y, starts, ends)
    row_view = np.repeat(np.arange(len(starts)), ends - starts)

    def cv(params, view_mask, alpha):
        """cross-fit over cv5 folds restricted to views in view_mask; returns OOF blend score array (nan outside)."""
        oof = np.full(len(y), np.nan)
        for k in sorted(set(vfold[view_mask].tolist())):
            tr_v = view_mask & (vfold != k); te_v = view_mask & (vfold == k)
            tr = tr_v[row_view]; te = te_v[row_view]
            if not te.any():
                continue
            pte, _, _ = fit_predict(X[tr], y[tr], qcodes[tr], X[te], params, a.device); oof[te] = pte
        return oof

    def blend_rr(oof, alpha, view_mask):
        s = np.where(np.isnan(oof), -1e9, oof); zs = zq(s, starts, ends); b = alpha * zs + (1 - alpha) * z5
        return rr_per_query(b, y, starts, ends)

    import optuna
    train_views = vcoh == 'R3TRAIN'
    def objective(trial):
        params = {'max_depth': trial.suggest_int('max_depth', 3, 9), 'eta': trial.suggest_float('eta', 0.02, 0.2, log=True),
                  'subsample': trial.suggest_float('subsample', 0.5, 1.0), 'colsample_bytree': trial.suggest_float('colsample_bytree', 0.2, 0.9),
                  'min_child_weight': trial.suggest_float('min_child_weight', 1, 50, log=True), 'lambda': trial.suggest_float('lambda', 0.1, 20, log=True),
                  'n_rounds': trial.suggest_int('n_rounds', 150, 700)}
        alpha = trial.suggest_float('alpha', 0.0, 1.0)
        oof = cv(params, train_views, alpha); rr = blend_rr(oof, alpha, train_views)
        m = train_views; gain = rr[m].mean() - rr_e5[m].mean()
        cls_loss = min(rr[m & (vcls == c)].mean() - rr_e5[m & (vcls == c)].mean() for c in set(vcls[m].tolist()))
        trial.set_user_attr('train_oof_mrr', float(rr[m].mean())); trial.set_user_attr('cls_min_delta', float(cls_loss))
        log(stage='trial', n=trial.number, mrr=round(float(rr[m].mean()), 4), e5=round(float(rr_e5[m].mean()), 4), cls_min=round(float(cls_loss), 4))
        return gain - (10 * (-cls_loss - 0.005) if cls_loss < -0.005 else 0.0)
    st = optuna.create_study(direction='maximize', sampler=optuna.samplers.TPESampler(seed=20261210)); st.optimize(objective, n_trials=a.trials)
    best = dict(st.best_params); alpha = best.pop('alpha'); log(stage='tuned', best=st.best_params, value=st.best_value)
    # final cross-fit over all R3 views (every case out-of-fold), report DEV once
    allv = np.ones(len(starts), bool); oof = cv(best, allv, alpha); rr = blend_rr(oof, alpha, allv)
    rr_e6 = rr_per_query(np.where(np.isnan(oof), -1e9, oof), y, starts, ends)
    rng = np.random.default_rng(20261210); res = {'features': {'base': base, 'new': new}, 'best': st.best_params, 'cohorts': {}}
    for c in sorted(set(vcoh.tolist())):
        m = vcoh == c; keys = vkey[m]; uk = np.unique(keys); d = rr[m] - rr_e5[m]
        per_key = {k: d[keys == k].mean() for k in uk}; vals = np.array(list(per_key.values()))
        boot = [rng.choice(vals, len(vals)).mean() for _ in range(2000)]
        res['cohorts'][c] = {'views': int(m.sum()), 'identities': int(len(uk)), 'e5_mrr': float(rr_e5[m].mean()), 'e6_mrr': float(rr_e6[m].mean()),
                             'blend_mrr': float(rr[m].mean()), 'delta_blend_vs_e5': float(d.mean()), 'ci95': [float(np.percentile(boot, 2.5)), float(np.percentile(boot, 97.5))],
                             'by_class': {k: {'e5': float(rr_e5[m & (vcls == k)].mean()), 'blend': float(rr[m & (vcls == k)].mean()), 'n': int((m & (vcls == k)).sum())}
                                          for k in sorted(set(vcls[m].tolist()))}}
        log(stage='report', cohort=c, **{k: v for k, v in res['cohorts'][c].items() if k != 'by_class'})
    # deploy model on all R3 + train-fit gap
    pte, ptr, bst = fit_predict(X, y, qcodes, X[:1], best, a.device)
    rr_fit = rr_per_query(alpha * zq(ptr, starts, ends) + (1 - alpha) * z5, y, starts, ends)
    res['train_fit_mrr_all'] = float(rr_fit.mean()); res['oof_mrr_all'] = float(rr.mean()); res['gap'] = res['train_fit_mrr_all'] - res['oof_mrr_all']
    bst.save_model(str(a.out / 'e6_model.json')); (a.out / 'e6_features.json').write_text(json.dumps({'features': feats, 'alpha': alpha, 'drop_regex': a.drop_regex}))
    D.select('molecule_id', 'cand_key', 'cohort').with_columns(pl.Series('e6_oof', oof), pl.Series('blend_oof_z', alpha * zq(np.where(np.isnan(oof), -1e9, oof), starts, ends) + (1 - alpha) * z5)).write_parquet(a.out / 'e6_oof_scores.parquet')
    (a.out / 'e6_result.json').write_text(json.dumps(res, indent=1)); log(stage='done', gap=round(res['gap'], 4), oof_all=round(res['oof_mrr_all'], 4))


if __name__ == '__main__':
    main()
