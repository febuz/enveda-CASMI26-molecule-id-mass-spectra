"""Remote identity-OOF C1 residual fit; never opens R3HOLD or submits to Kaggle."""
from __future__ import annotations

import argparse
import hashlib
import json
import time
from pathlib import Path
import numpy as np
import polars as pl
from residual import apply_c1_residual, feature_matrix, group_indices, identity_fold, query_metrics

ARMS = {'bi': ('cas9_bi',), 'jepa': ('cas9_jepa',), 'both': ('cas9_bi', 'cas9_jepa')}


def fit(frame, channels):
    from sklearn.linear_model import LogisticRegression
    X, usable = feature_matrix(frame, channels)
    labels = frame['label'].to_numpy()
    base = frame['baseline'].to_numpy()
    groups = frame['_group'].to_numpy()
    pairs, weights = [], []
    for ii in group_indices(groups):
        ii = ii[usable[ii]]
        positive = ii[labels[ii]]
        negative = ii[~labels[ii]]
        negative = negative[np.argsort(-base[negative], kind='stable')[:25]]
        if not len(positive) or not len(negative):
            continue
        delta = np.stack([X[p]-X[n] for p in positive for n in negative])
        pairs.extend([delta, -delta])
        weights.extend([np.full(len(delta), 1/len(delta))]*2)
    assert pairs, 'No usable training pairs'
    design = np.concatenate(pairs)
    target = np.concatenate([np.full(len(d), int(i % 2 == 0)) for i, d in enumerate(pairs)])
    model = LogisticRegression(C=.1, fit_intercept=False, solver='lbfgs', max_iter=500, random_state=20261201)
    model.fit(design, target, sample_weight=np.concatenate(weights))
    assert model.n_iter_[0] < 500, 'Unconverged fit'
    return model.coef_[0]


def metrics_with_universe(frame, scores, universe):
    return (universe.join(query_metrics(frame, scores), on=['_group', 'key', 'cls'], how='left', validate='1:1')
            .with_columns(pl.col('rr').fill_null(0.), pl.col('top1').fill_null(False),
                          pl.col('recall25').fill_null(False), pl.col('truth_in_pool').fill_null(False)))


def compare(baseline, candidate):
    paired = baseline.select('_group', 'key', 'cls', pl.col('rr').alias('base')).join(
        candidate, on=['_group', 'key', 'cls'], validate='1:1').with_columns((pl.col('rr')-pl.col('base')).alias('delta'))
    clustered = paired.group_by('key').agg(pl.col('delta').sum(), pl.len().alias('n')).sort('key')
    rng = np.random.default_rng(20261201)
    sums, sizes = clustered['delta'].to_numpy(), clustered['n'].to_numpy()
    samples = []
    for _ in range(2000):
        ii = rng.integers(0, len(sums), len(sums))
        samples.append(float(sums[ii].sum()/sizes[ii].sum()))
    strata = paired.group_by('cls').agg(pl.col('delta').mean(), pl.col('rr').mean(), pl.len()).sort('cls').to_dicts()
    proxy = {'class1': .25, 'class2': .20, 'class3': .55}
    return {'queries': paired.height, 'identities': len(sums), 'baseline_mrr25': float(paired['base'].mean()),
            'candidate_mrr25': float(paired['rr'].mean()), 'delta': float(paired['delta'].mean()),
            'lo90': float(np.quantile(samples, .05)), 'hi90': float(np.quantile(samples, .95)),
            'top1': float(paired['top1'].mean()), 'recall25': float(paired['recall25'].mean()),
            'candidate_pool_recall': float(paired['truth_in_pool'].mean()), 'class_strata': strata,
            'class_weighted_dev_proxy_delta': sum(proxy[r['cls']]*r['delta'] for r in strata)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--prepared', type=Path, required=True)
    ap.add_argument('--out', type=Path, required=True)
    args = ap.parse_args()
    assert not str(args.prepared).startswith('/Users/'), 'Remote tests only'
    args.out.mkdir(parents=True, exist_ok=True)
    start = time.monotonic()
    preparation = json.loads((args.prepared/'preparation.json').read_text())
    assert not preparation['holdout_opened']
    frame = pl.concat([pl.read_parquet(p) for p in sorted(args.prepared.glob('p[0-9][0-9].parquet'))])
    universe = pl.concat([pl.read_parquet(p) for p in sorted(args.prepared.glob('*_universe.parquet'))]).rename({'gid': '_group'})
    assert universe['_group'].n_unique() == universe.height
    assert set(frame['cohort']) <= {'R3TRAIN', 'R3DEV'}
    tr = frame.filter(pl.col('cohort') == 'R3TRAIN')
    utr = universe.filter(pl.col('cohort') == 'R3TRAIN')
    fold = np.array([identity_fold(k) for k in tr['key']])
    reference = metrics_with_universe(tr, tr['baseline'].to_numpy(), utr)
    reports, coefficients = {}, {}
    for arm, channels in ARMS.items():
        scores = tr['baseline'].to_numpy().copy()
        shuffled = scores.copy()
        fold_models = []
        for k in range(5):
            train, test = tr.filter(pl.Series(fold != k)), tr.filter(pl.Series(fold == k))
            assert not set(train['key']) & set(test['key'])
            coef = fit(train, channels)
            scores[fold == k] = apply_c1_residual(test, coef, channels)
            shuffled[fold == k] = apply_c1_residual(test, coef, channels, shuffled=True)
            fold_models.append(coef.tolist())
        result = compare(reference, metrics_with_universe(tr, scores, utr))
        control = compare(reference, metrics_with_universe(tr, shuffled, utr))
        result['within_query_shuffled_cas9'] = control
        result['fold_coefficients'] = fold_models
        result['exploratory_gate_pass'] = bool(result['delta'] >= .004 and result['lo90'] > 0
              and all(r['delta'] >= -.005 for r in result['class_strata']) and result['delta'] > control['delta'])
        reports[arm] = result
        coefficients[arm] = fit(tr, channels).tolist()
        perquery = metrics_with_universe(tr, scores, utr)
        perquery.write_parquet(args.out/(arm+'_oof.parquet'))
        print(json.dumps({'arm': arm, **result}), flush=True)
    eligible = [arm for arm in reports if reports[arm]['exploratory_gate_pass']]
    selected = max(eligible, key=lambda arm: reports[arm]['delta']) if eligible else None
    frozen = {'selected_arm': selected, 'channels': list(ARMS[selected]) if selected else [],
              'coefficients': coefficients[selected] if selected else [], 'bound': .10,
              'all_train_coefficients': coefficients, 'status': 'exploratory_only' if selected else 'baseline_fallback_no_arm_passed',
              'public_lb_score': None, 'production_ready': False}
    (args.out/'model.json').write_text(json.dumps(frozen, indent=2)+'\n')
    # All settings and the choice are serialized before diagnostics on reused DEV.
    ev = frame.filter(pl.col('cohort') == 'R3DEV')
    uev = universe.filter(pl.col('cohort') == 'R3DEV')
    assert not set(tr['key']) & set(ev['key'])
    base_ev = metrics_with_universe(ev, ev['baseline'].to_numpy(), uev)
    diagnostics = {}
    for arm, channels in ARMS.items():
        scores = apply_c1_residual(ev, np.asarray(coefficients[arm]), channels)
        diagnostics[arm] = compare(base_ev, metrics_with_universe(ev, scores, uev))
    dev = diagnostics.get(selected)
    report = {'protocol': 'C1 bounded residual 20261201', 'score_scope': 'exploratory R3TRAIN identity-OOF, reconstructed E5 recipe',
              'oof': reports, 'selected_arm': selected, 'reused_r3dev_selected_arm': dev,
              'reused_r3dev_fixed_arm_diagnostics': diagnostics, 'holdout_opened': False,
              'baseline_top1': float(reference['top1'].mean()), 'baseline_recall25': float(reference['recall25'].mean()),
              'missing_cas9_rows': {c: int((~np.isfinite(tr[c].to_numpy())).sum()) for c in ('cas9_bi', 'cas9_jepa')},
              'query_feature_coverage': {c: utr.select('_group').join(
                  tr.group_by('_group').agg(pl.col(c).is_finite().any().alias('usable')),
                  on='_group', how='left', validate='1:1')['usable'].fill_null(False).mean()
                  for c in ('cas9_bi', 'cas9_jepa')},
              'seconds': time.monotonic()-start, 'training_identities': tr['key'].n_unique(),
              'training_cohort_identities': utr['key'].n_unique(),
              'crossfit_scope': 'Residual learner only. Original frozen experts are not retrained inside these folds; their training-identity overlap is not yet certified.',
              'promotion_allowed': False, 'blockers': ['Production-panel parity', 'Canonical alias exclusions',
                    'Base-ranker training identity overlap audit', 'Unopened independent confirmation identities',
                    'GPU/autocast training-reference parity', 'Spectrum-swapped control'],
              'official_submission': False, 'code_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    (args.out/'report.json').write_text(json.dumps(report, indent=2)+'\n')
    print(json.dumps({'selected_arm': selected, 'seconds': report['seconds'], 'promotion_allowed': False}), flush=True)


if __name__ == '__main__':
    main()
