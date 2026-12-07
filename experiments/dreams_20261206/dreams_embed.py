"""DreaMS embeddings of every train.parquet row (sha 9423f90e), row-aligned (Claude, 6 December 2026).

Channel D (PREREG_P1_P3 addendum "channel D / arm E1UD"): a Search-free kNN channel from a host-permitted model.
DreaMS ssl/embedding model is explicitly permitted (host discussions #745604, #748882), MIT.
* Checkpoint: HF roman-bushuiev/DreaMS rev c81a62766b10dd1d39fcda3edec5ef88623e5f6b,
  DreaMS_embedding_model_torchscript.pt sha256 df698669... (checked before use).
* Preprocessing and loading: the project adapter archive/2026-12-05/experiments/advanced_ml_20261116/dreams_adapter.py
  (upstream SpectrumPreprocessor conventions: top-100 peaks by intensity in m/z order, base-peak normalisation,
  precursor token intensity 1.1, zero padding; scripted _device attribute moved). Domain: [M+H]+ and precursor <= 1000;
  other rows get ok=False and zeros.
* Output: ED_{lo}_{hi}.npy float16 [n, 1024] unit vectors, OKD_{lo}_{hi}.npy, DONED_{lo}_{hi}.json. Resumable after every
  parquet batch (PROGD_{lo}_{hi}.json), so a stop loses at most one batch (owner: never more than an hour of GPU work).
Usage: CUDA_VISIBLE_DEVICES=g python3 dreams_embed.py LO HI OUTDIR CKPT
"""
import importlib.util, json, os, sys, time
import numpy as np, pyarrow.parquet as pq, torch
lo, hi, out, ckpt = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3], sys.argv[4]
AD = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'dreams_adapter.py')
spec = importlib.util.spec_from_file_location('dreams_adapter', AD); A = importlib.util.module_from_spec(spec); spec.loader.exec_module(A)
TRAIN = '/home/knight2/casmi26/data/train.parquet'
DEV = os.environ.get('DREAMS_DEVICE', 'cuda'); emb = A.DreamsEmbedding(ckpt, device=DEV, threads=4); model = emb.model; D = 1024
os.makedirs(out, exist_ok=True)
prog = f'{out}/PROGD_{lo}_{hi}.json'; r0 = json.load(open(prog))['next_row'] if os.path.exists(prog) else lo
E = np.lib.format.open_memmap(f'{out}/ED_{lo}_{hi}.npy', 'r+' if r0 > lo else 'w+', np.float16, (hi - lo, D))
OK = np.load(f'{out}/OKD_partial_{lo}_{hi}.npy') if r0 > lo else np.zeros(hi - lo, bool)
if r0 > lo:
    print(json.dumps({'resumed_at_row': r0}), flush=True)
off = 0; t0 = time.time(); done = r0 - lo; BS = int(os.environ.get('DREAMS_BS', '512'))
for b in pq.ParquetFile(TRAIN).iter_batches(batch_size=32768, columns=['ms2_mzs', 'ms2_normalized_intensities', 'precursor_mz', 'adduct']):
    a, z = off, off + len(b); off = z
    if a >= hi:
        break
    if z <= max(lo, r0):
        continue
    if a < r0:
        b = b.slice(r0 - a); a = r0
    s, e = max(a, lo), min(z, hi); d = b.slice(s - a, e - s).to_pylist()
    idx, X = [], []
    for j, q in enumerate(d):
        try:
            if q['adduct'] is not None and q['precursor_mz'] is not None and A.eligible(q):
                X.append(A.preprocess(q)); idx.append(j)
        except ValueError:   # no valid peaks after the domain filter
            pass
    Eb = np.zeros((e - s, D), np.float32); ok = np.zeros(e - s, bool)
    for f in range(0, len(X), BS):
        x = torch.from_numpy(np.stack(X[f:f + BS])).to(DEV)
        with torch.inference_mode():
            y = model(x).float().cpu().numpy()
        fin = np.isfinite(y).all(1); ii = np.asarray(idx[f:f + BS])
        Eb[ii[fin]] = A.normalize(y[fin]); ok[ii[fin]] = True
    E[s - lo:e - lo] = Eb.astype(np.float16); OK[s - lo:e - lo] = ok; done += e - s
    E.flush(); np.save(f'{out}/OKD_partial_{lo}_{hi}.npy', OK); json.dump({'next_row': int(e)}, open(prog + '.tmp', 'w')); os.replace(prog + '.tmp', prog)
    print(json.dumps({'rows': done, 'of': hi - lo, 'ok_batch': int(ok.sum()), 's': round(time.time() - t0)}), flush=True)
E.flush(); np.save(f'{out}/OKD_{lo}_{hi}.npy', OK)
json.dump({'lo': lo, 'hi': hi, 'dim': D, 'ok': int(OK.sum()), 'seconds': round(time.time() - t0), 'ckpt_sha256': A.MODEL_SHA256,
           'hf': 'roman-bushuiev/DreaMS', 'revision': A.REVISION, 'train_sha256_prefix': '9423f90e'}, open(f'{out}/DONED_{lo}_{hi}.json', 'w'))
