"""Remote full-ranking parity and external evaluation; no local fitting."""
from pathlib import Path
import argparse
import importlib.util
import json
import resource
import sys
import time

assert importlib.util.find_spec('pandas') is None
import numpy as np
import polars as pl
from polars_catalogue_inference import FrozenEngine, build_expanded_cache, official_key, query_groups, digest


def evaluate(predictions, labels):
    truth = dict(labels.select('molecule_id', 'truth_key').iter_rows())
    values = []
    rows = []
    for row in predictions:
        keys = [official_key(s) for s in row['smiles'].split(';')]
        assert None not in keys and len(keys) == len(set(keys)) and 1 <= len(keys) <= 25
        rank = keys.index(truth[row['molecule_id']])+1 if truth[row['molecule_id']] in keys else None
        rr = 1/rank if rank else 0.
        values.append(rr)
        rows.append({'molecule_id': row['molecule_id'], 'rr': rr, 'rank': rank})
    v = np.asarray(values)
    return {'mrr25': float(v.mean()), 'top1': float((v == 1).mean()),
            'top5': float((v >= .2).mean()), 'top25': float((v >= .04).mean()), 'molecules': len(v)}, rows


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--mode', choices=['parity', 'external'], required=True)
    for name in ('assets', 'model', 'out'):
        parser.add_argument('--'+name, type=Path, required=True)
    for name in ('test', 'reference', 'benchmark', 'catalog'):
        parser.add_argument('--'+name, type=Path)
    args = parser.parse_args()
    started = time.monotonic()
    args.out.mkdir(exist_ok=True)
    engine = FrozenEngine(args.assets, args.model)
    try:
        if args.mode == 'parity':
            queries = pl.read_parquet(args.test)
            mids = sorted(queries['molecule_id'].unique().to_list())[:8]
            queries = queries.filter(pl.col('molecule_id').is_in(mids))
            predictions = engine.infer(queries, args.out)
            previous = dict(pl.read_csv(args.reference).select('molecule_id', 'smiles').iter_rows())
            checks = []
            for row in predictions['baseline']:
                old = [official_key(s) for s in previous[row['molecule_id']].split(';')]
                new = [official_key(s) for s in row['smiles'].split(';')]
                checks.append({'molecule_id': row['molecule_id'], 'top1_equal': old[0] == new[0],
                               'top25_order_equal': old == new, 'top25_set_equal': set(old) == set(new)})
            passed = all(r['top25_order_equal'] for r in checks)
            report = {'status': 'passed_exact_metric_parity' if passed else 'failed_parity', 'checks': checks,
                      'seconds': time.monotonic()-started, 'pandas_imported': 'pandas' in sys.modules,
                      'reference_submission_sha256': digest(args.reference), 'model_sha256': digest(args.model)}
            (args.out/'parity_report.json').write_text(json.dumps(report, indent=2))
            print(json.dumps(report, indent=2), flush=True)
            assert passed
        else:
            queries = pl.read_parquet(args.benchmark/'external_measured_queries.parquet')
            (args.out/'frozen_plan.json').write_text(json.dumps({'intervention': 'existing vs union catalogue',
                'ppm': 30, 'model_weights_changed': False, 'fusion_weights': [.25, .75],
                'scope': 'Reused external diagnostic, no model selection or production promotion',
                'labels_opened_after_inference': True}, indent=2))
            expanded = build_expanded_cache(args.catalog, query_groups(queries), args.out/'expanded_cache')
            predictions = engine.infer(queries, args.out, expanded=expanded)
            labels = pl.read_parquet(args.benchmark/'external_labels.parquet')
            metrics = {}; rows = {}
            for name, values in predictions.items():
                metrics[name], rows[name] = evaluate(values, labels)
            joined = pl.DataFrame(rows['baseline']).rename({'rr': 'baseline_rr', 'rank': 'baseline_rank'}).join(
                pl.DataFrame(rows['expanded']).rename({'rr': 'expanded_rr', 'rank': 'expanded_rank'}), on='molecule_id')
            joined.write_csv(args.out/'per_identity.csv')
            delta = joined['expanded_rr'].to_numpy()-joined['baseline_rr'].to_numpy()
            rng = np.random.default_rng(20261117)
            boot = delta[rng.integers(0, len(delta), size=(4000, len(delta)))].mean(1)
            report = {'status': 'completed_fixed_model_comparison', 'metrics': metrics,
                'absolute_mrr_delta': float(delta.mean()), 'paired_identity_delta_ci95': np.quantile(boot, [.025, .975]).tolist(),
                'improved': int((delta > 0).sum()), 'worsened': int((delta < 0).sum()),
                'seconds': time.monotonic()-started, 'peak_rss_mib': resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,
                'pandas_imported': 'pandas' in sys.modules, 'model_weights_changed': False,
                'production_promoted': False, 'official_score': None}
            (args.out/'ranking_quality_report.json').write_text(json.dumps(report, indent=2))
            print(json.dumps(report, indent=2), flush=True)
    finally:
        engine.close()


if __name__ == '__main__':
    main()
