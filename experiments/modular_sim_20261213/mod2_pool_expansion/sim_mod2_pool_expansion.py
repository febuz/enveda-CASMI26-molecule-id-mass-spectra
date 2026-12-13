#!/usr/bin/env python3
"""Reproducible simulator helper for Module 2: Pool Recall Curve, Shortlist Width & Decoy-Dilution Loss.
Models expected reciprocal-rank degradation when uncalibrated catalog expansion injects D same-formula decoys."""
from __future__ import annotations
import json
from pathlib import Path
import numpy as np


def simulate_decoy_dilution(true_score: float, decoy_scores: np.ndarray, n_extra_decoys: int, seed: int = 42) -> float:
    """Return simulated RR@25 after injecting n_extra_decoys sampled from empirical decoy_scores."""
    decoy_scores = np.asarray(decoy_scores, dtype=float)
    orig_better = int((decoy_scores >= true_score).sum())
    if len(decoy_scores) and n_extra_decoys > 0:
        rng = np.random.default_rng(seed)
        extra_better = int((rng.choice(decoy_scores, size=n_extra_decoys, replace=True) >= true_score).sum())
    else:
        extra_better = 0
    new_rank = 1 + orig_better + extra_better
    return 1.0 / new_rank if new_rank <= 25 else 0.0


if __name__ == "__main__":
    proof = json.loads((Path(__file__).parent / "mod2_pool_expansion_proof.json").read_text())
    print(json.dumps({k: v["e5_pool_recall_curve"] for k, v in proof["panels"].items()}, indent=2))
