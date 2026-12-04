"""Remote-only BIO5-J2 fixed hash-tail sample; no labels, spectra or model fitting."""
import collections
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import signal
import time

assert Path('/kaggle/input').is_dir(), 'Remote Kaggle only'
assert importlib.util.find_spec('pandas') is None, 'Use isolated pandas-free venv'
import polars as pl
from rdkit import Chem, RDLogger, __version__ as rdkit_version
from rdkit.Chem.MolStandardize import rdMolStandardize

assert rdkit_version == '2026.03.3', rdkit_version
RDLogger.DisableLog('rdApp.*')
signal.alarm(600)
started = time.monotonic()
out = Path('/kaggle/working')
pins = {
    'rhea-reaction-smiles.tsv': '2527ca690b774dec931fc509814c1b38f8fae95650cbccde3539e7bd6217ff54',
    'm2_enzyme_orthology.parquet': 'a898a78c2e61c46c175ae6914d9251a10a76bb7ff6466b94d90a880f40509e9c',
    'm3_molecule_alphafold.parquet': '76b8e63266525f6ab2cd75b508d400cbd38a0e9f1d4c4ee1c73e99576e62cb01',
}
paths = {}
inputs = {}
for name in pins:
    found = list(Path('/kaggle/input').rglob(name))
    assert len(found) == 1, (name, len(found))
    p = found[0]
    digest = hashlib.sha256(p.read_bytes()).hexdigest()
    if name in pins:
        assert digest == pins[name], (name, digest)
    paths[name] = p
    inputs[name] = {'path': str(p), 'sha256': digest, 'bytes': p.stat().st_size}
(out / 'inputs.json').write_text(json.dumps(inputs, indent=2))

strings = set()
reaction_lines = 0
for line in paths['rhea-reaction-smiles.tsv'].read_text().splitlines():
    fields = line.split('\t')
    if len(fields) < 2 or '>>' not in fields[1]:
        continue
    reaction_lines += 1
    left, right = fields[1].strip().split('>>', 1)
    strings.update(left.split('.'))
    strings.update(right.split('.'))
assert len(strings) <= 50000, len(strings)
enum = rdMolStandardize.TautomerEnumerator()
counts = collections.Counter()
rows = []
sample = sorted(strings, key=lambda x: hashlib.sha256(x.encode()).hexdigest(), reverse=True)[:1024]
assert len(sample) == 1024
for smi in sample:
    if not smi or '*' in smi:
        counts['historical_empty_or_wildcard'] += 1
        continue
    mol = Chem.MolFromSmiles(smi)
    if mol is None or mol.GetNumHeavyAtoms() < 4:
        counts['historical_parse_or_small'] += 1
        continue
    full = Chem.MolToInchiKey(mol)
    if not full:
        counts['historical_no_inchikey'] += 1
        continue
    raw = full[:14]
    Chem.RemoveStereochemistry(mol)
    stereo_key = Chem.MolToInchiKey(mol)[:14]
    canonical = enum.Canonicalize(mol)
    metric = Chem.MolToInchiKey(canonical)[:14]
    assert raw and metric
    counts['stereo_only_key_changes'] += int(raw != stereo_key)
    if len(rows) < 128:
        second = Chem.MolToInchiKey(enum.Canonicalize(canonical))[:14]
        counts['idempotence_failures'] += int(second != metric)
    rows.append({'source_smiles': smi, 'original_full_inchikey': full,
                 'raw_key': raw, 'metric_key': metric})
    if len(rows) % 1000 == 0:
        print(json.dumps({'processed_valid': len(rows), 'elapsed_s': time.monotonic()-started}), flush=True)
assert rows
mapping = pl.DataFrame(rows)
mapping.write_parquet(out / 'identity_mapping_research_only.parquet')
raw_to_metric = collections.defaultdict(set)
metric_to_raw = collections.defaultdict(set)
for row in rows:
    assert row['original_full_inchikey'][:14] == row['raw_key']
    raw_to_metric[row['raw_key']].add(row['metric_key'])
    metric_to_raw[row['metric_key']].add(row['raw_key'])
tables = {}
for name in pins:
    if name.endswith('.tsv'):
        continue
    frame = pl.read_parquet(paths[name])
    assert 'ik14' in frame.columns
    keys = set(frame['ik14'].to_list())
    mapped = keys & raw_to_metric.keys()
    groups = collections.defaultdict(list)
    for row in frame.iter_rows(named=True):
        for key in raw_to_metric.get(row['ik14'], ()):
            groups[key].append(row)
    entry = {'rows': frame.height, 'unique_raw_keys': len(keys),
             'raw_keys_not_observed_in_sample': len(keys - mapped), 'sample_mapped_metric_groups': len(groups),
             'changed_raw_keys': sum(raw_to_metric[k] != {k} for k in mapped),
             'ambiguous_raw_to_metric_keys': sum(len(raw_to_metric[k]) > 1 for k in mapped),
             'merged_metric_groups': sum(len({r['ik14'] for r in g}) > 1 for g in groups.values())}
    if name.startswith('m2_'):
        entry['annotation_conflicts'] = {
            col: sum(len({r[col] for r in g}) > 1 for g in groups.values())
            for col in ['primary_ec_class', 'is_secondary_metab_ec']}
    tables[name] = entry
controls_passed = counts['stereo_only_key_changes'] == 0 and counts['idempotence_failures'] == 0
report = {
    'protocol': 'BIO5-J2', 'status': 'COMPLETE' if controls_passed else 'CONTROL_FAILURE',
    'code_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
    'inputs': inputs, 'rdkit': rdkit_version, 'polars': pl.__version__,
    'pandas_available': False, 'reaction_lines': reaction_lines,
    'unique_component_strings': len(strings), 'selected_strings': len(sample), 'selection': 'largest 1024 SHA256(SMILES) descending, before parsing/filtering', 'sample_strings_sha256': hashlib.sha256(('\n'.join(sample)+'\n').encode()).hexdigest(), 'valid_strings': len(rows),
    'unique_raw_keys': len(raw_to_metric), 'unique_metric_keys': len(metric_to_raw),
    'changed_strings': sum(r['raw_key'] != r['metric_key'] for r in rows),
    'changed_raw_keys': sum(v != {k} for k, v in raw_to_metric.items()),
    'raw_to_many_metric': sum(len(v) > 1 for v in raw_to_metric.values()),
    'metric_to_many_raw': sum(len(v) > 1 for v in metric_to_raw.values()),
    'filter_and_control_counts': dict(counts), 'idempotence_control_n': min(128, len(rows)),
    'tables': tables, 'mapping_sha256': hashlib.sha256((out / 'identity_mapping_research_only.parquet').read_bytes()).hexdigest(),
    'runtime_seconds': time.monotonic()-started, 'kaggle_cpu_tested': True,
    'colab_tested': False, 'casmi_mrr_measured': False, 'spectra_read': False,
    'labels_read': False, 'source_license_scope': 'Inherited BIO5 source registry; no new full rights certification',
    'interpretation': 'Fixed-sample partition diagnostic only; counts/absence/conflicts are sample restricted. No full census, population rate, ranking gain, ligand specificity or CASMI recall established. J1 timeout remains failure.'}
(out / 'report.json').write_text(json.dumps(report, indent=2))
print(json.dumps(report), flush=True)
assert controls_passed, 'Control failures: diagnostic not interpretable'
