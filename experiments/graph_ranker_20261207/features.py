"""Label-free family-balanced rank features; bind context to a LightRAG snapshot.

Input is the data-model query_candidate_scores projection, never ranking_labels.
Graph text similarity is deliberately not treated as molecular evidence.
"""
import argparse
import hashlib
import itertools
import json
import math
from collections import defaultdict
from pathlib import Path

import polars as pl

REQUIRED = {'query_id', 'structure_id', 'model_id', 'score', 'score_status'}
FORBIDDEN = {'relevance', 'truth', 'truth_key', 'label', 'connectivity_match', 'full_structure_match'}


def file_digest(path):
    with Path(path).open('rb') as handle:
        return hashlib.file_digest(handle, 'sha256').hexdigest()


def bind_knowledge(root, source_bundle):
    """Verify the published source graph, not inferred candidate identities."""
    root = Path(root).resolve()
    current = root / 'CURRENT.json'
    report = json.loads(current.read_text())
    stage = Path(report['snapshot']).resolve()
    if not stage.is_relative_to(root / 'snapshots'):
        raise ValueError('Snapshot outside published knowledge root')
    success = json.loads((stage / 'SUCCESS.json').read_text())
    if report != success or report.get('passed') is not True:
        raise ValueError('Snapshot is not a successful published snapshot')
    # The publisher pretty-prints bundle.json without the input's trailing
    # newline. Verify the raw source hash AND equality of the saved JSON.
    if file_digest(source_bundle) != report['binding']['bundle_sha256']:
        raise ValueError('Knowledge source bundle changed after publication')
    if json.loads((stage / 'bundle.json').read_text()) != json.loads(Path(source_bundle).read_text()):
        raise ValueError('Saved knowledge snapshot differs from its bound source')
    return {'fingerprint': report['fingerprint'], 'bundle_sha256': report['binding']['bundle_sha256'],
            'saved_bundle_sha256': file_digest(stage / 'bundle.json'),
            'current_sha256': file_digest(current), 'llm_score_features': False,
            'scope': 'source and decision context only; no molecule-evidence claim'}


def central_moments(values):
    """Population moments of comparable family percentiles; undefined stays null."""
    n = len(values)
    if not n:
        return {'mean': None, 'variance': None, 'skewness': None, 'excess_kurtosis': None}
    mean = math.fsum(values) / n
    delta = [v - mean for v in values]
    variance = math.fsum(v * v for v in delta) / n
    return {'mean': mean, 'variance': variance,
            'skewness': math.fsum(v**3 for v in delta) / n / variance**1.5 if n >= 3 and variance > 1e-15 else None,
            'excess_kurtosis': math.fsum(v**4 for v in delta) / n / variance**2 - 3 if n >= 4 and variance > 1e-15 else None}


def rank_features(scores, model_families, interactions=()):
    """One output per (query_id, structure_id); never collapse stereo identities.

    Scores must already be aggregated across views under a recorded policy.
    Within-query average tie ranks become percentiles. Correlated model versions
    are averaged within a declared family before ensemble moments are computed.
    Singleton channels get percentile 0.5, not artificial certainty 1.0.
    """
    if not REQUIRED <= set(scores.columns) or FORBIDDEN & set(scores.columns):
        raise ValueError('Wrong score projection or labels in feature input')
    if scores.height > 2_000_000 or not model_families:
        raise ValueError('Bounded candidate projection and model-family map required')
    family_names = sorted(set(model_families.values()))
    if len(family_names) > 32 or any(not f.isidentifier() for f in family_names):
        raise ValueError('Invalid family names or too many families')
    interactions = [tuple(x) for x in interactions]
    if len(interactions) > 32 or len(set(interactions)) != len(interactions):
        raise ValueError('Interactions must be a bounded unique preregistered list')
    for parts in interactions:
        if len(parts) not in (2, 3) or len(set(parts)) != len(parts) or not set(parts) <= set(family_names):
            raise ValueError('Invalid pairwise or third-order interaction')
    groups, candidates, seen = defaultdict(list), set(), set()
    for row in scores.select(sorted(REQUIRED)).iter_rows(named=True):
        q, s, m = row['query_id'], row['structure_id'], row['model_id']
        if any(not isinstance(x, str) or not x for x in (q, s, m)) or m not in model_families:
            raise ValueError('Unbound query, structure or model ID')
        key = (q, s, m)
        if key in seen:
            raise ValueError('Duplicate score: aggregate views before this layer')
        seen.add(key); candidates.add((q, s))
        if row['score_status'] != 'ok':
            continue
        v = row['score']
        if v is None or not math.isfinite(v):
            raise ValueError('An ok score must be finite')
        groups[(q, m)].append((s, float(v)))
    ranks = defaultdict(lambda: defaultdict(list))
    for (q, model), items in sorted(groups.items()):
        items.sort(key=lambda x: (-x[1], x[0]))
        n = len(items); offset = 0
        for value, tied in itertools.groupby(items, key=lambda x: x[1]):
            tied = list(tied); average_rank = offset + (len(tied) + 1) / 2
            pct = (n - average_rank) / (n - 1) if n > 1 else 0.5
            for structure, _ in tied:
                ranks[(q, structure)][model_families[model]].append(pct)
            offset += len(tied)
    rows = []
    for query, structure in sorted(candidates):
        by_family = ranks[(query, structure)]
        values = {f: math.fsum(v) / len(v) for f, v in by_family.items()}
        row = {'query_id': query, 'structure_id': structure,
               'available_families': len(values), 'missing_families': len(family_names) - len(values)}
        row.update({'rank_' + k: v for k, v in central_moments(list(values.values())).items()})
        for family in family_names:
            row['family_' + family] = values.get(family)
            row['missing_' + family] = family not in values
        for parts in interactions:
            row['interaction_' + '_x_'.join(parts)] = math.prod(values[p] for p in parts) if all(p in values for p in parts) else None
        rows.append(row)
    schema = {'query_id': pl.String, 'structure_id': pl.String, 'available_families': pl.UInt16, 'missing_families': pl.UInt16}
    schema.update({'rank_' + k: pl.Float64 for k in ('mean', 'variance', 'skewness', 'excess_kurtosis')})
    for family in family_names:
        schema['family_' + family] = pl.Float64; schema['missing_' + family] = pl.Boolean
    schema.update({'interaction_' + '_x_'.join(p): pl.Float64 for p in interactions})
    return pl.DataFrame(rows, schema=schema)


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--scores', required=True); p.add_argument('--recipe', required=True)
    p.add_argument('--knowledge-root', required=True); p.add_argument('--knowledge-bundle', required=True)
    p.add_argument('--out', required=True)
    a = p.parse_args(); recipe = json.loads(Path(a.recipe).read_text())
    graph = bind_knowledge(a.knowledge_root, a.knowledge_bundle)
    output = rank_features(pl.read_parquet(a.scores), recipe['model_families'], recipe.get('interactions', []))
    out = Path(a.out); out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_suffix('.pending.parquet'); output.write_parquet(tmp, compression='zstd'); tmp.replace(out)
    report = {'rows': output.height, 'queries': output['query_id'].n_unique(), 'features': output.width - 2,
              'input_sha256': file_digest(a.scores), 'recipe_sha256': file_digest(a.recipe),
              'code_sha256': file_digest(__file__), 'output_sha256': file_digest(out), 'knowledge': graph,
              'quality_measured': False, 'promotion_allowed': False, 'gpu_used': False}
    out.with_suffix('.manifest.json').write_text(json.dumps(report, indent=2, allow_nan=False) + '\n')
    print(json.dumps(report, indent=2))
