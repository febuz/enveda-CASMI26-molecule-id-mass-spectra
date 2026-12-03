#!/usr/bin/env python3
"""Headless Colab runner for antigravity's Pillar 1+2 contrastive scorer notebook.

Source notebook: CASMI26_Pillar1_2_Contrastive_Scorer_RRF_Colab.ipynb
(sha256 efdb0e45808df73349e989ad333ff3e295e58dfb3b5fe2223da897a79b45878c).
Model architecture (SpecMolBiEnc), fingerprints (10,407 bits), peak preprocessing,
augmentation, optimiser and schedule are unchanged. Changes, each needed either to
run without a browser or to make the result fold-safe and interpretable:

1. No drive.mount / Colab Secrets (they need a browser). Outputs go to /content/p12/out;
   the token is read from /root/.kaggle/access_token (uploaded chmod 600).
2. Fold-safe exclusion = FPNet-v7 manifest (sha 0c1b5b28..., 3,110 identities);
   trainset sha 9423f90e... asserted. EXCL_MODE=union additionally drops the
   notebook's ingest_lib rule (enveda-np-examples, enveda-180: 183k identities,
   every timsTOF spectrum) from TRAINING only; eval queries and candidates are the
   same manifest-clean universe in both modes, so the two arms are comparable.
3. Hard negatives are drawn from train molecules only (the notebook also drew
   held-out validation molecules as negatives).
4. In-batch false negatives (same molecule twice in a batch, or a hard negative
   equal to another row's positive) are masked out of both cross-entropies.
5. Checkpoint selection and reporting use disjoint halves of the 3% fpval split
   (fpval_select_20261128, as in the FPNet-v7 seed-2 prereg).
6. prep_peaks: the window cap is vectorised and the O(n^2) set rebuild is removed;
   the selected peaks are the same.
7. Data lives on the GPU as tensors instead of a DataLoader (same sampling:
   shuffle, drop_last, same augmentation).
8. Reports a random-rank baseline on the same isomer groups and a train-probe
   metric for the train/validation gap.

Environment: SMOKE=1 (2% of identities, 1 epoch), EPOCHS (default 24), MAX_HOURS,
EXCL_MODE=manifest|union (default manifest).
No Kaggle dataset is created here.
"""
import os, sys, json, time, math, hashlib, subprocess, zipfile, gc
import multiprocessing as mp
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor

T0 = time.monotonic()
SMOKE = os.environ.get('SMOKE', '0') == '1'
EXCL_MODE = os.environ.get('EXCL_MODE', 'manifest')
assert EXCL_MODE in ('manifest', 'union')
EPOCHS = int(os.environ.get('EPOCHS', '1' if SMOKE else '24'))
MAX_HOURS = float(os.environ.get('MAX_HOURS', '10'))
SEED = 20261203

WORK = Path('/content/p12')
DATA = WORK / 'data'
OUT = WORK / (('out_smoke_' if SMOKE else 'out_') + EXCL_MODE)
for d in (DATA, OUT):
    d.mkdir(parents=True, exist_ok=True)

TRAIN_SHA = '9423f90ec08b941a9646b535bf0606183e86ff0c5a297978f5a70693d41bcd98'
EXCL_SHA = '0c1b5b28ef380249c94b9616e3dcecd5a4008a81ce1ac181eb6a93d14e6182f5'
NOTEBOOK_SHA = 'efdb0e45808df73349e989ad333ff3e295e58dfb3b5fe2223da897a79b45878c'


def log(**kw):
    kw['t'] = round(time.monotonic() - T0, 1)
    print(json.dumps(kw), flush=True)


def sha256_file(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for blk in iter(lambda: f.read(8 << 20), b''):
            h.update(blk)
    return h.hexdigest()


def h64(s):
    return int.from_bytes(hashlib.sha256(s.encode()).digest()[:8], 'big')


subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'polars', 'pyarrow',
                'rdkit==2026.3.3', 'kaggle==2.2.5'], check=True)
tok = Path.home() / '.kaggle/access_token'
assert tok.exists(), 'missing /root/.kaggle/access_token'
os.environ['KAGGLE_API_TOKEN'] = tok.read_text().strip()

import numpy as np
import polars as pl
import pyarrow.parquet as pq
import rdkit
assert 'pandas' not in sys.modules

# ---------------------------------------------------------------- data + hashes
TRAIN_PQ = DATA / 'train.parquet'
if not TRAIN_PQ.exists():
    from kaggle.api.kaggle_api_extended import KaggleApi
    api = KaggleApi(); api.authenticate()
    api.competition_download_file('enveda-CASMI26-molecule-id-mass-spectra', 'train.parquet',
                                  path=str(DATA), quiet=True)
    for z in DATA.glob('*.zip'):
        zipfile.ZipFile(z).extractall(DATA); z.unlink()
train_sha = sha256_file(TRAIN_PQ)
assert train_sha == TRAIN_SHA, train_sha
EXCL_JSON = WORK / 'fpnet_excluded_identities.json'
excl_sha = sha256_file(EXCL_JSON)
assert excl_sha == EXCL_SHA, excl_sha
manifest_ids = set(json.loads(EXCL_JSON.read_text()))
assert len(manifest_ids) == 3110
script_sha = sha256_file(__file__)
log(stage='inputs', train_sha=train_sha[:12], excl_sha=excl_sha[:12], script_sha=script_sha[:12],
    rdkit=rdkit.__version__, smoke=SMOKE, epochs=EPOCHS)

schema = pq.read_schema(TRAIN_PQ)
names = set(schema.names)
need = ['inchikey14', 'normalized_smiles', 'ingest_lib', 'precursor_mz', 'adduct', 'ionization_mode',
        'collision_energy_ev', 'ms2_mzs', 'ms2_normalized_intensities']
missing = [c for c in need if c not in names]
assert not missing, f'missing columns: {missing}'
HAS_INS = 'instrument_type' in names
meta_cols = ['inchikey14', 'normalized_smiles', 'ingest_lib', 'precursor_mz', 'adduct',
             'ionization_mode', 'collision_energy_ev'] + (['instrument_type'] if HAS_INS else [])
meta = pl.read_parquet(TRAIN_PQ, columns=meta_cols).with_row_index('row_id')
total_rows = meta.height
meta = meta.filter(pl.col('inchikey14').is_not_null() & pl.col('normalized_smiles').is_not_null()
                   & pl.col('precursor_mz').is_not_null())
lib_counts = meta.group_by('ingest_lib').len().sort('len', descending=True)
ENVEDA_LIBS = {'enveda-np-examples', 'enveda-180'}
ingest_ids = set(meta.filter(pl.col('ingest_lib').is_in(list(ENVEDA_LIBS)))['inchikey14'].unique().to_list())
excl_ids = manifest_ids  # eval universe; union mode filters training rows below
log(stage='exclusion', has_instrument_type=HAS_INS,
    ingest_libs_present=[r for r in lib_counts['ingest_lib'].to_list() if r and 'enveda' in str(r).lower()],
    n_libs=lib_counts.height, manifest=len(manifest_ids), ingest_rule=len(ingest_ids),
    overlap=len(manifest_ids & ingest_ids), ingest_not_in_manifest=len(ingest_ids - manifest_ids),
    manifest_not_in_ingest=len(manifest_ids - ingest_ids), union=len(manifest_ids | ingest_ids), mode=EXCL_MODE)
clean = meta.filter(~pl.col('inchikey14').is_in(list(excl_ids)))
if SMOKE:
    keep = {k for k in clean['inchikey14'].unique().to_list() if h64(k + 'smoke') % 50 == 0}
    full_rows = clean.height
    clean = clean.filter(pl.col('inchikey14').is_in(list(keep)))
else:
    full_rows = clean.height
log(stage='clean', total_rows=total_rows, clean_rows=clean.height, full_clean_rows=full_rows)

# ---------------------------------------------------------------- fingerprints
NBITS_TOTAL = 10407


def _fp_worker(batch):
    from rdkit import Chem, RDLogger
    from rdkit.Chem import rdFingerprintGenerator, MACCSkeys, rdMolDescriptors
    RDLogger.DisableLog('rdApp.*')
    g2 = rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=4096, includeChirality=False)
    g3 = rdFingerprintGenerator.GetMorganGenerator(radius=3, fpSize=4096, includeChirality=False)
    gr = rdFingerprintGenerator.GetRDKitFPGenerator(fpSize=2048, maxPath=6)
    out_fp, out_fm, out_ok = [], [], []
    for smi in batch:
        m = Chem.MolFromSmiles(smi)
        if m is None:
            out_fp.append(np.zeros((NBITS_TOTAL + 7) // 8, dtype=np.uint8)); out_fm.append(''); out_ok.append(False)
            continue
        b = np.concatenate([
            g2.GetFingerprintAsNumPy(m).astype(np.uint8),
            g3.GetFingerprintAsNumPy(m).astype(np.uint8),
            gr.GetFingerprintAsNumPy(m).astype(np.uint8),
            np.asarray(MACCSkeys.GenMACCSKeys(m), dtype=np.uint8),
        ])
        out_fp.append(np.packbits(b)); out_fm.append(rdMolDescriptors.CalcMolFormula(m)); out_ok.append(True)
    return np.stack(out_fp, 0), out_fm, np.asarray(out_ok, bool)


ik_smi = clean.group_by('inchikey14').agg(pl.col('normalized_smiles').first()).sort('inchikey14')
cand_keys = ik_smi['inchikey14'].to_list()
cand_smis = ik_smi['normalized_smiles'].to_list()
chunks = [cand_smis[i:i + 2000] for i in range(0, len(cand_smis), 2000)]
fps_all, fms_all, oks_all = [], [], []
try:  # fork after polars can hang; fall back to serial if the pool stalls
    with ProcessPoolExecutor(max_workers=os.cpu_count() or 4, mp_context=mp.get_context('fork')) as ex:
        for fp_c, fm_c, ok_c in ex.map(_fp_worker, chunks, timeout=1800):
            fps_all.append(fp_c); fms_all.extend(fm_c); oks_all.append(ok_c)
    fp_mode = 'pool'
except Exception as e:
    log(stage='fp_pool_fallback', err=repr(e)[:200])
    fps_all, fms_all, oks_all = [], [], []
    for ch in chunks:
        fp_c, fm_c, ok_c = _fp_worker(ch)
        fps_all.append(fp_c); fms_all.extend(fm_c); oks_all.append(ok_c)
    fp_mode = 'serial'
fp_mat = np.concatenate(fps_all, 0); ok_arr = np.concatenate(oks_all, 0)
keep_ix = np.flatnonzero(ok_arr)
mol_keys = [cand_keys[i] for i in keep_ix]
mol_formulas = [fms_all[i] for i in keep_ix]
mol_fp_packed = fp_mat[keep_ix]
del fps_all, fp_mat, chunks; gc.collect()
ik_to_mol_idx = {k: i for i, k in enumerate(mol_keys)}
NMOL = len(mol_keys)
log(stage='fingerprints', molecules=NMOL, parse_fail=int((~ok_arr).sum()))

# splits on identity: 3% fpval held out; within it, selection vs report halves
val_keys = {k for k in mol_keys if h64(k + 'fpval') % 100 < 3}
sel_keys = {k for k in val_keys if h64(k + 'fpval_select_20261128') % 2 == 0}
rep_keys = val_keys - sel_keys
probe_keys = {k for k in mol_keys if k not in val_keys and h64(k + 'trainprobe') % 100 < 2
              and not (EXCL_MODE == 'union' and k in ingest_ids)}
assert sel_keys and rep_keys and not (sel_keys & rep_keys)
is_val_mol = np.zeros(NMOL, bool); is_sel_mol = np.zeros(NMOL, bool); is_rep_mol = np.zeros(NMOL, bool)
is_probe_mol = np.zeros(NMOL, bool)
is_ingest_mol = np.zeros(NMOL, bool)
for k in ingest_ids:
    if k in ik_to_mol_idx: is_ingest_mol[ik_to_mol_idx[k]] = True
for k in val_keys: is_val_mol[ik_to_mol_idx[k]] = True
for k in sel_keys: is_sel_mol[ik_to_mol_idx[k]] = True
for k in rep_keys: is_rep_mol[ik_to_mol_idx[k]] = True
for k in probe_keys: is_probe_mol[ik_to_mol_idx[k]] = True
is_trainable_mol = ~is_val_mol & ~(is_ingest_mol if EXCL_MODE == 'union' else np.zeros(NMOL, bool))
assert not (is_trainable_mol & is_val_mol).any()

formula_to_mols = {}
for i, fm in enumerate(mol_formulas):
    if fm:
        formula_to_mols.setdefault(fm, []).append(i)
# train-only groups for hard-negative sampling (CSR)
tr_groups = {}
for i, fm in enumerate(mol_formulas):
    if fm and is_trainable_mol[i]:
        tr_groups.setdefault(fm, []).append(i)
members, g_start, g_len = [], np.zeros(NMOL, np.int64), np.zeros(NMOL, np.int64)
for fm, ms in tr_groups.items():
    s = len(members); members.extend(ms)
    for m in ms:
        g_start[m] = s; g_len[m] = len(ms)
members = np.asarray(members, np.int64)
log(stage='splits', val=len(val_keys), select=len(sel_keys), report=len(rep_keys), probe=len(probe_keys),
    formulas=len(formula_to_mols), train_groups_ge2=sum(1 for v in tr_groups.values() if len(v) > 1))

# ---------------------------------------------------------------- spectra
MAX_PEAKS = 128
ADDUCT_LIST = [
    '[M+H]+', '[M+NH4]+', '[M+Na]+', '[M+K]+', '[M-H2O+H]+', '[M-2H2O+H]+', '[M]+',
    '[M-H]-', '[M-H2O-H]-', '[M+CH2O2-H]-', '[M+C2H4O2-H]-', '[M+Cl]-', '[M]-',
    '[M+2H]2+', '[M-2H]-', '[2M+H]+', '[2M+Na]+', '[2M+NH4]+', '[2M-H]-', '[2M+K]+', '<unk>'
]
ADDUCT_IX = {a: i for i, a in enumerate(ADDUCT_LIST)}


def instr_family(s):
    if s is None: return 4
    t = str(s).lower()
    if 'timstof' in t: return 0
    if 'orbitrap' in t or 'qft' in t or 'ftms' in t or 'exactive' in t: return 1
    if 'tof' in t: return 2
    if 'trap' in t or 'qq' in t: return 3
    return 4


def prep_peaks(mz, it, prec, max_peaks=MAX_PEAKS):
    mz = np.asarray(mz if mz is not None else [], np.float64)
    it = np.asarray(it if it is not None else [], np.float64)
    ok = np.isfinite(mz) & np.isfinite(it) & (it > 0) & (mz > 0) & (mz <= float(prec) + 1.5)
    mz, it = mz[ok], it[ok]
    if not len(mz):
        return np.zeros(0, np.float32), np.zeros(0, np.float32)
    keep = it >= 1e-3 * it.max()
    mz, it = mz[keep], it[keep]
    if len(mz) > max_peaks:
        order = np.argsort(-it)
        b = (mz // 50.0).astype(np.int64)[order]
        si = np.argsort(b, kind='stable'); bs = b[si]
        starts = np.r_[0, np.flatnonzero(np.diff(bs)) + 1]
        lens = np.diff(np.r_[starts, len(bs)])
        rk_sorted = np.arange(len(bs)) - np.repeat(starts, lens)
        rk = np.empty_like(rk_sorted); rk[si] = rk_sorted
        sel = order[rk < 8]  # in intensity order, at most 8 per 50-Da window
        if len(sel) > max_peaks:
            sel = sel[np.argsort(-it[sel])[:max_peaks]]
        elif len(sel) < max_peaks:
            chosen = np.zeros(len(mz), bool); chosen[sel] = True
            sel = np.concatenate([sel, order[~chosen[order]][:max_peaks - len(sel)]])
        mz, it = mz[sel], it[sel]
    o = np.argsort(mz)
    return mz[o].astype(np.float32), np.sqrt(it[o] / it[o].max()).astype(np.float32)


clean = clean.filter(pl.col('inchikey14').is_in(list(ik_to_mol_idx.keys()))).sort('row_id')
ce_raw = clean['collision_energy_ev']
if isinstance(ce_raw.dtype, (pl.List, pl.Array)):
    ce_all = ce_raw.list.mean().cast(pl.Float64, strict=False).to_numpy()
else:
    ce_all = ce_raw.cast(pl.Float64, strict=False).to_numpy()
rows = clean['row_id'].to_numpy().astype(np.int64)
n_all = len(rows)
mol_all = np.fromiter((ik_to_mol_idx[k] for k in clean['inchikey14'].to_list()), np.int64, n_all)
prec_all = clean['precursor_mz'].to_numpy().astype(np.float32)
ad_list = clean['adduct'].to_list()
ad_all = np.fromiter((ADDUCT_IX.get(str(a or ''), len(ADDUCT_LIST) - 1) for a in ad_list), np.int64, n_all)
ins_all = (np.fromiter((instr_family(s) for s in clean['instrument_type'].to_list()), np.int64, n_all)
           if HAS_INS else np.full(n_all, 4, np.int64))
md_all = np.fromiter((1.0 if str(p or '').lower().startswith('pos') else -1.0
                      for p in clean['ionization_mode'].to_list()), np.float32, n_all)
ce_all = np.where(np.isfinite(ce_all), ce_all, 30.0).astype(np.float32)
log(stage='meta', rows=n_all, adduct_unk_rate=round(float((ad_all == len(ADDUCT_LIST) - 1).mean()), 4),
    instr_family_counts=np.bincount(ins_all, minlength=5).tolist(),
    pos_rate=round(float((md_all > 0).mean()), 4))

M_all = np.zeros((n_all, MAX_PEAKS), np.float32)
V_all = np.zeros((n_all, MAX_PEAKS), np.float32)
K_all = np.zeros(n_all, np.int16)
off = 0; j = 0
for batch in pq.ParquetFile(TRAIN_PQ).iter_batches(batch_size=65536,
                                                   columns=['ms2_mzs', 'ms2_normalized_intensities', 'precursor_mz']):
    lo, hi = np.searchsorted(rows, off), np.searchsorted(rows, off + len(batch))
    if hi > lo:
        b = batch.take(rows[lo:hi] - off)
        for m_, v_, p_ in zip(b.column(0).to_pylist(), b.column(1).to_pylist(), b.column(2).to_pylist()):
            pm, pv = prep_peaks(m_, v_, p_)
            k = len(pm); M_all[j, :k] = pm; V_all[j, :k] = pv; K_all[j] = k; j += 1
    off += len(batch)
    if (off // 65536) % 8 == 0:
        log(stage='peaks', scanned=off, cached=j, of=n_all)
assert j == n_all
okspec = K_all >= 3
is_val_row = is_val_mol[mol_all]
tr_ix = np.flatnonzero(okspec & is_trainable_mol[mol_all])
sel_ix = np.flatnonzero(okspec & is_sel_mol[mol_all])
rep_ix = np.flatnonzero(okspec & is_rep_mol[mol_all])
probe_ix = np.flatnonzero(okspec & is_probe_mol[mol_all])
log(stage='spectra', usable=int(okspec.sum()), train=len(tr_ix), select=len(sel_ix), report=len(rep_ix),
    probe=len(probe_ix), median_peaks=float(np.median(K_all[okspec])))

# ---------------------------------------------------------------- GPU model
import torch
import torch.nn as nn
import torch.nn.functional as F
assert torch.cuda.is_available(), 'GPU required'
torch.manual_seed(SEED); np.random.seed(SEED)
dev = torch.device('cuda')
GPU_NAME = torch.cuda.get_device_name(0)
VRAM_GB = torch.cuda.get_device_properties(0).total_memory / (1024 ** 3)
USE_BF16 = torch.cuda.is_bf16_supported()
AMP = torch.bfloat16 if USE_BF16 else torch.float16
BATCH_SIZE = 512 if VRAM_GB >= 35 else (384 if VRAM_GB >= 20 else 256)
LR = 3e-4
log(stage='gpu', gpu=GPU_NAME, vram_gb=round(VRAM_GB, 1), bf16=USE_BF16, batch=BATCH_SIZE, torch=torch.__version__)

G = lambda a: torch.from_numpy(a).to(dev)
M_g, V_g, K_g = G(M_all), G(V_all), G(K_all.astype(np.int64))
mol_g, prec_g, ad_g, ins_g, ce_g, md_g = G(mol_all), G(prec_all), G(ad_all), G(ins_all), G(ce_all), G(md_all)
members_g, gstart_g, glen_g = G(members), G(g_start), G(g_len)
del M_all, V_all; gc.collect()
AR = torch.arange(MAX_PEAKS, device=dev)


def batch_tensors(ix, train):
    k = K_g[ix]
    valid = AR[None, :] < k[:, None]
    M, V = M_g[ix], V_g[ix]
    pad = ~valid
    if train:
        big = k > 6
        drop = (torch.rand(len(ix), MAX_PEAKS, device=dev) < 0.10) & valid
        apply = big & (drop.sum(1) < k - 3)
        pad = pad | (drop & apply[:, None])
        jit = torch.empty(len(ix), MAX_PEAKS, device=dev).uniform_(0.85, 1.15)
        V = torch.where(valid & big[:, None], V * jit, V)
    return M, V, pad, prec_g[ix], ad_g[ix], ins_g[ix], ce_g[ix], md_g[ix]


class SinEmb(nn.Module):
    def __init__(self, dim, lo=-2.0, hi=3.2):
        super().__init__()
        n = dim // 2
        wav = torch.pow(10.0, (hi - lo) * torch.linspace(0, 1, n) + lo)
        self.register_buffer('inv', (2 * math.pi) / wav)

    def forward(self, x):
        a = x.unsqueeze(-1) * self.inv
        return torch.cat([torch.sin(a), torch.cos(a)], -1)


class Block(nn.Module):
    def __init__(self, d, h, drop):
        super().__init__(); self.h = h
        self.n1 = nn.LayerNorm(d); self.qkv = nn.Linear(d, 3 * d); self.o = nn.Linear(d, d)
        self.n2 = nn.LayerNorm(d)
        self.ff = nn.Sequential(nn.Linear(d, 4 * d), nn.GELU(), nn.Dropout(drop), nn.Linear(4 * d, d))
        self.drop = nn.Dropout(drop)

    def forward(self, x, pad):
        B, N, D = x.shape; y = self.n1(x)
        q, k, v = self.qkv(y).view(B, N, 3, self.h, D // self.h).permute(2, 0, 3, 1, 4)
        a = F.scaled_dot_product_attention(q, k, v, attn_mask=(~pad)[:, None, None, :])
        x = x + self.drop(self.o(a.transpose(1, 2).reshape(B, N, D)))
        return x + self.drop(self.ff(self.n2(x)))


class SpecMolBiEnc(nn.Module):
    def __init__(self, nbits=NBITS_TOTAL, d=512, layers=6, heads=8, emb_dim=512, drop=0.12):
        super().__init__()
        self.mz_emb = SinEmb(d); self.nl_emb = SinEmb(d)
        self.pk = nn.Linear(2 * d + 1, d); self.prec_emb = SinEmb(d)
        self.ad = nn.Embedding(len(ADDUCT_LIST), d); self.ins = nn.Embedding(5, d)
        self.gl = nn.Linear(d + 3, d)
        self.blocks = nn.ModuleList([Block(d, heads, drop) for _ in range(layers)])
        self.norm = nn.LayerNorm(d)
        self.spec_proj = nn.Sequential(nn.Linear(2 * d, 1024), nn.GELU(), nn.Dropout(drop), nn.Linear(1024, emb_dim))
        self.mol_in = nn.Sequential(nn.Linear(nbits, 1536), nn.LayerNorm(1536), nn.GELU(), nn.Dropout(0.20))
        self.mol_res = nn.Sequential(nn.Linear(1536, 1536), nn.LayerNorm(1536), nn.GELU(), nn.Dropout(0.20), nn.Linear(1536, 1536))
        self.mol_proj = nn.Sequential(nn.LayerNorm(1536), nn.Linear(1536, emb_dim))
        self.logit_scale = nn.Parameter(torch.tensor(math.log(20.0)))

    def encode_spec(self, mz, it, pad, prec, ad, ins, ce, mode):
        B, N = mz.shape; nl = (prec[:, None] - mz).clamp(min=0)
        p = self.pk(torch.cat([self.mz_emb(mz), self.nl_emb(nl), it.unsqueeze(-1)], -1))
        g = self.gl(torch.cat([self.prec_emb(prec), (ce / 100.0).unsqueeze(-1), mode.unsqueeze(-1),
                               torch.log1p(prec).unsqueeze(-1) / 10.0], -1)) + self.ad(ad) + self.ins(ins)
        x = torch.cat([g.unsqueeze(1), p], 1)
        pad2 = torch.cat([torch.zeros(B, 1, dtype=torch.bool, device=pad.device), pad], 1)
        for b in self.blocks: x = b(x, pad2)
        x = self.norm(x); cls = x[:, 0]
        msk = (~pad2[:, 1:]).float().unsqueeze(-1)
        mean = (x[:, 1:] * msk).sum(1) / msk.sum(1).clamp(min=1)
        return F.normalize(self.spec_proj(torch.cat([cls, mean], -1)), dim=-1)

    def encode_mol(self, fp_bits):
        h = self.mol_in(fp_bits)
        h = h + self.mol_res(h)
        return F.normalize(self.mol_proj(h), dim=-1)


bit_shifts = torch.arange(7, -1, -1, device=dev, dtype=torch.uint8)
fp_packed_gpu = torch.from_numpy(mol_fp_packed).to(dev)


def unpack_fps(mol_idxs_t):
    pk = fp_packed_gpu[mol_idxs_t]
    return ((pk.unsqueeze(-1) >> bit_shifts) & 1).reshape(len(mol_idxs_t), -1)[:, :NBITS_TOTAL].float()


def build_eval(row_ix):
    mols = sorted(set(mol_all[row_ix].tolist()))
    groups = {mi: formula_to_mols[mol_formulas[mi]] for mi in mols
              if len(formula_to_mols.get(mol_formulas[mi], [])) >= 2}
    rix = row_ix[np.isin(mol_all[row_ix], np.fromiter(groups.keys(), np.int64, len(groups)))]
    sizes = np.array([len(v) for v in groups.values()])
    rand = float(np.mean([sum(1.0 / r for r in range(1, min(n, 25) + 1)) / n for n in sizes])) if len(sizes) else 0.0
    return {'groups': groups, 'rows': rix, 'n': len(groups), 'median_group': float(np.median(sizes)) if len(sizes) else 0.0,
            'mean_group': float(sizes.mean()) if len(sizes) else 0.0, 'random_mrr25': rand}


@torch.inference_mode()
def eval_isomer_mrr(model, ev):
    model.eval()
    groups = ev['groups']
    needed = sorted({c for cs in groups.values() for c in cs})
    needed_map = {m: i for i, m in enumerate(needed)}
    embs = []
    for s in range(0, len(needed), 2048):
        idx_t = torch.tensor(needed[s:s + 2048], dtype=torch.long, device=dev)
        with torch.autocast('cuda', dtype=AMP):
            embs.append(model.encode_mol(unpack_fps(idx_t)).float())
    mol_embs = torch.cat(embs, 0)
    q_mols = sorted(groups.keys()); q_pos = {m: i for i, m in enumerate(q_mols)}
    acc = torch.zeros(len(q_mols), mol_embs.shape[1], device=dev)
    rix = torch.from_numpy(ev['rows']).to(dev)
    qmap = torch.full((NMOL,), -1, dtype=torch.long, device=dev)
    qmap[torch.tensor(q_mols, device=dev)] = torch.arange(len(q_mols), device=dev)
    for s in range(0, len(rix), 2048):
        ix = rix[s:s + 2048]
        with torch.autocast('cuda', dtype=AMP):
            zs = model.encode_spec(*batch_tensors(ix, False)).float()
        acc.index_add_(0, qmap[mol_g[ix]], zs)
    zq = F.normalize(acc, dim=-1)
    mrr, t1, t5 = [], [], []
    for mi in q_mols:
        cands = groups[mi]
        sims = zq[q_pos[mi]] @ mol_embs[[needed_map[c] for c in cands]].T
        true = sims[cands.index(mi)]
        rk = int((sims > true).sum().item()) + 1
        mrr.append(1.0 / rk if rk <= 25 else 0.0); t1.append(rk == 1); t5.append(rk <= 5)
    return {'mrr25': float(np.mean(mrr)), 'top1': float(np.mean(t1)), 'top5': float(np.mean(t5)), 'n': len(mrr)}


EV = {'select': build_eval(sel_ix), 'report': build_eval(rep_ix), 'trainprobe': build_eval(probe_ix),
      'report_timstof': build_eval(rep_ix[ins_all[rep_ix] == 0])}
log(stage='eval_sets', **{k: {kk: v[kk] for kk in ('n', 'median_group', 'mean_group', 'random_mrr25')} for k, v in EV.items()})

model = SpecMolBiEnc().to(dev)
opt = torch.optim.AdamW(model.parameters(), lr=LR, weight_decay=1e-2)
sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=EPOCHS, eta_min=1e-5)
scaler = torch.amp.GradScaler('cuda', enabled=not USE_BF16)
CKPT_LAST, CKPT_BEST = OUT / 'ckpt_last.pt', OUT / 'best_contrastive_scorer.pt'
start_ep, best = 1, -1.0
history = []
if CKPT_LAST.exists():
    ck = torch.load(CKPT_LAST, map_location=dev, weights_only=False)
    model.load_state_dict(ck['model']); opt.load_state_dict(ck['opt']); sched.load_state_dict(ck['sched'])
    start_ep, best, history = ck['epoch'] + 1, ck['best'], ck['history']
    log(stage='resume', epoch=ck['epoch'], best=best)
n_params = sum(p.numel() for p in model.parameters())
tr_ix_g = torch.from_numpy(tr_ix).to(dev)
steps_per_epoch = len(tr_ix) // BATCH_SIZE
log(stage='train_start', params_m=round(n_params / 1e6, 2), steps_per_epoch=steps_per_epoch,
    full_steps_per_epoch=(full_rows * len(tr_ix) // max(n_all, 1)) // BATCH_SIZE)

for ep in range(start_ep, EPOCHS + 1):
    model.train(); t_ep = time.monotonic(); loss_sum = 0.0; masked_sum = 0; hard_sum = 0
    perm = tr_ix_g[torch.randperm(len(tr_ix_g), device=dev)]
    for st in range(steps_per_epoch):
        ix = perm[st * BATCH_SIZE:(st + 1) * BATCH_SIZE]
        m_b = mol_g[ix]
        gl = glen_g[m_b]
        pick = members_g[gstart_g[m_b] + (torch.rand(len(m_b), device=dev) * gl.clamp(min=1)).long().clamp(max=(gl - 1).clamp(min=0))]
        hard = pick[(gl > 1) & (pick != m_b)]
        all_m = torch.cat([m_b, hard])
        B = len(m_b)
        same = m_b[:, None] == all_m[None, :]
        same[torch.arange(B, device=dev), torch.arange(B, device=dev)] = False
        opt.zero_grad(set_to_none=True)
        with torch.autocast('cuda', dtype=AMP):
            zs = model.encode_spec(*batch_tensors(ix, True))
            zm = model.encode_mol(unpack_fps(all_m))
        scale = model.logit_scale.exp().clamp(max=100.0)
        logits = (scale * (zs.float() @ zm.float().T)).masked_fill(same, float('-inf'))
        tgt = torch.arange(B, device=dev)
        loss = 0.5 * (F.cross_entropy(logits, tgt) + F.cross_entropy(logits[:, :B].T, tgt))
        scaler.scale(loss).backward()
        scaler.unscale_(opt)
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        scaler.step(opt); scaler.update()
        if st % 200 == 0:
            loss_sum += float(loss.item()); masked_sum += int(same.sum().item()); hard_sum += len(hard)
            if st % 1000 == 0:
                log(stage='step', ep=ep, step=st, loss=round(float(loss.item()), 4),
                    sec_per_step=round((time.monotonic() - t_ep) / (st + 1), 4))
    sched.step()
    t_train = time.monotonic() - t_ep
    res = {k: eval_isomer_mrr(model, EV[k]) for k in ('select', 'trainprobe')}
    n_samp = max(1, (steps_per_epoch + 199) // 200)
    rec = {'epoch': ep, 'loss': round(loss_sum / n_samp, 4), 'masked_fn_per_batch': round(masked_sum / n_samp, 2),
           'hard_per_batch': round(hard_sum / n_samp, 1), 'select': res['select'], 'trainprobe': res['trainprobe'],
           'train_sec': round(t_train, 1), 'epoch_sec': round(time.monotonic() - t_ep, 1),
           'logit_scale': round(float(model.logit_scale.detach().exp()), 2)}
    history.append(rec); log(stage='epoch', **rec)
    if res['select']['mrr25'] > best:
        best = res['select']['mrr25']
        torch.save({'model': model.state_dict(), 'nbits': NBITS_TOTAL, 'd': 512, 'layers': 6, 'heads': 8,
                    'emb_dim': 512, 'select_mrr25': best, 'epoch': ep}, CKPT_BEST)
    torch.save({'model': model.state_dict(), 'opt': opt.state_dict(), 'sched': sched.state_dict(),
                'epoch': ep, 'best': best, 'history': history}, CKPT_LAST)
    if (time.monotonic() - T0) / 3600 + rec['epoch_sec'] / 3600 > MAX_HOURS:
        log(stage='budget_stop', epoch=ep); break

# ---------------------------------------------------------------- final report + export
ck_best = torch.load(CKPT_BEST, map_location=dev, weights_only=False)
model.load_state_dict(ck_best['model'])
final = {k: eval_isomer_mrr(model, EV[k]) for k in ('select', 'report', 'report_timstof', 'trainprobe') if EV[k]['n'] > 0}
gap = ((final['trainprobe']['mrr25'] - final['report']['mrr25']) / final['trainprobe']['mrr25']
       if final['trainprobe']['mrr25'] > 0 else None)
EXPORT = OUT / 'export'
EXPORT.mkdir(exist_ok=True)
out_pt = EXPORT / 'contrastive_scorer.pt'
torch.save({k: (v.cpu() if hasattr(v, 'cpu') else v) for k, v in ck_best.items()} | {'model': {k: v.cpu() for k, v in ck_best['model'].items()}}, out_pt)
(EXPORT / 'excluded_identities.json').write_text(json.dumps(sorted(manifest_ids | ingest_ids if EXCL_MODE == 'union' else manifest_ids)))
verdict = {
    'run': 'p12_contrastive_headless', 'smoke': SMOKE, 'excl_mode': EXCL_MODE, 'train_spectra': int(len(tr_ix)), 'gpu': GPU_NAME, 'epochs_run': len(history),
    'epochs_planned': EPOCHS, 'best_epoch': int(ck_best['epoch']),
    'final': final, 'random_baseline_mrr25': {k: EV[k]['random_mrr25'] for k in EV},
    'eval_groups': {k: {kk: EV[k][kk] for kk in ('n', 'median_group', 'mean_group')} for k in EV},
    'train_report_gap_pct': None if gap is None else round(100 * gap, 2),
    'history': history,
    'hashes': {'trainset': train_sha, 'exclusion_manifest': excl_sha, 'script': script_sha,
               'source_notebook': NOTEBOOK_SHA, 'contrastive_scorer_pt': sha256_file(out_pt),
               'excluded_identities_union': sha256_file(EXPORT / 'excluded_identities.json')},
    'exclusions': {'manifest': len(manifest_ids), 'ingest_rule': len(ingest_ids), 'union': len(manifest_ids | ingest_ids),
                   'train_filter': 'manifest + ingest_lib rule' if EXCL_MODE == 'union' else 'manifest'},
    'arch': {'name': 'SpecMolBiEnc', 'nbits': NBITS_TOTAL, 'd': 512, 'layers': 6, 'heads': 8, 'emb_dim': 512,
             'max_peaks': MAX_PEAKS, 'adducts': ADDUCT_LIST, 'params_m': round(n_params / 1e6, 2)},
    'wall_hours': round((time.monotonic() - T0) / 3600, 3),
    'note': 'Internal isomer-group metric on train.parquet identities only; not comparable to Pad57 blind 0.808. '
            'Promotion needs a FRESHDEV screen and a review GO. No Kaggle dataset created.',
}
(EXPORT / 'scorer_config.json').write_text(json.dumps(verdict['arch'] | {'best_epoch': verdict['best_epoch']}, indent=2))
(OUT / 'p12_verdict.json').write_text(json.dumps(verdict, indent=2))
log(stage='done', final=final, gap_pct=verdict['train_report_gap_pct'], wall_h=verdict['wall_hours'])
