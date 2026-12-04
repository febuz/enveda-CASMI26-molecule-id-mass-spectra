#!/usr/bin/env python3
"""Two-engine weighted RRF fusion of ranked candidate lists (Claude, 04-12; mission 0.45; issue #15).

Pre-registered in PREREGISTRATION.md before any engine-2 output exists.
score(c) = 1/(K + r_main(c)) + W2/(K + r_eng2(c)), with K = 3 and W2 = 0.6 (the public 0.521 line's engine fusion;
obstacledeveloper V1.1). A candidate absent from a list gets no term from that list. Identity = the official metric
key (numeric_contract.identity: stereo stripped, then tautomer canonical, InChIKey14). Within each input list only the first
occurrence of a metric key counts (its best rank). Output: top 25 distinct metric keys, represented by the main engine's
SMILES when it has one, else engine 2's. Ties are broken by the main-engine rank, then by engine 2's rank, then by key, so
the result is deterministic. Pure function; no I/O except the CSV helpers.
"""
from __future__ import annotations
import csv


def first_ranks(smiles_list, identity_fn):
    """Return {metric_key: (rank_1based, smiles)} for the first occurrence of each key; unparsable entries are skipped."""
    out = {}
    for i, s in enumerate(smiles_list, start=1):
        ident = identity_fn(s) if s else None
        k = ident[0] if ident else None
        if k and k not in out:
            out[k] = (i, s)
    return out


def fuse(main_list, eng2_list, identity_fn, k=3.0, w2=0.6, n=25):
    a, b = first_ranks(main_list, identity_fn), first_ranks(eng2_list, identity_fn)
    keys = set(a) | set(b); big = 10**9
    def score(key):
        s = (1.0/(k + a[key][0]) if key in a else 0.0) + (w2/(k + b[key][0]) if key in b else 0.0)
        return (-s, a[key][0] if key in a else big, b[key][0] if key in b else big, key)
    ranked = sorted(keys, key=score)[:n]
    return [a[key][1] if key in a else b[key][1] for key in ranked]


def read_submission(path, sep=';'):
    with open(path, newline='') as fh:
        rd = csv.DictReader(fh)
        return {row['molecule_id']: row['smiles'].split(sep) for row in rd}


def write_submission(path, lists, sep=';'):
    with open(path, 'w', newline='') as fh:
        wr = csv.writer(fh); wr.writerow(['molecule_id', 'smiles'])
        for mid, lst in lists.items():
            wr.writerow([mid, sep.join(lst)])


def fuse_submissions(main_path, eng2_path, out_path, identity_fn, **kw):
    A, B = read_submission(main_path), read_submission(eng2_path)
    assert set(A) == set(B), 'molecule sets differ'
    fused = {mid: fuse(A[mid], B[mid], identity_fn, **kw) for mid in A}
    short = sum(1 for v in fused.values() if len(v) < 25)
    write_submission(out_path, fused)
    return {'molecules': len(fused), 'short_lists': short,
            'rank1_from_main': sum(1 for mid in fused if fused[mid] and fused[mid][0] == A[mid][0]),
            'rank1_from_eng2_only': sum(1 for mid in fused if fused[mid] and fused[mid][0] != A[mid][0])}


def _selftest():
    ident = lambda s: (s.upper(), s.upper())   # toy identity: case-insensitive
    m = ['a', 'b', 'c', 'd']; e = ['c', 'x', 'a', 'A']
    out = fuse(m, e, ident, n=5)
    # scores: a 1/4+0.6/6=.35, b 1/5=.2, c 1/6+0.6/4=.3167, d 1/7=.1429, x 0.6/5=.12
    assert out == ['a', 'c', 'b', 'd', 'x'], out
    assert fuse([], ['q'], ident) == ['q'] and fuse(['q'], [], ident) == ['q']
    return 'selftest ok'


if __name__ == '__main__':
    print(_selftest())
