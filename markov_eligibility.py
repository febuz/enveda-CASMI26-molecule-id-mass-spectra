"""Metadata/feature diagnostic only; no training, labels, tuning or submission."""
from pathlib import Path
from types import SimpleNamespace
import argparse, json, time
import numpy as np
import pandas as pd
from categorization_experiment import Router, acquisition_metadata, query_features, read_selected

def main():
    p = argparse.ArgumentParser()
    for name in ['ablation', 'external', 'benchmark', 'train', 'out']:
        p.add_argument('--'+name, required=True, type=Path)
    a = p.parse_args(); a.out.mkdir(parents=True, exist_ok=True); start = time.monotonic()
    # Source of parameters is the completed, frozen regime experiment output.
    root = Path('/kaggle/input')
    selection_path = next(p for p in root.rglob('frozen_selection.json')
                          if 'cluster_centers_scaled' in p.read_text())
    s = json.loads(selection_path.read_text())
    centers = np.asarray(s['cluster_centers_scaled'])
    mean, scale = np.asarray(s['scaler_mean']), np.asarray(s['scaler_scale'])
    router = Router.__new__(Router)
    router.scaler = SimpleNamespace(transform=lambda x: (x-mean)/scale)
    router.cluster = SimpleNamespace(transform=lambda z: np.sqrt(((z[:, None, :]-centers[None, :, :])**2).sum(axis=2)))
    router.temperature = s['gate_temperature']
    manifest = pd.read_parquet(a.ablation/'manifest.parquet')
    manifest = manifest[manifest.split == 'dev'].copy()
    peaks = read_selected(a.train, manifest.row_id)
    acquisition = acquisition_metadata(a.train, manifest.row_id)
    spectra = manifest.merge(peaks.drop(columns='precursor_mz'), on='row_id', validate='one_to_one')
    spectra = spectra.drop(columns=[c for c in acquisition if c != 'row_id' and c in spectra]).merge(acquisition, on='row_id', validate='one_to_one')
    external = pd.read_parquet(a.benchmark/'external_measured_queries.parquet')
    report = {'status': 'passed', 'training_performed': False, 'external_labels_read': False,
              'transition_prior': {'stay': .8, 'other': .1}, 'partitions': {}}
    for name, frame in [('development', spectra), ('external_primary_panel', external)]:
        q = query_features(frame); sequences = eligible = changed = 0; differences = []
        for item in q.values():
            soft, _ = router.gate(item, 'soft')
            markov, n = router.gate(item, 'markov')
            distance = float(np.abs(soft-markov).sum())
            sequences += n; eligible += n > 0; changed += distance > 1e-10; differences.append(distance)
        report['partitions'][name] = {'molecules': len(q), 'spectra': len(frame),
            'eligible_molecules': int(eligible), 'valid_energy_sequences': int(sequences),
            'changed_gate_weights_molecules': int(changed), 'max_gate_l1_change': max(differences),
            'observed_metadata_columns': [c for c in ['collision_energy_ev','instrument_type','instrument','instrument_model'] if c in frame]}
    report['seconds'] = time.monotonic()-start
    report['interpretation'] = 'No eligible energy sequence means Markov falls back to independent aggregation; it is not evidence that a genuine Markov model cannot help on richer acquisition series.'
    (a.out/'markov_eligibility_report.json').write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=2), flush=True)

if __name__ == '__main__': main()
