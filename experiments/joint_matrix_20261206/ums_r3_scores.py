"""P1, first channel: UltraMS U-head v1 scores on the r3 panels and the FRESHDEV T9 panels (Claude, 6 December 2026).

Plan: docs/PLAN_INTEGRATED_RANKER_2026-12-06.md, step 1 + the codex addendum.
Inventory: joint_matrix_inventory.json. All 1,800 r3 identities are in exclusions 0c1b5b28, so none is in the U-head
training split.

Reuses ums_pool_test.py unchanged (086f65e8, imported, not copied):
* query_arrays_u: row-aligned frozen UltraMS embeddings + the CAS9 META rule -> U-head, weights log1p(n_peaks);
* mol_emb_u: the CAS9 molecule tower of the U-head;
* score = sum_i w_i cos(z_i, e_c), exactly as the pool test.

Query rows come from the r3 harness's saved groups (groups_train*.parquet: mid -> train.parquet row ids, sha 9423f90e,
the same row order as the embedding table).

Output follows codex's scores_long contract:
* columns mid, cand_key, cand_smiles, model_id, checkpoint_sha256, source_sha256, score_name, score, available,
  missing_reason;
* score is null when the query has no usable UltraMS vector (never 0);
* scored per candidate SMILES; aggregation to the metric key is left to the matrix builder.

Labels are NOT read here (label-free materialisation). The CAS9 prefix requires CUDA: runs on GPU0 next to the v2 training (small footprint; GPU1 faulted).
Usage: CUDA_VISIBLE_DEVICES=0 python3 ums_r3_scores.py OUTDIR HEAD.pt
"""
import glob, hashlib, json, os, sys, time
from pathlib import Path

T0 = time.monotonic()
OUT, HEAD = Path(sys.argv[1]), sys.argv[2]
UMS_SRC = '/media/knight2/claude-data/knight1/casmi26_ultrams/src'
R3 = '/mnt/pmem1/casmi26/runs/r3/panels'
# no pandas: the CAS9 prefix itself asserts 'pandas' not in sys.modules (so no sys.modules block here)
import torch
torch.cuda.set_per_process_memory_fraction(float(os.environ.get('UMS_MEM_FRAC', '0.15')), 0)   # an OOM hits this scorer, never the v2 training on the same GPU
sys.argv = [sys.argv[0], str(OUT / '_pool_unused'), HEAD]
# v1 (default): ums_pool_test.py with the frozen-UltraMS embeddings. v2: UMS_POOL_SRC=.../src_v2 UMS_POOL_MOD=ums_pool_test_v2
# UMS_EMB_DIR=.../emb_v2 HEAD=ft_epXX.pt (its 'head' entry), UMS_TAG=u2, UMS_MODEL_ID=ultrams_uhead_v2_epXX.
TAG = os.environ.get('UMS_TAG', 'u'); MODEL_ID = os.environ.get('UMS_MODEL_ID', 'ultrams_uhead_v1_ep04')
sys.path.insert(0, UMS_SRC); sys.path.insert(0, os.environ.get('UMS_POOL_SRC', UMS_SRC))
import importlib
UPT = importlib.import_module(os.environ.get('UMS_POOL_MOD', 'ums_pool_test'))   # loads the head on UPT.DEV; main() not run (guarded)
import numpy as np, polars as pl


def sha(p):
    with open(p, 'rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


assert os.path.realpath(UPT.PT.TRAIN_PQ) == os.path.realpath('/home/knight2/casmi26/data/train.parquet'), UPT.PT.TRAIN_PQ   # sha 9423f90e = r3 row ids + embedding rows
OUT.mkdir(parents=True, exist_ok=True)
S1V7 = '/mnt/pmem1/casmi26/runs/s1v7/panels'   # FRESHDEV T9 panels (same harness, parity accepted 30-11)
SETS = {'r3': (f'{R3}/p*/groups_train*.parquet', f'{R3}/p*/panels/*.parquet'),
        'FRESHDEV': (f'{S1V7}/panels_FRESHDEV_p*/groups_eval*.parquet', f'{S1V7}/panels_FRESHDEV_p*/panels/*.parquet')}
gfiles = sorted(f for g, _ in SETS.values() for f in glob.glob(g))
qu = UPT.query_arrays_u(gfiles)                    # absolute paths: Path(PT.SRC) / abs == abs
cand = pl.concat([pl.scan_parquet(sorted(glob.glob(pg))).select('mid', 'cand_key', 'cand_smiles').unique().with_columns(pl.lit(n).alias('set'))
                  for n, (_, pg) in SETS.items()]).sort('set', 'mid', 'cand_key', 'cand_smiles').collect()
assert cand.select(pl.struct('mid', 'cand_key').n_unique()).item() == cand.height, 'one SMILES per (mid, cand_key) expected'
smis = sorted(set(cand['cand_smiles'].to_list()))
print(json.dumps({'stage': 'candidates', 'rows': cand.height, 'unique_smiles': len(smis), 't': round(time.monotonic() - T0)}), flush=True)
embu = UPT.mol_emb_u(smis)
sidx = {s: i for i, s in enumerate(smis)}
EM = np.stack([embu[s] for s in smis]).astype(np.float32); del embu
mids = cand['mid'].to_numpy(); ci = np.array([sidx[s] for s in cand['cand_smiles'].to_list()])
score = np.full(cand.height, np.nan, np.float64)
bounds = np.flatnonzero(np.r_[True, mids[1:] != mids[:-1], True])
for a, b in zip(bounds[:-1], bounds[1:]):
    q = mids[a]
    if q in qu:
        Zu, wu = qu[q]
        score[a:b] = (EM[ci[a:b]] @ Zu.T) @ wu
avail = np.isfinite(score)
np.save(OUT / f'{TAG}_score_rows.npy', score)        # raw row-aligned scores first, so a later failure loses nothing
res = cand.with_columns(
    pl.lit(MODEL_ID).alias('model_id'), pl.lit(sha(HEAD)).alias('checkpoint_sha256'),
    pl.lit(sha(Path(UPT.__file__))).alias('source_sha256'), pl.lit(TAG + '_cos_w').alias('score_name'),
    pl.Series('score', score, dtype=pl.Float64).fill_nan(None), pl.Series('available', avail)).with_columns(
    pl.when(pl.col('available')).then(pl.lit(None, dtype=pl.String)).otherwise(pl.lit('no usable UltraMS query vector')).alias('missing_reason'))
for n in SETS:
    res.filter(pl.col('set') == n).drop('set').write_parquet(OUT / f'scores_long_{TAG}_{n}.parquet')
meta = {'what': f'UltraMS {MODEL_ID} scores on r3 + FRESHDEV T9 panels (label-free)', 'rows': res.height,
        'queries': int(cand['mid'].n_unique()), 'queries_with_vectors': len(qu), 'available_rows': int(avail.sum()),
        'unique_smiles': len(smis), 'head_sha256': sha(HEAD), 'ums_pool_test_sha256': sha(Path(UPT.__file__)),
        'script_sha256': sha(__file__), 'groups_files_sha256': {Path(f).name: sha(f) for f in gfiles},
        'output_sha256': {n: sha(OUT / f'scores_long_{TAG}_{n}.parquet') for n in SETS}, 'model_id': MODEL_ID,
        'per_set': {n: {'rows': int((cand['set'] == n).sum()), 'available': int(avail[(cand['set'] == n).to_numpy()].sum())} for n in SETS}, 'device': str(UPT.DEV),
        'pandas_imported': 'pandas' in sys.modules, 'seconds': round(time.monotonic() - T0, 1)}
(OUT / f'scores_long_{TAG}.json').write_text(json.dumps(meta, indent=1))
print(json.dumps(meta), flush=True)
