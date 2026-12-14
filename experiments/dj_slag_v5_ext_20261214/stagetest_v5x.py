#!/usr/bin/env python3
"""Stage cell of v5-ext on open U0 molecules without a shield, against the offline score of the same package. stagetest_v5x.py safe|riskon N ok|v5|wissel|all
ok: score parity and what may move; v5: v5 heads broken in a rerun -> v3 ranker; wissel: swap model broken -> order without swap; all: stage broken -> E5 order. Set V is not used."""
import ast, hashlib, json, os, shutil, sys, time
os.environ.setdefault('CUDA_VISIBLE_DEVICES', '-1')   # CPU, as on Kaggle
from pathlib import Path
import numpy as np, polars as pl
C = Path(__file__).resolve().parent; K1 = C.parents[2]; H = K1/'experimenten_20261213/dj_slag_20261213'
def main():
    slot, n, mode = sys.argv[1], int(sys.argv[2]), sys.argv[3]; cand = pl.read_parquet(H/'frame250_U0.parquet'); lib = cand.group_by('molecule_id', maintain_order=True).agg(pl.max_horizontal('library', 'emax', 'dmax').max().alias('l')); L = dict(lib.iter_rows())
    ids = [m for m in L if (L[m] or 0) < .7][:n-5]+[m for m in L if (L[m] or 0) >= .7][:5]; cand = cand.filter(pl.col('molecule_id').is_in(ids)).drop([c for c in ('label', 'group_key', 'fold', 'cov_class', 'truth_rank_pool', 'pool') if c in cand.columns])
    cand = cand.with_columns(((pl.col('_e5')-pl.col('_e5').mean().over('molecule_id'))/pl.col('_e5').std().over('molecule_id')).fill_nan(0).fill_null(0).alias('e5_unbiased')); test = pl.read_parquet(K1/'testcases15k_20261212/U/U_test.parquet').filter(pl.col('molecule_id').is_in(ids))
    root = C/f'stagetest_{slot}_{mode}'; shutil.rmtree(root, ignore_errors=True); work, inp = root/'work', root/'input'; work.mkdir(parents=True); inp.mkdir()
    for d, f in (('casmi26-dj-slag', C/'pkg_v5x'), ('casmi26-stage10d-20261212', '/mnt/pmem1/casmi26/sim_1907/_extra/casmi26-stage10d-20261212'), ('ultrams', K1/'casmi26_ultrams/kaggle_ultrams'), ('uhead', K1/'kaggle_input_stage_20261211/casmi26-ultrams-head-20261206'), ('extlib', H/'pub'), ('isdb', H/'v3/isdb_pub')): shutil.copytree(f, inp/d)
    nb = json.loads((C/f'out_{slot}/notebook.ipynb').read_text()); code = ''.join(nb['cells'][26]['source']); cfg = next(ast.literal_eval(x.value) for x in ast.parse(''.join(nb['cells'][1]['source'])).body if isinstance(x, ast.Assign) and getattr(x.targets[0], 'id', '') == 'CFG')
    def brk(a, b): nonlocal code; assert code.count(a) == 1, a; code = code.replace(a, b)
    if mode == 'v5': brk('            _score, _v5_info = _V5.score_v5(', '            raise ValueError("test"); _score, _v5_info = _V5.score_v5(')
    if mode == 'wissel': brk('            import wisselmod as _WM\n', '            raise ValueError("test")\n            import wisselmod as _WM\n')
    if mode == 'all': brk('    # --- 4. the reranker', '    raise ValueError("test")\n    # --- 4. the reranker')
    class Ctx: candidates = cand; stage_timings, diagnostics = {}, {}
    sys.path.insert(0, str(H/'nbmods')); a0 = int(os.environ.get('TEST_CPU0', '0')); os.sched_setaffinity(0, set(range(a0, a0+8))); os.cpu_count = lambda: 4
    g = {'__name__': 'stage', 'np': np, 'pl': pl, 'json': json, 'hashlib': hashlib, 'os': os, 'sys': sys, 'time': time, 'Path': Path, 'INPUT': inp, 'WORK': work, '_test_df': test, 'CTX': Ctx(), 'IS_RERUN': mode != 'ok', 'CFG': cfg}
    sys.path.insert(0, str(H/'smr')); import shared_matrix_runtime as smr; assert 'pandas' not in sys.modules; smr.install_zero_pandas_guard(); exec(compile(code, 'stage', 'exec'), g); r = g['DJ_SLAG']; assert 'pandas' not in sys.modules
    print('RESULT', slot, mode, json.dumps({k: v for k, v in r.items() if not isinstance(v, (dict, list)) or len(str(v)) < 300}, default=str))
    if mode == 'all': assert g['CTX'].candidates is cand and r['status'] == 'FALLBACK_E5'; print('OK: E5 order untouched'); return
    new = g['CTX'].candidates; o = lambda f, m: f.filter(pl.col('molecule_id') == m).sort('e5_unbiased', descending=True, maintain_order=True)['cand_key'].to_list(); p1 = p25 = sh = 0
    for m in ids:
        a, b = o(cand, m), o(new, m); assert sorted(a) == sorted(b); p1 += a[0] != b[0]; p25 += a[1:25] != b[1:25]
        if (L[m] or 0) >= .7: assert a == b, 'shield broken'; sh += 1
    print('place 1 changed', p1, '| places 2-25 changed', p25, '| shielded and unchanged', sh, 'of', len(ids))
    if slot == 'safe': assert p1 == 0, 'SAFE moved place 1'
    if mode == 'v5': assert str(r['v5_status']).startswith('FALLBACK_V3'); print('OK: v3 ranker'); return
    if mode == 'wissel': assert p1 == 0 or slot == 'safe'; print('OK: no swap'); return
    assert r['v5_status'] == 'OK' and sh == 5 and p25 > 0; pred = pl.read_parquet(work/'dj_slag_predictions.parquet'); pred.select('molecule_id', 'cand_key', 'dj_slag_score').write_parquet(C/f'cell_{slot}.parquet')
    json.dump({m: o(new, m)[:25] for m in ids}, open(C/f'cell_{slot}_top25.json', 'w')); print('OK: run parity_v5x.py next')
if __name__ == '__main__': main()
