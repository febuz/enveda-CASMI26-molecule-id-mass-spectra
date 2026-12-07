"""One pinned CSI prior shared by training and inference; no silent recompute."""
import hashlib
from pathlib import Path
import numpy as np


def load_fixed_prior(path, file_sha256, vector_sha256):
    path=Path(path)
    with path.open('rb') as stream:
        got=hashlib.file_digest(stream,'sha256').hexdigest()
    if got!=file_sha256:raise ValueError('CSI prior file hash mismatch')
    pi=np.load(path,allow_pickle=False)
    if pi.dtype!=np.float64 or pi.shape!=(4096,):raise ValueError('CSI prior schema mismatch')
    if not np.isfinite(pi).all() or (pi<1e-4).any() or (pi>.999).any():raise ValueError('CSI prior probability bounds')
    if hashlib.sha256(pi.tobytes()).hexdigest()!=vector_sha256:raise ValueError('CSI prior vector hash mismatch')
    return pi
