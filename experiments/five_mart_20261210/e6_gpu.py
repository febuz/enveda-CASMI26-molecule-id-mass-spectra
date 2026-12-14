#!/usr/bin/env python3
"""5mart E6, GPU-bound variant (owner 10-12: "verplaats jobs naar de GPU"): native xgboost rank:ndcg on the cached E6 frame.

Same design as e6_crossfit.py (Optuna TPE on R3TRAIN only, cross-fit over cv5 metric14 folds for all R3, DEV reported once,
class protection, E5 blend alpha), but: no RDKit (loads e6_frame.parquet written by e6_h2o.py, identical features), one
QuantileDMatrix per fold (compact quantised copy, built with few CPU threads), training and prediction on the GPU.
Usage: e6_gpu.py --frame-dir DIR (with e6_frame.parquet + e6_frame_features.json) --out DIR [--trials 24] [--nthread 8]
"""
import argparse, json, sys, time
from pathlib import Path

import numpy as np
import polars as pl

sys.path.insert(0, str(Path(__file__).resolve().parent))
from e6_crossfit import groups_of, log, rr_per_query, zq


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--frame-dir', type=Path, required=True); ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--trials', type=int, default=24); ap.add_argument('--nthread', type=int, default=8)
    ap.add_argument('--storage', default=None, help='shared Optuna storage (sqlite) so several GPUs tune one study')
    ap.add_argument('--study', default='e6'); ap.add_argument('--role', choices=['main', 'worker'], default='main'); ap.add_argument('--total-trials', type=int, default=0)
    a = ap.parse_args(); a.out.mkdir(parents=True, exist_ok=True)
    import optuna, xgboost as xgb, cupy as cp
    feats = json.loads((a.frame_dir / 'e6_frame_features.json').read_text())['features']
    import pyarrow.parquet as pq
    D = pl.read_parquet(a.frame_dir / 'e6_frame.parquet', columns=['molecule_id', 'cand_key', 'cohort', 'fold', 'cls', 'key', 'label', '_e5'])
    assert D['molecule_id'].is_sorted(), 'frame must be sorted by molecule_id (e6_h2o.py writes it sorted)'
    cache = a.frame_dir / 'e6_X_f32.npy'
    if cache.exists():   # one host->GPU copy from a contiguous float32 cache
        X = cp.asarray(np.load(cache, mmap_mode='r'))
    else:
        tab = pq.read_table(a.frame_dir / 'e6_frame.parquet', columns=feats); X = cp.empty((tab.num_rows, len(feats)), dtype=cp.float32, order='F')
        for j, c in enumerate(feats):   # column-wise host->GPU copy: no wide host matrix, the GPU holds the only full copy
            X[:, j] = cp.asarray(tab.column(c).to_numpy(zero_copy_only=False).astype(np.float32))
        del tab; X = cp.ascontiguousarray(X)
        if a.role == 'main':
            tmp = cache.with_suffix('.tmp.npy'); np.save(tmp, cp.asnumpy(X)); tmp.rename(cache)
    log(stage='frame', rows=D.height, features=len(feats))
    y = D['label'].to_numpy().astype(np.float32)   # whole matrix resident on the GPU
    y_g = cp.asarray(y); log(stage='gpu_matrix', gb=round(X.nbytes / 1e9, 2))
    q = D['molecule_id'].to_numpy(); qc = np.unique(q, return_inverse=True)[1].astype(np.int64); fold = D['fold'].to_numpy(); coh = D['cohort'].to_numpy()
    e5 = D['_e5'].to_numpy().astype(np.float64); starts, ends = groups_of(qc)
    vfold, vcoh = fold[starts], coh[starts]; vcls = D['cls'].to_numpy()[starts]; vkey = D['key'].to_numpy()[starts]
    row_view = np.repeat(np.arange(len(starts)), ends - starts); z5 = zq(e5, starts, ends); rr_e5 = rr_per_query(e5, y, starts, ends)

    def cv(params, view_mask):
        oof = np.full(len(y), np.nan)
        for k in sorted(set(vfold[view_mask].tolist())):
            tr = (view_mask & (vfold != k))[row_view]; te = (view_mask & (vfold == k))[row_view]
            if not te.any():
                continue
            trg, teg = cp.asarray(tr), cp.asarray(te)
            dtr = xgb.QuantileDMatrix(X[trg], label=y_g[trg], qid=cp.asarray(qc[tr]))
            p = {'objective': 'rank:ndcg', 'eval_metric': 'ndcg@25', 'lambdarank_pair_method': 'topk', 'lambdarank_num_pair_per_sample': 25, 'tree_method': 'hist',
                 'device': 'cuda', 'nthread': a.nthread, 'seed': 20261210, **{k2: v for k2, v in params.items() if k2 != 'n_rounds'}}
            bst = xgb.train(p, dtr, num_boost_round=params['n_rounds'])
            oof[te] = cp.asnumpy(bst.inplace_predict(X[teg]))
        return oof

    def blend_rr(oof, alpha):
        s = np.where(np.isnan(oof), -1e9, oof); return rr_per_query(alpha * zq(s, starts, ends) + (1 - alpha) * z5, y, starts, ends)

    trv = vcoh == 'R3TRAIN'
    def objective(t):
        params = {'max_depth': t.suggest_int('max_depth', 3, 9), 'eta': t.suggest_float('eta', 0.02, 0.2, log=True), 'subsample': t.suggest_float('subsample', 0.5, 1.0),
                  'colsample_bytree': t.suggest_float('colsample_bytree', 0.2, 0.9), 'min_child_weight': t.suggest_float('min_child_weight', 1, 50, log=True),
                  'lambda': t.suggest_float('lambda', 0.1, 20, log=True), 'n_rounds': t.suggest_int('n_rounds', 150, 700)}
        oof = cv(params, trv); best = (-9, None)
        for alpha in np.linspace(0, 1, 11):
            rr = blend_rr(oof, alpha); g = rr[trv].mean() - rr_e5[trv].mean()
            cm = min(rr[trv & (vcls == c)].mean() - rr_e5[trv & (vcls == c)].mean() for c in set(vcls[trv].tolist()))
            if cm >= -0.005 and g > best[0]:
                best = (g, float(alpha))
        t.set_user_attr('alpha', best[1]); log(stage='trial', n=t.number, gain=round(best[0], 4), alpha=best[1], params=params)
        return best[0]
    st = optuna.create_study(direction='maximize', sampler=optuna.samplers.TPESampler(seed=20261210 + (a.role == 'worker')), storage=a.storage, study_name=a.study, load_if_exists=True)
    st.optimize(objective, n_trials=a.trials)
    if a.role == 'worker':
        log(stage='worker_done', trials=len(st.trials)); return
    while a.total_trials and len([t for t in st.trials if t.state.is_finished()]) < a.total_trials:
        time.sleep(30)
    bp = dict(st.best_params); alpha = st.best_trial.user_attrs['alpha']; log(stage='tuned', best=bp, alpha=alpha, train_gain=round(st.best_value, 4))
    oof = cv(bp, np.ones(len(starts), bool)); rr = blend_rr(oof, alpha); rr6 = rr_per_query(np.where(np.isnan(oof), -1e9, oof), y, starts, ends)
    rng = np.random.default_rng(20261210); res = {'engine': 'native xgboost rank:ndcg on GPU (cached frame)', 'alpha': alpha, 'params': bp, 'features': len(feats), 'cohorts': {}}
    for c in sorted(set(vcoh.tolist())):
        m = vcoh == c; keys = vkey[m]; d = rr[m] - rr_e5[m]; uk = np.unique(keys)
        vals = np.array([d[keys == k].mean() for k in uk]); boot = [rng.choice(vals, len(vals)).mean() for _ in range(2000)]
        res['cohorts'][c] = {'views': int(m.sum()), 'identities': int(len(uk)), 'e5_mrr': float(rr_e5[m].mean()), 'e6_mrr': float(rr6[m].mean()), 'blend_mrr': float(rr[m].mean()),
                             'delta_blend_vs_e5': float(d.mean()), 'ci95': [float(np.percentile(boot, 2.5)), float(np.percentile(boot, 97.5))],
                             'by_class': {k: {'e5': float(rr_e5[m & (vcls == k)].mean()), 'blend': float(rr[m & (vcls == k)].mean()), 'n': int((m & (vcls == k)).sum())} for k in sorted(set(vcls[m].tolist()))}}
        log(stage='report', cohort=c, **{k: v for k, v in res['cohorts'][c].items() if k != 'by_class'})
    dall = xgb.QuantileDMatrix(X, label=y_g, qid=cp.asarray(qc))
    p = {'objective': 'rank:ndcg', 'eval_metric': 'ndcg@25', 'lambdarank_pair_method': 'topk', 'lambdarank_num_pair_per_sample': 25, 'tree_method': 'hist', 'device': 'cuda',
         'nthread': a.nthread, 'seed': 20261210, **{k: v for k, v in bp.items() if k != 'n_rounds'}}
    bst = xgb.train(p, dall, num_boost_round=bp['n_rounds']); bst.save_model(str(a.out / 'e6_model.json'))
    pfit = cp.asnumpy(bst.inplace_predict(X)); rr_fit = rr_per_query(alpha * zq(pfit, starts, ends) + (1 - alpha) * z5, y, starts, ends)
    res['train_fit_mrr_all'] = float(rr_fit.mean()); res['oof_mrr_all'] = float(rr.mean()); res['gap'] = res['train_fit_mrr_all'] - res['oof_mrr_all']
    (a.out / 'e6_features.json').write_text(json.dumps({'features': feats, 'alpha': alpha, 'engine': res['engine']}))
    D.select('molecule_id', 'cand_key', 'cohort').with_columns(pl.Series('e6_oof', oof), pl.Series('blend_oof_z', alpha * zq(np.where(np.isnan(oof), -1e9, oof), starts, ends) + (1 - alpha) * z5)).write_parquet(a.out / 'e6_oof_scores.parquet')
    (a.out / 'e6_gpu_result.json').write_text(json.dumps(res, indent=1)); log(stage='done', gap=round(res['gap'], 4), oof_all=round(res['oof_mrr_all'], 4))


if __name__ == '__main__':
    main()
