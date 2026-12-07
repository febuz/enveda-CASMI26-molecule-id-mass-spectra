import sys, numpy as np, torch, pyarrow.parquet as pq, transformers
sys.path.insert(0, "/media/knight2/claude-data/knight1/casmi26_ultrams/src"); import ums_load as U
torch.backends.cuda.matmul.allow_tf32 = False
want = np.sort(np.random.default_rng(11).choice(2539608, 2000, replace=False))
t = pq.read_table("/home/knight2/casmi26/data/train.parquet", columns=["ms2_mzs","ms2_normalized_intensities","precursor_mz"]).take(want).to_pydict()
m = U.load("cpu", check_sha=False); torch.set_num_threads(16)
E, ok = U.embed(m, list(zip(t["ms2_mzs"], t["ms2_normalized_intensities"], t["precursor_mz"])), batch=64)
np.save(sys.argv[1], E); print(transformers.__version__, int(ok.sum()))
