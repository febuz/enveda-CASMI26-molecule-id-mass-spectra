"""S8B data: spectrum-to-SMILES text pairs for Qwen3-8B-Base fine-tuning (Claude, 28-11). Polars/numpy, no pandas.
Source: the DreaMS-B prep arrays (same fold-safe 3,110 exclusions, the same 3-way identity split as v7/DreaMS-B).
Prompt: "<instrument>|<adduct>|<CE bin>|P<precursor m/z, 4 dp>|<top-24 peaks by intensity, m/z-sorted, 'mz:int' with
3 dp and intensity 1-99>\nSMILES:". The target is the stereo-free RDKit canonical SMILES (the metric strips stereo).
Train: one spectrum per train identity, a timsTOF spectrum when there is one, else a random one. Eval: blind identities with
a timsTOF spectrum, the timsTOF spectrum with the most peaks, 300 seeded. Writes runs/llm8b/data/{train,eval}.parquet."""
from __future__ import annotations
import sys, time
from multiprocessing import Pool
from pathlib import Path
import numpy as np
import polars as pl
assert 'pandas' not in sys.modules
D = Path('/mnt/pmem0/casmi26/runs/dreams_b/data'); OUT = Path('/mnt/pmem0/casmi26/runs/llm8b/data'); OUT.mkdir(parents=True, exist_ok=True)
FAM = ['timsTOF', 'Orbitrap', 'QTOF', 'other']; ADDUCTS = ['[M+H]+', '[M-H]-', '[M+Na]+', '[M+NH4]+', '[M+K]+', '[M+CH2O2-H]-', '[M+Cl]-', '[M+H-H2O]+', 'other']
CE = ['CEnone', 'CE20', 'CE40', 'CE60']


def canon(smiles):
    from rdkit import Chem, RDLogger
    RDLogger.DisableLog('rdApp.*'); out = []
    for s in smiles:
        m = Chem.MolFromSmiles(s) if s else None
        if m is not None:
            Chem.RemoveStereochemistry(m)
        out.append(Chem.MolToSmiles(m, isomericSmiles=False) if m is not None else None)
    return out


def prompt(spec, mt):
    prec = spec[0, 0]; pk = spec[1:][spec[1:, 0] > 0]
    if len(pk) > 24:
        pk = pk[np.argsort(pk[:, 1])[-24:]]
    pk = pk[np.argsort(pk[:, 0])]
    peaks = ' '.join(f'{m:.3f}:{max(1, int(round(i*99)))}' for m, i in pk)
    return f'{FAM[mt[2]]}|{ADDUCTS[min(mt[4], 8)]}|{CE[mt[5]]}|P{prec:.4f}|{peaks}\nSMILES:'


def main():
    t0 = time.monotonic(); S = np.load(D/'spec.npy', mmap_mode='r'); MT = np.load(D/'meta.npy'); ids = pl.read_parquet(D/'ids.parquet')
    sm = ids['smiles'].to_list()
    with Pool(48) as pool:
        can = [x for part in pool.map(canon, [sm[i:i+5000] for i in range(0, len(sm), 5000)]) for x in part]
    rng = np.random.default_rng(20261128)
    order = rng.permutation(len(MT)); seen = {}; tims_first = {}
    for rw in order:   # one spectrum per identity, a timsTOF one preferred
        iid = int(MT[rw, 0])
        if MT[rw, 7] == 1 and iid not in tims_first:
            tims_first[iid] = int(rw)
        seen.setdefault(iid, int(rw))
    pick = {iid: tims_first.get(iid, rw) for iid, rw in seen.items()}
    tr = [(iid, rw) for iid, rw in pick.items() if MT[rw, 1] == 2 and can[iid]]
    rows = [{'iid': iid, 'row': rw, 'split': 'train', 'prompt': prompt(S[rw], MT[rw]), 'target': ' '+can[iid]} for iid, rw in tr]
    pl.DataFrame(rows).write_parquet(OUT/'train.parquet')
    bl = {}
    for rw in np.flatnonzero((MT[:, 1] == 1) & (MT[:, 7] == 1)):   # blind timsTOF: the spectrum with the most peaks
        iid = int(MT[rw, 0])
        if can[iid] and (iid not in bl or MT[rw, 6] > MT[bl[iid], 6]):
            bl[iid] = int(rw)
    ev_ids = sorted(rng.choice(sorted(bl), min(300, len(bl)), replace=False).tolist())
    ev = [{'iid': iid, 'row': bl[iid], 'split': 'blind_timsTOF', 'prompt': prompt(S[bl[iid]], MT[bl[iid]]), 'target': ' '+can[iid],
           'inchikey14': ids['inchikey14'][iid], 'precursor_mz': float(S[bl[iid], 0, 0]), 'adduct': ADDUCTS[min(MT[bl[iid], 4], 8)]} for iid in ev_ids]
    pl.DataFrame(ev).write_parquet(OUT/'eval.parquet')
    print({'train': len(rows), 'train_timsTOF_share': round(float(np.mean([MT[r['row'], 7] for r in rows])), 3), 'eval': len(ev), 'seconds': round(time.monotonic()-t0), 'example': rows[0]['prompt'][:300]+rows[0]['target']})


if __name__ == '__main__':
    main()
