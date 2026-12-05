"""Generate cas9_overlay.py from the CAS9 training code (Claude, 01-12; issue #15; V28b). Run on node2: python3 make_cas9_overlay.py OUT"""
import ast, json, pathlib, sys
SRC = pathlib.Path('/mnt/pmem1/casmi26/src')
s = (SRC/'cas9_pilot.py').read_text(); cut = s.rfind('\n# ====', 0, s.index('# TRAIN 1: Pad 7a')); pre = s[:cut]; src = pre.splitlines(); t = ast.parse(pre)
parts = ['\n'.join(src[n.lineno-1:n.end_lineno]) for n in t.body if (isinstance(n, ast.ClassDef) and n.name in {'ResBlock', 'CAS9Spec', 'CAS9'}) or (isinstance(n, ast.FunctionDef) and n.name == 'peaks_of')]
assert len(parts) == 4, len(parts)
b = (SRC/'build_pc_index.py').read_text(); bs = b.splitlines()
feats = ['\n'.join(bs[n.lineno-1:n.end_lineno]) for n in ast.parse(b).body if isinstance(n, ast.FunctionDef) and n.name == 'feats'][0]
v6 = json.loads(next(pathlib.Path('/home/knight2/casmi26/data/v6').rglob('fpnet_config.json')).read_text())
HDR = '''"""CAS9 inference overlay (Claude, 01-12; issue #15; V28b). Own code: model classes and peaks_of verbatim from cas9_pilot.py, feats verbatim from
build_pc_index.py, plus glue. The torch MHA fast path is disabled (AUDIT 30-11: it breaks the float per-head attention bias on CPU).
CUDA: autocast like the training path; CPU: fp32 with the fast path off."""
import hashlib, math
import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
torch.backends.mha.set_fastpath_enabled(False)
NBITS_R2, NBITS_R3, NBITS_MACCS, NDESC = 4096, 2048, 167, 12
MOL_DIM = NBITS_R2 + NBITS_R3 + NBITS_MACCS + NDESC
NPEAK = 64
CAS9_30M = dict(d=512, layers=8, heads=8, mol_w=1024, mol_blocks=2)
ADDUCTS = %s
META_DIM = 4 + len(ADDUCTS) + 1
''' % repr(list(v6['adducts']))
GLUE = '''

def load(ckpt, device):
    m = CAS9(META_DIM, CAS9_30M).to(device).eval()
    m.load_state_dict(torch.load(ckpt, map_location='cpu', weights_only=True), strict=True)
    return m


def mol_x(smiles):
    """Unpacked molecule vectors as in the CAS9 cache: r2 4096, r3 2048, MACCS bits 0..166, 12 descriptors."""
    out = feats(list(smiles)); r2, r3, mc, de = out[2], out[3], out[4], out[5]
    ok = np.asarray(out[6], bool) if len(out) > 6 else np.ones(len(smiles), bool)
    X = np.concatenate([np.unpackbits(r2, axis=1)[:, :NBITS_R2], np.unpackbits(r3, axis=1)[:, :NBITS_R3],
                        np.unpackbits(mc, axis=1)[:, :NBITS_MACCS], de.astype(np.float32)], 1).astype(np.float32)
    return X, ok


def spec_batch(spectra):
    """CAS9 META rule (cas9_pool_test.query_arrays): P/1000, polarity +-1, CE/100 (list mean), CE missing flag, adduct one-hot (+other)."""
    M, V, X, P, W = [], [], [], [], []
    for s in spectra:
        p = float(s['precursor_mz']); pm, pv = peaks_of(s['ms2_mzs'], s['ms2_normalized_intensities'], p)
        if len(pm) == 0:
            continue
        m = np.zeros(NPEAK, np.float32); v = np.zeros(NPEAK, np.float32); m[:len(pm)] = pm; v[:len(pv)] = pv
        ce = s.get('collision_energy_ev')
        if isinstance(ce, (list, tuple, np.ndarray)):
            ce = float(np.mean([float(c) for c in ce])) if len(ce) else float('nan')
        ce = float(ce) if ce is not None else float('nan')
        ad = np.zeros(len(ADDUCTS) + 1, np.float32); a_ = str(s.get('adduct') or ''); ad[ADDUCTS.index(a_) if a_ in ADDUCTS else len(ADDUCTS)] = 1.
        pol = 1.0 if str(s.get('ionization_mode') or '').lower() == 'positive' else -1.0
        X.append(np.r_[np.float32(p / 1000.), np.float32(pol), np.float32(0. if not np.isfinite(ce) else ce / 100.), np.float32(not np.isfinite(ce)), ad].astype(np.float32))
        M.append(m); V.append(v); P.append(np.float32(p)); W.append(math.log1p(len(pm)))
    if not M:
        return None
    W = np.asarray(W); W = W / W.sum()
    return np.stack(M), np.stack(V), np.stack(X), np.asarray(P, np.float32), W


@torch.inference_mode()
def scores(model, spectra, smiles, device):
    """Per candidate: sum_s w_s cos(z_spec_s, z_mol), the CAS9 pool-test score. Raises if no spectrum is usable."""
    sb = spec_batch(spectra)
    if sb is None:
        raise ValueError('no usable spectra')
    Xm, ok = mol_x(smiles)
    t = [torch.from_numpy(a).to(device) for a in sb[:4]]
    if device.type == 'cuda':
        with torch.autocast('cuda', dtype=torch.bfloat16 if torch.cuda.is_bf16_supported() else torch.float16):
            zs = model.encode_spec(*t).float(); zm = model.encode_mol(torch.from_numpy(Xm).to(device)).float()
    else:
        zs = model.encode_spec(*t).float(); zm = model.encode_mol(torch.from_numpy(Xm).to(device)).float()
    out = (torch.from_numpy(sb[4]).float().to(device) @ (zs @ zm.T)).cpu().numpy().astype(np.float64)
    out[~ok] = np.nan
    return out
'''
mod = HDR + '\n\n' + feats + '\n\n' + '\n\n'.join(parts) + GLUE
ast.parse(mod); pathlib.Path(sys.argv[1]).write_text(mod); print('written', len(mod))
