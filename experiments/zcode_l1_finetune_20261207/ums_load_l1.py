"""Pinned UltraMS-Unsupervised loader for the L1 fine-tune campaign (zcode 07-12).

Fetches model.pt of dsadd4/UltraMS-Unsupervised at the pinned revision ecf8d528 from HuggingFace, verifies sha256
33fee6cd... fail-closed, and loads it fp32 on the requested device. The package's own from_checkpoint calls
torch.load(weights_only=False), so the verified payload is routed in exactly like Claude's ums_load does.
Preprocessing (_prepare_spectrum: top-150 by intensity, max-normalised, clipped, m/z-sorted) is the package's own.
"""
import hashlib
import subprocess
import sys
from pathlib import Path
import numpy as np

REPO = 'dsadd4/UltraMS-Unsupervised'
REVISION = 'ecf8d5280f63cf068f8bd938761ab45d860b4e99'
FILENAME = 'model.pt'
EXPECTED_SHA = '33fee6cde5e9847b011cb0ff1ca7c3c621db95990c0b2730597f6f434e795d36'


def ensure_package():
    try:
        import ultrams  # noqa: F401
    except ImportError:
        subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'ultrams==0.3.2'], check=True)


def sha256(path, chunk=1 << 24):
    h = hashlib.sha256()
    with open(path, 'rb') as stream:
        while block := stream.read(chunk):
            h.update(block)
    return h.hexdigest()


def fetch():
    from huggingface_hub import hf_hub_download
    ensure_package()   # ultrams depends on huggingface_hub
    return hf_hub_download(REPO, FILENAME, revision=REVISION)


def load(device='cuda', ckpt_path=None, verify=True):
    import torch
    ckpt = Path(ckpt_path) if ckpt_path else Path(fetch())
    sha = sha256(ckpt)
    if verify:
        assert sha == EXPECTED_SHA, 'backbone sha mismatch: ' + sha
    from ultrams import UltraMS
    payload = torch.load(ckpt, map_location='cpu', weights_only=True)
    original = torch.load
    try:   # route the package's own builder through the already-loaded payload (it calls torch.load(weights_only=False))
        torch.load = lambda *a, **k: payload
        model = UltraMS.from_checkpoint(str(ckpt), device=device)
    finally:
        torch.load = original
    return model.eval(), sha


def clean(mz, it):
    """Drop non-finite peak pairs only (the package raises on them)."""
    mz = np.asarray(mz if mz is not None else [], np.float32)
    it = np.asarray(it if it is not None else [], np.float32)
    keep = np.isfinite(mz) & np.isfinite(it)
    return mz[keep], it[keep]


def valid(mz, it, prec):
    mz, _ = clean(mz, it)
    return int((mz > 0).sum()) >= 3 and prec is not None and bool(np.isfinite(prec)) and prec > 0


def embed(model, spectra, batch=256):
    """Inference-only embeddings (float32 [n, dim]; NaN rows for rejected spectra). NOT for training."""
    import torch
    dev = next(model.parameters()).device
    n = len(spectra)
    E = np.full((n, model.embedding_dim), np.nan, np.float32)
    ok = np.array([valid(*s) for s in spectra])
    idx = np.flatnonzero(ok)
    column = model.batch_converter()
    with torch.inference_mode():
        for start in range(0, len(idx), batch):
            ii = idx[start:start + batch]
            b = column([dict(zip(('mz', 'intensity'), clean(spectra[i][0], spectra[i][1])),
                             precursor_mz=float(spectra[i][2])) for i in ii])
            E[ii] = model(b['peaks'].to(dev), b['attention_mask'].to(dev), b['precursor_mz'].to(dev)).float().cpu().numpy()
    return E, ok
