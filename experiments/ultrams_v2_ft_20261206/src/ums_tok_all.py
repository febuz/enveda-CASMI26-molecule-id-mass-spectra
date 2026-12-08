"""Pre-tokenise every row of the official train.parquet (sha 9423f90e) with UltraMS's own _prepare_spectrum (top-150 by intensity,
max-normalised, clipped, m/z-sorted), row-aligned, for partial fine-tuning (Claude 06-12; ../PREREGISTRATION.md). Same validity rule
as ums_load.valid (>= 3 peaks with m/z > 0 after dropping non-finite pairs; finite positive precursor); invalid rows get NPK = 0.
Output OUT/{P.npy [N,150,2] f32, NPK.npy int16, PREC.npy f32, DONE.json}. No pandas: pyarrow iter_batches + to_pydict only.
Usage: python ums_tok_all.py OUTDIR"""
import json, sys, time
from pathlib import Path
import numpy as np, pyarrow.parquet as pq
sys.path.insert(0, '/media/knight2/claude-data/knight1/casmi26_ultrams/src')
import ums_load as U
from ultrams.inference import _prepare_spectrum
TRAIN = '/home/knight2/casmi26/data/train.parquet'; MAXP = 150
out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
pf = pq.ParquetFile(TRAIN); N = pf.metadata.num_rows
P = np.lib.format.open_memmap(out / 'P.npy', 'w+', np.float32, (N, MAXP, 2)); NPK = np.zeros(N, np.int16); PREC = np.zeros(N, np.float32)
off = 0; t0 = time.time()
for b in pf.iter_batches(batch_size=65536, columns=['ms2_mzs', 'ms2_normalized_intensities', 'precursor_mz']):
    d = b.to_pydict()
    for j, (mz, it, pr) in enumerate(zip(d['ms2_mzs'], d['ms2_normalized_intensities'], d['precursor_mz'])):
        i = off + j
        if not U.valid(mz, it, pr):
            continue
        pk, _ = _prepare_spectrum(*U.clean(mz, it), MAXP); n = len(pk); P[i, :n] = pk; NPK[i] = n; PREC[i] = pr
    off += len(b); print(json.dumps({'rows': off, 'of': N, 's': round(time.time() - t0)}), flush=True)
P.flush(); np.save(out / 'NPK.npy', NPK); np.save(out / 'PREC.npy', PREC)
json.dump({'rows': N, 'valid': int((NPK > 0).sum()), 'max_peaks': MAXP, 'seconds': round(time.time() - t0), 'train_sha256_prefix': '9423f90e',
           'ultrams_sha256': U.SHA}, open(out / 'DONE.json', 'w'))
