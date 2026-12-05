"""Remote regression/throughput check against the committed, pre-optimization scorer."""
import json
import subprocess
import time
from pathlib import Path
import numpy as np
import polars as pl
from residual import apply_c1_residual

reference_source = subprocess.check_output(['git', 'show', '4853994:experiments/c1_residual_20261201/residual.py'], text=True)
reference = {}
exec(compile(reference_source, 'committed_preoptimization_scorer', 'exec'), reference)
rng = np.random.default_rng(20261201)
nq, nc = 1000, 100
n = nq*nc
frame = pl.DataFrame({'_group': np.repeat([f'q{i:04}' for i in range(nq)], nc),
    'cand_key': np.tile([f'c{i:04}' for i in range(nc)], nq), 'baseline': rng.normal(size=n),
    'dmax': rng.uniform(size=n), 'cas9_bi': rng.normal(size=n), 'cas9_jepa': rng.normal(size=n)})
frame = frame.with_columns(pl.when(pl.int_range(0, pl.len()) % 17 == 0).then(float('nan')).otherwise(pl.col('cas9_bi')).alias('cas9_bi'))
coef = np.array([.2, -.1, .1, .2])
t0 = time.perf_counter()
expected = reference['apply_c1_residual'](frame, coef, ('cas9_bi', 'cas9_jepa'))
reference_seconds = time.perf_counter()-t0
t0 = time.perf_counter()
actual = apply_c1_residual(frame, coef, ('cas9_bi', 'cas9_jepa'))
new_seconds = time.perf_counter()-t0
np.testing.assert_array_equal(actual, expected)
np.testing.assert_array_equal(apply_c1_residual(frame, coef, ('cas9_bi', 'cas9_jepa'), shuffled=True),
                              reference['apply_c1_residual'](frame, coef, ('cas9_bi', 'cas9_jepa'), shuffled=True))
result = {'status': 'passed', 'queries': nq, 'candidate_rows': n, 'exact_score_parity': True,
          'shuffled_control_exact_parity': True, 'reference_seconds': reference_seconds,
          'new_seconds': new_seconds, 'speedup': reference_seconds/new_seconds,
          'scope': 'synthetic CPU residual scorer only; not full model or competition runtime'}
Path('vectorization.json').write_text(json.dumps(result, indent=2)+'\n')
print(json.dumps(result, indent=2))
