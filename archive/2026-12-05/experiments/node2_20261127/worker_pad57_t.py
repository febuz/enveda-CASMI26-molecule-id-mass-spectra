"""Colab A100 Proof — Pad 5 (Fast Neural Forward-MS2) + Pad 7 (Hard-Isomer Contrastive Bi-Encoder & Energy/Adduct JEPA World Model).

Strict zero-trust & anti-leakage design:
  - 0 NIST, 0 CONFIRM-200, 0 pandas, pinned rdkit==2026.3.3
  - Excludes exact 3,110 identities from casmi26-fpnet-foldsafe-v5 / casmi26-v24-fpnet-v6-highres-gpu
  - Strict 3-way identity-disjoint split (addresses Codex #534/#536):
      * train_ids:      h64(ik14+'fpval') % 100 >= 3   (~97% of fold-safe identities)
      * dev_sel_ids:    h64(ik14+'fpval') % 100 == 0   (epoch & blend-weight selection ONLY)
      * blind_test_ids: h64(ik14+'fpval') % 100 in {1,2} (SINGLE blind paired gate vs FPNet-v6!)
  - Zero ProcessPoolExecutor fork inside IPython; frequent flush=True heartbeats.
"""
import gc, hashlib, json, math, os, subprocess, sys, tarfile, time, zipfile
from pathlib import Path

assert (
    bool(os.environ.get('KAGGLE_API_TOKEN', '').strip())
    or (Path.home() / '.kaggle/access_token').exists()
    or (Path.home() / '.kaggle/kaggle.json').exists()
), 'Missing Kaggle creds: set KAGGLE_API_TOKEN via Colab User Secrets (no token file upload).'
if not os.environ.get('KAGGLE_API_TOKEN') and (Path.home() / '.kaggle/access_token').exists():
    os.environ['KAGGLE_API_TOKEN'] = (Path.home() / '.kaggle/access_token').read_text().strip()

os.environ["PATH"] = str(Path.home() / ".local/bin") + ":" + os.environ.get("PATH", "")

import numpy as np
import polars as pl
import pyarrow.parquet as pq
import torch
import torch.nn as nn
import torch.nn.functional as F

assert 'pandas' not in sys.modules
assert torch.cuda.is_available(), 'GPU required (A100/L4)!'

t0 = time.monotonic()
DEV = 'cuda'
GPU_NAME = torch.cuda.get_device_name(0)
USE_BF16 = torch.cuda.is_bf16_supported()
AMP_DTYPE = torch.bfloat16 if USE_BF16 else torch.float16
IS_A100 = any(k in GPU_NAME.upper() for k in ('A100', 'H100', 'A6000'))
print(f"torch {torch.__version__} | GPU: {GPU_NAME} | bf16: {USE_BF16} | A100_mode: {IS_A100}", flush=True)

NBITS_R2, NBITS_R3, NBITS_MACCS, NDESC = 4096, 2048, 167, 12
MOL_DIM = NBITS_R2 + NBITS_R3 + NBITS_MACCS + NDESC  # 6323
NPEAK, FRAG_BINS, LOSS_BINS = 64, 1500, 500
SPEC_BINS = FRAG_BINS + LOSS_BINS  # 2000

EPOCHS_BIENC = 10 if IS_A100 else 6
EPOCHS_FWD = 10 if IS_A100 else 6
# --- Pad57-T (Claude 28-11): transfer learning on our problem (Bruker/timsTOF), from the locked Pad57 checkpoints ---
import os
MODE = os.environ.get('P57T_MODE', 'bienc'); assert MODE in ('bienc', 'fwd'); EP_T = int(os.environ.get('P57T_EPOCHS', '3'))
EPOCHS_BIENC = EP_T if MODE == 'bienc' else 0; EPOCHS_FWD = EP_T if MODE == 'fwd' else 0
INIT_DIR = Path(os.environ.get('P57T_INIT', '/mnt/pmem1/casmi26/runs/pad57_a2b/eval_asset'))
FREEZE = int(os.environ.get('P57T_FREEZE', '3')); TIMS_W = int(os.environ.get('P57T_TIMSW', '3')); AUG_P = float(os.environ.get('P57T_AUG', '0.5'))
BS_BIENC = 1024 if IS_A100 else 512
BS_FWD = 1024 if IS_A100 else 512

ROOT_N2 = Path('/home/knight2/casmi26')
WORK = ROOT_N2 / f'runs/pad57_t_{MODE}'
DATA = ROOT_N2 / 'data'
OUT = WORK / 'out'
for d in (DATA, OUT):
    d.mkdir(parents=True, exist_ok=True)

# 1. Download competition train.parquet + FPNet-v6 High-Res (<10 files)
if not (DATA / 'train.parquet').exists():
    print("Downloading train.parquet...", flush=True)
    from kaggle.api.kaggle_api_extended import KaggleApi
    _kapi = KaggleApi(); _kapi.authenticate()
    _kapi.competition_download_file('enveda-CASMI26-molecule-id-mass-spectra', 'train.parquet', path=str(DATA), quiet=False)
    for z in DATA.glob('*.zip'):
        print(f"Extracting {z.name}...", flush=True)
        zipfile.ZipFile(z).extractall(DATA)
        z.unlink()

V6_DIR = DATA / 'v6'
V6_DIR.mkdir(parents=True, exist_ok=True)
if not any(V6_DIR.rglob('fpnet_config.json')):
    print("Downloading develuse/casmi26-v24-fpnet-v6-highres-gpu...", flush=True)
    from kaggle.api.kaggle_api_extended import KaggleApi
    _kapi = KaggleApi(); _kapi.authenticate()
    _kapi.kernels_output('develuse/casmi26-v24-fpnet-v6-highres-gpu', path=str(V6_DIR), force=True, quiet=False)
V6_ROOT = next(V6_DIR.rglob('fpnet_config.json')).parent
v6_cfg = json.loads((V6_ROOT / 'fpnet_config.json').read_text())
EXCL_JSON = next(V6_DIR.rglob('fpnet_excluded_identities.json'))
enveda_ids = set(json.loads(EXCL_JSON.read_text()))
TRAIN_PQ = next(DATA.rglob('train.parquet'))
print(f"Downloads ready in {time.monotonic()-t0:.1f}s | exclusions={len(enveda_ids)}", flush=True)

def h64(s: str) -> int:
    return int.from_bytes(hashlib.sha256(s.encode()).digest()[:8], 'big')

def peaks_of(m, v, p):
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

# 2. Load fold-safe metadata & build multi-view molecular features (single-process, no fork)
schema = pq.read_schema(TRAIN_PQ).names
has_ce = 'collision_energy_ev' in schema
cols = ['ingest_lib', 'normalized_smiles', 'inchikey14', 'molecular_formula', 'adduct', 'ionization_mode', 'precursor_mz', 'instrument_type']
meta = pl.read_parquet(TRAIN_PQ, columns=cols + (['collision_energy_ev'] if has_ce else [])).with_row_index('row_id')
if has_ce and isinstance(meta.schema['collision_energy_ev'], (pl.List, pl.Array)):
    meta = meta.with_columns(pl.col('collision_energy_ev').list.mean())
meta = meta.filter(~pl.col('inchikey14').is_in(list(enveda_ids)))
ids = meta.group_by('inchikey14', maintain_order=True).agg(
    pl.col('normalized_smiles').first(),
    pl.col('molecular_formula').first(),
)
n_ids = ids.height
print(f"Fold-safe rows={meta.height:,} | unique identities={n_ids:,}", flush=True)

from rdkit import Chem, RDLogger
from rdkit.Chem import Descriptors, MACCSkeys, rdFingerprintGenerator, rdMolDescriptors
RDLogger.DisableLog('rdApp.*')
gen_r2 = rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=NBITS_R2, includeChirality=False)
gen_r3 = rdFingerprintGenerator.GetMorganGenerator(radius=3, fpSize=NBITS_R3, includeChirality=False)

fp_r2 = np.zeros((n_ids, NBITS_R2 // 8), np.uint8)
fp_r3 = np.zeros((n_ids, NBITS_R3 // 8), np.uint8)
fp_maccs = np.zeros((n_ids, (NBITS_MACCS + 7) // 8), np.uint8)
desc_mat = np.zeros((n_ids, NDESC), np.float32)
ok = np.zeros(n_ids, bool)

# RAM prep cache (Claude 28-11; owner: 'nut het brede RAM uit'): mol features + spectrum arrays built once in /dev/shm, reused by every run
CACHE = Path(os.environ.get('PREP_CACHE', '/dev/shm/casmi26_prep_v1')); CACHE.mkdir(parents=True, exist_ok=True)
_IDS_SHA = hashlib.sha256('\n'.join(ids['inchikey14'].to_list()).encode()).hexdigest()
_MOL_CACHED = (CACHE / 'mol.done').exists() and (CACHE / 'mol.done').read_text().strip() == _IDS_SHA
if _MOL_CACHED:
    fp_r2, fp_r3, fp_maccs, desc_mat, ok = [np.load(CACHE / f'{k}.npy') for k in ('fp_r2', 'fp_r3', 'fp_maccs', 'desc_mat', 'ok')]
    print(f'PREP_CACHE: mol features loaded from {CACHE} ({time.monotonic()-t0:.1f}s)', flush=True)
smiles_list = ids['normalized_smiles'].to_list()
for i, s in enumerate(smiles_list if not _MOL_CACHED else []):
    m = Chem.MolFromSmiles(s) if isinstance(s, str) else None
    if m is None:
        continue
    b2 = np.zeros(NBITS_R2, np.uint8); b2[list(gen_r2.GetFingerprint(m).GetOnBits())] = 1
    b3 = np.zeros(NBITS_R3, np.uint8); b3[list(gen_r3.GetFingerprint(m).GetOnBits())] = 1
    mk = MACCSkeys.GenMACCSKeys(m)
    bm = np.zeros(168, np.uint8)
    for bit_i in mk.GetOnBits():
        if 0 <= bit_i < NBITS_MACCS:
            bm[bit_i] = 1
    fp_r2[i] = np.packbits(b2)
    fp_r3[i] = np.packbits(b3)
    fp_maccs[i] = np.packbits(bm)
    try:
        desc_mat[i] = [
            Descriptors.ExactMolWt(m) / 500.0,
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
            float(Chem.GetFormalCharge(m)),
        ]
        ok[i] = True
    except Exception:
        pass
    if (i + 1) % 15000 == 0 or (i + 1) == n_ids:
        print(f"  Multi-view Mol features: {i+1:,}/{n_ids:,} valid={int(ok.sum()):,} ({time.monotonic()-t0:.1f}s)", flush=True)

desc_mat = np.nan_to_num(desc_mat, nan=0.0, posinf=0.0, neginf=0.0)
desc_mat = np.clip(desc_mat, -10.0, 10.0)
if not _MOL_CACHED:
    for _k, _a in (('fp_r2', fp_r2), ('fp_r3', fp_r3), ('fp_maccs', fp_maccs), ('desc_mat', desc_mat), ('ok', ok)):
        np.save(CACHE / f'{_k}.npy', _a)
    (CACHE / 'mol.done').write_text(_IDS_SHA)
ids = ids.with_columns(pl.Series('fp_ok', ok)).with_row_index('iid')
iid_map = dict(zip(ids['inchikey14'].to_list(), ids['iid'].to_list()))

# Strict 3-way identity-disjoint split (ZERO overlap between train, dev_sel, blind_test!)
dev_sel_ids = {k for k in iid_map if h64(k + 'fpval') % 100 == 0}
blind_test_ids = {k for k in iid_map if h64(k + 'fpval') % 100 in (1, 2)}
assert len(dev_sel_ids & blind_test_ids) == 0

adducts = list(v6_cfg['adducts'])
ad_index = {x: i for i, x in enumerate(adducts)}
meta = meta.join(ids.select('inchikey14', 'iid', 'fp_ok'), on='inchikey14').filter(pl.col('fp_ok')).sort('row_id')
rows = meta['row_id'].to_numpy().astype(np.int64)
n = len(rows)

M = np.zeros((n, NPEAK), np.float32)
V = np.zeros((n, NPEAK), np.float32)
NP = np.zeros(n, np.float32)
P = meta['precursor_mz'].to_numpy().astype(np.float32)
off = 0
j = 0
_ROWS_SHA = hashlib.sha256(rows.tobytes()).hexdigest()
_SPEC_CACHED = (CACHE / 'spec.done').exists() and (CACHE / 'spec.done').read_text().strip() == _ROWS_SHA
if _SPEC_CACHED:
    M, V, NP = (np.load(CACHE / f'{k}.npy') for k in ('M', 'V', 'NP')); j = n
    print(f'PREP_CACHE: spectra loaded from {CACHE} ({time.monotonic()-t0:.1f}s)', flush=True)
for batch in (pq.ParquetFile(TRAIN_PQ).iter_batches(batch_size=65536, columns=['ms2_mzs', 'ms2_normalized_intensities', 'precursor_mz']) if not _SPEC_CACHED else []):
    lo, hi = np.searchsorted(rows, off), np.searchsorted(rows, off + len(batch))
    if hi > lo:
        b = batch.take(rows[lo:hi] - off)
        for m_, v_, p_ in zip(b.column(0).to_pylist(), b.column(1).to_pylist(), b.column(2).to_pylist()):
            pm, pv = peaks_of(m_, v_, p_)
            M[j, :len(pm)] = pm
            V[j, :len(pv)] = pv
            NP[j] = float(len(pm))
            j += 1
    off += len(batch)
    if (off // 65536) % 8 == 0:
        print(f"  Scanned {off:,} rows | cached {j:,}/{n:,} ({time.monotonic()-t0:.1f}s)", flush=True)
assert j == n
if not _SPEC_CACHED:
    for _k, _a in (('M', M), ('V', V), ('NP', NP)):
        np.save(CACHE / f'{_k}.npy', _a)
    (CACHE / 'spec.done').write_text(_ROWS_SHA)
if os.environ.get('PREP_ONLY'):
    print(f'PREP_ONLY: cache ready in {CACHE} ({time.monotonic()-t0:.1f}s)', flush=True); sys.exit(0)

pol = (meta['ionization_mode'].cast(pl.String).str.to_lowercase() == 'positive').to_numpy().astype(np.float32) * 2 - 1
ce = meta['collision_energy_ev'].cast(pl.Float64, strict=False).to_numpy() if has_ce else np.full(n, np.nan)
ad_col = meta['adduct'].to_list()
ad = np.zeros((n, len(adducts) + 1), np.float32)
ad[np.arange(n), [ad_index.get(x, len(adducts)) for x in ad_col]] = 1.0
META = np.c_[P / 1000., pol, np.nan_to_num(ce / 100.), np.isnan(ce).astype(np.float32), ad].astype(np.float32)
META_DIM = META.shape[1]

ik_arr = meta['inchikey14'].to_numpy()
has_peak = V.max(1) > 0
is_dev_sel = np.isin(ik_arr, list(dev_sel_ids))
is_blind = np.isin(ik_arr, list(blind_test_ids))
target = meta['iid'].to_numpy().astype(np.int64)
TIMS = (meta['instrument_type'].cast(pl.String).fill_null('') == 'timsTOF').to_numpy().astype(bool)   # nulls -> False

tr_idx = np.flatnonzero(has_peak & ~is_dev_sel & ~is_blind)
dev_idx = np.flatnonzero(has_peak & is_dev_sel)
blind_idx = np.flatnonzero(has_peak & is_blind)
tr_tims = tr_idx[TIMS[tr_idx]]; print(f'P57T: mode={MODE} timsTOF train spectra={len(tr_tims):,} of {len(tr_idx):,} | TIMS_W={TIMS_W} FREEZE={FREEZE} AUG_P={AUG_P}', flush=True)
print(f"3-WAY SPLIT READY ({time.monotonic()-t0:.1f}s) | train={len(tr_idx):,} | dev_sel={len(dev_idx):,} | blind_test={len(blind_idx):,}", flush=True)

formula = ids['molecular_formula'].to_list()
groups = {}
for i, f in enumerate(formula):
    if ok[i]:
        groups.setdefault(f, []).append(i)

# Pre-build formula-grouped training spectrum index for Hard-Isomer batch sampling!
tr_by_formula = {}
for r in tr_idx:
    f = formula[int(target[r])]
    if len(groups.get(f, [])) >= 2:
        tr_by_formula.setdefault(f, []).append(int(r))
hard_formulas = [f for f, rs in tr_by_formula.items() if len(rs) >= 4]
print(f"Hard-isomer training formula groups (>=4 spectra): {len(hard_formulas):,}", flush=True)

# Pin tensors & move compact bit-packed molecular views to GPU
FP_R2_G = torch.from_numpy(fp_r2).to(DEV)
FP_R3_G = torch.from_numpy(fp_r3).to(DEV)
FP_MC_G = torch.from_numpy(fp_maccs).to(DEV)
DESC_G = torch.from_numpy(desc_mat).to(DEV)
Mt = torch.from_numpy(M).pin_memory()
Vt = torch.from_numpy(V).pin_memory()
Pt = torch.from_numpy(P).pin_memory()
MT = torch.from_numpy(META).pin_memory()
T = torch.from_numpy(target).long()

del smiles_list, ad_col, ik_arr, meta; gc.collect()

_BIT_SHIFTS = torch.arange(7, -1, -1, device=DEV, dtype=torch.uint8)
def unpack_gpu(packed, nbits=None):
    bits = ((packed[..., None] >> _BIT_SHIFTS) & 1).reshape(packed.shape[0], -1).float()
    return bits[:, :nbits] if nbits is not None else bits

def mol_vec_gpu(iids_gpu):
    return torch.cat([
        unpack_gpu(FP_R2_G[iids_gpu], NBITS_R2),
        unpack_gpu(FP_R3_G[iids_gpu], NBITS_R3),
        unpack_gpu(FP_MC_G[iids_gpu], NBITS_MACCS),
        DESC_G[iids_gpu],
    ], dim=1)

def bin_spec_gpu(m, v, prec):
    b = m.shape[0]
    x = torch.zeros(b, SPEC_BINS, device=m.device, dtype=torch.float32)
    valid = v > 0
    fi = torch.clamp(m.long(), 0, FRAG_BINS - 1)
    x.scatter_reduce_(1, fi, v * valid, 'amax')
    loss = prec[:, None] - m
    li = FRAG_BINS + torch.clamp(loss.long(), 0, LOSS_BINS - 1)
    x.scatter_reduce_(1, li, v * valid * (loss > 0) * (loss < LOSS_BINS), 'amax')
    return F.normalize(x, p=2, dim=1, eps=1e-6)

def bruker_aug(m, v, prec, is_tims):
    # P57T: make non-timsTOF training spectra timsTOF-like, as dreams_b_train.augment: weak peaks (0.1-2% of base, sqrt scale) in free slots and a ppm shift
    B, N = m.shape; dev = m.device; non = ~is_tims
    sel = non & (torch.rand(B, device=dev) < AUG_P); fill = (v <= 0) & sel[:, None] & (torch.rand(B, N, device=dev) < .5)
    mz = 50. + torch.rand(B, N, device=dev) * (prec[:, None] - 51.).clamp(min=1.); it = torch.sqrt(10 ** (-3.0 + 1.3 * torch.rand(B, N, device=dev)))
    m2 = torch.where(fill, mz, m); v2 = torch.where(fill, it, v)
    shift = (non & (torch.rand(B, device=dev) < AUG_P)).float()[:, None] * (1.5e-6 + 1e-6 * torch.randn(B, 1, device=dev))
    m2 = torch.where((v > 0) & ~fill, m2 * (1 + shift), m2); return m2, v2

# --- MODEL DEFINITIONS ---
class PeakTransformer(nn.Module):
    def __init__(self, meta_dim, d=256, layers=4, heads=8, nfreq=16, dropout=.1, fmax=2.5, fp32_embed=False, out_dim=None):
        super().__init__()
        self.fp32_embed = fp32_embed
        self.freq = nn.Parameter(torch.logspace(-1, fmax, nfreq) * 2 * math.pi / 1000., requires_grad=False)
        self.peak = nn.Linear(4 * nfreq + 4, d)
        self.meta = nn.Linear(meta_dim, d)
        self.cls = nn.Parameter(torch.zeros(1, 1, d))
        enc = nn.TransformerEncoderLayer(d, heads, 4 * d, dropout=dropout, activation='gelu', batch_first=True, norm_first=True)
        self.enc = nn.TransformerEncoder(enc, layers, enable_nested_tensor=False)
        self.head = nn.Sequential(nn.LayerNorm(d), nn.Linear(d, 1024), nn.GELU(), nn.Linear(1024, out_dim or NBITS_R2))

    def forward(self, m, v, meta, prec):
        loss = prec[:, None] - m
        fm = m[..., None] * self.freq
        fl = loss[..., None] * self.freq
        x = torch.cat([fm.sin(), fm.cos(), fl.sin(), fl.cos(), v[..., None], torch.log1p(v[..., None] * 100), m[..., None] / 1000, loss[..., None] / 1000], -1)
        if self.fp32_embed:
            with torch.autocast(device_type=m.device.type, enabled=False):
                pk = self.peak(x.float())
        else:
            pk = self.peak(x)
        tok = torch.cat([self.cls.expand(m.shape[0], -1, -1), self.meta(meta)[:, None], pk.to(self.cls.dtype) if self.fp32_embed else pk], 1)
        pad = torch.cat([torch.zeros(m.shape[0], 2, dtype=torch.bool, device=m.device), v <= 0], 1)
        return self.head(self.enc(tok, src_key_padding_mask=pad)[:, 0])

class MLP(nn.Module):
    def __init__(self, meta_dim, width=2048, depth=2, dropout=.2):
        super().__init__()
        layers, d_in = [], FRAG_BINS + LOSS_BINS + meta_dim
        for _ in range(depth):
            layers += [nn.Linear(d_in, width), nn.GELU(), nn.LayerNorm(width), nn.Dropout(dropout)]
            d_in = width
        self.net = nn.Sequential(*layers, nn.Linear(d_in, NBITS_R2))

    def forward(self, m, v, meta, prec):
        b = m.shape[0]
        x = torch.zeros(b, FRAG_BINS + LOSS_BINS, device=m.device, dtype=torch.float32)
        valid = v > 0
        fi = torch.clamp(m.long(), 0, FRAG_BINS - 1)
        x.scatter_reduce_(1, fi, v * valid, 'amax')
        loss = prec[:, None] - m
        li = FRAG_BINS + torch.clamp(loss.long(), 0, LOSS_BINS - 1)
        x.scatter_reduce_(1, li, v * valid * (loss > 0) * (loss < LOSS_BINS), 'amax')
        return self.net(torch.cat([x, meta], 1))

class ResBlock(nn.Module):
    def __init__(self, d, dropout=0.15):
        super().__init__()
        self.net = nn.Sequential(nn.LayerNorm(d), nn.Linear(d, d), nn.GELU(), nn.Dropout(dropout), nn.Linear(d, d), nn.Dropout(dropout))
    def forward(self, x):
        return x + self.net(x)

class BiEncJEPA(nn.Module):
    """Pad 7a: High-Res Mass-Defect Spec Encoder + Multi-View Mol Encoder + Energy/Adduct JEPA Predictor."""
    def __init__(self, meta_dim, emb_dim=512):
        super().__init__()
        self.spec_enc = PeakTransformer(meta_dim, d=384, layers=6, heads=8, nfreq=32, dropout=0.12, fmax=5.3, fp32_embed=True, out_dim=emb_dim)
        self.mol_in = nn.Sequential(nn.Linear(MOL_DIM, 1024), nn.GELU(), nn.LayerNorm(1024), nn.Dropout(0.15))
        self.mol_res = nn.Sequential(ResBlock(1024, 0.15), ResBlock(1024, 0.15))
        self.mol_out = nn.Sequential(nn.LayerNorm(1024), nn.Linear(1024, emb_dim))
        # Chemical JEPA condition predictor: predicts condition-shifted latent z_spec from (z_mol, meta)
        self.jepa_pred = nn.Sequential(
            nn.Linear(emb_dim + meta_dim, 512), nn.GELU(), nn.LayerNorm(512), nn.Dropout(0.1),
            nn.Linear(512, emb_dim),
        )
        self.logit_scale = nn.Parameter(torch.tensor(math.log(14.0)))

    def encode_spec(self, m, v, meta, prec):
        return F.normalize(self.spec_enc(m, v, meta, prec).float(), p=2, dim=-1, eps=1e-6)

    def encode_mol(self, mol_x):
        h = self.mol_res(self.mol_in(mol_x))
        return F.normalize(self.mol_out(h).float(), p=2, dim=-1, eps=1e-6)

    def predict_jepa(self, z_mol, meta):
        delta = self.jepa_pred(torch.cat([z_mol, meta], dim=-1))
        return F.normalize((z_mol + 0.5 * delta).float(), p=2, dim=-1, eps=1e-6)

class ForwardMS2Net(nn.Module):
    """Pad 5: Fast Neural Forward-MS2 Predictor (Multi-View Mol + Adduct + CE -> 2000-bin Frag+NL MS2)."""
    def __init__(self, meta_dim, d=1536):
        super().__init__()
        self.inp = nn.Sequential(nn.Linear(MOL_DIM + meta_dim, d), nn.GELU(), nn.LayerNorm(d), nn.Dropout(0.15))
        self.blocks = nn.Sequential(ResBlock(d, 0.15), ResBlock(d, 0.15), ResBlock(d, 0.15))
        self.out = nn.Sequential(nn.LayerNorm(d), nn.Linear(d, SPEC_BINS))

    def forward(self, mol_x, meta):
        h = self.blocks(self.inp(torch.cat([mol_x, meta], dim=-1)))
        pred = F.softplus(self.out(h).float())
        return F.normalize(pred, p=2, dim=-1, eps=1e-6)

# Helper: build K<=3 identity evaluation sets for dev_sel and blind_test
def build_k3_eval(idx_arr, seed=20261126):
    by_id = {}
    for r in idx_arr:
        tid = int(target[r])
        if len(groups.get(formula[tid], [])) >= 2:
            by_id.setdefault(tid, []).append(int(r))
    eids = sorted(by_id.keys())
    rng = np.random.default_rng(seed)
    id_specs = {}
    for tid in eids:
        rs = by_id[tid]
        if len(rs) > 3:
            rs = rng.choice(rs, 3, replace=False).tolist()
        id_specs[tid] = rs
    return eids, id_specs

dev_eids, dev_specs = build_k3_eval(dev_idx, seed=20261126)
blind_eids, blind_specs = build_k3_eval(blind_idx, seed=20261127)
print(f"K<=3 Eval Identities | dev_sel={len(dev_eids):,} | blind_test={len(blind_eids):,}", flush=True)

# Pre-encode all unique candidate iids touched by dev_sel or blind_test
all_cand_iids = sorted({c for tid in (dev_eids + blind_eids) for c in groups[formula[tid]]})
cand_pos = {cid: i for i, cid in enumerate(all_cand_iids)}
print(f"Total unique isomer candidates across dev+blind: {len(all_cand_iids):,}", flush=True)

# Quick single-spectrum dev_sel sample for fast epoch monitoring
rng_m = np.random.default_rng(42)
dev_mon = rng_m.choice(dev_idx, min(3000, len(dev_idx)), replace=False)
dev_mon = np.array([e for e in dev_mon if len(groups.get(formula[int(target[e])], [])) >= 2])
tr_mon = rng_m.choice(tr_idx, min(3000, len(tr_idx)), replace=False)
tr_mon = np.array([e for e in tr_mon if len(groups.get(formula[int(target[e])], [])) >= 2])

# ==============================================================================
# TRAIN 1: Pad 7a — BiEncJEPA (Hard-Isomer Contrastive + Energy/Adduct JEPA)
# ==============================================================================
print(f"\n=== TRAINING MODEL 1: BiEncJEPA (epochs={EPOCHS_BIENC}, bs={BS_BIENC}) ===", flush=True)
bienc = BiEncJEPA(META_DIM, emb_dim=512).to(DEV)
bienc.load_state_dict(torch.load(INIT_DIR / 'bienc_jepa.pt', map_location='cpu', weights_only=True))   # P57T: start from the locked checkpoint
for _mod in (bienc.spec_enc.peak, bienc.spec_enc.meta, *bienc.spec_enc.enc.layers[:FREEZE]):
    for _p in _mod.parameters():
        _p.requires_grad_(False)
opt_b = torch.optim.AdamW([p for p in bienc.parameters() if p.requires_grad], lr=1e-4, weight_decay=1e-4)
steps_b = (len(tr_idx) + BS_BIENC - 1) // BS_BIENC
sched_b = torch.optim.lr_scheduler.CosineAnnealingLR(opt_b, T_max=EPOCHS_BIENC * steps_b, eta_min=1e-5)
scaler_b = torch.amp.GradScaler('cuda', enabled=(not USE_BF16))

@torch.inference_mode()
def quick_eval_bienc(model, idx_arr):
    model.eval()
    u_cands = sorted({c for e in idx_arr for c in groups[formula[int(target[e])]]})
    c_map = {c: i for i, c in enumerate(u_cands)}
    Z_c = []
    for s in range(0, len(u_cands), 2048):
        ix_c = torch.tensor(u_cands[s:s + 2048], device=DEV, dtype=torch.long)
        with torch.autocast('cuda', dtype=AMP_DTYPE):
            Z_c.append(model.encode_mol(mol_vec_gpu(ix_c)).cpu().numpy())
    Z_c = np.concatenate(Z_c, axis=0)
    Z_q = []
    for s in range(0, len(idx_arr), 512):
        ix = idx_arr[s:s + 512]
        with torch.autocast('cuda', dtype=AMP_DTYPE):
            Z_q.append(model.encode_spec(Mt[ix].to(DEV), Vt[ix].to(DEV), MT[ix].to(DEV), Pt[ix].to(DEV)).cpu().numpy())
    Z_q = np.concatenate(Z_q, axis=0)
    rrs = []
    for k_i, e in enumerate(idx_arr):
        tid = int(target[e])
        g = groups[formula[tid]]
        c_idx = [c_map[c] for c in g]
        sc = Z_c[c_idx] @ Z_q[k_i]
        pos = g.index(tid)
        rk = int((sc > sc[pos]).sum()) + 1
        rrs.append(1.0 / rk if rk <= 25 else 0.0)
    return float(np.mean(rrs))

def sample_hard_isomer_epoch(seed_ep):
    """Mix ~45% formula-grouped hard-isomer micro-clusters + ~55% uniform random spectra."""
    rng = np.random.default_rng(seed_ep)
    perm_rand = rng.permutation(np.r_[tr_idx, np.repeat(tr_tims, max(TIMS_W - 1, 0))])[:len(tr_idx)]   # P57T: timsTOF emphasis
    # Build hard blocks of 8 spectra from the same formula
    hard_blocks = []
    f_perm = rng.permutation(len(hard_formulas))
    for fi in f_perm:
        rs = tr_by_formula[hard_formulas[fi]]
        take = min(8, len(rs))
        hard_blocks.append(rng.choice(rs, take, replace=False))
    hard_flat = np.concatenate(hard_blocks) if hard_blocks else np.array([], dtype=np.int64)
    # Interleave per batch
    n_hard = BS_BIENC // 2
    n_rand = BS_BIENC - n_hard
    batches = []
    h_ptr, r_ptr = 0, 0
    while r_ptr < len(perm_rand):
        r_slice = perm_rand[r_ptr:r_ptr + n_rand]; r_ptr += n_rand
        if len(hard_flat) >= n_hard:
            if h_ptr + n_hard > len(hard_flat):
                h_ptr = 0
            h_slice = hard_flat[h_ptr:h_ptr + n_hard]; h_ptr += n_hard
            batches.append(np.concatenate([r_slice, h_slice]))
        else:
            batches.append(r_slice)
    return batches

best_b_mrr, best_b_sd, b_hist = quick_eval_bienc(bienc, dev_mon), {k: v.detach().float().cpu().clone() for k, v in bienc.state_dict().items()}, []
print(f'P57T locked BiEnc dev_sel mrr25={best_b_mrr:.5f}', flush=True)
for ep in range(1, EPOCHS_BIENC + 1):
    te = time.monotonic()
    bienc.train()
    batches = sample_hard_isomer_epoch(20261126 + ep * 13)
    loss_sum, jepa_sum, nb = 0.0, 0.0, 0
    for ix in batches:
        if len(ix) < 16:
            continue
        m_b = Mt[ix].to(DEV, non_blocking=True)
        v_b = Vt[ix].to(DEV, non_blocking=True)
        x_b = MT[ix].to(DEV, non_blocking=True)
        p_b = Pt[ix].to(DEV, non_blocking=True)
        t_b = T[ix].to(DEV, non_blocking=True)
        m_b, v_b = bruker_aug(m_b, v_b, p_b, torch.from_numpy(TIMS[ix]).to(DEV))   # P57T
        # Deduplicate molecules in batch for clean multi-positive CLIP!
        u_t, inv_idx = torch.unique(t_b, return_inverse=True)
        opt_b.zero_grad(set_to_none=True)
        with torch.autocast('cuda', dtype=AMP_DTYPE):
            z_s = bienc.encode_spec(m_b, v_b, x_b, p_b)
            z_m_u = bienc.encode_mol(mol_vec_gpu(u_t))
            z_m = z_m_u[inv_idx]
            scale = bienc.logit_scale.exp().clamp(max=50.0)
            logits_s2m = scale * (z_s @ z_m_u.T)
            loss_clip = F.cross_entropy(logits_s2m, inv_idx)
            # Symmetric mol->spec via soft multi-positive mask or unique-mol diagonal
            # JEPA latent transition loss: predict z_spec from (z_mol, meta)
            z_jepa = bienc.predict_jepa(z_m, x_b)
            loss_jepa = (1.0 - (z_jepa * z_s.detach()).sum(dim=-1)).mean()
            loss = loss_clip + 0.30 * loss_jepa
        if USE_BF16:
            loss.backward()
            torch.nn.utils.clip_grad_norm_(bienc.parameters(), 2.0)
            opt_b.step()
        else:
            scaler_b.scale(loss).backward()
            scaler_b.unscale_(opt_b)
            torch.nn.utils.clip_grad_norm_(bienc.parameters(), 2.0)
            scaler_b.step(opt_b)
            scaler_b.update()
        sched_b.step()
        loss_sum += float(loss_clip.item())
        jepa_sum += float(loss_jepa.item())
        nb += 1
    dev_mrr = quick_eval_bienc(bienc, dev_mon)
    tr_mrr = quick_eval_bienc(bienc, tr_mon)
    gap = 100.0 * (tr_mrr - dev_mrr) / max(tr_mrr, 1e-6)
    rec = {'ep': ep, 'clip_loss': round(loss_sum / nb, 4), 'jepa_loss': round(jepa_sum / nb, 4),
           'dev_sel_mrr25': round(dev_mrr, 5), 'train_mrr25': round(tr_mrr, 5), 'gap_pct': round(gap, 2),
           'sec': round(time.monotonic() - te, 1)}
    b_hist.append(rec)
    print(f"[BiEncJEPA] ep={ep}/{EPOCHS_BIENC} clip={rec['clip_loss']} jepa={rec['jepa_loss']} dev_sel={rec['dev_sel_mrr25']} tr={rec['train_mrr25']} gap={rec['gap_pct']}% ({rec['sec']}s)", flush=True)
    if dev_mrr > best_b_mrr:
        best_b_mrr = dev_mrr
        best_b_sd = {k: v.detach().float().cpu().clone() for k, v in bienc.state_dict().items()}

bienc.load_state_dict(best_b_sd)
bienc.eval()
torch.save(best_b_sd, OUT / 'bienc_jepa.pt')

# ==============================================================================
# TRAIN 2: Pad 5 — Fast Neural Forward-MS2 Predictor (Mol + Meta -> 2000-bin MS2)
# ==============================================================================
print(f"\n=== TRAINING MODEL 2: ForwardMS2Net (epochs={EPOCHS_FWD}, bs={BS_FWD}) ===", flush=True)
fwdnet = ForwardMS2Net(META_DIM, d=1536).to(DEV)
fwdnet.load_state_dict(torch.load(INIT_DIR / 'forward_ms2.pt', map_location='cpu', weights_only=True))   # P57T
opt_f = torch.optim.AdamW(fwdnet.parameters(), lr=1.5e-4, weight_decay=1e-4)
steps_f = (len(tr_idx) + BS_FWD - 1) // BS_FWD
sched_f = torch.optim.lr_scheduler.CosineAnnealingLR(opt_f, T_max=EPOCHS_FWD * steps_f, eta_min=1e-5)
scaler_f = torch.amp.GradScaler('cuda', enabled=(not USE_BF16))

@torch.inference_mode()
def quick_eval_fwd(model, idx_arr):
    model.eval()
    rrs = []
    # Evaluate on first 1200 spectra (fast isomer scoring)
    sub = idx_arr[:1200]
    for s in range(0, len(sub), 64):
        ix = sub[s:s + 64]
        q_bins = bin_spec_gpu(Mt[ix].to(DEV), Vt[ix].to(DEV), Pt[ix].to(DEV))
        x_q = MT[ix].to(DEV)
        for bi, e in enumerate(ix):
            tid = int(target[e])
            g = groups[formula[tid]]
            c_t = torch.tensor(g, device=DEV, dtype=torch.long)
            m_rep = x_q[bi:bi + 1].expand(len(g), -1)
            with torch.autocast('cuda', dtype=AMP_DTYPE):
                pred_s = model(mol_vec_gpu(c_t), m_rep)
            sc = (pred_s @ q_bins[bi]).cpu().numpy()
            pos = g.index(tid)
            rk = int((sc > sc[pos]).sum()) + 1
            rrs.append(1.0 / rk if rk <= 25 else 0.0)
    return float(np.mean(rrs))

best_f_mrr, best_f_sd, f_hist = quick_eval_fwd(fwdnet, dev_mon), {k: v.detach().float().cpu().clone() for k, v in fwdnet.state_dict().items()}, []
print(f'P57T locked Fwd dev_sel mrr25={best_f_mrr:.5f}', flush=True)
for ep in range(1, EPOCHS_FWD + 1):
    te = time.monotonic()
    fwdnet.train()
    perm = np.random.default_rng(20261199 + ep).permutation(np.r_[tr_idx, np.repeat(tr_tims, max(TIMS_W - 1, 0))])[:len(tr_idx)]   # P57T
    loss_sum, cos_sum, nb = 0.0, 0.0, 0
    for s in range(0, len(perm), BS_FWD):
        ix = perm[s:s + BS_FWD]
        m_b = Mt[ix].to(DEV, non_blocking=True)
        v_b = Vt[ix].to(DEV, non_blocking=True)
        x_b = MT[ix].to(DEV, non_blocking=True)
        p_b = Pt[ix].to(DEV, non_blocking=True)
        t_b = T[ix].to(DEV, non_blocking=True)
        y_spec = bin_spec_gpu(m_b, v_b, p_b)
        opt_f.zero_grad(set_to_none=True)
        with torch.autocast('cuda', dtype=AMP_DTYPE):
            pred = fwdnet(mol_vec_gpu(t_b), x_b)
            cos = (pred * y_spec).sum(dim=-1)
            loss = (1.0 - cos).mean() + 0.25 * F.smooth_l1_loss(pred, y_spec)
        if USE_BF16:
            loss.backward()
            torch.nn.utils.clip_grad_norm_(fwdnet.parameters(), 2.0)
            opt_f.step()
        else:
            scaler_f.scale(loss).backward()
            scaler_f.unscale_(opt_f)
            torch.nn.utils.clip_grad_norm_(fwdnet.parameters(), 2.0)
            scaler_f.step(opt_f)
            scaler_f.update()
        sched_f.step()
        loss_sum += float(loss.item())
        cos_sum += float(cos.mean().item())
        nb += 1
    dev_mrr = quick_eval_fwd(fwdnet, dev_mon)
    tr_mrr = quick_eval_fwd(fwdnet, tr_mon)
    gap = 100.0 * (tr_mrr - dev_mrr) / max(tr_mrr, 1e-6)
    rec = {'ep': ep, 'loss': round(loss_sum / nb, 4), 'train_cos': round(cos_sum / nb, 4),
           'dev_sel_mrr25': round(dev_mrr, 5), 'train_mrr25': round(tr_mrr, 5), 'gap_pct': round(gap, 2),
           'sec': round(time.monotonic() - te, 1)}
    f_hist.append(rec)
    print(f"[ForwardMS2] ep={ep}/{EPOCHS_FWD} loss={rec['loss']} cos={rec['train_cos']} dev_sel={rec['dev_sel_mrr25']} tr={rec['train_mrr25']} gap={rec['gap_pct']}% ({rec['sec']}s)", flush=True)
    if dev_mrr > best_f_mrr:
        best_f_mrr = dev_mrr
        best_f_sd = {k: v.detach().float().cpu().clone() for k, v in fwdnet.state_dict().items()}

fwdnet.load_state_dict(best_f_sd)
fwdnet.eval()
torch.save(best_f_sd, OUT / 'forward_ms2.pt')

# ==============================================================================
# STRICT BLIND EVALUATION: Select blend weights ONLY on dev_sel, evaluate ONCE on blind_test!
# ==============================================================================
# ==============================================================================
# P57T paired blind evaluation: new vs locked TriModal on the same 4,947-identity blind split, fixed locked weights (z(v6) + .6 bi + .3 jepa + .4 fwd)
# Pre-registered gate (AUDIT 28-11): timsTOF stratum delta >= +0.005 with lo90 > 0, and overall delta >= 0.
# ==============================================================================
v6_tf = PeakTransformer(v6_cfg['meta_dim'], **v6_cfg['arch']['tf']).to(DEV).eval(); v6_tf.load_state_dict(torch.load(V6_ROOT / 'fpnet_tf.pt', map_location='cpu', weights_only=True))
v6_mlp = MLP(v6_cfg['meta_dim'], **v6_cfg['arch']['mlp']).to(DEV).eval(); v6_mlp.load_state_dict(torch.load(V6_ROOT / 'fpnet_mlp.pt', map_location='cpu', weights_only=True))
bi_L = BiEncJEPA(META_DIM, emb_dim=512).to(DEV).eval(); bi_L.load_state_dict(torch.load(INIT_DIR / 'bienc_jepa.pt', map_location='cpu', weights_only=True))
fw_L = ForwardMS2Net(META_DIM, d=1536).to(DEV).eval(); fw_L.load_state_dict(torch.load(INIT_DIR / 'forward_ms2.pt', map_location='cpu', weights_only=True))
bi_N = bienc if MODE == 'bienc' else bi_L; fw_N = fwdnet if MODE == 'fwd' else fw_L

@torch.inference_mode()
def tri_rr(bi, fw, eids, id_specs):
    Zm = []
    for s_ in range(0, len(all_cand_iids), 2048):
        ix_c = torch.tensor(all_cand_iids[s_:s_ + 2048], device=DEV, dtype=torch.long)
        with torch.autocast('cuda', dtype=AMP_DTYPE):
            Zm.append(bi.encode_mol(mol_vec_gpu(ix_c)).float().cpu().numpy())
    Zm = np.concatenate(Zm, 0)
    all_rs = sorted({r for rs in id_specs.values() for r in rs}); r_pos = {r: i for i, r in enumerate(all_rs)}; arr = np.array(all_rs, np.int64)
    Pv, Zs = [], []
    for s_ in range(0, len(arr), 512):
        ix = arr[s_:s_ + 512]; m_b, v_b, x_b, p_b = Mt[ix].to(DEV), Vt[ix].to(DEV), MT[ix].to(DEV), Pt[ix].to(DEV)
        Pv.append((0.5 * (torch.sigmoid(v6_tf(m_b, v_b, x_b, p_b).float()) + torch.sigmoid(v6_mlp(m_b, v_b, x_b, p_b).float()))).cpu().numpy())
        with torch.autocast('cuda', dtype=AMP_DTYPE):
            Zs.append(bi.encode_spec(m_b, v_b, x_b, p_b).float().cpu().numpy())
    Pv = np.concatenate(Pv); Zs = np.concatenate(Zs); rr, t1 = [], []
    zn = lambda x: (x - x.mean()) / (x.std() + 1e-6)
    for tid in eids:
        rs = id_specs[tid]; ps = [r_pos[r] for r in rs]; w = np.log1p(np.maximum(NP[rs], 1.)).astype(np.float32); w /= (w.sum() + 1e-12)
        g = groups[formula[tid]]; C = np.unpackbits(fp_r2[g], axis=1).astype(np.float32); Zc = Zm[[cand_pos[c] for c in g]]
        pa = (Pv[ps] * w[:, None]).sum(0); inter = C @ pa; s6 = inter / (pa.sum() + C.sum(1) - inter + 1e-6)
        sb = np.zeros(len(g), np.float32); sj = np.zeros(len(g), np.float32); sf = np.zeros(len(g), np.float32)
        mv = mol_vec_gpu(torch.tensor(g, device=DEV, dtype=torch.long)); zc = torch.from_numpy(Zc).to(DEV)
        for wi, r_id, p_i in zip(w, rs, ps):
            sb += float(wi) * (Zc @ Zs[p_i]); xr = MT[r_id:r_id + 1].to(DEV).expand(len(g), -1)
            with torch.autocast('cuda', dtype=AMP_DTYPE):
                zj = bi.predict_jepa(zc, xr); pr = fw(mv, xr)
            sj += float(wi) * (zj.float() @ torch.from_numpy(Zs[p_i]).to(DEV)).cpu().numpy()
            qb = bin_spec_gpu(Mt[r_id:r_id + 1].to(DEV), Vt[r_id:r_id + 1].to(DEV), Pt[r_id:r_id + 1].to(DEV))[0]
            sf += float(wi) * (pr.float() @ qb.float()).cpu().numpy()
        sc = zn(s6) + 0.6 * zn(sb) + 0.3 * zn(sj) + 0.4 * zn(sf); pos = g.index(tid); rk = int((sc > sc[pos]).sum()) + 1
        rr.append(1.0 / rk if rk <= 25 else 0.0); t1.append(float(rk == 1))
    return np.array(rr), np.array(t1)

rr_L, t1_L = tri_rr(bi_L, fw_L, blind_eids, blind_specs); print(f'P57T locked TriModal blind mrr25={rr_L.mean():.5f} (reference 0.80772)', flush=True)
rr_N, t1_N = tri_rr(bi_N, fw_N, blind_eids, blind_specs); print(f'P57T new TriModal blind mrr25={rr_N.mean():.5f}', flush=True)
tims_mask = np.array([bool(TIMS[blind_specs[t]].any()) for t in blind_eids])
def pboot(d, n=4000, seed=20261128):
    rng_ = np.random.default_rng(seed); b = [rng_.choice(d, len(d)).mean() for _ in range(n)]
    return {'n': int(len(d)), 'delta': float(d.mean()), 'lo90': float(np.quantile(b, .05)), 'hi90': float(np.quantile(b, .95))}
res = {'all': pboot(rr_N - rr_L), 'timsTOF': pboot((rr_N - rr_L)[tims_mask]) if tims_mask.any() else None,
       'top1_all': pboot(t1_N - t1_L), 'locked_mrr25': float(rr_L.mean()), 'new_mrr25': float(rr_N.mean()),
       'locked_mrr25_timsTOF': float(rr_L[tims_mask].mean()) if tims_mask.any() else None, 'new_mrr25_timsTOF': float(rr_N[tims_mask].mean()) if tims_mask.any() else None}
gate = bool(res['timsTOF'] and res['timsTOF']['delta'] >= .005 and res['timsTOF']['lo90'] > 0 and res['all']['delta'] >= 0)
verdict = {'experiment': 'Pad57-T transfer learning (Claude 28-11)', 'mode': MODE, 'epochs': EP_T, 'freeze_layers': FREEZE, 'timsTOF_weight': TIMS_W, 'bruker_aug_p': AUG_P,
           'init_dir': str(INIT_DIR), 'blind_identities': len(blind_eids), 'blind_timsTOF_identities': int(tims_mask.sum()), 'results': res, 'gate_passed': gate,
           'history_bienc': b_hist, 'history_fwd': f_hist, 'total_seconds': round(time.monotonic() - t0, 1)}
(OUT / 'p57t_verdict.json').write_text(json.dumps(verdict, indent=2)); print('P57T VERDICT', json.dumps({k: verdict[k] for k in ('mode', 'results', 'gate_passed')}), flush=True)
