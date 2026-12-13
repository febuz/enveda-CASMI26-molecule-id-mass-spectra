"""UltraMS channel for dj_slag v2. Frozen UltraMS-Unsupervised spectrum embeddings (Apache-2.0), mapped by the own U-head; formulas of the V39z channel."""
import hashlib, importlib.util, json, math, sys
from pathlib import Path
import numpy as np

UMS_SHA = '33fee6cde5e9847b011cb0ff1ca7c3c621db95990c0b2730597f6f434e795d36'
WHEEL_SHA = 'ae28da50427bf805ae6327742cc1ca8fdd0f2fc75c6ace1d08b070ff2712640e'
HEAD_SHA = '68971f658444867acc01b670da94ae46c5d462f57c362ca222c61f93e79ba675'


def sha(p):
    with open(p, 'rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def load_ultrams(folder):
    import torch
    model_pt, wheel = Path(folder) / 'model.pt', next(Path(folder).glob('ultrams-*.whl'))
    assert sha(model_pt) == UMS_SHA and sha(wheel) == WHEEL_SHA, 'UltraMS asset hash mismatch'
    sys.modules.setdefault('pandas', None)   # transformers -> sklearn imports pandas optionally; keep the notebook free of pandas
    sys.path.insert(0, str(wheel))
    from ultrams.inference import UltraMS
    payload, orig = torch.load(model_pt, map_location='cpu', weights_only=True), torch.load
    try:
        torch.load = lambda *a, **k: payload   # the package calls torch.load(weights_only=False); give it the safe payload
        m = UltraMS.from_checkpoint(str(model_pt), device='cpu')
    finally:
        torch.load = orig
    return m.eval()


def load_head(folder):
    import torch
    from torch import nn
    import torch.nn.functional as NF
    f = Path(folder); cfg = json.loads((f / 'head_config.json').read_text())
    assert sha(f / 'uhead.pt') == cfg['uhead_sha256'] == HEAD_SHA, 'U-head hash mismatch'

    class ResBlock(nn.Module):
        def __init__(self, d, dropout=0.15):
            super().__init__()
            self.net = nn.Sequential(nn.LayerNorm(d), nn.Linear(d, d), nn.GELU(), nn.Dropout(dropout), nn.Linear(d, d), nn.Dropout(dropout))

        def forward(self, x):
            return x + self.net(x)

    class UHead(nn.Module):
        def __init__(self, meta_dim, mol_dim, nbits, w=1024, emb=512, ums_dim=1024):
            super().__init__()
            self.spec_in = nn.Sequential(nn.LayerNorm(ums_dim + meta_dim), nn.Linear(ums_dim + meta_dim, w), nn.GELU())
            self.spec_res = nn.Sequential(ResBlock(w, 0.1), ResBlock(w, 0.1))
            self.spec_out = nn.Sequential(nn.LayerNorm(w), nn.Linear(w, emb))
            self.fp_head = nn.Sequential(nn.Linear(w, 2048), nn.GELU(), nn.Linear(2048, nbits))
            self.mol_in = nn.Sequential(nn.Linear(mol_dim, w), nn.GELU(), nn.LayerNorm(w), nn.Dropout(0.1))
            self.mol_res = nn.Sequential(ResBlock(w, 0.1), ResBlock(w, 0.1))
            self.mol_out = nn.Sequential(nn.LayerNorm(w), nn.Linear(w, emb))
            self.logit_scale = nn.Parameter(torch.tensor(math.log(14.0)))

        def encode_uspec(self, e, meta):
            return NF.normalize(self.spec_out(self.spec_res(self.spec_in(torch.cat([e.float(), meta.float()], 1)))).float(), dim=-1, eps=1e-6)

        def encode_mol(self, x):
            return NF.normalize(self.mol_out(self.mol_res(self.mol_in(x))).float(), dim=-1, eps=1e-6)

    h = UHead(cfg['meta_dim'], cfg['mol_dim'], cfg['nbits_fp']); h.load_state_dict(torch.load(f / 'uhead.pt', map_location='cpu', weights_only=True)); return h.eval(), cfg


def read(t, adducts):
    """t: polars frame with the test spectra -> spectra, META, peak counts, usable flag."""
    n, ix = t.height, {a: i for i, a in enumerate(adducts)}; ce = np.full(n, np.nan)
    if 'collision_energy_ev' in t.columns:
        for j, v in enumerate(t['collision_energy_ev'].to_list()):
            if isinstance(v, (list, tuple)):
                x = [float(q) for q in v if q is not None]; ce[j] = float(np.mean(x)) if x else np.nan
            elif v is not None:
                try: ce[j] = float(v)
                except (TypeError, ValueError): pass
    P = np.asarray([float(p) if p is not None else np.nan for p in t['precursor_mz'].to_list()], np.float32); pol = np.asarray([str(x).lower() == 'positive' for x in t['ionization_mode'].to_list()], np.float32)*2 - 1
    ad = np.zeros((n, len(adducts) + 1), np.float32); ad[np.arange(n), [ix.get(x, len(adducts)) for x in t['adduct'].to_list()]] = 1.
    META = np.c_[P/1000., pol, np.nan_to_num(ce/100.), np.isnan(ce).astype(np.float32), ad].astype(np.float32); spectra, npk, ok = [], np.zeros(n, np.float32), np.zeros(n, bool)
    for j, (a, b) in enumerate(zip(t['ms2_mzs'].to_list(), t['ms2_normalized_intensities'].to_list())):
        mz, it = np.asarray(a or [], np.float32), np.asarray(b or [], np.float32); k = np.isfinite(mz) & np.isfinite(it); mz, it = mz[k], it[k]; c = int((mz > 0).sum())
        spectra.append((mz, it, P[j])); npk[j] = min(150, c); ok[j] = c >= 3 and bool(np.isfinite(P[j])) and P[j] > 0
    return spectra, META, npk, ok


def score(*args, **kw):
    """_score, and afterwards the pandas placeholder is gone again: the last notebook cell requires that the name is not in sys.modules."""
    try:
        return _score(*args, **kw)
    finally:
        if 'pandas' in sys.modules and sys.modules['pandas'] is None: del sys.modules['pandas']


def _score(t, ids, st, row, feats, ums_dir, head_dir, check=lambda: None):
    """Score per candidate row: sum_i w_i cos(z_i, e_c), w = log1p(peaks) normalised. feats = (r2, r3, maccs, descriptors) of the unique SMILES, row = index into them."""
    import torch
    head, cfg = load_head(head_dir); ums = load_ultrams(ums_dir); col = ums.batch_converter(); spectra, META, npk, ok = read(t, cfg['adducts']); Q = np.zeros((len(spectra), 512), np.float32); ix = np.flatnonzero(ok)
    ix = ix[np.argsort(npk[ix], kind='stable')]   # equal lengths together: less padding
    with torch.inference_mode():
        for k in range(0, len(ix), 16):
            check(); ii = ix[k:k+16]; b = col([{'mz': spectra[i][0], 'intensity': spectra[i][1], 'precursor_mz': float(spectra[i][2])} for i in ii]); Q[ii] = head.encode_uspec(ums(b['peaks'], b['attention_mask'], b['precursor_mz']), torch.from_numpy(META[ii])).numpy()
        Z = []
        for k in range(0, len(feats[0]), 2048):
            check(); f = [x[k:k+2048] for x in feats]; X = np.c_[np.unpackbits(f[0], axis=1)[:, :4096], np.unpackbits(f[1], axis=1)[:, :2048], np.unpackbits(f[2], axis=1)[:, :167], f[3].astype(np.float16)].astype(np.float32); Z.append(head.encode_mol(torch.from_numpy(X)).numpy())
    Z = np.concatenate(Z); good = feats[3][:, 0] > 0; by, v = {}, np.full(len(row), np.nan); [by.setdefault(m, []).append(j) for j, m in enumerate(t['molecule_id'].to_list()) if ok[j]]
    for m, a, b in zip(ids, st[:-1], st[1:]):
        js = by.get(m)
        if js: w = np.log1p(np.maximum(npk[js], 1.)); w = w/w.sum(); g = good[row[a:b]]; v[a:b][g] = (Z[row[a:b]]@(w@Q[js]))[g]
    return v, int(ok.sum())
