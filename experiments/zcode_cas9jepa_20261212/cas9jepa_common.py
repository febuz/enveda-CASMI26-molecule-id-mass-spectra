"""Gedeelde receptuur voor de cas9jepa-kenmerken (zcode). CPU only; draait op node2.

De route volgt de trainer (cas9_pilot_ddp_lr1e4.py) exact:
* de MultiheadAttention-fastpath staat uit (hoofdstuk 124; de trainer evalueert onder autocast, waar dat pad
  niet wordt genomen);
* een lijst botsingsenergie (stappen-CE) wordt eerst het lijstgemiddelde (trainer r. 137-138) en daarna pas
  strikt gecast. train.parquet heeft List(Float64), dus het model heeft alleen gemiddelden gezien.

parity_k1.py toetst deze functies tegen een onafhankelijke implementatie (claude cas9_rerank.py, ep18, op U0).
"""
import ast
import hashlib
import sys
from pathlib import Path

import numpy as np
import torch

NPEAK = 64
FRAG_BINS, LOSS_BINS = 1500, 500
ADDUCTS = ['[M+H]+', '[M-H]-', '[2M+Na]+', '[M+Na]+', '[2M+H]+', '[M+CH2O2-H]-', '[2M-H]-',
           '[M+NH4]+', '[M+Cl]-', '[M-H2O+H]+', '[M+K]+', '[M]+']          # fpnet v6 production config
META_DIM = 4 + len(ADDUCTS) + 1
TRAINER_SHA = '7a65681794600500'
CFG = {'d': 768, 'layers': 14, 'heads': 12, 'mol_w': 2048, 'mol_blocks': 3}   # '100M'


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def h64(s):
    return int.from_bytes(hashlib.sha256(s.encode()).digest()[:8], 'big')


def ce_of(x):
    """Botsingsenergie zoals de trainer: lijst -> gemiddelde; getal -> float; anders None (onbekend)."""
    if isinstance(x, (list, tuple)):
        vals = [float(v) for v in x if isinstance(v, (int, float)) and not isinstance(v, bool)]
        return float(np.mean(vals)) if vals else None
    return float(x) if isinstance(x, (int, float)) and not isinstance(x, bool) else None


def peaks_of(m, v, p):
    """Verbatim trainer-receptuur."""
    m = np.asarray(m if m is not None else [], np.float64)
    v = np.asarray(v if v is not None else [], np.float64)
    ok = np.isfinite(m) & np.isfinite(v) & (m > 0) & (v > 0) & (m < p - 0.5)
    m, v = m[ok], v[ok]
    if len(v) > NPEAK:
        ix = np.argpartition(v, -NPEAK)[-NPEAK:]
        m, v = m[ix], v[ix]
    if len(v):
        v = np.sqrt(v / v.max())
    return m, v


def meta_vec(prec, pol, ce, adduct):
    a = np.zeros(len(ADDUCTS) + 1, np.float32)
    a[ADDUCTS.index(adduct) if adduct in ADDUCTS else len(ADDUCTS)] = 1.0
    return np.array([prec / 1000.0, pol, 0.0 if ce is None else ce / 100.0,
                     1.0 if ce is None else 0.0, *a], np.float32)


def spec_row(r):
    """(mzs, intensiteiten, precursor, polariteit, ce, adduct) voor één spectrumrij van polars (named)."""
    return (r['ms2_mzs'], r['ms2_normalized_intensities'], float(r['precursor_mz']),
            1.0 if str(r['ionization_mode']).lower() == 'positive' else -1.0,
            ce_of(r.get('collision_energy_ev')), r['adduct'])


def spectrum_inputs(rows):
    """Pakt spectrumrijen (uit spec_row) in de vier invoertensoren van CAS9.encode_spec."""
    M = np.zeros((len(rows), NPEAK), np.float32)
    V = np.zeros((len(rows), NPEAK), np.float32)
    META = np.zeros((len(rows), META_DIM), np.float32)
    PREC = np.zeros(len(rows), np.float32)
    for i, (mzs, its, prec, pol, ce, ad) in enumerate(rows):
        m, v = peaks_of(mzs, its, prec)
        k = min(len(m), NPEAK)
        M[i, :k] = m[:k]
        V[i, :k] = v[:k]
        META[i] = meta_vec(prec, pol, ce, ad)
        PREC[i] = prec
    return M, V, META, PREC


def bin_spec(mzs, its, prec):
    """CPU-dubbel van bin_spec_gpu uit de trainer: amax per fragment- en verliesbin, L2-genormaliseerd."""
    x = np.zeros(FRAG_BINS + LOSS_BINS, np.float32)
    m = np.asarray(mzs, np.float64)
    v = np.asarray(its, np.float64)
    valid = v > 0
    np.maximum.at(x, np.clip(m.astype(np.int64), 0, FRAG_BINS - 1), np.where(valid, v, 0.0))
    loss = prec - m
    li = FRAG_BINS + np.clip(loss.astype(np.int64), 0, LOSS_BINS - 1)
    np.maximum.at(x, li, np.where(valid & (loss > 0) & (loss < LOSS_BINS), v, 0.0))
    n = np.linalg.norm(x)
    return x / n if n > 0 else x


from rdkit import Chem, RDLogger  # noqa: E402
from rdkit.Chem import Descriptors, MACCSkeys, rdFingerprintGenerator, rdMolDescriptors  # noqa: E402
RDLogger.DisableLog('rdApp.*')
_gen_r2 = rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=4096, includeChirality=False)
_gen_r3 = rdFingerprintGenerator.GetMorganGenerator(radius=3, fpSize=2048, includeChirality=False)


def mol_feat(smi):
    """Morgan r2 4096 + Morgan r3 2048 + MACCS 167 + 12 geschaalde descriptors = 6323 (trainerlay-out)."""
    m = Chem.MolFromSmiles(smi)
    if m is None:
        return None
    b2 = np.zeros(4096, np.uint8); b2[list(_gen_r2.GetFingerprint(m).GetOnBits())] = 1
    b3 = np.zeros(2048, np.uint8); b3[list(_gen_r3.GetFingerprint(m).GetOnBits())] = 1
    bm = np.zeros(168, np.uint8)                      # trainer layout: bit b stored at position b, packed to 167
    for bit_i in MACCSkeys.GenMACCSKeys(m).GetOnBits():
        if 0 <= bit_i < 167:
            bm[bit_i] = 1
    mc = bm[:167]
    d = np.array([Descriptors.ExactMolWt(m) / 500.0,
                  rdMolDescriptors.CalcTPSA(m) / 150.0,
                  Descriptors.MolLogP(m) / 5.0,
                  rdMolDescriptors.CalcNumHBD(m) / 5.0,
                  rdMolDescriptors.CalcNumHBA(m) / 10.0,
                  rdMolDescriptors.CalcNumRotatableBonds(m) / 10.0,
                  rdMolDescriptors.CalcNumAromaticRings(m) / 4.0,
                  rdMolDescriptors.CalcNumRings(m) / 5.0,
                  rdMolDescriptors.CalcFractionCSP3(m),
                  m.GetNumHeavyAtoms() / 40.0,
                  rdMolDescriptors.CalcLabuteASA(m) / 200.0,
                  float(Chem.GetFormalCharge(m))], np.float32)
    d = np.clip(np.nan_to_num(d, nan=0.0, posinf=0.0, neginf=0.0), -10.0, 10.0)
    return np.concatenate([b2, b3, mc, d]).astype(np.float32)


def extract_classes(trainer, out):
    """Kopieert de modelklassen letterlijk uit de gepinde trainer-bron naar out/cas9_extract.py."""
    text = Path(trainer).read_text()
    assert sha(trainer).startswith(TRAINER_SHA), sha(trainer)
    want = {'PeakTransformer', 'ResBlock', 'CAS9Spec', 'CAS9', 'ForwardMS2Net'}
    parts = [ast.get_source_segment(text, n) for n in ast.parse(text).body
             if isinstance(n, ast.ClassDef) and n.name in want]
    assert len(parts) == 5, sorted(n.name for n in ast.parse(text).body if isinstance(n, ast.ClassDef))
    header = ('import math\nimport torch\nimport torch.nn as nn\nimport torch.nn.functional as F\n'
              'NBITS_R2 = 4096\nNBITS_R3 = 2048\nNBITS_MACCS = 167\nNDESC = 12\nMOL_DIM = 6323\n'
              'SPEC_BINS = 2000\nFRAG_BINS = 1500\nLOSS_BINS = 500\n')
    (Path(out) / 'cas9_extract.py').write_text(header + '\n\n'.join(parts) + '\n')
    if str(out) not in sys.path:
        sys.path.insert(0, str(out))


def load_cas9(trainer, ckpt, out):
    """CAS9 strikt geladen (pariteit door constructie) op de CPU-route van de trainer: fastpath uit."""
    extract_classes(trainer, out)
    from cas9_extract import CAS9
    torch.backends.mha.set_fastpath_enabled(False)
    model = CAS9(META_DIM, CFG)
    model.load_state_dict(torch.load(ckpt, map_location='cpu', weights_only=True))
    model.eval()
    assert not torch.backends.mha.get_fastpath_enabled(), 'CAS9-CPU-route vereist fastpath uit (hoofdstuk 124)'
    return model


def load_forward(ckpt):
    from cas9_extract import ForwardMS2Net
    fwd = ForwardMS2Net(META_DIM, d=1536)
    fwd.load_state_dict(torch.load(ckpt, map_location='cpu', weights_only=True))
    fwd.eval()
    return fwd
