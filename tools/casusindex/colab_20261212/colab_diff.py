import numpy as np, polars as pl, json, torch, rdkit, lightgbm, sys
print(rdkit.__version__, torch.__version__, lightgbm.__version__, torch.backends.mha.get_fastpath_enabled())
d = np.load('/content/pak/uit/U/shard_22.npz'); c = pl.read_parquet('/content/pak/tabel/U/shard_22/tabel.parquet')
e = np.abs(d['FP'][0] - c['fp_mlp'].to_numpy()); ids = c['molecule_id'].to_numpy()
print('rijen', len(e), '>1e-6', int((e > 1e-6).sum()), '>1e-4', int((e > 1e-4).sum()), 'moleculen met >1e-5:', len(set(ids[e > 1e-5])), 'van', len(set(ids)))
cut = d['cut']
for i, m in list(enumerate(d['ids']))[:12]:
    a, b = cut[i], cut[i + 1]; x = e[a:b]; print(m, b - a, 'max', float(x.max()), 'mediaan', float(np.median(x)), '>1e-5', int((x > 1e-5).sum()))
