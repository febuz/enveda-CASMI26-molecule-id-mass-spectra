import hashlib
import json
from pathlib import Path
import sys
import tempfile

import polars as pl
from prepare_e5_full import project_e5_panel, require_clean_e5_part, require_e5_feature_names

original = pl.DataFrame({'mid': ['m1', 'm2'], 'cand_key': ['k1', 'k2'], 'dmax': [.1, .2],
                         'cas9_bi': [.4, .7], 'CAS9_alt': [.3, .8]})
projected = project_e5_panel(original)
assert projected.select('mid', 'cand_key', 'dmax').equals(original.select('mid', 'cand_key', 'dmax'))
assert set(projected.columns) == {'mid', 'cand_key', 'dmax', 'cas9_bi', 'cas9_jepa'}
assert projected['cas9_bi'].null_count() == projected['cas9_jepa'].null_count() == 2
assert project_e5_panel(original.select('mid', 'cand_key', 'dmax')).equals(projected)
with tempfile.TemporaryDirectory() as work:
    clean = Path(work) / 'clean.parquet'
    old = Path(work) / 'old.parquet'
    projected.write_parquet(clean)
    require_clean_e5_part(clean)
    projected.with_columns(pl.lit(.4).alias('cas9_bi')).write_parquet(old)
    try:
        require_clean_e5_part(old)
    except ValueError as exc:
        assert 'Unverified encoder scores' in str(exc), exc
    else:
        raise AssertionError('Legacy non-null scores were accepted')
    projected.drop('cas9_jepa').write_parquet(old)
    try:
        require_clean_e5_part(old)
    except ValueError as exc:
        assert 'Unrecognized score schema' in str(exc), exc
    else:
        raise AssertionError('Legacy malformed score schema was accepted')
assert require_e5_feature_names(['fp_mlp', 'dmax']) == ['fp_mlp', 'dmax']
try:
    require_e5_feature_names(['fp_mlp', 'CAS9_JEPA'])
except ValueError as exc:
    assert 'unverified encoder features' in str(exc), exc
else:
    raise AssertionError('Ranker was allowed to request a disabled feature')
assert 'pandas' not in sys.modules
print(json.dumps({'status':'PASS', 'platform':'node2 CPU', 'polars':pl.__version__,
    'checks':['keep_candidate_identity_and_non_encoder_features','null_placeholders_with_or_without_legacy_input',
              'resume_clean_part','reject_nonnull_legacy_part','reject_malformed_schema','reject_encoder_feature_requirement','no_pandas_import'],
    'source_sha256':hashlib.sha256(Path(__file__).with_name('prepare_e5_full.py').read_bytes()).hexdigest(),
    'fixture_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
    'model_inference':False,'dataset_rows_read':0}, indent=2))
