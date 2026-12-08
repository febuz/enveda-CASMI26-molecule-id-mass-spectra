"""Remote CPU contracts; synthetic score fixture, never quality evidence."""
import json
import math
import sys
import tempfile
from pathlib import Path
sys.modules['pandas'] = None
import polars as pl
from features import rank_features, bind_knowledge, file_digest

checks = {}
families = {'a': 'fp', 'b': 'forward', 'c': 'ultrams', 'd': 'dreams'}
raw = {'a': [8, 3, 1], 'b': [2, 9, 1], 'c': [2, 1, 9], 'd': [5, 5, 5]}
rows = [{'query_id': 'q', 'structure_id': s, 'model_id': m, 'score': float(v), 'score_status': 'ok'}
        for m, scores in raw.items() for s, v in zip(['stereo_A', 'stereo_B', 'tautomer_C'], scores)]
frame = pl.DataFrame(rows)
interactions = [('fp', 'forward'), ('fp', 'forward', 'ultrams')]
out = rank_features(frame, families, interactions)
a = out.filter(pl.col('structure_id') == 'stereo_A').row(0, named=True)
checks['identity_rows_retained'] = out.height == 3
checks['family_percentile_moments'] = abs(a['rank_mean'] - 0.625) < 1e-12 and abs(a['rank_variance'] - 0.046875) < 1e-12
checks['tie_rank_average'] = out['family_dreams'].to_list() == [0.5] * 3
checks['pair_and_third_order'] = a['interaction_fp_x_forward'] == 0.5 and a['interaction_fp_x_forward_x_ultrams'] == 0.25
checks['finite_higher_moments'] = math.isfinite(a['rank_skewness']) and math.isfinite(a['rank_excess_kurtosis'])
checks['order_invariant'] = out.equals(rank_features(frame.reverse(), families, interactions))
shifted = frame.with_columns((pl.col('score') * 71.0 + 1000).alias('score'))
checks['affine_scale_invariant'] = out.equals(rank_features(shifted, families, interactions))
dup_seed = frame.filter(pl.col('model_id') == 'a').with_columns(pl.lit('a2').alias('model_id'))
checks['duplicate_seed_not_extra_vote'] = out.equals(rank_features(pl.concat([frame, dup_seed]), {**families, 'a2': 'fp'}, interactions))
missing = pl.DataFrame([{'query_id': 'u', 'structure_id': 'unknown', 'model_id': 'a', 'score': None, 'score_status': 'error'}], schema=frame.schema)
one = pl.DataFrame([{'query_id': 'single', 'structure_id': 'only', 'model_id': 'a', 'score': 99., 'score_status': 'ok'}])
extra = rank_features(pl.concat([frame, missing, one]), families, interactions)
u = extra.filter(pl.col('query_id') == 'u').row(0, named=True)
s = extra.filter(pl.col('query_id') == 'single').row(0, named=True)
checks['missing_not_zero_score'] = u['rank_mean'] is None and u['missing_families'] == 4 and u['interaction_fp_x_forward'] is None
checks['singleton_neutral_undefined_moments'] = s['rank_mean'] == 0.5 and s['rank_skewness'] is None and s['rank_excess_kurtosis'] is None
for name, bad in [('duplicate_scores', pl.concat([frame, frame.head(1)])),
                  ('label_column', frame.with_columns(pl.lit(1).alias('relevance'))),
                  ('infinite_ok', frame.with_columns(pl.lit(float('inf')).alias('score'))),
                  ('unknown_model', frame.with_columns(pl.lit('other').alias('model_id')))]:
    try:
        rank_features(bad, families, interactions); checks[name + '_rejected'] = False
    except ValueError:
        checks[name + '_rejected'] = True

with tempfile.TemporaryDirectory() as td:
    root = Path(td); stage = root / 'snapshots' / 's'; stage.mkdir(parents=True)
    original = root / 'source.json'; original.write_text('{"entities": []}\n')
    saved = stage / 'bundle.json'; saved.write_text(json.dumps({'entities': []}, indent=2))
    report = {'snapshot': str(stage), 'fingerprint': 'test', 'passed': True,
              'binding': {'bundle_sha256': file_digest(original)}}
    (root / 'CURRENT.json').write_text(json.dumps(report)); (stage / 'SUCCESS.json').write_text(json.dumps(report))
    checks['format_only_snapshot_difference_accepted'] = bind_knowledge(root, original)['llm_score_features'] is False
    saved.write_text('{"entities": ["changed"]}')
    try:
        bind_knowledge(root, original); checks['changed_snapshot_rejected'] = False
    except ValueError:
        checks['changed_snapshot_rejected'] = True
report = {'checks': checks, 'passed': all(checks.values()), 'count': len(checks),
          'gpu_used': False, 'quality_measured': False, 'fixture': 'synthetic scores; no labels or experimental spectra',
          'code_sha256': file_digest(Path(__file__).with_name('features.py'))}
Path('contract_report.json').write_text(json.dumps(report, indent=2) + '\n')
frame.write_parquet('fixture_scores.parquet')
Path('fixture_recipe.json').write_text(json.dumps({'model_families': families, 'interactions': interactions}))
print(json.dumps(report, indent=2)); assert report['passed']
