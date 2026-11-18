"""Remote size-confound and clustered-uncertainty controls; no new model choice."""
from pathlib import Path
import argparse
import gc
import importlib.util
import json
import sys
import time
assert importlib.util.find_spec('pandas') is None
import lightgbm as lgb
import numpy as np
import polars as pl
from scipy.stats import spearmanr
from train_ring_router import calibrated, metrics

def clustered_accuracy_interval(frame, difference):
    groups = {}
    for key, value in zip(frame['scaffold_group'], difference):
        groups.setdefault(key, []).append(float(value))
    totals = np.array([sum(values) for values in groups.values()])
    sizes = np.array([len(values) for values in groups.values()])
    rng = np.random.default_rng(202611181)
    draw = rng.integers(0, len(totals), (4000, len(totals)))
    bootstrap = totals[draw].sum(1) / sizes[draw].sum(1)
    return {'delta': float(np.mean(difference)), 'ci95': np.quantile(bootstrap, [.025, .975]).tolist(), 'scaffold_groups': len(groups)}

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--backend')
    parser.add_argument('--ablation', type=Path)
    parser.add_argument('--out', type=Path)
    args = parser.parse_args()
    started = time.monotonic()
    args.out.mkdir(exist_ok=True)
    root = args.ablation
    quantum_root = next(root.rglob('quantum_labels_report.json')).parent
    embedding_root = next(root.rglob('physics_embeddings_report.json')).parent
    model_root = next(root.rglob('frozen_physics_classifiers.json')).parent
    quantum_report = json.loads((quantum_root / 'quantum_labels_report.json').read_text())
    frozen = json.loads((model_root / 'frozen_physics_classifiers.json').read_text())
    quantum = pl.read_parquet(quantum_root / 'quantum_regime_labels.parquet')
    embeddings = pl.read_parquet(embedding_root / 'physics_training_embeddings.parquet')
    targets = quantum_report['targets']
    quantum = quantum.with_columns(
        (2*pl.col('label_'+targets[0])+pl.col('label_'+targets[1])).alias('ion_regime'),
        pl.col('label_'+targets[2]).alias('raw_curvature'),
    )
    joined = embeddings.join(quantum.select('metric_key', 'ion_regime', 'raw_curvature', *targets), on='metric_key', how='inner')
    roles = {role: joined.filter((pl.col('role') == role) & (pl.col('variant') == 'real')).sort('row_id')
             for role in ['train', 'development', 'validation']}
    correlations = {role: {target: float(spearmanr(frame['h_log_precursor'].to_numpy(), frame[target].to_numpy()).statistic)
                           for target in targets} for role, frame in roles.items()}
    training = joined.filter(pl.col('role') == 'train')
    development, validation = roles['development'], roles['validation']
    findings = {}
    for task, count in [('ion_regime', 4), ('raw_curvature', 2)]:
        ytrain = training[task].to_numpy().astype(int)
        ydev = development[task].to_numpy().astype(int)
        yval = validation[task].to_numpy().astype(int)
        # Query mass is the only feature. Hyperparameters/temperature grid fixed
        # before seeing this diagnostic, with the same class model budget.
        data = lgb.Dataset(training.select('h_log_precursor').to_numpy(), label=ytrain,
                           weight=training['weight'].to_numpy(), free_raw_data=True)
        model = lgb.train({'objective': 'multiclass', 'num_class': count, 'num_leaves': 15, 'max_depth': 5,
            'learning_rate': .04, 'min_data_in_leaf': 30, 'lambda_l2': 10., 'num_threads': 2,
            'verbosity': -1, 'seed': 20261118, 'deterministic': True, 'force_row_wise': True}, data, num_boost_round=100)
        devp = model.predict(development.select('h_log_precursor').to_numpy())
        temperature = min([.7, 1., 1.5, 2., 3.], key=lambda value: metrics(ydev, calibrated(devp, value), count)['log_loss'])
        massp = calibrated(model.predict(validation.select('h_log_precursor').to_numpy()), temperature)
        spec = frozen['models'][task]
        selected_model = lgb.Booster(model_file=str(model_root / spec['model_file']))
        selected = calibrated(selected_model.predict(validation.select(spec['features']).to_numpy(), num_threads=2), spec['temperature'])
        real_train_labels = roles['train'][task].to_numpy().astype(int)
        prior = np.bincount(real_train_labels, minlength=count).astype(float)
        prior /= prior.sum()
        histogram_spec = model_root / (task + '_histogram_native')
        histogram_model = lgb.Booster(model_file=str(next(histogram_spec.glob('part-*'))))
        histogram_features = json.loads((embedding_root / 'physics_embeddings_report.json').read_text())['feature_sets']['histogram']
        # Recover the already-fixed temperature from the original experiment.
        classifier_report = json.loads((model_root / 'physics_classifiers_report.json').read_text())
        histogram_temp = classifier_report['all_variants'][task]['histogram']['temperature']
        histp = calibrated(histogram_model.predict(validation.select(histogram_features).to_numpy(), num_threads=2), histogram_temp)
        findings[task] = {
            'training_prior_control': metrics(yval, np.tile(prior, (len(yval), 1)), count),
            'precursor_mass_only_control': metrics(yval, massp, count),
            'selected_model': metrics(yval, selected, count),
            'mass_control_temperature_from_development': temperature,
            'selected_minus_mass_accuracy': clustered_accuracy_interval(validation, (selected.argmax(1) == yval).astype(float) - (massp.argmax(1) == yval)),
            'selected_minus_histogram_accuracy': clustered_accuracy_interval(validation, (selected.argmax(1) == yval).astype(float) - (histp.argmax(1) == yval)),
        }
        del data, model, selected_model, histogram_model
        gc.collect()
    report = {'status': 'completed_quantum_size_confound_diagnostic', 'mass_descriptor_spearman_by_role': correlations,
        'tasks': findings, 'model_selection_changed': False, 'new_confirmation_labels_read': False,
        'validation_scope': 'Reused scaffold panel; diagnostic evidence, not independent identification accuracy.',
        'quantum_curvature_scope': 'Raw GFN2 charge energy curvature at a classical geometry; not an optical gap, BDE or calibrated hardness.',
        'pandas_imported': 'pandas' in sys.modules, 'seconds': time.monotonic() - started}
    (args.out / 'quantum_size_diagnostic.json').write_text(json.dumps(report, indent=2, allow_nan=False))
    print(json.dumps(report, indent=2), flush=True)

if __name__ == '__main__':
    main()
