"""Execution test of Stage 10b + finalize on Safe v3's real visible-test tables (label-free, CPU)."""
import json, sys, time
from pathlib import Path
import numpy as np
import polars as pl
sys.path.insert(0, sys.argv[1])
import shared_matrix_runtime as smr
WORK = Path(sys.argv[2]); INPUT = Path(sys.argv[3])
cell, check = open(sys.argv[4]).read(), open(sys.argv[5]).read()
def build():
    ctx = smr.SharedCandidateMatrix(cfg={})
    ctx.bind_candidates(pl.read_parquet(WORK / 'e5_dump.parquet'), stage_name='5')
    ctx.add_evidence_channel('e5_unbiased', ctx.candidates['_e5'].to_numpy(), z_normalize=True)
    ctx.apply_dual_neural_and_extlib_hook(external_score_parquets={'l2tims_score': WORK / 'l2tims_score.parquet'})
    return ctx
W = {'e5_unbiased': 0.24, 'ev_dual_neural': 0.26}
CTX = build()
base_by_mid, _ = CTX.finalize_cascade_and_late_dedup(leader_col='e5_unbiased', evidence_weights=W, rank1_swap_margin_gate=999.0)
CTX = build()
g = {'CTX': CTX, 'pl': pl, 'json': json, 'INPUT': INPUT, 'WORK': WORK}
exec(compile(cell, 'stage10b', 'exec'), g)
_by_mid, _fin = CTX.finalize_cascade_and_late_dedup(leader_col='e5_c104', evidence_weights=W, rank1_swap_margin_gate=999.0)
g['_by_mid'] = _by_mid
exec(compile(check, 'check', 'exec'), g)
changed = sorted(m for m in base_by_mid if base_by_mid[m][0][1] != _by_mid[m][0][1])
same25 = np.mean([len({k for _, k in base_by_mid[m]} & {k for _, k in _by_mid[m]}) for m in base_by_mid])
print(json.dumps({'applied': sorted(g['_c104_apply'].items()), 'rank1_changed_vs_e5_lead': changed,
                  'changed_equals_applied': set(changed) == set(g['_c104_apply']), 'mean_top25_overlap': round(float(same25), 2),
                  'diag': {k: v for k, v in CTX.diagnostics['c104_context_ranker'].items() if k != 'promoted'}}))
