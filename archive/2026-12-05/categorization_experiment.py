"""Remote-only, preregistered spectrum regimes, Markov smoothing and confidence.

No competition test inputs are attached. Experts/weights/calibration use only
the 156 development identities. The 332 external identities are never fitted.
Cluster probabilities are regime membership, not chemical-class certainty.
"""
from pathlib import Path
import argparse, hashlib, json, time
import numpy as np
import pandas as pd
import lightgbm as lgb
import pyarrow.parquet as pq
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score, average_precision_score, brier_score_loss, log_loss
from pipeline import FEATURES, read_selected, rrf
from fragment_features import NAMES

SEED = 20261116
FEATURE_ORDER = FEATURES + NAMES
REGIME_FEATURES = ['log_precursor', 'negative_mode', 'protonated', 'deprotonated', 'metal_adduct',
                  'log_peaks', 'entropy', 'base_peak_fraction', 'low_fragment_fraction',
                  'high_fragment_fraction', 'mean_relative_mass', 'relative_mass_sd',
                  'water_loss_fraction', 'carbon_dioxide_loss_fraction']
GLOBAL_SHA = 'e82e37753b61d1fc5a9ac1da665a25eac44fb7a97449e93ec30d9f0659a3c5ff'

def sha(p):
    return hashlib.file_digest(Path(p).open('rb'), 'sha256').hexdigest()

def write(p, obj):
    Path(p).write_text(json.dumps(obj, indent=2, allow_nan=False))

def spectrum_features(row):
    mz = np.asarray(row['ms2_mzs'], float)
    v = np.asarray(row['ms2_normalized_intensities'], float)
    precursor = float(row['precursor_mz'])
    ok = np.isfinite(mz) & np.isfinite(v) & (v > 0) & (mz > 0) & (np.abs(mz - precursor) > 1)
    mz, v = mz[ok], v[ok]
    if len(v):
        ok = v >= .005 * v.max()
        mz, v = mz[ok], v[ok]
    if not len(v):
        mz, v = np.array([precursor]), np.array([1.])
    v = v / v.sum()
    rel = mz / max(precursor, 1)
    adduct = str(row.get('adduct', ''))
    negative = str(row.get('ionization_mode', '')).casefold().startswith('neg')
    entropy = float(-(v * np.log(np.maximum(v, 1e-20))).sum() / max(np.log(len(v)), 1))
    loss = precursor - mz
    vector = [np.log1p(precursor), float(negative), float(adduct == '[M+H]+'),
              float(adduct == '[M-H]-'), float('Na' in adduct or 'K]' in adduct),
              np.log1p(len(v)), entropy, float(v.max()), float(v[rel < .25].sum()),
              float(v[rel > .75].sum()), float(v @ rel), float(np.sqrt(v @ (rel - v @ rel)**2)),
              float(v[np.abs(loss - 18.010565) < .01].sum()),
              float(v[np.abs(loss - 43.989829) < .01].sum())]
    assert len(vector) == len(REGIME_FEATURES) and np.isfinite(vector).all()
    return np.asarray(vector)

def query_features(frame):
    return {str(mid): {'x': np.vstack([spectrum_features(r) for r in g.to_dict('records')]),
                      'meta': g.reset_index(drop=True)}
            for mid, g in frame.groupby('molecule_id', sort=True)}

def acquisition_metadata(train, ids):
    """Restore observed energy/instrument metadata omitted from the old manifest."""
    ids = np.unique(np.asarray(ids, np.int64))
    pf = pq.ParquetFile(train)
    names = set(pf.schema_arrow.names)
    columns = [c for c in ['collision_energy_ev', 'instrument_type', 'instrument', 'instrument_model',
                            'mass_spectrometer', 'collision_energy_type'] if c in names]
    if not columns:
        return pd.DataFrame({'row_id': ids})
    parts = []; offset = 0
    for batch in pf.iter_batches(batch_size=8192, columns=columns):
        lo, hi = np.searchsorted(ids, [offset, offset + len(batch)])
        if hi > lo:
            part = batch.take(ids[lo:hi] - offset).to_pandas()
            part['row_id'] = ids[lo:hi]; parts.append(part)
        offset += len(batch)
    out = pd.concat(parts, ignore_index=True)
    if 'instrument_type' not in out:
        instrument = next((c for c in ['instrument', 'instrument_model', 'mass_spectrometer'] if c in out), None)
        if instrument:
            out['instrument_type'] = out[instrument]
    return out

def softmax(logits):
    e = np.exp(logits - logits.max(axis=1, keepdims=True))
    return e / e.sum(axis=1, keepdims=True)

def markov_posterior(emission, stay=.8):
    """Fixed sticky HMM, conditional only on a same-ion/instrument energy series."""
    n, k = emission.shape
    transition = np.full((k, k), (1 - stay) / (k - 1))
    np.fill_diagonal(transition, stay)
    forward = np.zeros_like(emission)
    forward[0] = emission[0] / emission[0].sum()
    for t in range(1, n):
        forward[t] = (forward[t-1] @ transition) * emission[t]
        forward[t] /= max(forward[t].sum(), 1e-20)
    backward = np.ones_like(emission)
    for t in reversed(range(n-1)):
        backward[t] = transition @ (emission[t+1] * backward[t+1])
        backward[t] /= max(backward[t].sum(), 1e-20)
    posterior = forward * backward
    posterior /= posterior.sum(axis=1, keepdims=True)
    return posterior

def fit_ranker(groups):
    ds = lgb.Dataset(np.concatenate([g['frame'][FEATURE_ORDER].to_numpy(np.float32) for g in groups]),
                     label=np.concatenate([g['y'] for g in groups]),
                     group=[len(g['y']) for g in groups], feature_name=FEATURE_ORDER)
    return lgb.train({'objective': 'lambdarank', 'num_leaves': 15, 'max_depth': 5,
                      'learning_rate': .035, 'min_data_in_leaf': 40, 'feature_fraction': .9,
                      'num_threads': 2, 'seed': 20261115, 'verbosity': -1}, ds, num_boost_round=120)

class Router:
    def __init__(self, groups, q, global_model=None):
        self.global_model = global_model or fit_ranker(groups)
        x = np.vstack([q[g['id']]['x'] for g in groups])
        weights = np.concatenate([np.full(len(q[g['id']]['x']), 1 / len(q[g['id']]['x'])) for g in groups])
        self.scaler = StandardScaler().fit(x, sample_weight=weights)
        z = np.clip(self.scaler.transform(x), -4, 4)
        self.cluster = KMeans(n_clusters=3, n_init=10, random_state=SEED).fit(z, sample_weight=weights)
        distances = self.cluster.transform(z)**2
        self.temperature = max(float(np.average(distances.min(axis=1), weights=weights)), 1.)
        assignments = [int(self.gate(q[g['id']], 'soft')[0].argmax()) for g in groups]
        self.support = [sum(c == i for c in assignments) for i in range(3)]
        self.experts = [fit_ranker([g for g, c in zip(groups, assignments) if c == i])
                        if self.support[i] >= 20 else self.global_model for i in range(3)]

    def gate(self, q, mode):
        z = np.clip(self.scaler.transform(q['x']), -4, 4)
        emission = softmax(-self.cluster.transform(z)**2 / self.temperature)
        posterior = emission.copy()
        sequences = 0
        # Energy order is allowed only for >=2 DISTINCT known eV values from the
        # same adduct, polarity and known instrument. No ordering across molecules.
        meta = q['meta'].copy()
        if mode == 'markov' and 'collision_energy_ev' in meta:
            meta['_energy'] = pd.to_numeric(meta.collision_energy_ev, errors='coerce')
            instrument_col = next((c for c in ['instrument_type', 'instrument'] if c in meta), None)
            if instrument_col:
                keys = [c for c in ['adduct', 'ionization_mode', instrument_col] if c in meta]
                for _, part in meta.groupby(keys, dropna=False, sort=False):
                    part = part[np.isfinite(part._energy)]
                    instrument = str(part[instrument_col].iloc[0]) if len(part) else ''
                    if len(part) < 2 or part._energy.nunique() < 2 or instrument.lower() in {'', 'nan', 'none', 'unknown'}:
                        continue
                    # Simultaneous energy observations are averaged; row order is not a state transition.
                    energy_groups = [g.index.to_numpy() for _, g in part.groupby('_energy', sort=True)]
                    sequence = np.vstack([emission[ix].mean(axis=0) for ix in energy_groups])
                    smoothed = markov_posterior(sequence)
                    for ix, p in zip(energy_groups, smoothed):
                        posterior[ix] = p
                    sequences += 1
        return posterior.mean(axis=0), sequences

    def score(self, group, q, mode, alpha):
        x = group['frame'][FEATURE_ORDER].to_numpy(np.float32)
        probabilities, sequences = self.gate(q, mode)
        global_rank = rrf(self.global_model.predict(x, num_threads=2))
        analogue = rrf(group['frame'].analog.to_numpy())
        specialist = sum(p * rrf(model.predict(x, num_threads=2)) for p, model in zip(probabilities, self.experts))
        fused = .25 * analogue + (.75 - alpha) * global_rank + alpha * specialist
        baseline = .25 * analogue + .75 * global_rank
        return fused, baseline, probabilities, sequences

def reciprocal_rank(y, score):
    order = np.argsort(-score, kind='stable')[:25]
    hit = np.flatnonzero(y[order])
    return float(1 / (hit[0] + 1)) if len(hit) else 0.

def ranking_metrics(values):
    v = np.asarray(values)
    return {'mrr25': float(v.mean()), 'top1': float((v == 1).mean()),
            **{f'top{k}': float((v >= 1/k).mean()) for k in [5, 10, 25]}, 'molecules': len(v)}

def confidence_features(scores, gate):
    ordered = np.sort(scores)[::-1]
    gap = float(ordered[0] - ordered[1]) if len(ordered) > 1 else .1
    ent = float(-(gate * np.log(np.maximum(gate, 1e-20))).sum())
    return [100 * gap, float(ordered[0]) * 10, np.log1p(len(scores)), ent]

def probability_metrics(y, p):
    y, p = np.asarray(y, int), np.clip(p, 1e-6, 1-1e-6)
    bins = np.minimum((p * 5).astype(int), 4)
    reliability = [{'bin': i, 'count': int((bins == i).sum()),
                    'mean_confidence': float(p[bins == i].mean()), 'empirical_accuracy': float(y[bins == i].mean())}
                   for i in range(5) if (bins == i).any()]
    auc = float(roc_auc_score(y, p)) if len(set(y)) == 2 else None
    return {'roc_auc_top1_correct': auc, 'average_precision': float(average_precision_score(y, p)) if y.any() else None,
            'brier': float(brier_score_loss(y, p)), 'log_loss': float(log_loss(y, p, labels=[0, 1])),
            'ece_5bins': float(sum(r['count'] * abs(r['mean_confidence'] - r['empirical_accuracy']) for r in reliability) / len(y)),
            'mean_confidence': float(p.mean()), 'actual_top1_accuracy': float(y.mean()), 'reliability': reliability,
            'probability_target': 'first candidate has correct official atom-connectivity identity; NOT regime membership or gold medal chance'}

def main():
    ap = argparse.ArgumentParser()
    for name in ['ablation', 'external', 'benchmark', 'train', 'out']:
        ap.add_argument('--' + name, required=True, type=Path)
    a = ap.parse_args(); a.out.mkdir(parents=True, exist_ok=True); start = time.monotonic()
    plan = {'seed': SEED, 'groups': 3, 'minimum_expert_training_identities': 20,
            'route_grid': [{'mode': mode, 'alpha': alpha} for mode in ['soft', 'markov'] for alpha in [0., .25, .5]],
            'select_only_on': '156 development identities, three identity-grouped OOF folds; minimum MRR gain .005',
            'markov': 'fixed 0.8 same-state transition, 0.1 each other state; sorted eV within same ion/instrument only; no inter-molecule chain',
            'calibration': 'fixed L2 logistic regression on development OOF confidence features; external labels opened only after model freeze',
            'primary_metric': 'MRR@25', 'external_used_for_selection': False,
            'external_interpretation': 'Previously observed 332-identity benchmark reused for a new development-only choice; needs a fresh final holdout before promotion',
            'code_sha256': sha(__file__), 'regime_features': REGIME_FEATURES,
            'chemical_class_labels': False, 'local_model_testing': False, 'production_promotion': False}
    write(a.out/'frozen_plan.json', plan)
    # HMM algebra fixture runs only on Kaggle/Colab, not on the laptop.
    fixture = np.full((3, 3), 1/3)
    assert np.allclose(markov_posterior(fixture), fixture)
    assert np.allclose(markov_posterior(fixture[:1]), fixture[:1])
    pairs = pd.read_parquet(a.ablation/'pairs.parquet')
    manifest = pd.read_parquet(a.ablation/'manifest.parquet')
    dev_manifest = manifest[manifest.split == 'dev'].copy()
    peaks = read_selected(a.train, dev_manifest.row_id)
    dev_spectra = dev_manifest.drop(columns=[c for c in ['ms2_mzs', 'ms2_normalized_intensities'] if c in dev_manifest]).merge(
        peaks.drop(columns='precursor_mz'), on='row_id', validate='one_to_one')
    acquired = acquisition_metadata(a.train, dev_manifest.row_id)
    dev_spectra = dev_spectra.drop(columns=[c for c in acquired if c != 'row_id' and c in dev_spectra]).merge(
        acquired, on='row_id', validate='one_to_one')
    q = query_features(dev_spectra)
    groups = [{'id': str(mid), 'truth': f.truth_key.iloc[0], 'frame': f, 'y': f.label.to_numpy()}
              for mid, f in pairs[pairs.split == 'dev'].groupby('molecule_id', sort=True)]
    assert len(groups) == 156 and len(set(g['truth'] for g in groups)) == len(groups)
    fold = lambda g: int(hashlib.sha256(g['truth'].encode()).hexdigest()[8:16], 16) % 3
    grid = plan['route_grid']; oof = {i: {} for i in range(len(grid))}; fold_support = []
    fit_started = time.monotonic()
    for f in range(3):
        router = Router([g for g in groups if fold(g) != f], q)
        fold_support.append(router.support)
        for g in groups:
            if fold(g) != f:
                continue
            for i, config in enumerate(grid):
                score, base, gate, _ = router.score(g, q[g['id']], **config)
                oof[i][g['id']] = {'rr': reciprocal_rank(g['y'], score), 'confidence': confidence_features(score, gate)}
        print(json.dumps({'fold_complete': f, 'support': router.support, 'seconds': time.monotonic()-start}), flush=True)
    for i, config in enumerate(grid):
        config.update(ranking_metrics([oof[i][g['id']]['rr'] for g in groups]))
    chosen_index = max(range(len(grid)), key=lambda i: (grid[i]['mrr25'], -grid[i]['alpha'], grid[i]['mode'] == 'soft'))
    if grid[chosen_index]['mrr25'] < grid[0]['mrr25'] + .005:
        chosen_index = 0
    chosen = grid[chosen_index]
    global_path = a.ablation/'experimental_ranker.txt'
    assert sha(global_path) == GLOBAL_SHA
    router = Router(groups, q, lgb.Booster(model_file=str(global_path)))
    cx = np.asarray([oof[chosen_index][g['id']]['confidence'] for g in groups])
    cy = np.asarray([oof[chosen_index][g['id']]['rr'] == 1 for g in groups], int)
    calibration_scaler = StandardScaler().fit(cx)
    calibration = LogisticRegression(C=.1, max_iter=1000, random_state=SEED).fit(calibration_scaler.transform(cx), cy)
    # The following checkpoint and all model parameters are written before external labels.
    model_manifest = {'selected': chosen, 'grid': grid, 'full_support': router.support,
                      'fold_support': fold_support, 'calibration_support': {'correct': int(cy.sum()), 'total': len(cy)},
                      'external_labels_read': False, 'features': FEATURE_ORDER, 'global_sha256': GLOBAL_SHA,
                      'cluster_centers_scaled': router.cluster.cluster_centers_.tolist(),
                      'scaler_mean': router.scaler.mean_.tolist(), 'scaler_scale': router.scaler.scale_.tolist(),
                      'gate_temperature': router.temperature, 'calibration_coef': calibration.coef_.tolist(),
                      'calibration_intercept': calibration.intercept_.tolist(),
                      'calibration_mean': calibration_scaler.mean_.tolist(), 'calibration_scale': calibration_scaler.scale_.tolist()}
    for i, model in enumerate(router.experts):
        path = a.out/f'expert_{i}.txt'; model.save_model(str(path))
        model_manifest[f'expert_{i}_sha256'] = sha(path)
    write(a.out/'frozen_selection.json', model_manifest)
    training_seconds = time.monotonic() - fit_started
    queries = pd.read_parquet(a.benchmark/'external_measured_queries.parquet')
    eq = query_features(queries)
    ext = pd.read_parquet(a.external/'inference/inference_features.parquet')
    predictions = []; inference_started = time.monotonic()
    for mid, frame in ext.groupby('molecule_id', sort=True):
        group = {'frame': frame}
        s, baseline, gate, sequences = router.score(group, eq[str(mid)], chosen['mode'], chosen['alpha'])
        assert np.allclose(baseline, frame.fusion_score.to_numpy(), rtol=1e-6, atol=1e-8), 'Frozen baseline drift'
        order = np.argsort(-s, kind='stable')[:25]
        base_order = np.argsort(-baseline, kind='stable')[:25]
        probability = float(calibration.predict_proba(calibration_scaler.transform([confidence_features(s, gate)]))[0, 1])
        predictions.append({'molecule_id': str(mid), 'keys': frame.candidate_key.iloc[order].tolist(),
                            'baseline_keys': frame.candidate_key.iloc[base_order].tolist(),
                            'all_keys': set(frame.candidate_key), 'confidence_top1': probability,
                            'regime': int(gate.argmax()), 'regime_weights': gate.tolist(), 'markov_sequences': sequences})
    inference_seconds = time.monotonic() - inference_started
    assert len(predictions) == 332
    # Only now open external labels. They are never candidate features.
    labels = pd.read_parquet(a.benchmark/'external_labels.parquet')
    truth = dict(zip(labels.molecule_id.astype(str), labels.truth_key))
    assert not set(truth.values()) & set(g['truth'] for g in groups)
    rows = []
    for p in predictions:
        target = truth[p['molecule_id']]
        value = lambda keys: 1/(keys.index(target)+1) if target in keys else 0.
        rows.append({'molecule_id': p['molecule_id'], 'baseline_rr': value(p['baseline_keys']), 'routed_rr': value(p['keys']),
                     'candidate_recall': target in p['all_keys'], 'confidence_top1': p['confidence_top1'],
                     'regime': p['regime'], 'regime_weights': json.dumps(p['regime_weights']), 'markov_sequences': p['markov_sequences']})
    result = pd.DataFrame(rows); result.to_csv(a.out/'external_per_molecule.csv', index=False)
    delta = (result.routed_rr - result.baseline_rr).to_numpy()
    rng = np.random.default_rng(SEED)
    ci = np.quantile(delta[rng.integers(len(delta), size=(4000, len(delta)))].mean(axis=1), [.025, .975]).tolist()
    report = {'status': 'passed', 'protocol': 'development_frozen_regime_router_v1', 'platform': 'kaggle_cpu',
              'selected': chosen, 'development_grid': grid,
              'external': {'baseline': ranking_metrics(result.baseline_rr), 'routed': ranking_metrics(result.routed_rr),
                           'candidate_recall': float(result.candidate_recall.mean()), 'absolute_mrr_delta': float(delta.mean()),
                           'paired_identity_bootstrap_delta95': ci,
                           'probability_metrics': probability_metrics(result.routed_rr == 1, result.confidence_top1),
                           'markov_sequences_used': int(result.markov_sequences.sum()),
                           'per_regime': {str(i): {'baseline': ranking_metrics(f.baseline_rr), 'routed': ranking_metrics(f.routed_rr)}
                                          for i, f in result.groupby('regime')}},
              'training_seconds': training_seconds, 'inference_seconds': inference_seconds,
              'seconds_total': time.monotonic()-start, 'candidate_generation_unchanged': True,
              'model_tuned_on_external': False, 'chemical_class_accuracy_auc': None,
              'probability_caveat': 'Top1 confidence is estimated from only 156 OOF identities; external candidate coverage differs. Read reliability bins before trusting any percentage.',
              'colab_tested': False, 'production_promoted': False,
              'positive_external_evidence': bool(delta.mean() > 0 and ci[0] > 0),
              'plan_sha256': sha(a.out/'frozen_plan.json'), 'selection_sha256': sha(a.out/'frozen_selection.json'),
              'sample_checks': {'uniform_markov_posterior': True, 'single_step_markov_identity': True, 'frozen_baseline_reproduced': True}}
    write(a.out/'categorization_report.json', report)
    print(json.dumps(report, indent=2), flush=True)

if __name__ == '__main__':
    main()
