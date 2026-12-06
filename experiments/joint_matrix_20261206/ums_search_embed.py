"""UltraMS-Search embeddings of every train.parquet row (sha 9423f90e), row-aligned (Claude, 6 December 2026).
Ladder L2: experiments/ultrams_v2_ft_20261206/PREREG_LADDER.md, 08:46 UTC addendum; owner exception: at most 1 of the 2
final selections.
* Checkpoint: HF dsadd4/UltraMS-Search rev 669ac09d, model.pt sha256 b5975a24 (checked before use).
* Loader, preprocessing and embed(): the same ums_load.py as v1 (byte-identical package path); only CKPT/SHA are swapped.
* Dimension 512, unit vectors; stored fp16. TF32 matmul as v1. Rows the package rejects get ok=False and zeros.
Usage: CUDA_VISIBLE_DEVICES=g python3 ums_search_embed.py LO HI OUTDIR"""
import json, sys, time
import numpy as np, pyarrow.parquet as pq, torch
sys.path.insert(0, '/media/knight2/claude-data/knight1/casmi26_ultrams/src')
import ums_load as U
U.CKPT = U.W / 'assets_search' / 'model.pt'; U.SHA = 'b5975a2431a0a29e01930de8cf9250aa50876ee1bc877ae9806c112cb91d0c5c'
torch.backends.cuda.matmul.allow_tf32 = True; torch.backends.cudnn.allow_tf32 = True
TRAIN = '/home/knight2/casmi26/data/train.parquet'
lo, hi, out = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
m = U.load('cuda'); D = m.embedding_dim
E = np.lib.format.open_memmap(f'{out}/ES_{lo}_{hi}.npy', 'w+', np.float16, (hi - lo, D)); OK = np.zeros(hi - lo, bool)
off = 0; t0 = time.time(); done = 0
for b in pq.ParquetFile(TRAIN).iter_batches(batch_size=32768, columns=['ms2_mzs', 'ms2_normalized_intensities', 'precursor_mz']):
    a, z = off, off + len(b); off = z
    if z <= lo or a >= hi:
        continue
    s, e = max(a, lo), min(z, hi); d = b.slice(s - a, e - s).to_pydict()
    Eb, ok = U.embed(m, list(zip(d['ms2_mzs'], d['ms2_normalized_intensities'], d['precursor_mz'])), batch=512)
    E[s - lo:e - lo] = np.nan_to_num(Eb).astype(np.float16); OK[s - lo:e - lo] = ok; done += e - s
    print(json.dumps({'rows': done, 'of': hi - lo, 's': round(time.time() - t0), 'per_s': round(done / (time.time() - t0))}), flush=True)
E.flush(); np.save(f'{out}/OKS_{lo}_{hi}.npy', OK)
json.dump({'lo': lo, 'hi': hi, 'dim': D, 'ok': int(OK.sum()), 'seconds': round(time.time() - t0), 'ckpt_sha256': U.SHA,
           'train_sha256_prefix': '9423f90e'}, open(f'{out}/DONES_{lo}_{hi}.json', 'w'))
