"""Remote-only mass-window and conservative, verified catalogue-coverage audit.

Candidate generation never reads labels. A later label-aware verifier establishes
a lower bound on metric coverage; unverified raw-key aliases are NOT called absent.
No ranking/model selection, competition test data or pandas is used.
"""
from pathlib import Path
import argparse
import bisect
import collections
import gc
import hashlib
import importlib.util
import json
import re
import resource
import sys
import time

assert importlib.util.find_spec('pandas') is None, 'Use isolated_catalog_runtime.py'

import numpy as np
import polars as pl
import pyarrow as pa
import pyarrow.parquet as pq
import rdkit
from rdkit import Chem, RDLogger
from rdkit.Chem.MolStandardize import rdMolStandardize

assert rdkit.__version__ == '2026.03.3'
RDLogger.DisableLog('rdApp.*')
PT = Chem.GetPeriodicTable()
TAUT = rdMolStandardize.TautomerEnumerator()
ELECTRON = .000548579909065


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def formula_mass(formula):
    if not isinstance(formula, str):
        return float('nan')
    parts = re.findall(r'([A-Z][a-z]?)(\d*)', formula)
    if ''.join(e+n for e, n in parts) != formula:
        return float('nan')
    return sum(PT.GetMostCommonIsotopeMass(e)*int(n or 1) for e, n in parts)


def neutral_mass(mz, adduct):
    match = re.fullmatch(r'\[(\d*)M([^\]]*)\](\d*)([+-])', adduct or '')
    if not match:
        return float('nan')
    parts = re.findall(r'([+-])(\d*)([A-Z][A-Za-z0-9]*)', match[2])
    if ''.join(s+n+f for s, n, f in parts) != match[2]:
        return float('nan')
    delta = sum((1 if s == '+' else -1)*int(n or 1)*formula_mass(f) for s, n, f in parts)
    z = int(match[3] or 1)*(1 if match[4] == '+' else -1)
    return (float(mz)*abs(z)-delta+z*ELECTRON)/int(match[1] or 1)


def metric_key(smiles):
    mol = Chem.MolFromSmiles(smiles)
    if mol is None:
        return None
    Chem.RemoveStereochemistry(mol)
    return Chem.MolToInchiKey(TAUT.Canonicalize(mol))[:14]


def raw_key(smiles):
    mol = Chem.MolFromSmiles(smiles)
    return Chem.MolToInchiKey(mol)[:14] if mol else None


def main():
    parser = argparse.ArgumentParser()
    for name in ('benchmark', 'assets', 'catalog', 'out'):
        parser.add_argument('--'+name, type=Path, required=True)
    args = parser.parse_args()
    start = time.monotonic()
    args.out.mkdir(parents=True, exist_ok=True)
    query_path = args.benchmark/'external_measured_queries.parquet'
    label_path = args.benchmark/'external_labels.parquet'
    assert sha(query_path) == '2712812eb2b211de88ca9a3569695eea23eff756c05d5f0fa3be188ff2a616e2'
    assert sha(label_path) == '8b99db8efaecae841bb17bc67572568c179dde3e583afa9dbcbd8bfe111a2b4d'
    plan = {
        'protocol': 'mass_window_catalogue_coverage_lower_bound_v1',
        'queries_sha256': sha(query_path), 'labels_sha256': sha(label_path),
        'mass_window': 'max(0.003 Da, observed neutral mass * 30 ppm)',
        'generation': 'observed precursor/adduct only; no label/formula-dependent retrieval',
        'verification': 'post-generation labels select raw-key aliases to canonicalize; verified hits only',
        'scope': 'Reused 332-identity external diagnostic, no new independent accuracy estimate',
        'no_model_fit': True, 'no_hidden_test': True,
    }
    (args.out/'frozen_plan.json').write_text(json.dumps(plan, indent=2))
    queries = pl.read_parquet(query_path, columns=['molecule_id', 'precursor_mz', 'adduct'])
    masses = [neutral_mass(r['precursor_mz'], r['adduct']) for r in queries.iter_rows(named=True)]
    query = queries.with_columns(pl.Series('neutral_mass', masses)).group_by('molecule_id').agg(
        pl.col('neutral_mass').median()).sort('molecule_id')
    assert query.height == 332 and query['neutral_mass'].is_finite().all()
    windows = []
    for mass in sorted(query['neutral_mass'].to_list()):
        tolerance = max(.003, mass*30e-6)
        lo, hi = mass-tolerance, mass+tolerance
        if windows and lo <= windows[-1][1]:
            windows[-1][1] = max(windows[-1][1], hi)
        else:
            windows.append([lo, hi])
    starts, ends = np.array(windows).T

    def keep_window(values):
        index = np.searchsorted(starts, values, side='right')-1
        return (index >= 0) & np.isfinite(values) & (values <= ends[np.maximum(index, 0)])

    manifest = []
    # All inputs below are chemical catalogues, not spectra labels.
    for name in ('training_candidate_catalog.parquet', 'coconut_catalog.parquet'):
        path = args.assets/name
        frame = pl.read_parquet(path)
        if 'mass' not in frame.columns:
            frame = frame.with_columns(pl.Series('mass', [formula_mass(f) for f in frame['formula']]))
        frame = frame.filter(pl.Series(keep_window(frame['mass'].cast(pl.Float64).to_numpy())))
        if 'raw_key' not in frame.columns:
            frame = frame.with_columns(pl.Series('raw_key', [raw_key(s) for s in frame['smiles']]))
        frame = frame.select('smiles', 'raw_key', pl.col('mass').cast(pl.Float64))
        destination = args.out/('filtered_'+name)
        frame.write_parquet(destination)
        manifest.append({'kind': 'baseline', 'source': name, 'file': destination.name,
                         'input_rows': pq.read_metadata(path).num_rows, 'selected_rows': frame.height,
                         'source_sha256': sha(path), 'filtered_sha256': sha(destination)})
        del frame
        gc.collect()
    for path in sorted(args.catalog.rglob('*_shard_*.parquet')):
        file = pq.ParquetFile(path)
        destination = args.out/('filtered_'+path.parent.name+'_'+path.name)
        selected = 0
        writer = None
        for batch in file.iter_batches(batch_size=65536, columns=['smiles', 'inchikey14', 'exact_mass']):
            values = batch.column('exact_mass').to_numpy(zero_copy_only=False)
            table = pa.Table.from_batches([batch]).filter(pa.array(keep_window(values)))
            if table.num_rows:
                table = table.rename_columns(['smiles', 'raw_key', 'mass'])
                table = table.cast(pa.schema([('smiles', pa.string()), ('raw_key', pa.string()), ('mass', pa.float64())]))
                if writer is None:
                    writer = pq.ParquetWriter(destination, table.schema)
                writer.write_table(table)
                selected += table.num_rows
            del table, values, batch
        if writer is not None:
            writer.close()
            manifest.append({'kind': 'expanded', 'source': str(path.relative_to(args.catalog)),
                             'file': destination.name, 'input_rows': file.metadata.num_rows,
                             'selected_rows': selected, 'source_sha256': sha(path),
                             'filtered_sha256': sha(destination)})
        print(json.dumps({'shard': path.name, 'filtered_rows': selected, 'seconds': time.monotonic()-start}), flush=True)
        gc.collect()
    assert any(m['kind'] == 'expanded' for m in manifest)
    generation_seconds = time.monotonic()-start
    (args.out/'label_blind_generation_manifest.json').write_text(json.dumps({
        'labels_read': False, 'seconds': generation_seconds, 'files': manifest}, indent=2))

    # Only now read labels. This verification never changes candidate generation.
    labels = pl.read_parquet(label_path)
    label_by_id = {r['molecule_id']: r for r in labels.iter_rows(named=True)}
    aliases = collections.defaultdict(set)
    for row in labels.iter_rows(named=True):
        aliases[raw_key(row['smiles'])].add(row['truth_key'])
    provenance = pl.read_csv(args.benchmark/'source_and_composition_manifest.csv', infer_schema_length=1000)
    for row in provenance.select('molecule_id', 'raw_smiles').unique().iter_rows(named=True):
        aliases[raw_key(row['raw_smiles'])].add(label_by_id[row['molecule_id']]['truth_key'])
    wanted = set(aliases)
    reference = query.to_dicts()
    counts = {kind: {r['molecule_id']: 0 for r in reference} for kind in ('baseline', 'expanded')}
    hits = {kind: collections.defaultdict(set) for kind in counts}
    checked = {}
    violations = 0
    for item in manifest:
        kind = item['kind']
        for batch in pq.ParquetFile(args.out/item['file']).iter_batches(batch_size=65536):
            frame = pl.from_arrow(batch)
            sorted_mass = np.sort(frame['mass'].to_numpy())
            for q in reference:
                mass = q['neutral_mass']; tol = max(.003, mass*30e-6)
                counts[kind][q['molecule_id']] += int(np.searchsorted(sorted_mass, mass+tol, side='right')-np.searchsorted(sorted_mass, mass-tol))
            possible = frame.filter(pl.col('raw_key').is_in(list(wanted)))
            for row in possible.unique(subset=['smiles', 'mass']).iter_rows(named=True):
                smiles = row['smiles']
                if smiles not in checked:
                    checked[smiles] = metric_key(smiles)
                key = checked[smiles]
                if key not in aliases[row['raw_key']]:
                    violations += 1
                    continue
                for q in reference:
                    if label_by_id[q['molecule_id']]['truth_key'] == key and abs(row['mass']-q['neutral_mass']) <= max(.003, q['neutral_mass']*30e-6):
                        hits[kind][q['molecule_id']].add(key)
            del frame, possible, batch, sorted_mass
            gc.collect()
    rows = []
    for q in reference:
        mid = q['molecule_id']
        rows.append({'molecule_id': mid, 'baseline_verified_present': bool(hits['baseline'][mid]),
                     'expanded_verified_present': bool(hits['expanded'][mid]),
                     'union_verified_present': bool(hits['baseline'][mid] or hits['expanded'][mid]),
                     'baseline_raw_candidate_rows': counts['baseline'][mid],
                     'expanded_raw_candidate_rows': counts['expanded'][mid]})
    pl.DataFrame(rows).write_csv(args.out/'coverage_per_identity.csv')
    n = len(rows)
    summary = {}
    for name in ('baseline', 'expanded', 'union'):
        field = name+'_verified_present'
        present = sum(r[field] for r in rows)
        summary[name] = {'verified_hits': present, 'identities': n, 'verified_coverage_lower_bound': present/n}
    dilution = {}
    for name in counts:
        values = np.array(list(counts[name].values()))
        dilution[name] = {label: float(np.quantile(values, fraction)) for label, fraction in [('p50', .5), ('p90', .9), ('p99', .99), ('max', 1.)]}
    report = {
        'status': 'passed_coverage_diagnostic_only', 'protocol': plan['protocol'],
        'coverage': summary, 'new_verified_identities': sum(r['union_verified_present'] and not r['baseline_verified_present'] for r in rows),
        'candidate_row_counts': dilution, 'source_catalogue_rows': sum(m['input_rows'] for m in manifest if m['kind'] == 'expanded'),
        'selected_expanded_rows': sum(m['selected_rows'] for m in manifest if m['kind'] == 'expanded'),
        'candidate_generation_seconds': generation_seconds, 'seconds': time.monotonic()-start,
        'verification_smiles_canonicalized': len(checked), 'raw_key_verification_disagreements': violations,
        'label_recanonicalization_disagreements': sum(metric_key(r['smiles']) != r['truth_key'] for r in labels.iter_rows(named=True)),
        'peak_rss_mib': resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,
        'pandas_imported': 'pandas' in sys.modules, 'gpu_used': False,
        'limits': ['Verified-hit coverage is a lower bound; unmatched raw-key aliases are unresolved, not proven absent.',
                   'Candidate counts are raw catalogue rows, before official metric deduplication.',
                   'Label-aware verification time is not a production inference runtime estimate.',
                   'Reused external panel; no new independent MRR, ranking accuracy or medal evidence.'],
        'mrr25': None, 'production_promoted': False, 'test_labels_loaded': False,
    }
    assert not report['pandas_imported']
    (args.out/'candidate_coverage_report.json').write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=2), flush=True)


if __name__ == '__main__':
    main()
