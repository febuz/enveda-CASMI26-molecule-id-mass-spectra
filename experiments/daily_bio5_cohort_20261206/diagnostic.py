"""Frozen FRESHDEV BIO5 lookup diagnostic; no labels or model fitting."""
import hashlib
import importlib.util
import json
import math
import sys
import time
from collections import defaultdict
from pathlib import Path

import polars as pl
from rdkit import Chem, rdBase
from rdkit.Chem.MolStandardize import rdMolStandardize

ROOT = Path('/mnt/pmem1/casmi26')
FILES = {
    'candidates': ('runs/L350F/pqA5000_base_FRESHDEV_cands.parquet', '312cca451a5a60f0fc5cccfac9e7c96693bbcb6c3ac9400ea08f944cdb3d9df1'),
    'queries': ('runs/L350F/pqA5000_base_FRESHDEV_queries.parquet', 'e72b7ded1825f4e06c1e18d2a29f04ad16deff9294701f988679d6df4bf17bb9'),
    'm2': ('runs/ideas/v33/m234/m2_enzyme_orthology.parquet', 'a898a78c2e61c46c175ae6914d9251a10a76bb7ff6466b94d90a880f40509e9c'),
    'm3': ('runs/ideas/v33/m234/m3_molecule_alphafold.parquet', '76b8e63266525f6ab2cd75b508d400cbd38a0e9f1d4c4ee1c73e99576e62cb01'),
}


def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda: f.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def load_scores(name):
    frame = pl.read_parquet(ROOT / FILES[name][0])
    assert frame['ik14'].n_unique() == frame.height, name + ': duplicate table keys'
    out = {}
    for r in frame.iter_rows(named=True):
        if name == 'm2':
            hub, n = bool(r['is_hub_cofactor']), int(r['n_sprot_enzymes'])
            raw = math.tanh(.3 * math.log1p(n) + .35 * float(bool(r['is_secondary_metab_ec']))) if not hub else .1
            conf = (.85 if n > 0 else .55) if not hub else .15
        else:
            sq = float(r['max_global_plddt']) / 100 * (.5 + .5 * float(r['max_frac_plddt_very_high']))
            pb = 0.0
            if r['has_afill_pocket'] and r['min_afill_local_rmsd'] is not None:
                pb = .35 * math.exp(-max(float(r['min_afill_local_rmsd']), 0.0)) / (1 + .25 * max(int(r['min_afill_clash_count'] or 0), 0))
            raw = min(max(sq * .65 + pb, 0), 1)
            conf = .9 if r['has_afill_pocket'] else .65
        out[r['ik14']] = raw * conf
    return out


def main():
    start = time.monotonic()
    assert rdBase.rdkitVersion == '2026.03.3', rdBase.rdkitVersion
    assert importlib.util.find_spec('pandas') is None and 'pandas' not in sys.modules
    for path, digest in FILES.values():
        assert sha(ROOT / path) == digest, path
    queries = pl.read_parquet(ROOT / FILES['queries'][0], columns=['mid'])
    assert queries['mid'].n_unique() == queries.height and queries.height > 0
    qids = set(queries['mid'].to_list())
    frame = pl.read_parquet(ROOT / FILES['candidates'][0], columns=['mid', 'smiles', 'RAW']).with_row_index('original_row')
    assert set(frame['mid'].to_list()) <= qids
    frame = frame.sort(['mid', 'RAW', 'smiles', 'original_row'], descending=[False, True, False, False], nulls_last=True)
    scores = {name: load_scores(name) for name in ('m2', 'm3')}
    assert all('__ABSENT_SENTINEL__' not in table for table in scores.values())
    enum = rdMolStandardize.TautomerEnumerator()
    cache = {}
    summaries = {scope: {'rows': 0, 'valid_rows': 0, 'invalid_rows': 0, 'groups_with_rows': set(), 'groups_with_valid': set(),
        'raw_keys': set(), 'metric_keys': set(), 'smiles': set(), 'unchanged_key_controls': 0,
        'tables': {n: {'raw_hits': 0, 'metric_hits': 0, 'lost_hits': 0, 'gained_hits': 0, 'changed_scalars': 0, 'weighted_signed_delta_sum': 0.0, 'affected_queries': set()} for n in scores},
        'aliases': defaultdict(dict)} for scope in ('all', 'top150')}
    positions = defaultdict(int)
    for mid, smiles, raw_score, _ in frame.select(['mid', 'smiles', 'RAW', 'original_row']).iter_rows():
        positions[mid] += 1
        if smiles not in cache:
            try:
                molecule = Chem.MolFromSmiles(smiles) if smiles else None
                if molecule is None:
                    cache[smiles] = None
                else:
                    full = Chem.MolToInchiKey(molecule)
                    Chem.RemoveStereochemistry(molecule)
                    metric = Chem.MolToInchiKey(enum.Canonicalize(molecule))[:14]
                    cache[smiles] = (full, full[:14], metric) if full and metric else None
            except (ValueError, RuntimeError, TypeError):
                cache[smiles] = None
        keys = cache[smiles]
        for scope in ('all', 'top150'):
            if scope == 'top150' and positions[mid] > 150:
                continue
            s = summaries[scope]
            s['rows'] += 1
            s['groups_with_rows'].add(mid)
            if keys is None:
                s['invalid_rows'] += 1
                continue
            full, raw_key, metric = keys
            s['valid_rows'] += 1
            s['groups_with_valid'].add(mid)
            s['smiles'].add(smiles)
            s['raw_keys'].add(raw_key)
            s['metric_keys'].add(metric)
            vals = []
            for name, table in scores.items():
                a, b = table.get(raw_key), table.get(metric)
                if raw_key == metric:
                    assert a == b
                x, y = a if a is not None else 0.0, b if b is not None else 0.0
                t = s['tables'][name]
                t['raw_hits'] += a is not None
                t['metric_hits'] += b is not None
                t['lost_hits'] += a is not None and b is None
                t['gained_hits'] += a is None and b is not None
                t['changed_scalars'] += x != y
                t['weighted_signed_delta_sum'] += .28 * (y - x)
                if x != y:
                    t['affected_queries'].add(mid)
                vals.append((a is not None, x))
            s['unchanged_key_controls'] += raw_key == metric
            s['aliases'][metric][raw_key] = tuple(vals)
    assert len(cache) and any(x['valid_rows'] for x in summaries.values())
    for s in summaries.values():
        aliases = s.pop('aliases')
        s['metric_alias_groups_multiple_raw_keys'] = sum(len(v) > 1 for v in aliases.values())
        for index, name in enumerate(scores):
            s['tables'][name]['alias_groups_with_conflicting_raw_annotations'] = sum(len({v[index] for v in values.values()}) > 1 for values in aliases.values())
            t = s['tables'][name]
            t['affected_queries'] = len(t['affected_queries'])
            t['weighted_signed_delta_mean_per_valid_row'] = t.pop('weighted_signed_delta_sum') / s['valid_rows'] if s['valid_rows'] else None
        for field in ('groups_with_rows', 'groups_with_valid', 'raw_keys', 'metric_keys', 'smiles'):
            s[field] = len(s[field])
        s['all_query_denominator'] = len(qids)
        s['groups_without_rows'] = len(qids) - s['groups_with_rows']
        s['groups_without_valid_structure'] = len(qids) - s['groups_with_valid']
    assert 'pandas' not in sys.modules
    result = {'status': 'PASS_DIAGNOSTIC_ONLY', 'scope': 'reused FRESHDEV PubChem pool; RAW top150 proxy, not production parity',
              'rdkit': rdBase.rdkitVersion, 'polars': pl.__version__, 'pandas_available': False, 'pandas_imported': False,
              'input_sha256': {k: v[1] for k, v in FILES.items()}, 'script_sha256': sha(Path(__file__)),
              'runtime_seconds': time.monotonic() - start, 'summary': summaries,
              'no_labels_or_model_fitting': True, 'official_submission': False}
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == '__main__':
    main()
