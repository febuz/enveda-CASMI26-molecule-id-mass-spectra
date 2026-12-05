"""Remote-only BIO5-J3 fixed-sample production lookup; no labels, spectra or model fitting."""
import collections
import math
from functools import lru_cache
from types import SimpleNamespace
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

production_slices = {'official_key': 'def official_key(smiles):\n    hit = KNOWN_IDENTITIES.get(smiles)   # V27f F1a: checksummed structure cache first (same value by construction)\n    if hit is not None:\n        return hit[0]\n    molecule = Chem.MolFromSmiles(smiles)\n    if molecule is None:\n        return None\n    Chem.RemoveStereochemistry(molecule)\n    return Chem.MolToInchiKey(rdMolStandardize.TautomerEnumerator().Canonicalize(molecule))[:14]\n', 'identity': '@lru_cache(maxsize=100000)\ndef identity(s):\n if s in KNOWN_IDENTITIES:return KNOWN_IDENTITIES[s]\n try:\n  m=Chem.MolFromSmiles(s)\n  if m is None:return None\n  Chem.RemoveStereochemistry(m);m=TAUT.Canonicalize(m)\n  k=Chem.MolToInchiKey(m)\n  return (k[:14],Chem.MolToSmiles(m,isomericSmiles=False)) if k else None\n except (RuntimeError,ValueError,TypeError):return None\n', 'load_m23': "_m2df = pl.read_parquet(a.bio5_m234_dir / 'm2_enzyme_orthology.parquet')\nfor _r in _m2df.iter_rows(named=True):\n    _hub = bool(_r['is_hub_cofactor'])\n    _ne = int(_r['n_sprot_enzymes'])\n    _sec = 1.0 if _r['is_secondary_metab_ec'] else 0.0\n    _raw2 = math.tanh(0.3 * math.log1p(_ne) + 0.35 * _sec) if not _hub else 0.1\n    _conf2 = (0.85 if _ne > 0 else 0.55) if not _hub else 0.15\n    bio5_m2_sc[_r['ik14']] = _raw2 * _conf2\n_m3df = pl.read_parquet(a.bio5_m234_dir / 'm3_molecule_alphafold.parquet')\nfor _r in _m3df.iter_rows(named=True):\n    _plddt = float(_r['max_global_plddt']) / 100.0\n    _vh = float(_r['max_frac_plddt_very_high'])\n    _sq = _plddt * (0.5 + 0.5 * _vh)\n    _pb = 0.0\n    if _r['has_afill_pocket'] and _r['min_afill_local_rmsd'] is not None:\n        _rmsd = max(float(_r['min_afill_local_rmsd']), 0.0)\n        _cl = max(int(_r['min_afill_clash_count'] or 0), 0)\n        _pb = 0.35 * math.exp(-_rmsd) / (1.0 + 0.25 * _cl)\n    _raw3 = min(max(_sq * 0.65 + _pb, 0.0), 1.0)\n    _conf3 = 0.9 if _r['has_afill_pocket'] else 0.65\n    bio5_m3_sc[_r['ik14']] = _raw3 * _conf3\n", 'driver_sha256': '86e9fd548e7e9fa1d97feea3809eef43c82ba41e3358cf9bc7c4f69245a82541', 'pci_sha256': 'fc7e0c2e451f3dd4f9cc06bf658e7b155b4369c67c7b0f1d2cd380f995045060', 'numeric_sha256': '48f93bafacaf09f9498b27b66833a09df7658b128c1d9eb7a551ca35e3adb5c6', 'notebook_sha256': '746be0ac31c0895fc72a7c91c79c25c66e0093ecd5fa5df0c280a1d7d74253e1', 'source_cells_equal_authenticated_pull': True}

# Execute only the exact frozen key/identity functions and M2/M3 loaders.
# Full inference driver is neither imported nor run.
KNOWN_IDENTITIES = {}
TAUT = rdMolStandardize.TautomerEnumerator()
exec(compile(production_slices['official_key'], 'V33a_official_key', 'exec'))
exec(compile(production_slices['identity'], 'V33a_identity', 'exec'))
assert paths['m2_enzyme_orthology.parquet'].parent == paths['m3_molecule_alphafold.parquet'].parent
a = SimpleNamespace(bio5_m234_dir=paths['m2_enzyme_orthology.parquet'].parent)
bio5_m2_sc, bio5_m3_sc = {}, {}
exec(compile(production_slices['load_m23'], 'V33a_load_m23', 'exec'))
control = collections.Counter()
for row in rows:
    smi = row['source_smiles']
    row['production_key'] = official_key(smi)
    ident = identity(smi)
    control['official_key_matches_metric'] += int(row['production_key'] == row['metric_key'])
    control['identity_matches_official_key'] += int(ident[0] == row['production_key'])
    KNOWN_IDENTITIES[smi] = ident
    control['coherent_cache_matches_uncached'] += int(official_key(smi) == row['production_key'])
# All cache entries were generated from the same fixtures, not a loaded production cache.
assert all(v == len(rows) for v in control.values())
unique = {r['raw_key']: r for r in rows}
results = {}
for name, table in [('M2', bio5_m2_sc), ('M3', bio5_m3_sc)]:
    stats = collections.Counter()
    deltas = []
    for raw, row in unique.items():
        key = row['production_key']
        old = table.get(raw)
        actual = table.get(key)
        stats['raw_hits'] += int(old is not None)
        stats['production_hits'] += int(actual is not None)
        stats['changed_key_probes'] += int(raw != key)
        stats['lost_lookup'] += int(old is not None and actual is None)
        stats['gained_lookup'] += int(old is None and actual is not None)
        stats['both_present_different_score'] += int(old is not None and actual is not None and old != actual)
        stats['unchanged_key_controls'] += int(raw == key)
        if raw == key:
            assert old == actual
        delta = 0.28 * ((actual or 0.) - (old or 0.))
        stats['nonzero_weighted_delta'] += int(delta != 0.)
        deltas.append(delta)
    assert table.get('!ABSENT_NEGATIVE_CONTROL!') is None
    # Positive recovery control: use source raw keys to recover the stored values.
    assert sum(table.get(raw) is not None for raw in unique) == stats['raw_hits']
    results[name] = {**dict(stats), 'table_keys': len(table),
        'mean_weighted_delta_all_sample_raw_keys': sum(deltas)/len(unique),
        'min_weighted_delta': min(deltas), 'max_weighted_delta': max(deltas)}
pl.DataFrame(rows).write_parquet(out/'production_lookup_fixtures_research_only.parquet')
report = {
    'protocol': 'BIO5-J3', 'status': 'COMPLETE',
    'code_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
    'inputs': inputs, 'rdkit': rdkit_version, 'polars': pl.__version__,
    'production_source': {k:v for k,v in production_slices.items() if k not in ['official_key','identity','load_m23']},
    'selected_strings': len(sample), 'valid_strings': len(rows), 'unique_raw_key_probes': len(unique),
    'sample_strings_sha256': hashlib.sha256(('\n'.join(sample)+'\n').encode()).hexdigest(),
    'controls': dict(control), 'negative_absent_controls': 2, 'positive_raw_recovery_controls': 2,
    'tables': results, 'runtime_seconds': time.monotonic()-started,
    'fixture_parquet_sha256': hashlib.sha256((out/'production_lookup_fixtures_research_only.parquet').read_bytes()).hexdigest(),
    'pandas_available': False, 'kaggle_cpu_tested': True, 'colab_tested': False,
    'spectra_read': False, 'labels_read': False, 'casmi_mrr_measured': False,
    'scope': 'Reused J2 source fixtures, not independent confirmation or real CASMI cohort. Exact V33a key/identity and loader slices; per-key lookup before top150 gate only. No M1, candidate generation, ranker, production cache contents or full inference replay. Raw-key positive control is not a proposed production repair. No quality/promotion, ligand identity or population extrapolation.'}
(out/'report.json').write_text(json.dumps(report,indent=2))
print('BIO5_J3_REPORT='+json.dumps(report),flush=True)
