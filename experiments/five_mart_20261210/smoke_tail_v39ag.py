#!/usr/bin/env python3
"""Smoke of the V39cd/V39ce tail cells on a real Safe-Max Kaggle output (Claude, 10-12-2026). Label-free; CPU.

Executes the built notebook's Stage 10b cells (V39ag) with the zero-pandas guard installed first, then the Stage 11 tail
composition on the production order of that output (molecule_detail.jsonl = Safe-Max's final top-25 per molecule), and
diffs the result against its submission.csv. Optional: --gpu-parity compares xgb CPU vs CUDA predictions on the first chunk.
Usage: smoke_tail_v39ag.py NOTEBOOK SMR_MODULE INPUT_DIR OUT_DIR(with e5_dump.parquet, submission.csv, molecule_detail.jsonl)
       [--panel-frame PARQUET] [--gpu-parity]
"""
import argparse, importlib.util, json, sys, time
from pathlib import Path

ap = argparse.ArgumentParser(); ap.add_argument('notebook', type=Path); ap.add_argument('smr', type=Path); ap.add_argument('input', type=Path)
ap.add_argument('work', type=Path); ap.add_argument('--panel-frame', type=Path, default=None); ap.add_argument('--gpu-parity', action='store_true')
ap.add_argument('--fallback-tests', action='store_true', help='after the normal run: V39ag off, CatBoost unavailable/failing, rerun fallback, time-guard skip')
a = ap.parse_args()
spec = importlib.util.spec_from_file_location('smr_guard', a.smr); smr = importlib.util.module_from_spec(spec); sys.modules['smr_guard'] = smr; spec.loader.exec_module(smr)
smr.install_zero_pandas_guard()
import hashlib, subprocess
import numpy as np
import polars as pl

nb = json.loads(a.notebook.read_text())
cells = nb['cells']
i0 = next(i for i, c in enumerate(cells) if c['cell_type'] == 'code' and ''.join(c['source']).startswith('# Stage 10b (V39cd/V39ce)'))
i11 = next(i for i, c in enumerate(cells) if '_by_mid, _fin = CTX.finalize_cascade_and_late_dedup(' in ''.join(c['source']))
c1 = ''.join(cells[1]['source']); g0 = c1.index('NB_T0 = time.monotonic()'); g1 = c1.index('    return True\n', g0) + len('    return True\n')


class _Ctx:
    stage_timings = {}


ns = {'__name__': '__main__', 'json': json, 'time': time, 'sys': sys, 'hashlib': hashlib, 'subprocess': subprocess, 'np': np, 'pl': pl,
      'IS_RERUN': False, 'INPUT': a.input, 'WORK': a.work, 'PROJECT': a.work / '_project', 'CTX': _Ctx()}
import ast as _ast
_cfg_node = next(n for n in _ast.parse(c1).body if isinstance(n, _ast.Assign) and getattr(n.targets[0], 'id', '') == 'CFG')
ns['CFG'] = _ast.literal_eval(_cfg_node.value)   # the built notebook's own CFG (lib_shield_tau, grok28 knobs)
(a.work / '_project').mkdir(exist_ok=True)
exec(compile(c1[g0:g1], 'cell1_time_guard', 'exec'), ns)
T = {}
for i in range(i0, i11):
    if cells[i]['cell_type'] != 'code':
        continue
    t = time.monotonic(); exec(compile(''.join(cells[i]['source']), f'cell_{i}', 'exec'), ns); T[f'cell_{i}'] = round(time.monotonic() - t, 2)
assert ns['V39AG_OK'], ns['V39AG'].get('error')
# Stage 11 composition exactly as inserted (the lines after the finalize call), on Safe-Max's final production order
prod = {}
for ln in (a.work / 'molecule_detail.jsonl').read_text().splitlines():
    r = json.loads(ln); prod[str(r['molecule_id'])] = list(zip(r['smiles'], r['keys']))
s11 = ''.join(cells[i11]['source'])
f0 = s11.index('# V39cd/V39ce: last ranking step'); f1 = s11.index('print(json.dumps({"stage": "11_tail_compose"')
ns['_by_mid'], ns['_fin'] = prod, {}
t = time.monotonic(); exec(compile(s11[f0:f1], 'stage11_compose', 'exec'), ns); T['compose'] = round(time.monotonic() - t, 3)
out, st = ns['_by_mid'], ns['_fin']['tail_compose']
sub = {}
for ln in (a.work / 'submission.csv').read_text().splitlines()[1:]:
    mid, smis = ln.split(',', 1); sub[mid] = smis.strip('"').split(';')
chk = dict(molecules=len(out), lock_kept=sum(1 for m in out if out[m][0] == prod[m][0]),
           len25=sum(1 for m in out if len(out[m]) == 25), unique_keys=all(len({k for _, k in v}) == len(v) for v in out.values()),
           nonempty=all(s and k for v in out.values() for s, k in v),
           sub_top1_same=sum(1 for m in out if out[m][0][0] == sub[m][0]),
           sub_lists_changed=sum(1 for m in out if [s for s, _ in out[m]] != sub[m]),
           sub_positions_changed_2_25=int(sum(sum(1 for i in range(1, 25) if (out[m][i][0] if i < len(out[m]) else None) != (sub[m][i] if i < len(sub[m]) else None)) for m in out)),
           prod_equals_submission=sum(1 for m in out if [s for s, _ in prod[m]] == sub[m]))
per = [json.loads(x) for x in (a.work / 'tail_compose_per_molecule.jsonl').read_text().splitlines()]
chk['per_molecule_rows'] = len(per); chk['lib_max_q10_50_90'] = [round(float(x), 4) for x in np.percentile([r['lib_max'] for r in per], [10, 50, 90])]
res = {'stage_json': st, 'checks': chk, 'seconds': T, 'v39ag': {k: v for k, v in ns['V39AG'].items() if k != 'parity_log'},
       'pandas_imported': 'pandas' in sys.modules, 'xgboost_file': ns['_vxgb'].__file__}
# pool-size dependent BASE features in the V39ag cut: this dump vs a panel frame (label-free quantiles)
POOL = ['log_candidate_count', 'rk', 'n_hit05', 'n_hit07', 'n_ehit05', 'top1cnt', 'dmax', 'emax', 'fp_mlp', 'fp_mlp_gap', 'pop_e1', 'coconut']


def cutq(path):
    D = pl.read_parquet(path, columns=['molecule_id', 'cand_key', 'ci', 'baseline'] + POOL).with_columns(pl.col('molecule_id').cast(pl.Utf8))
    D = D.filter(pl.col('ci') == pl.col('ci').min().over(['molecule_id', 'cand_key']))
    D = D.with_columns(pl.col('baseline').rank('ordinal', descending=True).over('molecule_id').alias('_b')).filter(pl.col('_b') <= 100)
    g = D.group_by('molecule_id').len()['len'].to_numpy()
    return {'groups': int(len(g)), 'group_size_q50': float(np.median(g)),
            **{c: [round(float(x), 4) for x in np.percentile(D[c].cast(pl.Float64).fill_null(0).to_numpy(), [10, 50, 90])] for c in POOL}}


res['cut_quantiles'] = {'dump': cutq(a.work / 'e5_dump.parquet')}
if a.panel_frame:
    res['cut_quantiles']['panel_frame'] = cutq(a.panel_frame)
assert res['pandas_imported'] is False
if a.gpu_parity:   # xgb CPU vs CUDA on the first ~50k rows of the cut (the V39ag notebook ran xgb with device='cuda')
    c3 = next(''.join(c['source']) for c in cells[i0:i11] if '_C = _D.filter(' in ''.join(c['source']))
    exec(compile(c3, 'cell_c3_again', 'exec'), ns)
    SZ = ns['_SIZES']; n_g = int(np.searchsorted(np.cumsum(SZ), 50000)) + 1; rows = int(SZ[:n_g].sum())
    Xb = np.nan_to_num(ns['_C'].slice(0, rows).select(ns['_BASE']).to_numpy().astype(np.float64), nan=0.0, posinf=0.0, neginf=0.0)
    X, names = ns['v39ag_fx'].expand(Xb, SZ[:n_g], ns['_BASE'], inter=ns['V39AG_SPEC']['interaction_base'])
    XK = np.ascontiguousarray(X[:, ns['V39AG_SPEC']['keep_idx']])
    par = {}
    for k in range(ns['V39AG_SPEC']['nfold']):
        m = ns['_VM'][('xgb_fx', k)]; pc = m.predict(XK); m.set_params(device='cuda'); pg = m.predict(XK); m.set_params(device='cpu')
        par[f'xgb_fx_f{k}'] = dict(max_abs_diff=float(np.max(np.abs(pc - pg))), rows=rows)
    res['xgb_cpu_vs_cuda'] = par
if a.fallback_tests:   # exercise every degraded / fallback branch once, in this process (models already loaded)
    FT = {}
    code_cells = [i for i in range(i0, i11) if cells[i]['cell_type'] == 'code']
    src = {k: ''.join(cells[i]['source']) for k, i in zip(('C1', 'C2', 'C3', 'C4'), code_cells)}
    run = lambda k: exec(compile(src[k], 'ft_' + k, 'exec'), ns)
    same_as_prod = lambda o: all(o[m] == prod[m] for m in prod)
    full_order = {m: list(v) for m, v in ns['V39AG_ORDER'].items()}
    # a. V39ag off -> production everywhere
    ns['V39AG_OK'] = False; o, s_ = ns['tail_compose'](prod); FT['v39ag_off'] = dict(equals_production=same_as_prod(o), top1_changed=s_['top1_changed'], v39ag_applied=s_['v39ag_applied'])
    ns['V39AG_OK'] = True
    # b. CatBoost unavailable in the child interpreter -> xgb + lgb, degraded flag
    ns['_CB_OK'] = False; run('C3'); run('C4')
    FT['catboost_unavailable'] = dict(degraded=ns['V39AG']['degraded'], ensemble_used=ns['V39AG']['ensemble_used'], molecules=len(ns['V39AG_ORDER']),
                                      order_differs_from_full=sum(1 for m in full_order if ns['V39AG_ORDER'][m] != full_order[m]), v39ag_ok=ns['V39AG_OK'])
    # c. CatBoost child fails (missing model file) -> non-zero exit, same degraded result, no exception
    ns['_CB_OK'] = True; cb0 = ns['_VM'][('cb_fx', 0)]; ns['_VM'][('cb_fx', 0)] = str(a.work / '_project' / 'missing_cb_fx_f0.cbm')
    run('C3'); run('C4'); ns['_VM'][('cb_fx', 0)] = cb0
    FT['catboost_child_fails'] = dict(returncode=ns['V39AG']['catboost_child']['returncode'], degraded=ns['V39AG']['degraded'],
                                      ensemble_used=ns['V39AG']['ensemble_used'], molecules=len(ns['V39AG_ORDER']), v39ag_ok=ns['V39AG_OK'])
    # d. rerun: a failing guarded cell sets V39AG_OK False without raising; the composition returns production
    ns['IS_RERUN'] = True; inp = ns['INPUT']; ns['INPUT'] = a.work / '_project' / 'empty_input'; ns['INPUT'].mkdir(exist_ok=True)
    run('C2'); ns['INPUT'] = inp
    o, s_ = ns['tail_compose'](prod)
    FT['rerun_guarded_failure'] = dict(v39ag_ok=ns['V39AG_OK'], error=ns['V39AG'].get('error', '')[:160], equals_production=same_as_prod(o), top1_changed=s_['top1_changed'])
    # e. rerun: the composition itself raises -> Stage 11 keeps production (the FIN_NEW try/except)
    cfg = ns['CFG']; ns['CFG'] = {}; ns['_by_mid'], ns['_fin'] = prod, {}
    exec(compile(s11[f0:f1], 'stage11_compose_rerun', 'exec'), ns); ns['CFG'] = cfg
    FT['rerun_compose_exception'] = dict(tail_compose=ns['_fin']['tail_compose'], equals_production=same_as_prod(ns['_by_mid']))
    # f. time guard: budget 0 -> Stage 10b skipped with the skip JSON
    ns['IS_RERUN'] = False; ns['TIME_BUDGET_S'] = 0.0; run('C1')
    FT['time_guard_skip'] = dict(v39ag_ok=ns['V39AG_OK'], skipped=ns['V39AG'].get('skipped'), time_skipped=ns['TIME_SKIPPED'])
    FT['pandas_imported'] = 'pandas' in sys.modules
    res['fallback_tests'] = FT
print(json.dumps(res, indent=1))
