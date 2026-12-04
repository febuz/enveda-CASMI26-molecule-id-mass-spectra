#!/usr/bin/env python3
"""C6 step D1: DreaMS ssl_model.ckpt spectrum embeddings for every train.parquet spectrum (Claude, 04-12; issue #15).

Owner 04-12: "also utilize dreams checkpoints". Host (Marie Killian): "DreaMS checkpoint ssl_model.ckpt is allowed."
- Weights: downloaded from the primary source, Zenodo record 10997887 (CC BY 4.0), sha256 pinned (4b73da58...). Nothing is
  re-uploaded; this kernel is the replication notebook.
- Model code: our pure-torch DreaMS re-implementation dreams_b_core.py (MIT, after pluskal-lab/DreaMS dbec3a0b; parity 1e-5).
- Embedding: the precursor-token output (1024-d, the DreaMS embedding), all layers frozen, eval mode, fp32.
  v2 (04-12): v1 ran under fp16 autocast and the PCA SVD did not converge (non-finite rows); v2 runs fp32, counts and
  zeroes non-finite rows, and fits the PCA by eigh of the float64 covariance of finite sample rows.
- Output (/kaggle/working): emb256.npy float16 (N, 256), L2-normalised PCA-256 projection fitted on a hashed 200k sample;
  pca.npz (mean, components); row_index = train.parquet row order; manifest.json (hashes, counts, sanity check).
No pandas. One GPU run (owner rule #1552).
"""
import hashlib, io, json, os, pickle, sys, time, urllib.request
from pathlib import Path
import numpy as np
T0 = time.monotonic(); OUT = Path('/kaggle/working'); OUT.mkdir(exist_ok=True)
log = lambda **k: print(json.dumps({**k, 't': round(time.monotonic()-T0, 1)}), flush=True)
assert 'pandas' not in sys.modules
import polars as pl, pyarrow.parquet as pq, torch
sys.path.insert(0, str(OUT))
import dreams_b_core as C

CKPT_URL = 'https://zenodo.org/api/records/10997887/files/ssl_model.ckpt/content'   # md5 4deee91d (Zenodo API)
CKPT_SHA = '4b73da583a4b4e4abef4bb3ab496dc12f716ed484ea0e4066ad45d6952856fef'
ck = OUT/'ssl_model.ckpt'
if not ck.exists():
    urllib.request.urlretrieve(CKPT_URL, ck)
h = hashlib.sha256()
with open(ck, 'rb') as f:
    for b in iter(lambda: f.read(1 << 24), b''): h.update(b)
assert h.hexdigest() == CKPT_SHA, h.hexdigest()
log(stage='ckpt', sha=h.hexdigest()[:12], bytes=ck.stat().st_size)


class _Stub:   # the checkpoint pickles hyper-parameter objects from the original 'msml' package; we only need tensors
    def __init__(self, *a, **k): pass
    def __setstate__(self, s): self.__dict__.update(s if isinstance(s, dict) else {'_state': s})


class _Unpickler(pickle.Unpickler):
    def find_class(self, module, name):
        try:
            return super().find_class(module, name)
        except Exception:
            return _Stub


class _PM:   # pickle_module shim for torch.load
    Unpickler = _Unpickler
    @staticmethod
    def load(f, **kw): return _Unpickler(f, **kw).load()


raw = torch.load(ck, map_location='cpu', weights_only=False, pickle_module=_PM)
sd = raw.get('state_dict', raw) if isinstance(raw, dict) else raw
model = C.DreaMSBackbone(n_frozen=7)
own = model.state_dict(); mapped = {}
for k in own:
    hits = [s for s in sd if s == k or s.endswith('.' + k)]
    assert len(hits) == 1, (k, hits[:3])
    mapped[k] = sd[hits[0]]
model.load_backbone(mapped); model.eval()
dev = torch.device('cuda' if torch.cuda.is_available() else 'cpu'); model.to(dev)
log(stage='model', params=sum(p.numel() for p in model.parameters()), device=str(dev), gpu=torch.cuda.get_device_name(0) if dev.type == 'cuda' else None)


def prep(mz, it, prec, n=C.N_PEAKS):   # identical to dreams_b_bench.prep (floor 0)
    mz = np.asarray(mz if mz is not None else [], np.float64); it = np.asarray(it if it is not None else [], np.float64)
    ok = np.isfinite(mz) & np.isfinite(it) & (mz > 0) & (it > 0); mz, it = mz[ok], it[ok]
    out = np.zeros((n+1, 2), np.float32); out[0] = [prec, C.PREC_INTENS]
    if len(it):
        it = it/it.max()
        if len(it) > n:
            ix = np.argsort(it)[-n:]; mz, it = mz[ix], it[ix]
        o = np.argsort(mz); out[1:len(mz)+1, 0] = mz[o]; out[1:len(mz)+1, 1] = it[o]/it.max()
    return out


TRAIN = next(Path('/kaggle/input').rglob('train.parquet'))
pf = pq.ParquetFile(TRAIN); N = pf.metadata.num_rows
E = np.lib.format.open_memmap(OUT/'emb1024_tmp.npy', mode='w+', dtype=np.float16, shape=(N, 1024))
j = 0; BS = 512; NONFIN = 0
with torch.inference_mode():
    for b in pf.iter_batches(batch_size=16384, columns=['ms2_mzs', 'ms2_normalized_intensities', 'precursor_mz']):
        S = np.stack([prep(m, i, p if p is not None else 0.) for m, i, p in zip(b.column(0).to_pylist(), b.column(1).to_pylist(), b.column(2).to_pylist())])
        for s in range(0, len(S), BS):
            x = torch.from_numpy(S[s:s+BS]).to(dev)
            z = torch.nn.functional.normalize(model(x).float(), dim=-1).cpu().numpy()
            bad = ~np.isfinite(z).all(1); NONFIN += int(bad.sum()); z[bad] = 0.
            E[j:j+len(z)] = z.astype(np.float16); j += len(z)
        if (j // 16384) % 20 == 0:
            log(stage='embed', done=j, of=N, nonfinite=NONFIN)
assert j == N; E.flush()
rng = np.random.default_rng(20261204); samp = np.sort(rng.choice(N, size=min(200000, N), replace=False))
X = E[samp].astype(np.float64); X = X[np.isfinite(X).all(1) & (np.abs(X).sum(1) > 0)]; mu = X.mean(0)
ev, V = np.linalg.eigh((X - mu).T @ (X - mu) / len(X)); W = V[:, ::-1][:, :256].astype(np.float32); mu = mu.astype(np.float32)
log(stage='pca', fit_rows=len(X), var_kept=round(float(ev[::-1][:256].sum() / ev.sum()), 4))
np.savez(OUT/'pca.npz', mean=mu, components=W)
E2 = np.lib.format.open_memmap(OUT/'emb256.npy', mode='w+', dtype=np.float16, shape=(N, 256))
for s in range(0, N, 200000):
    y = (E[s:s+200000].astype(np.float32) - mu) @ W; y /= np.linalg.norm(y, axis=1, keepdims=True) + 1e-9; E2[s:s+200000] = y.astype(np.float16)
E2.flush(); del E; os.remove(OUT/'emb1024_tmp.npy')
# sanity: same-identity vs different-identity cosine on a hashed sample
ik = pl.read_parquet(TRAIN, columns=['inchikey14'])['inchikey14'].to_list()
by = {}
for r in samp[:50000]:
    by.setdefault(ik[r], []).append(int(r))
same = [float(E2[a].astype(np.float32) @ E2[b].astype(np.float32)) for v in by.values() if len(v) >= 2 for a, b in [(v[0], v[1])]][:5000]
diff = [float(E2[a].astype(np.float32) @ E2[b].astype(np.float32)) for a, b in zip(samp[:5000], samp[5000:10000])]
man = {'ckpt_sha256': CKPT_SHA, 'ckpt_source': CKPT_URL, 'rows': N, 'dim': 256, 'pca_fit_rows': int(len(X)), 'nonfinite_rows_zeroed': NONFIN, 'precision': 'fp32',
       'sanity': {'same_identity_cos_median': float(np.median(same)) if same else None, 'random_pair_cos_median': float(np.median(diff)), 'n_same': len(same)},
       'code': 'dreams_b_core.py (MIT, after pluskal-lab/DreaMS dbec3a0b)', 'seconds': round(time.monotonic()-T0, 1)}
(OUT/'manifest.json').write_text(json.dumps(man, indent=1)); os.remove(ck); log(stage='done', **man)
