import time, numpy as np, torch, pyarrow.parquet as pq
import ums_load as U
pf = pq.ParquetFile("/home/knight2/casmi26/data/train.parquet"); n = pf.metadata.num_rows
want = np.sort(np.random.default_rng(7).choice(n, 4000, replace=False))
t = pq.read_table("/home/knight2/casmi26/data/train.parquet", columns=["ms2_mzs","ms2_normalized_intensities","precursor_mz"]).take(want).to_pydict()
S = list(zip(t["ms2_mzs"], t["ms2_normalized_intensities"], t["precursor_mz"]))
g = U.load("cuda", check_sha=False)
torch.backends.cuda.matmul.allow_tf32 = False; E32, ok = U.embed(g, S)
for tf in (True,):
    torch.backends.cuda.matmul.allow_tf32 = tf; torch.backends.cudnn.allow_tf32 = tf
    torch.cuda.synchronize(); t0=time.time(); E, _ = U.embed(g, S, batch=512); torch.cuda.synchronize(); dt=time.time()-t0
    c = (E[ok]*E32[ok]).sum(1); print("tf32", tf, "spec_per_s", round(ok.sum()/dt), "min_cos", float(c.min()), "p01", float(np.quantile(c,.01)))
