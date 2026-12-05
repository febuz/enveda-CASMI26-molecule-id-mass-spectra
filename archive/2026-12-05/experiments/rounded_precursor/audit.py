"""Frozen precursor rounding experiment on fresh DEV. Evaluates candidate coverage."""
import argparse
from collections import Counter
import gc
import hashlib
import json
import os
from pathlib import Path
import time

import numpy as np
import polars as pl

from competition_safe_inference import SafeEngine
from numeric_contract import adduct, neutral_mass
from polars_catalogue_inference import load_structure_cache, official_key


def rounding_interval(rows):
    intervals = []
    for mz, annotation in rows:
        parsed = adduct(annotation)
        if parsed is None or not np.isfinite(mz) or mz <= 0:
            return None
        # The tolerance accounts for a float32 representation of an exact decimal.
        eps = float(np.spacing(np.float32(mz))) * 0.51
        if abs(mz - round(mz)) <= eps:
            step = 1.0
        elif abs(mz - round(mz, 1)) <= eps:
            step = 0.1
        else:
            return None
        center = neutral_mass(mz, annotation)
        if not np.isfinite(center):
            return None
        half = (step / 2 + eps) * abs(parsed[2]) / parsed[0]
        intervals.append((center - half, center + half))
    lo = max(v[0] for v in intervals)
    hi = min(v[1] for v in intervals)
    return (lo, hi) if lo <= hi else None


def frozen_queries(args):
    os.environ['CASMI_FRESH_MANIFEST'] = str(args.manifest)
    os.environ['CASMI_FRESH_SHARD'] = '0'
    import harness_v4 as fresh
    queries = []
    for shard in range(4):
        fresh.SHARD = shard
        batch = fresh.build_groups(args)
        row_ids = {i for group in batch['groups'] for i in group['rows']}
        subset = batch['meta'].filter(pl.col('row_id').is_in(sorted(row_ids)))
        spectra = {i: (mz, ann) for i, mz, ann in
                   subset.select('row_id', 'precursor_mz', 'adduct').iter_rows()}
        for group in batch['groups']:
            queries.append((group['key'], group['qlib'], group['smiles'],
                            [spectra[i] for i in group['rows']]))
        del batch, subset, spectra
        gc.collect()
    assert len({q[0] for q in queries}) == len(queries) == 1000
    return queries


def experiment(args):
    started = time.monotonic()
    queries = frozen_queries(args)
    load_structure_cache(args.cache)
    engine = SafeEngine(args.assets, args.model)
    counts, sources = Counter(), {}
    try:
        masses = engine.catalogue['mass'].to_numpy()
        for _, lib, smiles, rows in queries:
            sources.setdefault(lib, Counter())['queries'] += 1
            interval = rounding_interval(rows)
            if interval is None:
                continue
            counts['triggered'] += 1
            mass = float(np.median([neutral_mass(m, a) for m, a in rows]))
            tol = max(0.003, mass * 30e-6)
            a = int(np.searchsorted(masses, mass - tol))
            b = int(np.searchsorted(masses, mass + tol, side='right'))
            if a == b:  # FrozenEngine's nearest-100 fallback.
                a = max(0, int(np.searchsorted(masses, mass)) - 50)
                b = min(a + 100, len(masses))
            lo, hi = interval
            candidates = np.arange(np.searchsorted(masses, lo),
                                   np.searchsorted(masses, hi, side='right'))
            candidates = candidates[(candidates < a) | (candidates >= b)]
            counts['over_cap'] += int(len(candidates) > 512)
            # Closest to interval midpoint first, then stable catalogue order.
            midpoint = (lo + hi) / 2
            indices = candidates[np.argsort(abs(masses[candidates] - midpoint), kind='stable')[:512]]
            counts['extra_raw_rows'] += len(indices)
            if not len(indices):
                continue
            baseline = {r['key'] for r in engine.candidates(engine.catalogue, mass)}
            new = {official_key(s) for s in engine.catalogue['smiles'].gather(indices).to_list()}
            truth = official_key(smiles)
            if not truth:
                raise ValueError('Invalid evaluation label')
            recovered = int(truth not in baseline and truth in new)
            counts['recovered'] += recovered
            sources[lib]['recovered'] += recovered
    finally:
        engine.close()
    return {'protocol': 'rounding-v1', 'dev_identities': len(queries),
            'manifest_sha256': hashlib.sha256(args.manifest.read_bytes()).hexdigest(),
            'triggered': counts['triggered'], 'new_truths': counts['recovered'],
            'lost_by_union': 0, 'over_512_raw': counts['over_cap'],
            'extra_raw_rows': counts['extra_raw_rows'],
            'extra_raw_per_query': counts['extra_raw_rows'] / len(queries),
            'sources': sources,
            'advance_to_ranking_replay': bool(counts['recovered'] >= 10 and
                                              counts['extra_raw_rows'] <= 50 * len(queries)),
            'seconds': time.monotonic() - started}


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    for name in ('train', 'test', 'model', 'assets', 'cache', 'manifest', 'out'):
        p.add_argument('--' + name, type=Path, required=True)
    args = p.parse_args()
    result = experiment(args)
    (args.out / 'coverage.json').write_text(json.dumps(result, indent=2))
    print(json.dumps(result), flush=True)
