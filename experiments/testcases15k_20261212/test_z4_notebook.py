#!/usr/bin/env python3
"""Parity of a built Z4 notebook: its own cells of Stage 10c and Stage 11 on a finished shard of set U (saved Stage 10 table, saved Stage 5 dump, the packaged
dataset) must give the lists of z4_train.py, molecule by molecule. Reads no labels. Claude 0440f7, 12-12-2026.

  test_z4_notebook.py --notebook notebook.ipynb --dataset DIR --arm Z4b --mode mix30 --shards 3 --work DIR [--workers 8]"""
import argparse
import ast
import json
import os
import shutil
import sys
import types
from pathlib import Path

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
for n in ('notebook', 'dataset', 'arm', 'mode', 'work'):
    ap.add_argument('--' + n, required=True)
ap.add_argument('--shards', default='3')
ap.add_argument('--workers', type=int, default=8)
ap.add_argument('--final', default='/dev/shm/testcases15k/z4out')
a = ap.parse_args()
os.environ['CUDA_VISIBLE_DEVICES'] = '-1'
import numpy as np
import polars as pl

import z4_train as Z

cells = [''.join(c['source']) for c in json.loads(Path(a.notebook).read_text())['cells']]
lib = {}
for s in cells:
    if s.startswith('_BASE_MODULES = {'):
        for n in ast.parse(s).body:
            if isinstance(n, ast.Assign) and n.targets[0].id in ('_BASE_MODULES', '_MODULAR_LIBS'):
                lib.update(ast.literal_eval(n.value))
W = Path(a.work)
shutil.rmtree(W, ignore_errors=True)
(W / 'lib').mkdir(parents=True)
for n, t in lib.items():
    (W / 'lib' / n).write_text(t)
sys.path.insert(0, str(W / 'lib'))
import shared_matrix_runtime as SM

cfg = next(s for s in cells if "'candidate':" in s and s.startswith('# Stage 0'))
CFG = next(ast.literal_eval(n.value) for n in ast.parse(cfg).body if isinstance(n, ast.Assign) and getattr(n.targets[0], 'id', '') == 'CFG')
c10 = next(s for s in cells if s.startswith('# Stage 10c (V39cp)'))
c11 = next(s for s in cells if s.startswith('import csv\n_by_mid, _fin = CTX.finalize'))
c11 = c11[:c11.index('# P0b fix')]
cls = next(v for v in vars(SM).values() if isinstance(v, type) and hasattr(v, 'finalize_cascade_and_late_dedup'))
os.cpu_count = lambda: a.workers
blank, jev = Z.columns(a.arm)
bst = Z.load_final(Path(a.final), a.arm, a.workers)
tot = same = 0
diff = []
for sh in a.shards.split(','):
    name = f'shard_{int(sh):02d}'
    run = Path('/dev/shm/testcases15k/runs/V39cp_v2_U') / name
    w = W / name
    (w / 'work').mkdir(parents=True), (w / 'project').mkdir(), (w / 'input').mkdir()
    (w / 'input/zoo').symlink_to(Path(a.dataset).resolve())
    (w / 'work/e5_dump.parquet').symlink_to((run / 'work/e5_dump.parquet').resolve())
    ctx = object.__new__(cls)
    ctx.candidates = pl.read_parquet(run / 'work/ctx_candidates_stage10.parquet')
    mid = ctx.candidates['molecule_id'].cast(pl.Utf8).to_numpy()
    cut = np.flatnonzero(mid[1:] != mid[:-1]) + 1
    ctx.mol_ids_u, ctx.gsizes = [str(mid[i]) for i in np.r_[0, cut]], np.diff(np.r_[0, cut, len(mid)])
    assert len(set(ctx.mol_ids_u)) == len(ctx.mol_ids_u)
    ctx.diagnostics, ctx.stage_timings, ctx.funnel_counts = {}, {}, {}
    g = {'__name__': 'nb', 'json': json, 'os': os, 'sys': sys, 'np': np, 'pl': pl, 'Path': Path, 'CFG': CFG, 'CTX': ctx, 'IS_RERUN': False, 'ZOO_CHILD_CVD': '-1', 'INPUT': w / 'input', 'WORK': w / 'work', 'PROJECT': w / 'project',
         'TEST': Path('/dev/shm/testcases15k/shardsU') / name / 'test.parquet'}
    # rglob does not follow the link to the dataset, so the notebook sees a real folder
    (w / 'input/zoo').unlink(), (w / 'input/zoo').mkdir()
    for p in Path(a.dataset).iterdir():
        (w / 'input/zoo' / p.name).symlink_to(p.resolve())
    # node2 has xgboost 3.0.0 itself; the wheel is the same version
    (w / 'project/xgb300cuda/xgboost').mkdir(parents=True), shutil.rmtree(w / 'project/xgb300cuda/xgboost')
    import xgboost
    (w / 'project/xgb300cuda/xgboost').symlink_to(Path(xgboost.__file__).parent)
    exec(compile(c10, '<stage 10c>', 'exec'), g)
    exec(compile(c11, '<stage 11>', 'exec'), g)
    b = Z.Block(Path('/dev/shm/testcases15k/z4'), name, Path('/dev/shm/testcases15k/runs/V39cp_v2_U'))
    for i, s in Z.predict(bst, b, blank, jev, list(range(len(b.mids)))).items():
        mine, nb = Z.lists_u(b, i, s, a.mode), [k for _, k in g['_by_mid'][b.mids[i]]]
        tot += 1
        same += mine == nb
        if mine != nb:
            diff.append([b.mids[i], next((p + 1 for p, (x, y) in enumerate(zip(mine, nb)) if x != y), None), len(mine), len(nb)])
print(json.dumps({'mode': a.mode, 'arm': a.arm, 'candidate': CFG['candidate'], 'molecules': tot, 'equal_lists': same, 'different': diff[:20], 'pass': same == tot}))
sys.exit(0 if same == tot else 3)
