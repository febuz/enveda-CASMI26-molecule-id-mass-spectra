import time, json, numpy as np, torch, pyarrow.parquet as pq
torch.backends.cuda.matmul.allow_tf32 = False; torch.backends.cudnn.allow_tf32 = False
import ums_load as U
pf = pq.ParquetFile("/home/knight2/casmi26/data/train.parquet"); n = pf.metadata.num_rows
rng = np.random.default_rng(20261206); want = np.sort(rng.choice(n, 10000, replace=False))
t = pq.read_table("/home/knight2/casmi26/data/train.parquet", columns=["ms2_mzs","ms2_normalized_intensities","precursor_mz","instrument_type"]).take(want).to_pydict()
S = list(zip(t["ms2_mzs"], t["ms2_normalized_intensities"], t["precursor_mz"]))
t0 = time.time(); g = U.load("cuda"); print("load_s", round(time.time()-t0,1), "dim", g.embedding_dim, "max_peaks", g.input_max_peaks, flush=True)
torch.cuda.synchronize(); t0 = time.time(); E, ok = U.embed(g, S, batch=256); torch.cuda.synchronize(); dt = time.time()-t0
print("gpu_10k_s", round(dt,1), "spec_per_s", round(ok.sum()/dt), "skipped", int((~ok).sum()), flush=True)
idx = np.flatnonzero(ok)[:50]
one = np.stack([g.encode(*U.clean(S[i][0], S[i][1]), precursor_mz=float(S[i][2])).embedding for i in idx])
c1 = (one*E[idx]).sum(1)/np.linalg.norm(one,axis=1)/np.linalg.norm(E[idx],axis=1)
c = U.load("cpu", check_sha=False); torch.set_num_threads(4)
t0 = time.time(); Ec, okc = U.embed(c, [S[i] for i in idx], batch=16); dtc = time.time()-t0
c2 = (Ec*E[idx]).sum(1)/np.linalg.norm(Ec,axis=1)/np.linalg.norm(E[idx],axis=1)
tims = np.array([x == "timsTOF" for x in t["instrument_type"]])
print(json.dumps({"batched_vs_single_min_cos": float(c1.min()), "cpu_vs_gpu_min_cos": float(c2.min()), "cpu4_s_per_spectrum": round(dtc/len(idx),3),
  "norm_mean": float(np.linalg.norm(E[ok],axis=1).mean()), "tims_in_sample": int(tims.sum()), "skipped_tims": int((~ok & tims).sum())}))
