"""Independent-process aggregate readback, not an independent scientific review."""
import hashlib
import json
from pathlib import Path
import socket
import numpy as np
import polars as pl

assert socket.gethostname() == 'node2'
base = Path('/mnt/pmem1/casmi26/research_ext/metacyc_20261203/spectral_results')
raw = (base / 'report.json').read_bytes()
report = json.loads(raw)
result = {'report_sha256': hashlib.sha256(raw).hexdigest(),
          'scope': 'Saved-output aggregate/fold/neighbor recomputation; same worker, no independent scientific review',
          'remote_code_sha256': hashlib.sha256(Path('experiments/daily_m4_20261203/spectral_bridge.py').read_bytes()).hexdigest()}
assert result['remote_code_sha256'] == report['code_sha256']
if report['status'] == 'INSUFFICIENT_COHORT':
    assert report['evaluated_identities'] < 100 and not report['further_study_gate_passed']
    result['status'] = 'PASS_INSUFFICIENT_COHORT_READBACK'
else:
    p = Path(report['remote_output']['path'])
    assert hashlib.sha256(p.read_bytes()).hexdigest() == report['remote_output']['sha256']
    frame = pl.read_parquet(p)
    assert frame.height == report['evaluated_identities'] == frame['metric_key'].n_unique()
    fold_map = dict(frame.select('metric_key', 'fold').iter_rows())
    for r in frame.iter_rows(named=True):
        expected = int(hashlib.sha256(('M4-S1-fold:' + r['metric_key']).encode()).hexdigest(), 16) % 5
        assert expected == r['fold']
        assert fold_map[r['spectrum_neighbour']] != r['fold']
        assert fold_map[r['mass_neighbour']] != r['fold']
    for arm, expected in report['recall10'].items():
        assert abs(float(frame[arm].mean()) - expected) < 1e-12
    for arm, expected in report['paired_differences'].items():
        actual = float((frame['spectrum_nn'] - frame[arm]).mean())
        assert abs(actual - expected['mean']) < 1e-12
    for fold in report['folds']:
        part = frame.filter(pl.col('fold') == fold['fold'])
        assert part.height == fold['test']
        for arm in report['recall10']:
            assert abs(float(part[arm].mean()) - fold[arm]) < 1e-12
    gate = (all(report['paired_differences'][a]['mean'] >= .02 and
                report['paired_differences'][a]['ci90'][0] > 0 for a in ['mass_nn', 'permuted_spectrum_nn']) and
            all(f['spectrum_nn'] > f['frequency'] for f in report['folds']))
    assert gate == report['further_study_gate_passed']
    result.update(status='PASS_AGGREGATE_FOLD_READBACK', identities=frame.height,
                  remote_parquet_sha256=report['remote_output']['sha256'],
                  means=report['recall10'], zero_within_fold_neighbours=True)
(base / 'verification.json').write_text(json.dumps(result, indent=2) + '\n')
print(json.dumps(result, indent=2))
