"""v7ext (Claude 28-11): v7 recipe (TF 12 epochs, same seed; v7 MLP kept) + clean public spectra. Derived from the v8 worker.
Colab GPU Proof 4: High-Res Mass-Defect FPNet-v6 (PeakTransformer fmax=5.3 fp32_embed=True + Wide/Deep MLP).

100% compatible with production casmi_final.py / fpnet_train.py (ZERO driver code changes!).
100% fold-safe: excludes exact 3,110 identities from casmi26-fpnet-foldsafe-v5/fpnet_excluded_identities.json.
Evaluates PAIRED against FP4+A3 (prod+v5) on held-out fpval identities (K<=3, peak_w_prob, 2000 bootstrap).
"""
import os, sys, json, time, math, hashlib, subprocess, zipfile, tarfile
from pathlib import Path
import gc

_tok = Path.home() / '.kaggle/access_token'
assert _tok.exists(), 'Missing Kaggle creds'
os.environ['KAGGLE_API_TOKEN'] = _tok.read_text().strip()


import numpy as np
import polars as pl
import pyarrow.parquet as pq
import torch
import torch.nn as nn
import torch.nn.functional as F

assert 'pandas' not in sys.modules
assert torch.cuda.is_available(), 'GPU required'

t0 = time.monotonic()
DEV = 'cuda'
GPU_NAME = torch.cuda.get_device_name(0)
USE_BF16 = torch.cuda.is_bf16_supported()
AMP_DTYPE = torch.bfloat16 if USE_BF16 else torch.float16
print(f"torch {torch.__version__} | GPU: {GPU_NAME} | bf16: {USE_BF16}", flush=True)

# Scale epochs & batch size gracefully to GPU class so total run stays ~25-45 min
IS_FAST_GPU = True
EPOCHS_TF = 12   # v7 recipe; v7ext (Claude 28-11) changes only the training data
EPOCHS_MLP = 10
BS_TF = 512 if IS_FAST_GPU else 256
BS_MLP = 1024 if IS_FAST_GPU else 512

NBITS, NPEAK, FRAG_BINS, LOSS_BINS = 4096, 64, 1500, 500
ARCH_TF = {'d': 256, 'layers': 6, 'heads': 8, 'nfreq': 32, 'fmax': 5.3, 'fp32_embed': True, 'dropout': 0.12}
ARCH_MLP = {'width': 3072, 'depth': 3, 'dropout': 0.25}

VARIANT = os.environ.get('V7EXT_VARIANT', 'all'); assert VARIANT in ('all', 'mb')   # all = MassBank + GNPS-MULTIPLEX; mb = MassBank only
WORK = Path(f'/home/knight2/casmi26/runs/fpnet_v7ext_{VARIANT}')
DATA = Path('/home/knight2/casmi26/data')
OUT = WORK / 'out'
for d in (DATA, OUT):
    d.mkdir(parents=True, exist_ok=True)

def dl_kernel(slug: str, sub: str) -> Path:
    dest = DATA / sub
    dest.mkdir(parents=True, exist_ok=True)
    if not any(dest.rglob('fpnet_config.json')):
        print(f"Downloading kernel {slug}...", flush=True)
        from kaggle.api.kaggle_api_extended import KaggleApi
        _a = KaggleApi(); _a.authenticate()
        _a.kernels_output(slug, path=str(dest), force=True, quiet=True)
    return next(dest.rglob('fpnet_config.json')).parent

_w0 = time.time()
while (not (DATA / 'train.parquet').exists() or list(DATA.glob('*.zip'))) and time.time() - _w0 < 1500:
    print('waiting for shared train.parquet (pad57 download)...', flush=True); time.sleep(30)
if not (DATA / 'train.parquet').exists():
    print("Downloading train.parquet from Kaggle competition...", flush=True)
    from kaggle.api.kaggle_api_extended import KaggleApi
    _a = KaggleApi(); _a.authenticate()
    _a.competition_download_file('enveda-CASMI26-molecule-id-mass-spectra', 'train.parquet', path=str(DATA), quiet=True)
    print("Extracting train.parquet.zip...", flush=True)
    for z in DATA.glob('*.zip'):
        zipfile.ZipFile(z).extractall(DATA)
        z.unlink()
    print("train.parquet ready.", flush=True)

DIR_PROD = dl_kernel('develuse/casmi26-fpnet-production', 'prod')
DIR_V5M = dl_kernel('develuse/casmi26-fpnet-foldsafe-v5', 'v5m')
DIR_V5T = dl_kernel('develuse/casmi26-fpnet-foldsafe-v5-tf', 'v5t')

TRAIN_PQ = next(DATA.rglob('train.parquet'))
EXCL_JSON = next(DIR_V5M.rglob('fpnet_excluded_identities.json'))
enveda_ids = set(json.loads(EXCL_JSON.read_text()))
print(f"Loaded datasets in {time.monotonic()-t0:.1f}s | exclusions={len(enveda_ids)}", flush=True)

def h64(s: str) -> int:
    return int.from_bytes(hashlib.sha256(s.encode()).digest()[:8], 'big')

def fp_chunk(smiles):
    from rdkit import Chem, RDLogger
    from rdkit.Chem import rdFingerprintGenerator
    RDLogger.DisableLog('rdApp.*')
    gen = rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=NBITS, includeChirality=False)
    out = np.zeros((len(smiles), NBITS // 8), np.uint8)
    ok = np.zeros(len(smiles), bool)
    for i, s in enumerate(smiles):
        m = Chem.MolFromSmiles(s) if isinstance(s, str) else None
        if m is None:
            continue
        bits = np.zeros(NBITS, np.uint8)
        bits[list(gen.GetFingerprint(m).GetOnBits())] = 1
        out[i] = np.packbits(bits)
        ok[i] = True
    return out, ok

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

class MLP(nn.Module):
    def __init__(self, meta_dim, width=2048, depth=2, dropout=.2):
        super().__init__()
        layers, d_in = [], FRAG_BINS + LOSS_BINS + meta_dim
        for _ in range(depth):
            layers += [nn.Linear(d_in, width), nn.GELU(), nn.LayerNorm(width), nn.Dropout(dropout)]
            d_in = width
        self.net = nn.Sequential(*layers, nn.Linear(d_in, NBITS))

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
        self.head = nn.Sequential(nn.LayerNorm(d), nn.Linear(d, 1024), nn.GELU(), nn.Linear(1024, out_dim or NBITS))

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

def unpack(packed):
    bits = (packed[..., None] >> torch.arange(7, -1, -1, device=packed.device, dtype=torch.uint8)) & 1
    return bits.reshape(packed.shape[0], -1).float()

def prob_tanimoto(p, f):
    inter = p @ f.T
    return inter / (p.sum(1, keepdim=True) + f.sum(1)[None] - inter + 1e-6)

# Use exact adduct list from v5 so meta_dim & encoding match 100%
v5_cfg = json.loads((DIR_V5M / 'fpnet_config.json').read_text())
adducts = list(v5_cfg['adducts'])
ad_index = {x: i for i, x in enumerate(adducts)}

schema = pq.read_schema(TRAIN_PQ).names
has_ce = 'collision_energy_ev' in schema
cols = ['ingest_lib', 'normalized_smiles', 'inchikey14', 'molecular_formula', 'adduct', 'ionization_mode', 'precursor_mz']
meta = pl.read_parquet(TRAIN_PQ, columns=cols + (['collision_energy_ev'] if has_ce else [])).with_row_index('row_id')
if has_ce and isinstance(meta.schema['collision_energy_ev'], (pl.List, pl.Array)):
    meta = meta.with_columns(pl.col('collision_energy_ev').list.mean())
meta = meta.filter(~pl.col('inchikey14').is_in(list(enveda_ids)))
# --- v7ext (Claude 28-11): clean public spectra, commercially usable per record and NIST-free (owner decision 14:40Z),
# built from primary sources by build_public_clean.py; FRESHDEV/NP-DEV hold-out, the 3,110 exclusions and fpval identities removed.
EXT = pl.read_parquet('/mnt/pmem1/casmi26/ext_clean/spectra.parquet').filter(
    ~pl.col('in_holdout') & ~pl.col('in_excl') & ~pl.col('in_fpval') & pl.col('precursor_mz').is_not_null()
    & pl.col('ion_mode').is_in(['POS', 'NEG']) & (pl.col('n_peaks') > 0) & ~pl.col('inchikey14').is_in(list(enveda_ids)))
if VARIANT == 'mb':
    EXT = EXT.filter(pl.col('source') == 'MassBank')
_ADD_FIX = {'[M+H-H2O]+': '[M-H2O+H]+', '[M+HCOO]-': '[M+CH2O2-H]-', '[M+FA-H]-': '[M+CH2O2-H]-', '[M+CHO2]-': '[M+CH2O2-H]-'}
def _norm_add(a, pos):
    a = (a or '').strip()
    if a and not a.startswith('['):
        a = '[' + a + ']' + ('+' if pos else '-')
    return _ADD_FIX.get(a, a) or None
def _ce(x):
    import re as _re
    x = (x or '').lower(); m_ = _re.search(r'(\d+(?:\.\d+)?)', x)
    return None if (not m_ or '%' in x or 'nce' in x or 'nominal' in x) else float(m_.group(1))
_pos = (EXT['ion_mode'] == 'POS').to_list()
ext_meta = pl.DataFrame({
    'row_id': np.arange(int(meta['row_id'].max()) + 1, int(meta['row_id'].max()) + 1 + EXT.height),
    'ingest_lib': ('ext:' + EXT['source']).to_list(), 'normalized_smiles': EXT['smiles'].to_list(), 'inchikey14': EXT['inchikey14'].to_list(),
    'molecular_formula': [None] * EXT.height, 'adduct': [_norm_add(a, p_) for a, p_ in zip(EXT['adduct'].to_list(), _pos)],
    'ionization_mode': ['positive' if p_ else 'negative' for p_ in _pos], 'precursor_mz': EXT['precursor_mz'].to_list(),
    **({'collision_energy_ev': [_ce(c) for c in EXT['collision_energy'].to_list()]} if has_ce else {})})
ext_meta = ext_meta.select([pl.col(c).cast(meta.schema[c]) for c in meta.columns]).with_columns(pl.Series('ext_ix', np.arange(EXT.height)))
EXT_MZ, EXT_IT = EXT['mz'].to_list(), EXT['intensity'].to_list()
print(f"v7ext[{VARIANT}]: external rows={ext_meta.height:,} | identities={ext_meta['inchikey14'].n_unique():,} | "
      f"adducts in vocabulary={float(ext_meta['adduct'].is_in(adducts).mean()):.3f}", flush=True)
ids = pl.concat([meta.select('inchikey14', 'normalized_smiles', 'molecular_formula'), ext_meta.select('inchikey14', 'normalized_smiles', 'molecular_formula')]).group_by('inchikey14', maintain_order=True).agg(pl.col('normalized_smiles').first(), pl.col('molecular_formula').first())   # train first: train SMILES/formula win
print(f"Fold-safe meta: rows={meta.height:,} | identities={ids.height:,}", flush=True)

smiles = ids['normalized_smiles'].to_list()
chunks = [smiles[i:i + 8192] for i in range(0, len(smiles), 8192)]
res = []
for ci, ch in enumerate(chunks):
    res.append(fp_chunk(ch))
    print(f"  FP chunk {ci+1}/{len(chunks)} done ({time.monotonic()-t0:.1f}s)", flush=True)
fps = np.concatenate([r[0] for r in res])
ok = np.concatenate([r[1] for r in res])
del res, chunks, smiles; gc.collect()
ids = ids.with_columns(pl.Series('fp_ok', ok)).with_row_index('iid')
iid_map = dict(zip(ids['inchikey14'].to_list(), ids['iid'].to_list()))
val_ids = {k for k in iid_map if h64(k + 'fpval') % 100 < 3}

meta = meta.join(ids.select('inchikey14', 'iid', 'fp_ok'), on='inchikey14').filter(pl.col('fp_ok')).sort('row_id')
rows = meta['row_id'].to_numpy().astype(np.int64)
n = len(rows)
M = np.zeros((n, NPEAK), np.float32)
V = np.zeros((n, NPEAK), np.float32)
NP = np.zeros(n, np.float32)
P = meta['precursor_mz'].to_numpy().astype(np.float32)
off = 0
j = 0
for batch in pq.ParquetFile(TRAIN_PQ).iter_batches(batch_size=65536, columns=['ms2_mzs', 'ms2_normalized_intensities', 'precursor_mz']):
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
    if (off // 65536) % 5 == 0:
        print(f"  scanned {off:,} rows | cached {j:,}/{n:,} ({time.monotonic()-t0:.1f}s)", flush=True)
assert j == n
# v7ext: append the external spectra after the train rows (same peak rule as train: m<p-0.5, top64, sqrt(v/max))
ext_j = ext_meta.join(ids.select('inchikey14', 'iid', 'fp_ok'), on='inchikey14').filter(pl.col('fp_ok'))
ne = ext_j.height; Me = np.zeros((ne, NPEAK), np.float32); Ve = np.zeros((ne, NPEAK), np.float32); NPe = np.zeros(ne, np.float32)
for k_, (ix_, p_) in enumerate(zip(ext_j['ext_ix'].to_list(), ext_j['precursor_mz'].to_list())):
    pm, pv = peaks_of(EXT_MZ[ix_], EXT_IT[ix_], p_); Me[k_, :len(pm)] = pm; Ve[k_, :len(pv)] = pv; NPe[k_] = float(len(pm))
meta = pl.concat([meta, ext_j.select(meta.columns)])
M = np.concatenate([M, Me]); V = np.concatenate([V, Ve]); NP = np.concatenate([NP, NPe]); P = meta['precursor_mz'].to_numpy().astype(np.float32); n = meta.height
del EXT_MZ, EXT_IT, Me, Ve; gc.collect()
print(f"v7ext[{VARIANT}]: appended {ne:,} external spectra; total rows {n:,}", flush=True)

pol = (meta['ionization_mode'].cast(pl.String).str.to_lowercase() == 'positive').to_numpy().astype(np.float32) * 2 - 1
ce = meta['collision_energy_ev'].cast(pl.Float64, strict=False).to_numpy() if has_ce else np.full(n, np.nan)
ad = np.zeros((n, len(adducts) + 1), np.float32)
ad[np.arange(n), [ad_index.get(x, len(adducts)) for x in meta['adduct'].to_list()]] = 1.0
META = np.c_[P / 1000., pol, np.nan_to_num(ce / 100.), np.isnan(ce).astype(np.float32), ad].astype(np.float32)
assert META.shape[1] == int(v5_cfg['meta_dim']), (META.shape[1], v5_cfg['meta_dim'])

has_peak = V.max(1) > 0
is_val = np.isin(meta['inchikey14'].to_numpy(), list(val_ids))
target = meta['iid'].to_numpy().astype(np.int64)
tr_idx = np.flatnonzero(has_peak & ~is_val)
va_idx = np.flatnonzero(has_peak & is_val)
print(f"Spectra cached in {time.monotonic()-t0:.1f}s | train={len(tr_idx):,} | val={len(va_idx):,} | val_ids={len(val_ids):,}", flush=True)

formula = ids['molecular_formula'].to_list()
groups = {}
for i, f in enumerate(formula):
    if ok[i]:
        groups.setdefault(f, []).append(i)

rng_ev = np.random.default_rng(17)
ev = rng_ev.choice(va_idx, min(5000, len(va_idx)), replace=False)
ev = np.array([e for e in ev if len(groups.get(formula[target[e]], [])) >= 2])

FP_GPU = torch.from_numpy(fps).to(DEV)
Mt = torch.from_numpy(M).pin_memory()
Vt = torch.from_numpy(V).pin_memory()
Pt = torch.from_numpy(P).pin_memory()
MT = torch.from_numpy(META).pin_memory()
T = torch.from_numpy(target).long()

@torch.inference_mode()
def eval_single_spec(model, idx_arr, bs=512):
    model.eval()
    probs_all = []
    for s in range(0, len(idx_arr), bs):
        ix = idx_arr[s:s + bs]
        with torch.autocast('cuda', dtype=AMP_DTYPE):
            lg = model(Mt[ix].to(DEV, non_blocking=True), Vt[ix].to(DEV, non_blocking=True), MT[ix].to(DEV, non_blocking=True), Pt[ix].to(DEV, non_blocking=True))
        probs_all.append(torch.sigmoid(lg.float()).cpu().numpy())
    P_out = np.concatenate(probs_all, axis=0)
    rrs = []
    for k_i, e in enumerate(idx_arr):
        tid = int(target[e])
        g = groups[formula[tid]]
        cands = np.unpackbits(fps[g], axis=1).astype(np.float32)
        p = P_out[k_i]
        inter = cands @ p
        sc = inter / (p.sum() + cands.sum(1) - inter + 1e-6)
        pos = g.index(tid)
        rk = int((sc > sc[pos]).sum()) + 1
        rrs.append(1.0 / rk if rk <= 25 else 0.0)
    return float(np.mean(rrs)), float(P_out.sum(1).mean())

def train_model(name, model, epochs, bs, lr, seed):
    torch.manual_seed(seed)
    np.random.seed(seed)
    model = model.to(DEV)
    opt = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=1e-4)
    steps_per_ep = (len(tr_idx) + bs - 1) // bs
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=epochs * steps_per_ep, eta_min=lr * 0.03)
    scaler = torch.amp.GradScaler('cuda', enabled=(not USE_BF16))
    best_mrr, best_sd = -1.0, None
    hist = []
    for ep in range(1, epochs + 1):
        te = time.monotonic()
        model.train()
        perm = np.random.default_rng(seed + ep).permutation(tr_idx)
        tot_loss, nb = 0.0, 0
        for s in range(0, len(perm), bs):
            ix = perm[s:s + bs]
            m_b = Mt[ix].to(DEV, non_blocking=True)
            v_b = Vt[ix].to(DEV, non_blocking=True)
            x_b = MT[ix].to(DEV, non_blocking=True)
            p_b = Pt[ix].to(DEV, non_blocking=True)
            y_b = unpack(FP_GPU[T[ix].to(DEV, non_blocking=True)])
            opt.zero_grad(set_to_none=True)
            with torch.autocast('cuda', dtype=AMP_DTYPE):
                lg = model(m_b, v_b, x_b, p_b)
                loss = F.binary_cross_entropy_with_logits(lg, y_b)
            if USE_BF16:
                loss.backward()
                torch.nn.utils.clip_grad_norm_(model.parameters(), 2.0)
                opt.step()
            else:
                scaler.scale(loss).backward()
                scaler.unscale_(opt)
                torch.nn.utils.clip_grad_norm_(model.parameters(), 2.0)
                scaler.step(opt)
                scaler.update()
            sched.step()
            tot_loss += float(loss.item())
            nb += 1
        mrr, psum = eval_single_spec(model, ev)
        rec = {'ep': ep, 'loss': round(tot_loss / nb, 5), 'val_mrr25': round(mrr, 5), 'mean_prob_sum': round(psum, 2), 'sec': round(time.monotonic() - te, 1)}
        hist.append(rec)
        print(f"[{name}] ep={ep}/{epochs} loss={rec['loss']} val_mrr25={rec['val_mrr25']} psum={rec['mean_prob_sum']} ({rec['sec']}s)", flush=True)
        if mrr > best_mrr:
            best_mrr = mrr
            best_sd = {k: v.detach().float().cpu().clone() for k, v in model.state_dict().items()}
    model.load_state_dict(best_sd)
    return model.eval(), best_sd, best_mrr, hist

# Train High-Res Mass-Defect PeakTransformer (v6_tf) and Deep/Wide MLP (v6_mlp)
tf_v6 = PeakTransformer(META.shape[1], **ARCH_TF)
tf_v6, tf_sd, tf_best, tf_hist = train_model('v6_tf_fmax53', tf_v6, EPOCHS_TF, BS_TF, lr=4e-4, seed=20261130)

mlp_v6 = MLP(META.shape[1], **ARCH_MLP)
mlp_v6.load_state_dict(torch.load('/home/knight2/casmi26/runs/fpnet_v7/out/fpnet_mlp.pt', map_location='cpu', weights_only=True))   # v8: the v7 MLP is kept (MLP adds little)
mlp_v6 = mlp_v6.to(DEV).eval(); mlp_sd = {k: v.detach().float().cpu().clone() for k, v in mlp_v6.state_dict().items()}; mlp_best = None; mlp_hist = []

# Save production-compatible FPNet v6 bundle
cfg_v6 = {
    'nbits': NBITS, 'npeak': NPEAK, 'frag_bins': FRAG_BINS, 'loss_bins': LOSS_BINS,
    'adducts': adducts, 'meta_dim': int(META.shape[1]),
    'morgan': {'radius': 2, 'fpSize': NBITS, 'includeChirality': False},
    'peaks': 'm<p-0.5, top64 by intensity, sqrt(v/max)',
    'excluded_identity_libraries': ['enveda-np-examples', 'enveda-180'],
    'val_rule': "sha256(inchikey14+'fpval')%100<3",
    'precision': 'train AMP bf16/fp16 with fp32 master weights; checkpoints fp32; fp32_embed=True for exact mass defects',
    'arch': {'tf': ARCH_TF, 'mlp': ARCH_MLP},
}
torch.save(tf_sd, OUT / 'fpnet_tf.pt')
torch.save(mlp_sd, OUT / 'fpnet_mlp.pt')
(OUT / 'fpnet_config.json').write_text(json.dumps(cfg_v6, indent=1))
(OUT / 'fpnet_excluded_identities.json').write_text(json.dumps(sorted(enveda_ids)))

# --- EXACT PAIRED ADMISSION GATE vs FP4+A3 on held-out fpval (K <= 3, peak_w_prob) ---
def load_existing(d: Path, fam: str):
    c = json.loads((d / 'fpnet_config.json').read_text())
    cls = MLP if fam == 'mlp' else PeakTransformer
    m = cls(c['meta_dim'], **(c.get('arch') or {}).get(fam, {}))
    m.load_state_dict(torch.load(d / f'fpnet_{fam}.pt', map_location='cpu', weights_only=True))
    return m.to(DEV).eval(), c

prod_mlp, cfg_prod = load_existing(DIR_PROD, 'mlp')
prod_tf, _ = load_existing(DIR_PROD, 'tf')
v5_mlp, cfg_v5 = load_existing(DIR_V5M, 'mlp')
v5_tf, _ = load_existing(DIR_V5T, 'tf')

# Build exact K<=3 held-out fpval identity set
by_id = {}
for r in va_idx:
    tid = int(target[r])
    if len(groups.get(formula[tid], [])) >= 2:
        by_id.setdefault(tid, []).append(int(r))
eval_ids = sorted(by_id.keys())
rng_k3 = np.random.default_rng(20261126)
id_specs = {}
for tid in eval_ids:
    rs = by_id[tid]
    if len(rs) > 3:
        rs = rng_k3.choice(rs, 3, replace=False).tolist()
    id_specs[tid] = rs
all_eval_rows = sorted({r for rs in id_specs.values() for r in rs})
row_pos = {r: i for i, r in enumerate(all_eval_rows)}
arr_eval = np.array(all_eval_rows, dtype=np.int64)
print(f"Paired admission gate on n={len(eval_ids)} held-out fpval identities (mean K={np.mean([len(id_specs[i]) for i in eval_ids]):.2f})...", flush=True)

def build_meta_for_cfg(c, idx_arr):
    ads = c['adducts']
    amap = {x: i for i, x in enumerate(ads)}
    ad_col = meta['adduct'].to_list()
    out_m = np.zeros((len(idx_arr), c['meta_dim']), np.float32)
    out_m[:, :4] = META[idx_arr, :4]
    for i, r in enumerate(idx_arr):
        out_m[i, 4 + amap.get(ad_col[r], len(ads))] = 1.0
    return torch.from_numpy(out_m)

@torch.inference_mode()
def predict_rows(model, c, idx_arr, bs=512):
    Xm = build_meta_for_cfg(c, idx_arr)
    out_p = []
    for s in range(0, len(idx_arr), bs):
        ix = idx_arr[s:s + bs]
        lg = model(Mt[ix].to(DEV), Vt[ix].to(DEV), Xm[s:s + bs].to(DEV), Pt[ix].to(DEV))
        out_p.append(torch.sigmoid(lg.float()).cpu().numpy())
    return np.concatenate(out_p, axis=0)

P_pm = predict_rows(prod_mlp, cfg_prod, arr_eval)
P_pt = predict_rows(prod_tf, cfg_prod, arr_eval)
P_5m = predict_rows(v5_mlp, cfg_v5, arr_eval)
P_5t = predict_rows(v5_tf, cfg_v5, arr_eval)
P_6m = predict_rows(mlp_v6, cfg_v6, arr_eval)
P_6t = predict_rows(tf_v6, cfg_v6, arr_eval)

def agg_id(P_mat, mode='peakw'):
    res = np.zeros((len(eval_ids), NBITS), np.float32)
    for i, tid in enumerate(eval_ids):
        rs = id_specs[tid]
        ps = [row_pos[r] for r in rs]
        if mode == 'mean':
            res[i] = P_mat[ps].mean(0)
        else:
            w = np.log1p(np.maximum(NP[rs], 1.0)).astype(np.float32)
            w /= (w.sum() + 1e-12)
            res[i] = (P_mat[ps] * w[:, None]).sum(0)
    return res

arms = {
    'V23a_prod2_mean': 0.5 * (agg_id(P_pm, 'mean') + agg_id(P_pt, 'mean')),
    'A3_prod2_peakw': 0.5 * (agg_id(P_pm, 'peakw') + agg_id(P_pt, 'peakw')),
    'FP4_A3': 0.5 * ((agg_id(P_pm) + agg_id(P_5m)) / 2.0 + (agg_id(P_pt) + agg_id(P_5t)) / 2.0),
    'FP5_TF6_A3': 0.5 * ((agg_id(P_pm) + agg_id(P_5m)) / 2.0 + (agg_id(P_pt) + agg_id(P_5t) + agg_id(P_6t)) / 3.0),
    'FP6_A3': 0.5 * ((agg_id(P_pm) + agg_id(P_5m) + agg_id(P_6m)) / 3.0 + (agg_id(P_pt) + agg_id(P_5t) + agg_id(P_6t)) / 3.0),
    'V6_only_A3': 0.5 * (agg_id(P_6m) + agg_id(P_6t)),
}

# Precompute isomer bit matrices once
cands_cache = {}
truth_bits = np.unpackbits(fps[eval_ids], axis=1).astype(np.float32)
arm_rrs, arm_top1, arm_summary = {}, {}, {}
for aname, P_id in arms.items():
    rr = np.zeros(len(eval_ids), np.float64)
    t1 = np.zeros(len(eval_ids), np.float64)
    for i, tid in enumerate(eval_ids):
        f = formula[tid]
        if f not in cands_cache:
            g = groups[f]
            cands_cache[f] = (g, np.unpackbits(fps[g], axis=1).astype(np.float32))
        g, C = cands_cache[f]
        p = P_id[i]
        inter = C @ p
        sc = inter / (p.sum() + C.sum(1) - inter + 1e-6)
        pos = g.index(tid)
        rk = int((sc > sc[pos]).sum()) + 1
        rr[i] = 1.0 / rk if rk <= 25 else 0.0
        t1[i] = 1.0 if rk == 1 else 0.0
    arm_rrs[aname] = rr
    arm_top1[aname] = t1
    brmse = float(np.sqrt(np.mean((P_id - truth_bits) ** 2)))
    arm_summary[aname] = {
        'isomer_mrr25': round(float(rr.mean()), 5),
        'isomer_top1': round(float(t1.mean()), 5),
        'bit_rmse': round(brmse, 5),
        'mean_prob_sum': round(float(P_id.sum(1).mean()), 2),
    }

def paired(a_name, b_name, n_boot=2000):
    d = arm_rrs[a_name] - arm_rrs[b_name]
    rng = np.random.default_rng(20261126)
    idx_b = rng.integers(0, len(d), size=(n_boot, len(d)))
    boots = d[idx_b].mean(axis=1)
    lo90, hi90 = np.quantile(boots, [0.05, 0.95])
    lo95, hi95 = np.quantile(boots, [0.025, 0.975])
    return {
        'a': a_name, 'b': b_name,
        'mrr_a': arm_summary[a_name]['isomer_mrr25'], 'mrr_b': arm_summary[b_name]['isomer_mrr25'],
        'delta_mrr25': round(float(d.mean()), 5),
        'lo90': round(float(lo90), 5), 'hi90': round(float(hi90), 5),
        'ci95': [round(float(lo95), 5), round(float(hi95), 5)],
        'wins': int((d > 1e-12).sum()), 'losses': int((d < -1e-12).sum()),
        'delta_top1': round(float(arm_top1[a_name].mean() - arm_top1[b_name].mean()), 5),
        'delta_bit_rmse': round(arm_summary[a_name]['bit_rmse'] - arm_summary[b_name]['bit_rmse'], 5),
        'admitted_lo90_gt_0': bool(lo90 > 0),
    }

comps = {
    'FP6_A3_vs_FP4_A3': paired('FP6_A3', 'FP4_A3'),
    'FP5_TF6_A3_vs_FP4_A3': paired('FP5_TF6_A3', 'FP4_A3'),
    'FP6_A3_vs_A3_ONLY': paired('FP6_A3', 'A3_prod2_peakw'),
    'FP6_A3_vs_V23a': paired('FP6_A3', 'V23a_prod2_mean'),
}
best_go = comps['FP6_A3_vs_FP4_A3']['admitted_lo90_gt_0'] or comps['FP5_TF6_A3_vs_FP4_A3']['admitted_lo90_gt_0']

verdict = {
    'experiment': 'V24_Colab_Proof4_FPNet_v6_HighRes_fmax53',
    'verdict': 'GO' if best_go else 'NO-GO',
    'gpu': GPU_NAME,
    'confirm_opened': False,
    'n_heldout_identities': len(eval_ids),
    'mean_k': round(float(np.mean([len(id_specs[i]) for i in eval_ids])), 2),
    'arch': {'tf': ARCH_TF, 'mlp': ARCH_MLP},
    'train_history': {'tf': tf_hist, 'mlp': mlp_hist},
    'arm_summary': arm_summary,
    'paired_comparisons': comps,
    'total_seconds': round(time.monotonic() - t0, 1),
}
(OUT / 'fpnet_v8_verdict.json').write_text(json.dumps(verdict, indent=2))

# Bundle checkpoints + config + exclusions + verdict for clean upload if GO
with tarfile.open(OUT / 'fpnet_v8_bundle.tar.gz', 'w:gz') as tfp:
    for fn in ('fpnet_config.json', 'fpnet_tf.pt', 'fpnet_mlp.pt', 'fpnet_excluded_identities.json', 'fpnet_v8_verdict.json'):
        tfp.add(OUT / fn, arcname=fn)

print("\n=== PROOF 4 VERDICT:", verdict['verdict'], "===", flush=True)
print(json.dumps({'arm_summary': arm_summary, 'paired_comparisons': comps, 'total_seconds': verdict['total_seconds']}, indent=2), flush=True)
