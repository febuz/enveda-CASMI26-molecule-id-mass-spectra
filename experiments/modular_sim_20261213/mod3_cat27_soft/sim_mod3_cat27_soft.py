#!/usr/bin/env python3
"""Modular G27 (Cat27) soft-posterior & within-root explainability helper (Experiment 08).
Provides frozen G27 SHA-256 verification, pool-posterior computation, and true-root oracle headroom."""
from __future__ import annotations
import hashlib
import json
from pathlib import Path
import numpy as np
import categories_f766385f as C

EXPECTED_RULES_SHA256 = "f766385fd12645341876a2b3c609b24f9baa920b93ee789be1eae01bc036f3fc"


def verify_rules_sha256() -> str:
    digest = hashlib.sha256(Path(C.__file__).read_bytes()).hexdigest()
    if digest != EXPECTED_RULES_SHA256:
        raise ValueError(f"G27 rule hash mismatch: {digest}")
    return digest


def pool_root_log_posterior(e5_zscores: np.ndarray, candidate_roots: np.ndarray, n_roots: int = 27) -> np.ndarray:
    """Compute smoothed log-posterior over G27 roots from within-query E5 standard scores."""
    z = np.asarray(e5_zscores, dtype=float)
    r = np.asarray(candidate_roots, dtype=int)
    if len(z) == 0:
        return np.full(n_roots, -np.log(n_roots))
    v = np.exp(z - z.max())
    counts = np.bincount(r, weights=v, minlength=n_roots)
    return np.log((counts + 1e-3) / (v.sum() + 1e-3 * n_roots))


if __name__ == "__main__":
    verify_rules_sha256()
    proof = json.loads((Path(__file__).parent / "mod3_cat27_soft_proof.json").read_text())
    print(json.dumps(proof["U0_root_top1_accuracy"], indent=2))
