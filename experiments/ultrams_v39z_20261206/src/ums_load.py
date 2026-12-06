"""UltraMS-Unsupervised loader for CASMI26 (Claude 06-12). The original model.pt (sha256 33fee6cd..., HF rev ecf8d528) is loaded
byte-identical with torch.load(weights_only=True), fp32; the package's own preprocessing (_prepare_spectrum: top-150 by
intensity, max-normalised, clipped, m/z-sorted) is used unchanged. Spectra the package rejects (< 3 peaks, precursor <= 0 or
non-finite) are skipped per spectrum, never per batch."""
import hashlib, sys
from pathlib import Path
import numpy as np, torch
W = Path('/media/knight2/claude-data/knight1/casmi26_ultrams')
sys.path.insert(0, str(W / 'wheel_x'))
from ultrams import inference as UI
from ultrams.inference import UltraMS, _checkpoint_state, _prepare_spectrum
from ultrams._architecture import UltraMSBackbone, UltraMSWithHeads
CKPT = W / 'assets' / 'model.pt'
SHA = '33fee6cde5e9847b011cb0ff1ca7c3c621db95990c0b2730597f6f434e795d36'


def sha256(p, chunk=1 << 24):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        while b := f.read(chunk):
            h.update(b)
    return h.hexdigest()


def load(device='cuda', check_sha=True):
    if check_sha:
        assert sha256(CKPT) == SHA, 'model.pt sha256 mismatch'
    payload = torch.load(CKPT, map_location='cpu', weights_only=True)
    orig = torch.load
    try:   # route the package's own builder through the already-loaded payload (it calls torch.load(weights_only=False))
        torch.load = lambda *a, **k: payload
        m = UltraMS.from_checkpoint(str(CKPT), device=device)
    finally:
        torch.load = orig
    return m.eval()


def clean(mz, it):
    """Drop non-finite peak pairs only (the package raises on them); everything else is left to _prepare_spectrum."""
    mz = np.asarray(mz if mz is not None else [], np.float32); it = np.asarray(it if it is not None else [], np.float32)
    k = np.isfinite(mz) & np.isfinite(it)
    return mz[k], it[k]


def valid(mz, it, prec):
    mz, _ = clean(mz, it)
    return int((mz > 0).sum()) >= 3 and prec is not None and bool(np.isfinite(prec)) and prec > 0


@torch.inference_mode()
def embed(model, spectra, batch=256):
    """spectra: list of (mz, intensity, precursor). Returns (E float32 [n,1024] with NaN rows for skipped spectra, ok mask)."""
    dev = next(model.parameters()).device; n = len(spectra); E = np.full((n, model.embedding_dim), np.nan, np.float32)
    ok = np.array([valid(*s) for s in spectra]); idx = np.flatnonzero(ok); col = model.batch_converter()
    for s in range(0, len(idx), batch):
        ii = idx[s:s + batch]
        b = col([dict(zip(('mz', 'intensity'), clean(spectra[i][0], spectra[i][1])), precursor_mz=float(spectra[i][2])) for i in ii])
        E[ii] = model(b['peaks'].to(dev), b['attention_mask'].to(dev), b['precursor_mz'].to(dev)).float().cpu().numpy()
    return E, ok
