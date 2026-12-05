"""Path 8 data preparation (Claude, 26-11; AUDIT 'Pre-registration: path 8'). RUN ON COLAB/SERVER ONLY (RDKit), never on the laptop.
Adapted from cubres/enveda-casmi-2026 legacy-v2 (Apache-2.0, see NOTICE): spectra prep, 10407-bit structure fingerprints,
frequency-selected bits, NP/COCONUT validation split, and the train-structures-plus-COCONUT decoy pool. Pickle-free outputs.
Our evaluation identities (union of the given exclusion lists) are removed from training spectra, structures and the pool.
Usage: python ctr_prep.py --train train.parquet --coconut coconut_catalog.parquet --exclude a.json [--exclude b.json] --out DIR"""
from __future__ import annotations
import argparse, hashlib, json, os, sys, time
from multiprocessing import Pool
from pathlib import Path
sys.modules['pandas'] = None
import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq

MAX_PEAKS = 128
ADDUCT_LIST = ["[M+H]+", "[M+NH4]+", "[M+Na]+", "[M+K]+", "[M-H2O+H]+", "[M-2H2O+H]+", "[M]+", "[M-H]-", "[M-H2O-H]-", "[M+CH2O2-H]-",
               "[M+C2H4O2-H]-", "[M+Cl]-", "[M]-", "[M+2H]2+", "[M-2H]-", "[2M+H]+", "[2M+Na]+", "[2M+NH4]+", "[2M-H]-", "[2M+K]+",
               "[2M+CH2O2-H]-", "[2M+C2H4O2-H]-", "[2M+Na-2H]-", "[M+Na-2H]-", "[M-H2O]+", "<unk>"]
ADDUCT_IX = {a: i for i, a in enumerate(ADDUCT_LIST)}
NP_LIBS = {'enveda-np-examples', 'riken', 'gnps', 'massbank', 'mona', 'spectraverse', 'msdial', 'drug_plus', 'masaryk'}
T0 = time.time()


def log(**k):
    print(json.dumps({'t': round(time.time() - T0), **k}, default=str), flush=True)


def instr_family(s):
    if s is None:
        return 4
    t = str(s).lower()
    if 'timstof' in t: return 0
    if any(x in t for x in ('orbitrap', 'qft', 'ftms', 'hybrid ft', 'itft', 'exactive')): return 1
    if 'tof' in t: return 2
    if 'trap' in t or 'qq' in t: return 3
    return 4


def prep_peaks(mz, inten, prec_mz, max_peaks=MAX_PEAKS, floor=1e-3, win=50.0, per_win=8):
    """Filter -> window-diversified top-N -> sort by m/z; returns (mz, sqrt-intensity) (as upstream fpmodel.prep_peaks)."""
    mz = np.asarray(mz, np.float64); it = np.asarray(inten, np.float64)
    if len(mz) == 0 or not np.isfinite(prec_mz):
        return np.zeros(0, np.float32), np.zeros(0, np.float32)
    keep = mz <= prec_mz + 1.5; mz, it = mz[keep], it[keep]
    if len(mz) == 0 or it.max() <= 0:
        return np.zeros(0, np.float32), np.zeros(0, np.float32)
    keep = it >= floor * it.max(); mz, it = mz[keep], it[keep]
    if len(mz) > max_peaks:
        order = np.argsort(-it, kind='stable'); bucket = (mz // win).astype(np.int64); cnt = {}; sel = []
        for i in order:
            b = bucket[i]; c = cnt.get(b, 0)
            if c < per_win:
                cnt[b] = c + 1; sel.append(i)
        sel = np.asarray(sel)
        if len(sel) > max_peaks:
            sel = sel[np.argsort(-it[sel], kind='stable')[:max_peaks]]
        elif len(sel) < max_peaks:
            chosen = set(sel.tolist()); rest = np.asarray([i for i in order if i not in chosen])
            if len(rest): sel = np.concatenate([sel, rest[:max_peaks - len(sel)]])
        mz, it = mz[sel], it[sel]
    o = np.argsort(mz, kind='stable'); mz, it = mz[o], it[o]
    return mz.astype(np.float32), np.sqrt(it / it.max()).astype(np.float32)


def _prep_chunk(args):
    return [prep_peaks(m, i, p) for m, i, p in zip(*args)]


_G = {}


def _fp(smi):
    """10407 bits: Morgan r2 4096 + Morgan r3 4096 + RDKit path (maxPath 6) 2048 + MACCS 167, plus exact mass."""
    from rdkit import Chem, RDLogger
    from rdkit.Chem import rdFingerprintGenerator, MACCSkeys
    from rdkit.Chem.Descriptors import ExactMolWt
    if not _G:
        RDLogger.DisableLog('rdApp.*')
        _G.update(m2=rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=4096), m3=rdFingerprintGenerator.GetMorganGenerator(radius=3, fpSize=4096),
                  rk=rdFingerprintGenerator.GetRDKitFPGenerator(fpSize=2048, maxPath=6))
    m = Chem.MolFromSmiles(smi) if smi else None
    if m is None:
        return None
    try:
        frags = Chem.GetMolFrags(m, asMols=True, sanitizeFrags=False)
        if len(frags) > 1:
            m = max(frags, key=lambda x: x.GetNumHeavyAtoms()); Chem.SanitizeMol(m)
        fp = np.concatenate([_G['m2'].GetFingerprintAsNumPy(m).astype(np.uint8), _G['m3'].GetFingerprintAsNumPy(m).astype(np.uint8),
                             _G['rk'].GetFingerprintAsNumPy(m).astype(np.uint8), np.asarray(MACCSkeys.GenMACCSKeys(m), dtype=np.uint8)])
        charged = any(a.GetFormalCharge() != 0 for a in m.GetAtoms())
        return fp, float(ExactMolWt(m)), charged
    except Exception:
        return None


_SELG = None


def _fp_sel(smi):
    r = _fp(smi)
    return None if r is None else (np.packbits(r[0][_SELG]), r[1], r[2])


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 22), b''):
            h.update(b)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--train', type=Path, required=True); ap.add_argument('--coconut', type=Path, required=True)
    ap.add_argument('--exclude', type=Path, action='append', required=True); ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--workers', type=int, default=os.cpu_count() or 4); ap.add_argument('--n-val-extra', type=int, default=2500)
    a = ap.parse_args(); a.out.mkdir(parents=True, exist_ok=True)
    EXCL = set()
    for p in a.exclude:
        EXCL |= {str(x)[:14] for x in json.loads(p.read_text())}
    log(stage='exclusions', n=len(EXCL), files=[str(p) for p in a.exclude])
    # ---- spectra and metadata (pyarrow, flat arrays) ----
    cols = ['inchikey14', 'normalized_smiles', 'ingest_lib', 'adduct', 'precursor_mz', 'instrument_type', 'ionization_mode', 'collision_energy_ev',
            'precursor_error_ppm', 'ms2_mzs', 'ms2_normalized_intensities']
    t = pq.read_table(a.train, columns=cols)
    mzc = t.column('ms2_mzs').combine_chunks(); itc = t.column('ms2_normalized_intensities').combine_chunks()
    off = mzc.offsets.to_numpy().astype(np.int64); AMZ = mzc.values.to_numpy(zero_copy_only=False).astype(np.float32)
    AIN = itc.values.to_numpy(zero_copy_only=False).astype(np.float32)
    ik = np.asarray([None if x is None else str(x)[:14] for x in t.column('inchikey14').to_pylist()], dtype=object)
    smi = t.column('normalized_smiles').to_pylist(); lib = np.asarray(t.column('ingest_lib').cast(pa.string()).to_pylist(), dtype=object)
    add = t.column('adduct').cast(pa.string()).to_pylist(); prec = t.column('precursor_mz').to_numpy(zero_copy_only=False).astype(np.float64)
    ins = np.asarray([instr_family(s) for s in t.column('instrument_type').to_pylist()], dtype=np.int8)
    mode = np.asarray([1.0 if str(m) == 'positive' else -1.0 for m in t.column('ionization_mode').to_pylist()], dtype=np.float32)
    ce = np.asarray([float(np.mean(v)) if v else -1.0 for v in t.column('collision_energy_ev').to_pylist()], dtype=np.float32)
    ppm = t.column('precursor_error_ppm').to_numpy(zero_copy_only=False).astype(np.float64)
    n = len(off) - 1; del t; log(stage='loaded', spectra=n, peaks=len(AMZ))
    # ---- structures (excluded identities removed) ----
    seen = {}
    for k, s in zip(ik, smi):
        if k and s and k not in seen and k not in EXCL:
            seen[k] = s
    keys = sorted(seen)
    with Pool(a.workers) as p:
        res = p.map(_fp, [seen[k] for k in keys], chunksize=500)
    ok = [i for i, r in enumerate(res) if r is not None]
    K = np.asarray([keys[i] for i in ok]); FP = np.stack([res[i][0] for i in ok]); TMASS = np.asarray([res[i][1] for i in ok]); del res
    freq = FP.mean(0); SEL = np.where((freq >= 0.005) & (freq <= 0.995))[0]; FPS = FP[:, SEL]; del FP
    log(stage='structures', n=len(K), selected_bits=len(SEL))
    key2six = {k: i for i, k in enumerate(K)}
    six = np.asarray([key2six.get(k, -1) if k else -1 for k in ik], dtype=np.int32)
    npk = np.diff(off)
    good = np.isfinite(prec) & (npk >= 3) & ~(np.isfinite(ppm) & (np.abs(ppm) > 20)) & (six >= 0)
    idx = np.where(good)[0]; log(stage='usable_spectra', n=len(idx), excluded_spectra=int(sum(1 for k in ik if k in EXCL)))
    # ---- split: NP-library structures that are also in COCONUT (upstream rule), on the non-excluded set ----
    cat = pq.read_table(a.coconut); names = cat.column_names; log(stage='coconut_schema', columns=names)
    kcol = next(c for c in ('raw_key', 'inchikey14', 'ik14', 'inchikey', 'key') if c in names)
    scol = next(c for c in ('smiles', 'canonical_smiles', 'normalized_smiles', 'smiles_canonical') if c in names)
    ckeys = [None if x is None else str(x)[:14] for x in cat.column(kcol).to_pylist()]; csmi = cat.column(scol).to_pylist(); del cat
    coco = set(k for k in ckeys if k)
    np_keys = sorted({ik[i] for i in idx if lib[i] in NP_LIBS and ik[i] in coco})
    forced = {ik[i] for i in idx if lib[i] == 'enveda-np-examples'}
    rng = np.random.default_rng(0); cand = np.asarray([k for k in np_keys if k not in forced])
    VAL = forced | set(rng.choice(cand, size=min(a.n_val_extra, len(cand)), replace=False).tolist())
    is_val = np.asarray([ik[i] in VAL for i in idx]); log(stage='split', val_structures=len(VAL), forced=len(forced), val_spectra=int(is_val.sum()))
    # ---- peaks ----
    CH = 20000; chunks = [([AMZ[off[i]:off[i + 1]] for i in idx[s:s + CH]], [AIN[off[i]:off[i + 1]] for i in idx[s:s + CH]], [prec[i] for i in idx[s:s + CH]])
                          for s in range(0, len(idx), CH)]
    out = []
    with Pool(a.workers) as p:
        for r in p.imap(_prep_chunk, chunks):
            out.extend(r)
    del chunks, AMZ, AIN
    lens = np.asarray([len(m) for m, _ in out], dtype=np.int64); noff = np.zeros(len(out) + 1, np.int64); np.cumsum(lens, out=noff[1:])
    FMZ = np.concatenate([m for m, _ in out]).astype(np.float32); FIT = np.concatenate([i for _, i in out]).astype(np.float32); del out
    ad = np.asarray([ADDUCT_IX.get(add[i], ADDUCT_IX['<unk>']) for i in idx], dtype=np.int16)
    np.savez(a.out / 'spec.npz', off=noff, mz=FMZ, it=FIT, prec=prec[idx].astype(np.float32), ad=ad, ins=ins[idx], ce=ce[idx], mode=mode[idx],
             six=six[idx], is_val=is_val, src=idx.astype(np.int64))
    np.savez(a.out / 'structs.npz', keys=K.astype('U14'), sel=SEL.astype(np.int32), fp=np.packbits(FPS, axis=1), mass=TMASS, nbits=np.int32(len(SEL)))
    log(stage='spec_saved', spectra=len(idx), peaks=len(FMZ))
    # ---- pool: train structures + COCONUT not in train and not excluded ----
    trainset = set(K.tolist()); seen_c = {}
    for k, s in zip(ckeys, csmi):
        if k and s and k not in trainset and k not in EXCL and k not in seen_c:
            seen_c[k] = s
    ck = sorted(seen_c)
    global _SELG
    _SELG = SEL   # inherited by the forked workers: they return packed selected bits only (memory)
    with Pool(a.workers) as p:
        res = p.map(_fp_sel, [seen_c[k] for k in ck], chunksize=500)
    okc = [i for i, r in enumerate(res) if r is not None and not r[2]]
    CFP = np.stack([res[i][0] for i in okc]); CMASS = np.asarray([res[i][1] for i in okc]); CK = np.asarray([ck[i] for i in okc]); del res
    PFP = np.concatenate([np.packbits(FPS, axis=1), CFP]); PMASS = np.concatenate([TMASS, CMASS]); PK = np.concatenate([K, CK]).astype('U14')
    PSRC = np.concatenate([np.zeros(len(K), np.int8), np.ones(len(CK), np.int8)])
    g = np.isfinite(PMASS) & (PMASS >= 80) & (PMASS <= 1400); o = np.argsort(PMASS[g], kind='stable')
    np.savez(a.out / 'pool.npz', fp=PFP[g][o], mass=PMASS[g][o], keys=PK[g][o], src=PSRC[g][o], nbits=np.int32(len(SEL)))
    assert not (set(PK[g].tolist()) & EXCL), 'excluded identity in pool'
    man = {'inputs': {'train': sha(a.train), 'coconut': sha(a.coconut), 'exclude': {str(p): sha(p) for p in a.exclude}}, 'excluded_identities': len(EXCL),
           'structures': len(K), 'selected_bits': int(len(SEL)), 'spectra': int(len(idx)), 'val_structures': len(VAL), 'pool': int(g.sum()),
           'pool_coconut': int(PSRC[g].sum()), 'outputs': {f: sha(a.out / f) for f in ('spec.npz', 'structs.npz', 'pool.npz')}, 'seconds': round(time.time() - T0),
           'pandas_imported': False, 'nist': 'none (train.parquet + COCONUT only)'}
    (a.out / 'prep_manifest.json').write_text(json.dumps(man, indent=1)); log(stage='done', **{k: v for k, v in man.items() if k != 'outputs'})


if __name__ == '__main__':
    main()
