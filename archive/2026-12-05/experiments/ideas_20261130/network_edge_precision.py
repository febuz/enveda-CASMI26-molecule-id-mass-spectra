"""Test-network edge precision with and without query signal filtering (Claude, 30-11; NOISE-1 x V27c/V27e).
Spectra, binning, top-120, sqrt, precursor-shift-aware greedy cosine and the edge rule (cos >= 0.6, >= 6 matched peaks, shared adduct
[M+H]+ / [M-H]-) are copied from build_v27c.py. Variant 'signal' drops peaks below 1% of each spectrum's base peak before binning.
Pseudo-labels: the 297 locked molecules (their V26e rank 1 is the exact library identity, cosine 1.0 to the train spectrum).
Edge precision on locked-locked edges = share whose identities are structural analogs (Morgan-2 Tanimoto >= 0.5); random-pair baseline.
Also reported: edges touching non-locked molecules (the only ones the overlay can help). Label-free; diagnostic only."""
from __future__ import annotations
import json, sys
import numpy as np
import pyarrow.parquet as pq
from rdkit import Chem, DataStructs, RDLogger
from rdkit.Chem import rdFingerprintGenerator
RDLogger.DisableLog('rdApp.*')
TAU, MINP = 0.6, 6


def spectra(test, ids, signal):
    grp = {}
    for r in pq.read_table(test).to_pylist():
        ad = str(r.get('adduct') or '').strip(); m = str(r['molecule_id'])
        if ad in ('[M+H]+', '[M-H]-') and m in ids:
            grp.setdefault((m, ad), []).append(r)
    SP = {}
    for (m, ad), g in grp.items():
        pr = float(np.median([float(x['precursor_mz']) for x in g])); mzs, its = [], []
        for x in g:
            mz = np.asarray(x['ms2_mzs'] or [], float); it = np.asarray(x['ms2_normalized_intensities'] or [], float)
            if not it.size:
                continue
            it = it/max(float(it.max()), 1e-9)
            if signal:
                k = it >= 0.01; mz, it = mz[k], it[k]
            mzs.append(mz); its.append(it)
        if not mzs:
            continue
        mz, it = np.concatenate(mzs), np.concatenate(its); k = mz < pr-1.5; mz, it = mz[k], it[k]
        if not mz.size:
            continue
        u, inv = np.unique(np.round(mz, 2), return_inverse=True); w = np.zeros(len(u)); np.maximum.at(w, inv, it)
        o = np.argsort(-w)[:120]; u, w = u[o], np.sqrt(w[o]); oo = np.argsort(u)
        SP.setdefault(m, {})[ad] = (u[oo], (w/max(np.linalg.norm(w), 1e-12))[oo], pr)
    return SP


def mcos(a, b):
    (ma, wa, pa), (mb, wb, pb) = a, b; sh = pa-pb; cand = []
    for i in range(len(ma)):
        for off in ((0.0,) if abs(sh) < 0.02 else (0.0, sh)):
            lo, hi = np.searchsorted(mb, ma[i]-off-0.0101), np.searchsorted(mb, ma[i]-off+0.0101, 'right')
            for j in range(lo, hi):
                cand.append((wa[i]*wb[j], i, j))
    cand.sort(reverse=True); ui, uj, s, n = set(), set(), 0.0, 0
    for v, i, j in cand:
        if i in ui or j in uj:
            continue
        ui.add(i); uj.add(j); s += v; n += 1
    return s, n


def main():
    det = {d['molecule_id']: d for d in (json.loads(l) for l in open('molecule_detail.jsonl') if l.strip())}
    gen = rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=2048)
    fp = {m: gen.GetFingerprint(Chem.MolFromSmiles(d['smiles'][0])) for m, d in det.items() if Chem.MolFromSmiles(d['smiles'][0])}
    lock = {m for m, d in det.items() if d['library_lock']}; rep = {}
    rng = np.random.default_rng(1); lk = sorted(lock & set(fp)); rnd = [DataStructs.TanimotoSimilarity(fp[a], fp[b]) for a, b in (rng.choice(lk, 2, replace=False) for _ in range(3000))]
    rep['random_locked_pair_tanimoto_ge_0_5'] = round(float(np.mean(np.asarray(rnd) >= .5)), 3)
    for variant in ('as_is', 'signal'):
        SP = spectra('/home/knight2/casmi26/data/test.parquet', set(det), variant == 'signal'); K = sorted(SP); E = []
        for x in range(len(K)):
            for y in range(x+1, len(K)):
                best = None
                for ad in set(SP[K[x]]) & set(SP[K[y]]):
                    s, n = mcos(SP[K[x]][ad], SP[K[y]][ad])
                    if n >= MINP and s >= TAU and (best is None or s > best):
                        best = s
                if best is not None:
                    E.append((K[x], K[y], best))
        ll = [(a, b, w) for a, b, w in E if a in lock and b in lock and a in fp and b in fp]
        tan = [DataStructs.TanimotoSimilarity(fp[a], fp[b]) for a, b, _ in ll]
        nl = [(a, b, w) for a, b, w in E if a not in lock or b not in lock]
        rep[variant] = {'molecules_with_spectra': len(K), 'edges': len(E), 'locked_locked_edges': len(ll),
                        'locked_edge_precision_tan_ge_0_5': round(float(np.mean(np.asarray(tan) >= .5)), 3) if tan else None,
                        'locked_edge_tanimoto_median': round(float(np.median(tan)), 3) if tan else None,
                        'edges_touching_non_locked': len(nl), 'non_locked_molecules_with_edge': len({m for a, b, _ in nl for m in (a, b) if m not in lock})}
        print(variant, json.dumps(rep[variant]), flush=True)
    json.dump(rep, open('network_edge_precision.json', 'w'), indent=1); print(json.dumps(rep, indent=1))


if __name__ == '__main__':
    sys.exit(main())
