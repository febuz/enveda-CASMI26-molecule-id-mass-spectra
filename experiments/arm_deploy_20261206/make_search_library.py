"""Test-time Search library for the E1S arm on Kaggle (Claude, 6 December 2026).

The test library is the s_knn.py library rule with no exclusions: test identities are unknown and no test spectrum is in
train.parquet, so this is the 'class1' view_lib rule. Rule:
* all train.parquet rows (sha 9423f90e);
* up to 3 rows per (inchikey14, ionization mode), ordered by priority (enveda-np-examples, enveda-180, pluskal_ms2,
  rest), then |CE - 30|, then row id;
* only rows with a usable UltraMS-Search vector (OKS).
Output (one Kaggle dataset, develuse/casmi26-search-library-20261206):
* lib_rows.npy: int64 train row ids, ascending;
* lib_es.npy: float16 [n, 512] UltraMS-Search embeddings of those rows, as computed by ums_search_embed.py (HF
  dsadd4/UltraMS-Search rev 669ac09d, model.pt b5975a24; node2 A6000/A5000, TF32);
* receipt.json: counts, sha256 of every file, the train sha, the rule, the sources of the generator scripts.
The Kaggle notebook recomputes the row selection from the competition train.parquet and asserts it equals lib_rows, and
re-embeds a random sample of library rows on the T4 to check the vectors (replication check, PREREG deploy addendum).
Usage: python3 make_search_library.py OUTDIR
"""
import glob, hashlib, json, shutil, sys, time
from pathlib import Path

import numpy as np
import polars as pl
import pyarrow.parquet as pq

T0 = time.monotonic()
OUT = Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True)
EMB = Path('/media/knight2/claude-data/knight1/casmi26_ultrams/emb_search')
TRAIN = '/home/knight2/casmi26/data/train.parquet'
SRC = Path('/media/knight2/claude-data/knight1/joint_matrix_20261206')


def sha(p):
    with open(p, 'rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


spans = sorted(tuple(map(int, Path(p).stem.split('_')[1:])) for p in glob.glob(str(EMB / 'DONES_*.json')))
assert spans == [(0, 1270000), (1270000, 2539608)], spans
ES = np.concatenate([np.load(EMB / f'ES_{a}_{b}.npy', mmap_mode='r') for a, b in spans])
OKS = np.concatenate([np.load(EMB / f'OKS_{a}_{b}.npy') for a, b in spans])
assert len(ES) == len(OKS) == pq.ParquetFile(TRAIN).metadata.num_rows == 2539608


def select(train):
    """The s_knn.py library rule without exclusions. Same code as in the Kaggle step (s_test.select)."""
    cols = ['ingest_lib', 'normalized_smiles', 'inchikey14', 'ionization_mode', 'collision_energy_ev']
    meta = pl.read_parquet(train, columns=cols).with_row_index('row_id').with_columns(
        pl.col('ionization_mode').cast(pl.String).str.to_lowercase(), pl.col('row_id').cast(pl.Int64))
    if isinstance(meta.schema['collision_energy_ev'], (pl.List, pl.Array)):
        meta = meta.with_columns(pl.col('collision_energy_ev').list.mean())
    pri = (pl.when(pl.col('ingest_lib') == 'enveda-np-examples').then(0).when(pl.col('ingest_lib') == 'enveda-180').then(1)
           .when(pl.col('ingest_lib') == 'pluskal_ms2').then(2).otherwise(3))
    dist = (pl.col('collision_energy_ev').cast(pl.Float64, strict=False).fill_null(30.) - 30).abs()
    base = meta.with_columns(pri.alias('priority'), dist.alias('distance')).sort(['priority', 'distance', 'row_id'])
    return base.group_by(['inchikey14', 'ionization_mode'], maintain_order=True).head(3).sort('row_id')


multi = select(TRAIN)
lib = multi.filter(pl.Series(OKS[multi['row_id'].to_numpy()]))
rows = lib['row_id'].to_numpy().astype(np.int64)
np.save(OUT / 'lib_rows.npy', rows)
E = np.lib.format.open_memmap(OUT / 'lib_es.npy', 'w+', np.float16, (len(rows), ES.shape[1]))
for s in range(0, len(rows), 200000):
    E[s:s + 200000] = ES[rows[s:s + 200000]]
E.flush(); del E
for f in ('ums_search_embed.py', 's_knn.py'):
    shutil.copy(SRC / f, OUT / f)
shutil.copy('/media/knight2/claude-data/knight1/casmi26_ultrams/src/ums_load.py', OUT / 'ums_load.py')
shutil.copy(__file__, OUT / Path(__file__).name)
dones = {Path(p).name: json.load(open(p)) for p in sorted(glob.glob(str(EMB / 'DONES_*.json')))}
rec = {'what': 'test-time Search library (s_knn.py rule, no exclusions) for arm E1S', 'train_rows': len(OKS), 'rows_rule': multi.height,
       'rows_usable': int(len(rows)), 'identities': int(lib['inchikey14'].n_unique()), 'dim': int(ES.shape[1]),
       'checkpoint': {'hf': 'dsadd4/UltraMS-Search', 'revision': '669ac09d77c10bc3971928f26b144bf2a2fbb024',
                      'model_pt_sha256': 'b5975a2431a0a29e01930de8cf9250aa50876ee1bc877ae9806c112cb91d0c5c'},
       'embedding_runs': dones, 'train_sha256_prefix': '9423f90e',
       'files_sha256': {p.name: sha(p) for p in sorted(OUT.iterdir()) if p.is_file() and p.name != 'receipt.json'},
       'seconds': round(time.monotonic() - T0, 1)}
(OUT / 'receipt.json').write_text(json.dumps(rec, indent=1))
print(json.dumps({k: v for k, v in rec.items() if k != 'embedding_runs'}), flush=True)
