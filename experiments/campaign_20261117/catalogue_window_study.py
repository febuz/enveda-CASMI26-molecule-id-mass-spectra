"""Remote diagnostic: mass precision, isomer ambiguity and verified-hit retention.

Fixed tolerances are explored as diagnostics, never selected on this reused panel.
Candidate composition samples are chosen without labels.
"""
from pathlib import Path
import argparse
import collections
import gc
import hashlib
import importlib.util
import json
import resource
import sys
import time

assert importlib.util.find_spec('pandas') is None
import numpy as np
import polars as pl
import pyarrow.parquet as pq
from rdkit import Chem
from rdkit.Chem import rdMolDescriptors
from candidate_coverage_audit import neutral_mass, metric_key, raw_key, sha


def main():
    parser = argparse.ArgumentParser()
    for name in ('coverage', 'benchmark', 'out'):
        parser.add_argument('--'+name, required=True, type=Path)
    a = parser.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    started = time.monotonic()
    ppm = np.array([5., 10., 20., 30.])
    (a.out/'frozen_window_plan.json').write_text(json.dumps({
        'ppm_grid': ppm.tolist(), 'absolute_floor_da': .003,
        'selection': 'No tolerance selected or promoted; reused-panel diagnostics only',
        'formula_sample': '4 query IDs selected by SHA256 plus largest raw window for resource stress; up to512 unique candidate SMILES by SHA256 per query',
        'mass_source_bias': 'Benchmark curation already required precursor mass consistency within max(.003Da,10ppm).',
    }, indent=2))
    prior = json.loads((a.coverage/'candidate_coverage_report.json').read_text())
    assert prior['status'] == 'passed_coverage_diagnostic_only' and not prior['pandas_imported']
    manifest = json.loads((a.coverage/'label_blind_generation_manifest.json').read_text())['files']
    query_path = a.benchmark/'external_measured_queries.parquet'
    assert sha(query_path) == '2712812eb2b211de88ca9a3569695eea23eff756c05d5f0fa3be188ff2a616e2'
    data = pl.read_parquet(query_path, columns=['molecule_id', 'precursor_mz', 'adduct'])
    data = data.with_columns(pl.Series('neutral_mass', [neutral_mass(r['precursor_mz'], r['adduct']) for r in data.iter_rows(named=True)]))
    queries = data.group_by('molecule_id').agg(pl.col('neutral_mass').median()).sort('molecule_id').to_dicts()
    n = len(queries)
    ids = [r['molecule_id'] for r in queries]
    masses = np.array([r['neutral_mass'] for r in queries])
    tolerances = np.maximum(.003, masses[:, None]*ppm[None, :]*1e-6)
    counts = {k: np.zeros((n, 4), dtype=np.int64) for k in ('baseline', 'expanded')}
    for item in manifest:
        path = a.coverage/item['file']
        assert sha(path) == item['filtered_sha256']
        for batch in pq.ParquetFile(path).iter_batches(batch_size=65536, columns=['mass']):
            values = np.sort(pl.from_arrow(batch)['mass'].to_numpy())
            for i, mass in enumerate(masses):
                counts[item['kind']][i] += np.searchsorted(values, mass+tolerances[i], side='right')-np.searchsorted(values, mass-tolerances[i])
    # Candidate chemistry samples are label blind and are not scored predictions.
    sample_indices = sorted(range(n), key=lambda i: hashlib.sha256(('formula_sample_v1'+ids[i]).encode()).hexdigest())[:4]
    sample_indices = sorted(set(sample_indices+[int(np.argmax(counts['expanded'][:, 3]))]))
    pools = {i: set() for i in sample_indices}
    for item in manifest:
        if item['kind'] != 'expanded':
            continue
        for batch in pq.ParquetFile(a.coverage/item['file']).iter_batches(batch_size=65536):
            frame = pl.from_arrow(batch)
            for i in sample_indices:
                subset = frame.filter((pl.col('mass')-masses[i]).abs() <= tolerances[i, 3])
                pools[i].update(subset['smiles'].to_list())
    samples = []
    for i, pool in pools.items():
        chosen = sorted(pool, key=lambda s: hashlib.sha256(s.encode()).hexdigest())[:512]
        formulas = collections.Counter()
        invalid = 0
        for smiles in chosen:
            mol = Chem.MolFromSmiles(smiles)
            if mol is None:
                invalid += 1
            else:
                formulas[rdMolDescriptors.CalcMolFormula(mol)] += 1
        samples.append({'molecule_id': ids[i], 'candidate_smiles_in_window': len(pool),
                        'sampled_smiles': len(chosen), 'invalid_smiles': invalid,
                        'distinct_sampled_formulae': len(formulas),
                        'dominant_formula_fraction': max(formulas.values(), default=0)/max(1, len(chosen)-invalid)})
    del pools
    gc.collect()

    # Ground truth is opened after all mass-count and composition calculations.
    labels = pl.read_parquet(a.benchmark/'external_labels.parquet')
    label_by_id = {r['molecule_id']: r for r in labels.iter_rows(named=True)}
    aliases = collections.defaultdict(set)
    for r in labels.iter_rows(named=True):
        aliases[raw_key(r['smiles'])].add(r['truth_key'])
    provenance = pl.read_csv(a.benchmark/'source_and_composition_manifest.csv', infer_schema_length=1000)
    for r in provenance.select('molecule_id', 'raw_smiles').unique().iter_rows(named=True):
        aliases[raw_key(r['raw_smiles'])].add(label_by_id[r['molecule_id']]['truth_key'])
    wanted = list(aliases)
    hits = {k: np.zeros((n, 4), dtype=bool) for k in counts}
    key_to_queries = collections.defaultdict(list)
    for i, mid in enumerate(ids):
        key_to_queries[label_by_id[mid]['truth_key']].append(i)
    checked = {}
    for item in manifest:
        for batch in pq.ParquetFile(a.coverage/item['file']).iter_batches(batch_size=65536):
            frame = pl.from_arrow(batch).filter(pl.col('raw_key').is_in(wanted))
            for row in frame.unique(subset=['smiles', 'mass']).iter_rows(named=True):
                smiles = row['smiles']
                if smiles not in checked:
                    checked[smiles] = metric_key(smiles)
                key = checked[smiles]
                if key not in aliases[row['raw_key']]:
                    continue
                for i in key_to_queries[key]:
                    hits[item['kind']][i] |= abs(row['mass']-masses[i]) <= tolerances[i]
    rows = []
    for j, value in enumerate(ppm):
        expanded = counts['expanded'][:, j]
        prior_counts = counts['expanded'][:, -1]
        predicted_retention = float(np.sum(prior_counts*tolerances[:, j]/tolerances[:, -1])/max(1, prior_counts.sum()))
        union = hits['baseline'][:, j] | hits['expanded'][:, j]
        rows.append({'ppm': int(value), 'baseline_verified_hits': int(hits['baseline'][:, j].sum()),
                     'expanded_verified_hits': int(hits['expanded'][:, j].sum()),
                     'union_verified_hits': int(union.sum()), 'union_verified_coverage_lower_bound': float(union.mean()),
                     'expanded_median_raw_candidates': float(np.median(expanded)),
                     'expanded_total_raw_candidate_rows': int(expanded.sum()),
                     'expanded_raw_row_fraction_vs_30ppm': float(expanded.sum()/max(1, prior_counts.sum())),
                     'predicted_row_fraction_under_uniform_mass_density': predicted_retention})
    assert rows[-1]['union_verified_hits'] == prior['coverage']['union']['verified_hits']
    assert float(np.median(counts['expanded'][:, -1])) == prior['candidate_row_counts']['expanded']['p50']
    pl.DataFrame(rows).write_csv(a.out/'window_metrics.csv')
    report = {'status': 'passed_diagnostic_only', 'identities': n, 'window_metrics': rows,
              'label_blind_formula_samples': samples, 'coverage_source_report_sha256': sha(a.coverage/'candidate_coverage_report.json'),
              'seconds': time.monotonic()-started, 'peak_rss_mib': resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,
              'pandas_imported': 'pandas' in sys.modules, 'gpu_used': False,
              'production_tolerance_changed': False, 'mrr_measured': False,
              'limitations': ['Mass-consistency preselection favours narrow tolerances in this benchmark; do not generalize to new instruments.',
                              'Raw rows include duplicates. Same-formula isomers cannot be separated by precursor mass.',
                              'Formula composition samples are candidate samples, not query labels or model accuracy.']}
    assert not report['pandas_imported']
    (a.out/'window_study_report.json').write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=2), flush=True)


if __name__ == '__main__':
    main()
