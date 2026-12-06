"""Embed every row of the official train.parquet (sha 9423f90e) with frozen UltraMS-Unsupervised (sha 33fee6cd), row-aligned.
TF32 matmul (min cos 0.999999 vs fp32 on 4k rows, 06-12); stored fp16 (unit vectors). Rows the package rejects -> ok=False, zeros.
Usage: CUDA_VISIBLE_DEVICES=g python ums_embed_all.py LO HI OUTDIR"""
import sys, time, json, numpy as np, torch, pyarrow.parquet as pq
import ums_load as U
torch.backends.cuda.matmul.allow_tf32 = True; torch.backends.cudnn.allow_tf32 = True
TRAIN = "/home/knight2/casmi26/data/train.parquet"
lo, hi, out = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
m = U.load("cuda"); E = np.lib.format.open_memmap(f"{out}/E_{lo}_{hi}.npy", "w+", np.float16, (hi - lo, 1024)); OK = np.zeros(hi - lo, bool)
off = 0; t0 = time.time(); done = 0
for b in pq.ParquetFile(TRAIN).iter_batches(batch_size=32768, columns=["ms2_mzs", "ms2_normalized_intensities", "precursor_mz"]):
    a, z = off, off + len(b); off = z
    if z <= lo or a >= hi:
        continue
    s, e = max(a, lo), min(z, hi); d = b.slice(s - a, e - s).to_pydict()
    Eb, ok = U.embed(m, list(zip(d["ms2_mzs"], d["ms2_normalized_intensities"], d["precursor_mz"])), batch=512)
    E[s - lo:e - lo] = np.nan_to_num(Eb).astype(np.float16); OK[s - lo:e - lo] = ok; done += e - s
    print(json.dumps({"rows": done, "of": hi - lo, "s": round(time.time() - t0), "per_s": round(done / (time.time() - t0))}), flush=True)
E.flush(); np.save(f"{out}/OK_{lo}_{hi}.npy", OK)
json.dump({"lo": lo, "hi": hi, "ok": int(OK.sum()), "seconds": round(time.time() - t0), "ckpt_sha256": U.SHA, "train_sha256_prefix": "9423f90e"}, open(f"{out}/DONE_{lo}_{hi}.json", "w"))
