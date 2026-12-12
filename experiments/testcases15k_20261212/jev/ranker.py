"""JEV ranker (12-12-2026, Claude 0440f7): an extra ranking channel next to the notebook's ensemble.

Input: the notebook's final list (rank 1..25) and the JEV features of each candidate. Score of candidate j:
    s_j = -ln(rank_j) + sum over the rules with a ranker feature of sign * w * feature
The signs are fixed by what each rule means (ruleset.py); only the sizes w >= 0 are learned. A DEMOTE rule puts a candidate below every
non-demoted one, in list order (protocol 01-12); no candidate is ever removed. With every w = 0 and no demotion, the JEV
order equals the notebook's order.
Weights are fitted out of fold: 5 folds by metric key, coordinate search over a small grid, maximising MRR@25 on the other
four folds. `fit_oof` returns the per-fold weights (used for the case records), the OOF result with a paired bootstrap CI and
weights fitted on all cases (for a later notebook; labelled in-sample).
"""
from __future__ import annotations

import hashlib

import numpy as np

from .ruleset import FEATURES
from .ruleset import SIGN as _SIGN

SIGN = np.array(_SIGN)
GRID = (0.0, 0.1, 0.25, 0.5, 1.0, 2.0, 4.0)
K = 25
N_FOLDS = 5


def fold_of(metric_key):
    return int.from_bytes(hashlib.sha256(('testcases15k-jev|' + str(metric_key)).encode()).digest()[:8], 'big') % N_FOLDS


class CaseMatrix:
    """Padded arrays for one version: base score, features, demotion, truth position per case."""

    def __init__(self, cases):
        """cases: list of dicts {case_id, metric_key, bucket, rows: [{rank, demote, is_truth, features...}]} in rank order."""
        n = len(cases)
        self.ids = [c['case_id'] for c in cases]
        self.bucket = np.array([c['bucket'] for c in cases])
        self.fold = np.array([fold_of(c['metric_key']) for c in cases])
        self.base = np.full((n, K), -np.inf)
        self.F = np.zeros((n, K, len(FEATURES)))
        self.demote = np.zeros((n, K), bool)
        self.truth = np.full(n, -1)
        for i, c in enumerate(cases):
            for r in c['rows'][:K]:
                j = r['rank'] - 1
                self.base[i, j] = -np.log(r['rank'])
                self.F[i, j] = [r[f] for f in FEATURES]
                self.demote[i, j] = bool(r['demote'])
                if r['is_truth'] and self.truth[i] < 0:
                    self.truth[i] = j

    def scores(self, w):
        s = self.base + (self.F * (SIGN * np.asarray(w, float))[None, None, :]).sum(-1)
        return np.where(self.demote, s - 1e6, s)

    def truth_ranks(self, w, idx=None):
        """New rank of the truth per case (0 = not in the list). Ties keep the notebook's order."""
        idx = np.arange(len(self.truth)) if idx is None else idx
        s = self.scores(w)[idx]
        t = self.truth[idx]
        out = np.zeros(len(idx), int)
        has = t >= 0
        st = np.where(has, s[np.arange(len(idx)), np.maximum(t, 0)], np.nan)
        better = (s > st[:, None]) | ((s == st[:, None]) & (np.arange(K)[None, :] < t[:, None]))
        out[has] = 1 + better[has].sum(1)
        return out

    def rr(self, w, idx=None):
        r = self.truth_ranks(w, idx)
        return np.where(r > 0, 1.0 / np.maximum(r, 1), 0.0)


def fit(cm: CaseMatrix, idx, rounds=3):
    w = np.zeros(len(FEATURES))
    best = cm.rr(w, idx).mean()
    for _ in range(rounds):
        changed = False
        for k in range(len(FEATURES)):
            for g in GRID:
                if g == w[k]:
                    continue
                w2 = w.copy()
                w2[k] = g
                m = cm.rr(w2, idx).mean()
                if m > best + 1e-12 or (abs(m - best) <= 1e-12 and g < w[k]):
                    best, w, changed = m, w2, True
        if not changed:
            break
    return w


def bootstrap_ci(d, n=2000, seed=20261212):
    rng = np.random.default_rng(seed)
    m = len(d)
    if not m:
        return [None, None]
    b = np.array([d[rng.integers(0, m, m)].mean() for _ in range(n)])
    return [float(np.percentile(b, 2.5)), float(np.percentile(b, 97.5))]


def summary(rr):
    return {'n': int(len(rr)), 'mrr25': float(rr.mean()) if len(rr) else None, 'top1': float((rr == 1).mean()) if len(rr) else None,
            'in_top25': float((rr > 0).mean()) if len(rr) else None}


def fit_oof(cases):
    cm = CaseMatrix(cases)
    allidx = np.arange(len(cases))
    w_fold = {}
    rr_oof = np.zeros(len(cases))
    base = cm.rr(np.zeros(len(FEATURES)))
    for f in range(N_FOLDS):
        tr, te = allidx[cm.fold != f], allidx[cm.fold == f]
        if not len(tr) or not len(te):
            w_fold[f] = np.zeros(len(FEATURES))
            continue
        w_fold[f] = fit(cm, tr)
        rr_oof[te] = cm.rr(w_fold[f], te)
    w_all = fit(cm, allidx)
    d = rr_oof - base
    res = {'features': list(FEATURES), 'grid': list(GRID), 'folds': N_FOLDS, 'weights_per_fold': {str(k): [float(x) for x in v] for k, v in w_fold.items()},
           'weights_all_in_sample': [float(x) for x in w_all], 'base': summary(base), 'jev_oof': summary(rr_oof),
           'delta_mrr25': float(d.mean()), 'delta_ci95': bootstrap_ci(d), 'by_bucket': {}}
    for b in sorted(set(cm.bucket)):
        m = cm.bucket == b
        res['by_bucket'][b] = {'base': summary(base[m]), 'jev_oof': summary(rr_oof[m]), 'delta_mrr25': float(d[m].mean()), 'delta_ci95': bootstrap_ci(d[m])}
    return res, cm, w_fold


def apply_order(cm: CaseMatrix, i, w):
    """Order of case i's candidates under weights w: list positions (0-based) in the new order, and the scores."""
    s = cm.scores(w)[i]
    n = int(np.isfinite(cm.base[i]).sum())
    order = sorted(range(n), key=lambda j: (-s[j], j))
    return order, [float(s[j]) for j in range(n)]
