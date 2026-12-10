#!/usr/bin/env python3
"""5mart phase 3, E6 with H2O XGBoost on GPU (house standard; owner 10-12: "for xgboost we use the h2o implementation with GPU").

Pointwise H2OXGBoostEstimator(distribution='bernoulli', backend='gpu') on E5 columns + notebook feature factory, ranked per query.
* Frame: e6_crossfit.load() (same features, artefacts expansion/coconut/nat dropped) -> Parquet -> h2o.import_file (no pandas).
* Tuning (TRAIN only): H2OGridSearch random-discrete with fold_column = cv5 metric14 fold on R3TRAIN rows; each model's OOF
  (cross_validation_holdout_predictions) is scored by MRR@25 per query, the E5 blend alpha in [0, 1] chosen on TRAIN OOF;
  class protection: no class may lose more than 0.005 MRR against E5 on TRAIN OOF.
* Final: best params with fold_column over all R3 (TRAIN + DEV) -> OOF for every case; DEV reported once (identity
  bootstrap 95%, per class); train-fit MRR of the main model for the train/val gap.
* Deploy artefact: native xgboost (binary:logistic) with convert_H2OXGBoostParams_2_XGBoostParams, fit on all R3 rows,
  saved as JSON (notebook loads it with the shipped xgboost-cpu 3.0.0 wheel; no Java on Kaggle); parity vs the H2O main
  model on DEV rows (Spearman per query).
Usage: e6_h2o.py --frame R3TRAIN=DIR --frame R3DEV=DIR --out DIR [--max-models 6] [--gpu-id 0] [--grid-seconds 3600]
"""
import argparse, json, re, sys, time
from pathlib import Path

import numpy as np
import polars as pl

sys.path.insert(0, str(Path(__file__).resolve().parent))
from e6_crossfit import groups_of, load, log, rr_per_query, zq   # same frame, same metric code as the native-rank run

T0 = time.monotonic()


def oof_vector(model, out_dir, tag):
    import h2o
    p = out_dir / f'oof_{tag}.csv'; h2o.export_file(model.cross_validation_holdout_predictions(), str(p), force=True)
    return pl.read_csv(p)['p1'].to_numpy().astype(np.float64)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--frame', action='append', required=True); ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--max-models', type=int, default=6); ap.add_argument('--gpu-id', type=int, default=0); ap.add_argument('--grid-seconds', type=int, default=3600)
    ap.add_argument('--workers', type=int, default=24); ap.add_argument('--drop-regex', default=r'expansion|coconut|_nat\b|_nat_|_x_nat|sq_nat')
    ap.add_argument('--reuse-frame', type=Path, default=None); a = ap.parse_args(); a.out.mkdir(parents=True, exist_ok=True)
    DROP = re.compile(a.drop_regex)
    if a.reuse_frame and a.reuse_frame.exists():
        D = pl.read_parquet(a.reuse_frame); meta = json.loads((a.reuse_frame.parent / 'e6_frame_features.json').read_text()); feats = meta['features']
    else:
        D, cat = load([f.split('=', 1) for f in a.frame], a.workers)
        new = [c['name'] for c in cat if not DROP.search(c['name'])]
        skip = {'molecule_id', 'cand_key', 'cand_smiles', 'output_smiles', 'ci', 'label', 'fold', 'cls', 'key', 'cohort'} | {c['name'] for c in cat}
        base = [c for c in D.columns if c not in skip and D[c].dtype.is_numeric() and not DROP.search(c)]
        feats = base + new
        D = D.select('molecule_id', 'cand_key', 'cohort', 'fold', 'cls', 'key', pl.col('label').cast(pl.Int8), *[pl.col(c).cast(pl.Float32) for c in feats]).sort('molecule_id')
        D.write_parquet(a.out / 'e6_frame.parquet'); (a.out / 'e6_frame_features.json').write_text(json.dumps({'features': feats, 'base': base, 'new': new, 'drop_regex': a.drop_regex}))
    log(stage='frame', rows=D.height, features=len(feats))
    q = D['molecule_id'].to_numpy(); y = D['label'].to_numpy().astype(np.float64); e5 = D['_e5'].to_numpy().astype(np.float64)
    qc = np.unique(q, return_inverse=True)[1]; starts, ends = groups_of(qc)
    vcoh = D['cohort'].to_numpy()[starts]; vcls = D['cls'].to_numpy()[starts]; vkey = D['key'].to_numpy()[starts]
    z5 = zq(e5, starts, ends); rr_e5 = rr_per_query(e5, y, starts, ends)

    import h2o
    from h2o.estimators.xgboost import H2OXGBoostEstimator
    from h2o.grid.grid_search import H2OGridSearch
    h2o.init(nthreads=48, max_mem_size='256G', port=54731, verbose=False)
    path = a.out / 'e6_frame.parquet'
    if not path.exists():
        D.write_parquet(path)
    H = h2o.import_file(str(path)); H['label'] = H['label'].asfactor(); H['fold'] = H['fold'].asnumeric()
    tr_mask_rows = (D['cohort'] == 'R3TRAIN').to_numpy()
    Htr = H[H['cohort'] == 'R3TRAIN', :]
    tr_idx = np.flatnonzero(tr_mask_rows); tq = qc[tr_idx]; ts, te = groups_of(tq)
    tr_views = np.flatnonzero(vcoh == 'R3TRAIN')
    hyper = {'max_depth': [4, 6, 8, 10], 'learn_rate': [0.02, 0.05, 0.1], 'sample_rate': [0.7, 0.9], 'col_sample_rate': [0.3, 0.6, 0.9],
             'min_rows': [20.0, 100.0, 400.0], 'reg_lambda': [0.1, 1.0, 10.0]}
    base_params = dict(ntrees=400, distribution='bernoulli', backend='gpu', gpu_id=a.gpu_id, seed=20261210, fold_column='fold',
                       keep_cross_validation_predictions=True, stopping_rounds=10, stopping_metric='logloss', score_tree_interval=25)
    grid = H2OGridSearch(H2OXGBoostEstimator(**base_params), hyper_params=hyper,
                         search_criteria={'strategy': 'RandomDiscrete', 'max_models': a.max_models, 'max_runtime_secs': a.grid_seconds, 'seed': 20261210})
    grid.train(x=feats, y='label', training_frame=Htr); log(stage='grid', models=len(grid.models))
    best = None; trials = []
    for i, m in enumerate(grid.models):
        p = oof_vector(m, a.out, f'grid{i}'); z6 = zq(p, ts, te); z5t = z5[tr_idx]; yt = y[tr_idx]
        for alpha in np.linspace(0, 1, 11):
            rr = rr_per_query(alpha * z6 + (1 - alpha) * z5t, yt, ts, te); gain = rr.mean() - rr_e5[tr_views].mean()
            cls_min = min(rr[vcls[tr_views] == c].mean() - rr_e5[tr_views][vcls[tr_views] == c].mean() for c in set(vcls[tr_views].tolist()))
            ok = cls_min >= -0.005; trials.append({'model': i, 'alpha': float(alpha), 'train_oof_mrr': float(rr.mean()), 'gain': float(gain), 'cls_min': float(cls_min), 'ok': ok})
            if ok and (best is None or gain > best[0]):
                best = (gain, i, float(alpha), {k: m.actual_params[k] for k in hyper})
        log(stage='grid_model', i=i, params={k: m.actual_params[k] for k in hyper}, best_alpha_gain=round(max(t['gain'] for t in trials if t['model'] == i), 4))
    (a.out / 'e6_h2o_trials.json').write_text(json.dumps(trials, indent=1))
    if best is None:
        log(stage='no_protected_gain'); h2o.cluster().shutdown(); return
    _, bi, alpha, bparams = best; log(stage='tuned', model=bi, alpha=alpha, params=bparams, train_gain=round(best[0], 4))
    # final cross-fit over all R3 views
    fin = H2OXGBoostEstimator(**base_params, **bparams); fin.train(x=feats, y='label', training_frame=H)
    oof = oof_vector(fin, a.out, 'final'); z6 = zq(oof, starts, ends); blend = alpha * z6 + (1 - alpha) * z5
    rr = rr_per_query(blend, y, starts, ends); rr6 = rr_per_query(oof, y, starts, ends)
    pf = a.out / 'fit_final.csv'; h2o.export_file(fin.predict(H), str(pf), force=True); pfit = pl.read_csv(pf)['p1'].to_numpy()
    rr_fit = rr_per_query(alpha * zq(pfit, starts, ends) + (1 - alpha) * z5, y, starts, ends)
    rng = np.random.default_rng(20261210); res = {'engine': 'H2O XGBoost GPU (bernoulli, pointwise)', 'alpha': alpha, 'params': bparams, 'features': len(feats), 'cohorts': {},
                                                  'train_fit_mrr_all': float(rr_fit.mean()), 'oof_mrr_all': float(rr.mean())}
    res['gap'] = res['train_fit_mrr_all'] - res['oof_mrr_all']
    for c in sorted(set(vcoh.tolist())):
        m = vcoh == c; keys = vkey[m]; d = rr[m] - rr_e5[m]; uk = np.unique(keys)
        vals = np.array([d[keys == k].mean() for k in uk]); boot = [rng.choice(vals, len(vals)).mean() for _ in range(2000)]
        res['cohorts'][c] = {'views': int(m.sum()), 'identities': int(len(uk)), 'e5_mrr': float(rr_e5[m].mean()), 'e6_mrr': float(rr6[m].mean()), 'blend_mrr': float(rr[m].mean()),
                             'delta_blend_vs_e5': float(d.mean()), 'ci95': [float(np.percentile(boot, 2.5)), float(np.percentile(boot, 97.5))],
                             'by_class': {k: {'e5': float(rr_e5[m & (vcls == k)].mean()), 'blend': float(rr[m & (vcls == k)].mean()), 'n': int((m & (vcls == k)).sum())} for k in sorted(set(vcls[m].tolist()))}}
        log(stage='report', cohort=c, **{k: v for k, v in res['cohorts'][c].items() if k != 'by_class'})
    D.select('molecule_id', 'cand_key', 'cohort').with_columns(pl.Series('e6_oof', oof), pl.Series('blend_oof_z', blend)).write_parquet(a.out / 'e6_h2o_oof_scores.parquet')
    # deploy artefact: native xgboost with the H2O-converted params, fit on all R3 rows
    import xgboost as xgb
    xp = fin.convert_H2OXGBoostParams_2_XGBoostParams()
    nat = dict(xp[0]) if isinstance(xp, tuple) else dict(xp); nrounds = int(nat.pop('nround', nat.pop('num_boost_round', fin.actual_params.get('ntrees', 400))))
    nat.update({'objective': 'binary:logistic', 'device': f'cuda:{a.gpu_id}', 'tree_method': 'hist'}); nat.pop('silent', None)
    X = D.select([pl.col(c) for c in feats]).to_numpy(); dall = xgb.DMatrix(X, label=y)
    bst = xgb.train(nat, dall, num_boost_round=nrounds); bst.save_model(str(a.out / 'e6_model.json'))
    pn = bst.predict(xgb.DMatrix(X)); dev = np.flatnonzero(vcoh == 'R3DEV')
    from scipy.stats import spearmanr
    rho = [spearmanr(pn[s:e], pfit[s:e]).correlation for s, e in zip(starts[dev], ends[dev]) if e - s > 2]
    res['deploy_native'] = {'params': nat, 'rounds': nrounds, 'parity_spearman_median_dev': float(np.nanmedian(rho)), 'parity_spearman_p10_dev': float(np.nanpercentile(rho, 10))}
    (a.out / 'e6_features.json').write_text(json.dumps({'features': feats, 'alpha': alpha, 'engine': 'native xgboost from H2O params', 'drop_regex': a.drop_regex}))
    (a.out / 'e6_h2o_result.json').write_text(json.dumps(res, indent=1)); log(stage='done', gap=round(res['gap'], 4), parity=res['deploy_native'])
    h2o.cluster().shutdown()


if __name__ == '__main__':
    main()
