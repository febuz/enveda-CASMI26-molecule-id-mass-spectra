#!/usr/bin/env python3
"""Compact store of ISDB v5 (Zenodo 14887271, CC BY 4.0, CFM-ID 4.4.7 predicted spectra, energies summed): one spectrum per molecule and polarity,
   at most 40 fragments, precursor region removed. All molecules, also those in the competition train set: the spectra are predicted, and a benchmark must
   see the same store as the scored run (leaving out train molecules except the test answers would give the answers away). No polars in the children."""
import glob, hashlib, json, sys
from multiprocessing import Pool
from pathlib import Path
import numpy as np
I, O, TOP = '/mnt/pmem1/casmi26/research_ext/primary/isdb/', Path(__file__).resolve().parent/'isdb_store', 40


def chunk(a):
    f, lo, hi = a; h = open(f, 'rb'); h.seek(lo); b = h.read(hi-lo); keys, n, M, V, drop = [], [], [], [], 0
    for r in b.split(b'BEGIN IONS')[1:]:
        i = r.find(b'INCHIKEY='); j = r.find(b'PRECURSOR_MZ='); e = r.find(b'\n', j)
        if i < 0 or j < 0: drop += 1; continue
        k, p = r[i+9:i+23], float(r[j+13:e]); t = r[e+1:r.find(b'END IONS')].split()
        if not 157 <= p <= 1159 or len(t) < 2 or len(k) != 14: drop += 1; continue
        x = np.array(t[:len(t)//2*2], dtype=float).reshape(-1, 2); x = x[(x[:, 0] < p-1.5) & (x[:, 1] > 0)]
        if len(x) < 2: drop += 1; continue
        if len(x) > TOP: x = x[np.argsort(-x[:, 1], kind='stable')[:TOP]]
        x = x[np.argsort(x[:, 0])]; keys.append(k); n.append(len(x)); M.append(x[:, 0].astype(np.float32)); V.append(np.sqrt(x[:, 1]/x[:, 1].max()).astype(np.float16))
    return np.array(keys, 'S14'), np.array(n, np.int32), np.concatenate(M) if M else np.zeros(0, np.float32), np.concatenate(V) if V else np.zeros(0, np.float16), drop


def cuts(f, n):
    s = Path(f).stat().st_size; h = open(f, 'rb'); c = [0]
    for q in range(1, n):
        h.seek(s*q//n); b = h.read(4_000_000); i = b.find(b'BEGIN IONS'); c.append(s*q//n + i if i >= 0 else s)
    return [(f, a, b) for a, b in zip(c, c[1:]+[s]) if b > a]


if __name__ == '__main__':
    O.mkdir(exist_ok=True); rep = {}
    with Pool(40) as p:
        for mode in ('pos', 'neg'):
            R = []
            for src in ('lotus', 'wikidata'):
                r = p.map(chunk, cuts(f'{I}isdb_{src}_{mode}_energySum.mgf', 40), chunksize=1); R += r; rep[f'{src}_{mode}'] = {'kept': int(sum(len(x[0]) for x in r)), 'dropped': int(sum(x[4] for x in r))}
            K, N = np.concatenate([x[0] for x in R]), np.concatenate([x[1] for x in R]); M, V = np.concatenate([x[2] for x in R]), np.concatenate([x[3] for x in R]); at = np.r_[0, np.cumsum(N, dtype=np.int64)]
            u, first = np.unique(K, return_index=True)   # first = LOTUS before Wikidata
            ix = np.concatenate([np.arange(at[i], at[i+1]) for i in first]) if len(first) < 1 else np.repeat(at[first]-np.r_[0, np.cumsum(N[first], dtype=np.int64)[:-1]], N[first]) + np.arange(int(N[first].sum()))
            np.savez(O/f'isdb_{mode}.npz', key=u, start=np.r_[0, np.cumsum(N[first], dtype=np.int64)], mz=M[ix], v=V[ix]); rep[mode] = {'molecules': len(u), 'peaks': int(len(ix)), 'bytes': (O/f'isdb_{mode}.npz').stat().st_size, 'sha256': hashlib.sha256((O/f'isdb_{mode}.npz').read_bytes()).hexdigest()}
    (O/'isdb_report.json').write_text(json.dumps(rep, indent=1)); print(json.dumps(rep, indent=1))
