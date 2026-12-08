"""V39ag feature expansion (Claude, 8 December 2026; owner 08-12: "feature expansion using higher order moments and
multiplications (no divisions) as well as triple interaction effects and panel data research").

Input: rows of one or more query groups, contiguous per group and, within a group, in incumbent order (row 0 of a group
is the incumbent's rank 1). Base matrix X (n_rows x n_base, float), group sizes. Same code on panels and on the test dump.

Blocks (no feature-by-feature division anywhere; the only /n is the group average that defines a mean or a moment):
* within  (panel fixed effects): w = x - mean_g(x)
* powers  (candidate contribution to the group's central moments): w^2, w^3, w^4
* moments (between effects; constant within a group, only useful through interactions): M2, M3, M4 = mean_g(w^k)
* gaps    x - max_g(x), x - x[incumbent rank 1]
* lag     first difference along the incumbent order: x_i - x_(i-1), 0 for the first row of a group
* rank    descending within-group rank of x (1 = largest), as float
* pairs   w_a * w_b and triples w_a * w_b * w_c over a chosen base subset S (centred products, so they do not just
          restate the main effects)
NaN/inf in X are set to 0 first (the V39af convention). Output float32, clipped to +-1e30. No pandas.
"""
from itertools import combinations

import numpy as np

BLOCKS = ('raw', 'within', 'pow2', 'pow3', 'pow4', 'M2', 'M3', 'M4', 'gapmax', 'gaptop1', 'lag1', 'rank')


def _starts(sizes):
    sizes = np.asarray(sizes, np.int64)
    assert sizes.ndim == 1 and (sizes > 0).all(), 'every group needs at least one row'
    return np.concatenate([[0], np.cumsum(sizes)[:-1]]), sizes


def _gmean(x, starts, sizes):
    return np.add.reduceat(x, starts, axis=0) / sizes[:, None]


def expand(X, sizes, names, inter=(), blocks=BLOCKS, triples=True):
    """X: (n, p) base features; sizes: group sizes in row order; names: p base names; inter: base names for products."""
    X = np.nan_to_num(np.asarray(X, np.float64), nan=0.0, posinf=0.0, neginf=0.0)
    n, p = X.shape
    assert len(names) == p and int(np.sum(sizes)) == n
    starts, sz = _starts(sizes)
    seg = np.repeat(np.arange(len(sz)), sz)
    mu = _gmean(X, starts, sz)
    W = X - mu[seg]
    cols, out = [], []

    def add(block, mat):
        out.append(np.clip(mat, -1e30, 1e30).astype(np.float32))
        cols.extend(f'{block}__{c}' for c in names)

    if 'raw' in blocks:
        add('raw', X)
    if 'within' in blocks:
        add('within', W)
    W2 = W * W
    if 'pow2' in blocks:
        add('pow2', W2)
    if 'pow3' in blocks:
        add('pow3', W2 * W)
    if 'pow4' in blocks:
        add('pow4', W2 * W2)
    for k, blk in ((2, 'M2'), (3, 'M3'), (4, 'M4')):
        if blk in blocks:
            add(blk, _gmean(W ** k, starts, sz)[seg])
    if 'gapmax' in blocks:
        add('gapmax', X - np.maximum.reduceat(X, starts, axis=0)[seg])
    if 'gaptop1' in blocks:
        add('gaptop1', X - X[starts][seg])
    if 'lag1' in blocks:
        L = np.zeros_like(X); L[1:] = X[1:] - X[:-1]; L[starts] = 0.0
        add('lag1', L)
    if 'rank' in blocks:
        R = np.empty_like(X)
        for j in range(p):
            o = np.lexsort((-X[:, j], seg))           # by group, then descending value; stable
            pos = np.empty(n, np.int64); pos[o] = np.arange(n)
            R[:, j] = pos - starts[seg] + 1
        add('rank', R)
    idx = {c: i for i, c in enumerate(names)}
    S = [c for c in inter if c in idx]
    if S:
        pw = [W[:, idx[a]] * W[:, idx[b]] for a, b in combinations(S, 2)]
        out.append(np.clip(np.stack(pw, 1), -1e30, 1e30).astype(np.float32)); cols.extend(f'pair__{a}*{b}' for a, b in combinations(S, 2))
        if triples and len(S) >= 3:
            tr = [W[:, idx[a]] * W[:, idx[b]] * W[:, idx[c]] for a, b, c in combinations(S, 3)]
            out.append(np.clip(np.stack(tr, 1), -1e30, 1e30).astype(np.float32)); cols.extend(f'triple__{a}*{b}*{c}' for a, b, c in combinations(S, 3))
    M = np.concatenate(out, 1)
    assert M.shape == (n, len(cols)) and np.isfinite(M).all()
    return M, cols


def self_test():
    """Hand-checked case: two groups (3 rows, 2 rows), two base features."""
    X = np.array([[1., 10.], [3., 20.], [5., 0.], [2., 4.], [np.nan, 8.]])
    M, cols = expand(X, [3, 2], ['a', 'b'], inter=('a', 'b'), triples=False)
    c = {k: M[:, i] for i, k in enumerate(cols)}
    assert np.allclose(c['within__a'], [-2, 0, 2, 1, -1])             # group means a: 3, 1 (nan -> 0)
    assert np.allclose(c['pow3__a'], [-8, 0, 8, 1, -1])
    assert np.allclose(c['M2__a'], [8 / 3] * 3 + [1, 1])
    assert np.allclose(c['M4__b'], [(1e4 + 1e4) / 3] * 3 + [16, 16])   # b: mean 10 -> w = 0, 10, -10; then 6 -> -2, 2
    assert np.allclose(c['gapmax__b'], [-10, 0, -20, -4, 0])
    assert np.allclose(c['gaptop1__a'], [0, 2, 4, 0, -2])
    assert np.allclose(c['lag1__b'], [0, 10, -20, 0, 4])
    assert np.allclose(c['rank__a'], [3, 2, 1, 1, 2]) and np.allclose(c['rank__b'], [2, 1, 3, 2, 1])
    assert np.allclose(c['pair__a*b'], [0, 0, -20, -2, -2])
    M3, cols3 = expand(np.random.default_rng(0).normal(size=(7, 4)), [4, 3], list('pqrs'), inter=list('pqrs'))
    assert sum(k.startswith('triple__') for k in cols3) == 4 and sum(k.startswith('pair__') for k in cols3) == 6
    return 'FX_SELF_TEST_OK'


if __name__ == '__main__':
    print(self_test())
