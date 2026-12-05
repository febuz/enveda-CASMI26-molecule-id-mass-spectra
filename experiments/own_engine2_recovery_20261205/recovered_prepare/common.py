"""Own raw-data contracts; no prepared upstream data or model files are read."""
import hashlib
import json
from pathlib import Path
import numpy as np

ADDUCTS = ['[M+H]+','[M+NH4]+','[M+Na]+','[M+K]+','[M-H2O+H]+','[M-2H2O+H]+','[M]+',
           '[M-H]-','[M-H2O-H]-','[M+CH2O2-H]-','[M+C2H4O2-H]-','[M+Cl]-','[M]-',
           '[M+2H]2+','[M-2H]-','[2M+H]+','[2M+Na]+','[2M+NH4]+','[2M-H]-','[2M+K]+',
           '[2M+CH2O2-H]-','[2M+C2H4O2-H]-','[2M+Na-2H]-','[M+Na-2H]-','[M-H2O]+','<unk>']


def own_sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def own_write(path, value):
    Path(path).write_text(json.dumps(value, indent=2, allow_nan=False)+'\n')


def own_hash(text):
    return int.from_bytes(hashlib.sha256(text.encode()).digest()[:8], 'big')


def own_role(key, salt):
    r = own_hash(salt+'|'+key) % 10000
    return 'train' if r < 8500 else 'ranker' if r < 9500 else 'dev' if r < 9800 else 'holdout'


def own_structure(smiles):
    from rdkit import Chem, RDLogger
    from rdkit.Chem import rdMolDescriptors, rdFingerprintGenerator, MACCSkeys
    from rdkit.Chem.MolStandardize import rdMolStandardize
    RDLogger.DisableLog('rdApp.*')
    try:
        mol = Chem.MolFromSmiles(smiles)
        if mol is None:
            return None
        Chem.RemoveStereochemistry(mol)
        mol = rdMolStandardize.TautomerEnumerator().Canonicalize(mol)
        key = Chem.MolToInchiKey(mol).split('-')[0]
        if len(key) != 14:
            return None
        canonical = Chem.MolToSmiles(mol, isomericSmiles=False)
        generators = [rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=4096),
                      rdFingerprintGenerator.GetMorganGenerator(radius=3, fpSize=4096),
                      rdFingerprintGenerator.GetRDKitFPGenerator(fpSize=2048, maxPath=6)]
        bits = np.concatenate([g.GetFingerprintAsNumPy(mol) for g in generators]+
                              [np.asarray(MACCSkeys.GenMACCSKeys(mol), dtype=np.uint8)])
        return key, canonical, rdMolDescriptors.CalcExactMolWt(mol), np.packbits(bits)
    except (ValueError, RuntimeError, TypeError):
        return None


def own_peaks(mz, intensity, precursor, limit=128):
    m = np.asarray([] if mz is None else mz, dtype=np.float64)
    v = np.asarray([] if intensity is None else intensity, dtype=np.float64)
    if len(m) != len(v) or not np.isfinite(precursor):
        return np.empty(0, np.float32), np.empty(0, np.float32)
    keep = np.isfinite(m) & np.isfinite(v) & (m > 0) & (v > 0) & (m <= precursor+1.5)
    m, v = m[keep], v[keep]
    if not len(v):
        return np.empty(0, np.float32), np.empty(0, np.float32)
    keep = v >= v.max()*0.001
    m, v = m[keep], v[keep]
    if len(v) > limit:
        order = np.lexsort((m, -v)); counts = {}; chosen = []
        for i in order:
            bucket = int(m[i]//50)
            if counts.get(bucket, 0) < 8:
                counts[bucket] = counts.get(bucket, 0)+1; chosen.append(int(i))
        chosen = chosen[:limit]
        selected = set(chosen)
        chosen += [int(i) for i in order if i not in selected][:limit-len(chosen)]
        m, v = m[chosen], v[chosen]
    order = np.argsort(m, kind='stable')
    return m[order].astype(np.float32), np.sqrt(v[order]/v.max()).astype(np.float32)


def own_instrument(text):
    t = str(text).lower()
    return 0 if 'timstof' in t else 1 if any(s in t for s in ['orbitrap','qft','ftms','exactive','itft']) else 2 if 'tof' in t else 3 if any(s in t for s in ['trap','qq']) else 4


def own_energy(value):
    if isinstance(value, (list, tuple)):
        values = [own_energy(x) for x in value]
        return float(np.mean(values)) if values else 25.0
    try:
        x = float(value)
        return x if np.isfinite(x) and x >= 0 else 25.0
    except (TypeError, ValueError):
        return 25.0
