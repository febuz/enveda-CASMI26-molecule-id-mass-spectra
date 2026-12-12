"""Whole-molecule sharding for two GPUs (LPT), without cuDF or Dask.

Window features are grouped by molecule. A molecule must therefore never be split across
shards, or its per-group statistics would be computed on partial data. Work is assigned with
the longest-processing-time rule: molecules sorted by size (largest first) go to the currently
lightest shard. Ties are broken by molecule key, so the assignment does not depend on dict order.

Pure Python, no third-party imports: the module runs the same on a Mac, on node2 and in a Kaggle
kernel. It does not import torch or xgboost; device choice is returned as a string only.
"""
from __future__ import annotations


def lpt_assign(sizes, k=2):
    """Map each molecule key to a shard index in range(k).

    sizes: mapping key -> positive int (e.g. number of candidate rows).
    Returns a dict key -> shard index. Deterministic for a given set of (key, size) pairs.
    """
    if k < 1:
        raise ValueError('k must be >= 1')
    loads = [0] * k
    out = {}
    for key, n in sorted(sizes.items(), key=lambda kv: (-int(kv[1]), str(kv[0]))):
        n = int(n)
        if n < 0:
            raise ValueError(f'negative size for {key!r}')
        s = min(range(k), key=lambda i: (loads[i], i))
        out[key] = s
        loads[s] += n
    return out


def shard_loads(assign, sizes, k):
    """Total rows per shard for an assignment."""
    loads = [0] * k
    for key, s in assign.items():
        loads[s] += int(sizes[key])
    return loads


def imbalance(assign, sizes, k):
    """max load / mean load. 1.0 is perfect balance."""
    loads = shard_loads(assign, sizes, k)
    mean = sum(loads) / k
    return max(loads) / mean if mean else 1.0


def device_for_shard(i, n_gpu):
    """'cuda:i' when a GPU with that index exists, otherwise 'cpu'. Only the string is decided here."""
    return f'cuda:{i}' if 0 <= i < n_gpu else 'cpu'


def split_rows(rows, key_of, assign):
    """Partition rows (any iterable of records) into per-shard lists, keeping their order."""
    k = max(assign.values()) + 1 if assign else 1
    parts = [[] for _ in range(k)]
    for r in rows:
        parts[assign[key_of(r)]].append(r)
    return parts
