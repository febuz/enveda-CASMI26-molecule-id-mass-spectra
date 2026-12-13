"""Pinned UltraMS checkpoint loader for Kaggle CPU (zcode 06-12, for the L2 search experiment).

Fetches the checkpoint straight from HuggingFace (pinned repo/revision), measures the sha256 (the search checkpoint has
no team pin yet - first fetch; the sha is recorded in the experiment output), and loads it fp32 on CPU. The package's own
from_checkpoint calls torch.load(weights_only=False), so we route it through an already-loaded payload like Claude's
ums_load does. Preprocessing (_prepare_spectrum: top-150 by intensity, max-normalised, clipped, m/z-sorted) is the
package's own, used unchanged.
"""
import hashlib, subprocess, sys
from pathlib import Path
import numpy as np

REPO = 'dsadd4/UltraMS-Search'
FILENAME = 'model.pt'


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
    return hf_hub_download(REPO, FILENAME)


def load(device='cpu', ckpt_path=None):
    ensure_package()
    import torch
    ckpt = Path(ckpt_path) if ckpt_path else Path(fetch())
    sha = sha256(ckpt)
    from ultrams import UltraMS
    payload = torch.load(ckpt, map_location='cpu', weights_only=True)
    original = torch.load
    try:   # the package's builder re-loads the same file with weights_only=False; serve the verified payload
        torch.load = lambda *a, **k: payload
        model = UltraMS.from_checkpoint(str(ckpt), device=device)
    finally:
        torch.load = original
    return model.eval(), sha


def clean(mz, it):
    """Drop non-finite peak pairs only (the package raises on them); the rest is _prepare_spectrum's job."""
    mz = np.asarray(mz if mz is not None else [], np.float32)
    it = np.asarray(it if it is not None else [], np.float32)
    keep = np.isfinite(mz) & np.isfinite(it)
    return mz[keep], it[keep]


def valid(mz, it, prec):
    mz, _ = clean(mz, it)
    return int((mz > 0).sum()) >= 3 and prec is not None and bool(np.isfinite(prec)) and prec > 0
