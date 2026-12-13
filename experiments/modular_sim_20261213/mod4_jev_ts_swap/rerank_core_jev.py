"""Reordering of the E5 top 100, shared by the experiments and by the notebook cell (numpy only).
Input per candidate, sorted per molecule by E5 (ties by cand_key): the columns of PAIR plus optional channels. Output: a permutation per molecule. Nothing is added or removed."""
import numpy as np
K, TOP = 25, 100

def starts(ids): ids = np.asarray(ids); return np.r_[0, np.flatnonzero(ids[1:] != ids[:-1])+1, len(ids)]

def zs(x, st):
    """Standard score within the molecule; a missing value counts as the mean (no evidence), a constant column as zero."""
    x = np.asarray(x, float); o = np.zeros(len(x))
    for a, b in zip(st[:-1], st[1:]):
        v = x[a:b]; k = np.isfinite(v)
        if k.sum() > 1 and v[k].std() > 1e-9: o[a:b][k] = (v[k]-v[k].mean())/v[k].std()
    return o

def reorder(score, st, n=TOP):
    """Sorts the first n places of each molecule by score; a tie and every later place keep the E5 order. n may differ per molecule."""
    n = np.broadcast_to(n, len(st)-1); p = np.arange(st[-1])
    for i, (a, b) in enumerate(zip(st[:-1], st[1:])): e = min(b, a+n[i]); p[a:e] = a+np.argsort(-score[a:e], kind='stable')
    return p

def swap(p, st, i, on):
    """Swaps place i and i+1 (1-based) for the molecules in `on`."""
    p = p.copy(); a = st[:-1]+i-1; ok = np.asarray(on, bool) & (st[1:]-st[:-1] > i); a = a[ok]; p[a], p[a+1] = p[a+1].copy(), p[a].copy(); return p

def pair_x(Z, st, i):
    """Feature difference (place i+1 minus place i), zero where the place does not exist."""
    a = st[:-1]+i-1; ok = st[1:]-st[:-1] > i; x = np.zeros((len(a), Z.shape[1])); x[ok] = Z[a[ok]+1]-Z[a[ok]]; return x

def fit_pair(x, y, l2=10.):
    """Ridge logistic regression on scaled differences: log-odds that the lower place holds the truth rather than the upper one."""
    sd = x.std(0); sd[sd < 1e-9] = 1.; X = np.c_[np.ones(len(x)), x/sd]; w = np.zeros(X.shape[1]); R = l2*np.eye(X.shape[1]); R[0, 0] = 0
    for _ in range(50):
        q = 1/(1+np.exp(-X@w)); d = np.linalg.solve(X.T@(X*(q*(1-q))[:, None])+R+1e-9*np.eye(len(w)), X.T@(y-q)-R@w); w += d
        if np.abs(d).max() < 1e-8: break
    return np.r_[w[0], w[1:]/sd]

def pair_on(x, w): return w[0]+x@w[1:] > 0   # swap when p(lower) > p(upper): expected gain (p2-p1)/2 or (p3-p2)/6 is positive
