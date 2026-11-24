"""Spectrum -> 4096-bit Morgan fingerprint networks on the full competition train set.

Two architectures on the same padded-peak representation, same identity-disjoint split:
  mlp  binned spectrum (1 Da fragments 0-1500 + 1 Da neutral losses 0-500, sqrt intensity) + meta -> 2x2048 -> 4096
  tf   peak-set transformer (Fourier m/z, log-intensity, loss), meta token + CLS, 4 layers d=256 -> 4096
Identities from enveda libraries (all harness DEV/CONFIRM/TRAIN pools) are excluded completely, so the
fingerprint feature is fold-safe for the class-mixed ranker. VAL = 3% of the remaining identities (hash).
Selection metric per epoch: isomer MRR@25 = rank of the truth among all train identities with the same
molecular formula, scored by probability-Tanimoto. Also bit RMSE/Brier vs a bit-frequency baseline.
Precision: training AMP fp16 + GradScaler on CUDA (T4 has no bf16), fp32 master weights; checkpoints fp32;
an fp32-vs-fp16 inference parity check is reported. CPU smoke mode for pipeline checks.
"""
from pathlib import Path
import argparse, gc, hashlib, json, math, sys, time
import numpy as np
import polars as pl
import pyarrow.parquet as pq
import torch
import torch.nn as nn
import torch.nn.functional as F
from concurrent.futures import ProcessPoolExecutor

NBITS, NPEAK, FRAG_BINS, LOSS_BINS = 4096, 64, 1500, 500
ENVEDA = ('enveda-np-examples', 'enveda-180')


def h(s):
    return int.from_bytes(hashlib.sha256(s.encode()).digest()[:8], 'big')


def fp_chunk(smiles):
    from rdkit import Chem, RDLogger
    from rdkit.Chem import rdFingerprintGenerator
    RDLogger.DisableLog('rdApp.*'); gen = rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=NBITS, includeChirality=False)
    out = np.zeros((len(smiles), NBITS//8), np.uint8); ok = np.zeros(len(smiles), bool)
    for i, s in enumerate(smiles):
        m = Chem.MolFromSmiles(s) if isinstance(s, str) else None
        if m is None:
            continue
        bits = np.zeros(NBITS, np.uint8); bits[list(gen.GetFingerprint(m).GetOnBits())] = 1
        out[i] = np.packbits(bits); ok[i] = True
    return out, ok


def harness_identities(meta, a, cap_eval=150, cap_s1b=500, cap_s2=400):
    """Replicates harness_v3.build_groups pool/split/cap selection (both parts). fp_score.py hard-checks the result."""
    excluded = set(pl.read_parquet(a.validation_manifest, columns=['inchikey14'])['inchikey14'].to_list()) | set(json.loads(a.audit_keys_json))
    pools = {'S1': [], 'S1b': [], 'S2': []}
    for k, l in meta.group_by('inchikey14').agg(pl.col('ingest_lib').unique()).iter_rows():
        if k in excluded:
            continue
        l = set(l); public = any(x not in ENVEDA for x in l)
        if 'enveda-np-examples' in l:
            pools['S1'].append(k)
        elif 'enveda-180' in l and public:
            pools['S1b'].append(k)
        elif l == {'enveda-180'}:
            pools['S2'].append(k)
    v2_s2 = set(sorted(pools['S2'], key=lambda k: h(k+'s2'))[:200]); out = set(excluded) | set(pools['S1'])
    for subset, keys in pools.items():
        by = {}
        for k in sorted(keys, key=lambda k: h(k+'order')):
            if subset == 'S1':
                sp = 'DEV' if h(k+'v3') % 2 == 0 else 'CONFIRM'
            elif subset == 'S2' and k in v2_s2:
                sp = 'DEV'
            else:
                r = h(k+'v3') % 100; sp = 'DEV' if r < 20 else 'CONFIRM' if r < 40 else 'TRAIN'
            by.setdefault(sp, []).append(k)
        caps = {'DEV': cap_eval, 'CONFIRM': cap_eval, 'TRAIN': cap_s1b if subset == 'S1b' else cap_s2 if subset == 'S2' else 0}
        for sp, ks in by.items():
            out |= set(ks[:caps[sp]])
    return out


def peaks_of(m, v, p):
    m = np.asarray(m if m is not None else [], np.float64); v = np.asarray(v if v is not None else [], np.float64)
    ok = np.isfinite(m) & np.isfinite(v) & (m > 0) & (v > 0) & (m < p-.5)
    m, v = m[ok], v[ok]
    if len(v) > NPEAK:
        ix = np.argpartition(v, -NPEAK)[-NPEAK:]; m, v = m[ix], v[ix]
    if len(v):
        v = np.sqrt(v/v.max())
    return m, v


class MLP(nn.Module):
    def __init__(self, meta_dim, width=2048, depth=2, dropout=.2):   # defaults = the trained production architecture
        super().__init__()
        layers, d_in = [], FRAG_BINS+LOSS_BINS+meta_dim
        for _ in range(depth):
            layers += [nn.Linear(d_in, width), nn.GELU(), nn.LayerNorm(width), nn.Dropout(dropout)]; d_in = width
        self.net = nn.Sequential(*layers, nn.Linear(d_in, NBITS))

    def forward(self, m, v, meta, prec):
        b = m.shape[0]; x = torch.zeros(b, FRAG_BINS+LOSS_BINS, device=m.device, dtype=torch.float32)
        valid = v > 0
        fi = torch.clamp(m.long(), 0, FRAG_BINS-1); x.scatter_reduce_(1, fi, v*valid, 'amax')
        loss = prec[:, None]-m; li = FRAG_BINS+torch.clamp(loss.long(), 0, LOSS_BINS-1)
        x.scatter_reduce_(1, li, v*valid*(loss > 0)*(loss < LOSS_BINS), 'amax')
        return self.net(torch.cat([x, meta], 1))


class PeakTransformer(nn.Module):
    def __init__(self, meta_dim, d=256, layers=4, heads=8, nfreq=16, dropout=.1, fmax=2.5, fp32_embed=False, out_dim=None):   # defaults = production
        # fmax: log10 of the highest m/z frequency in cycles per 1000 Da. 2.5 (production) resolves ~3 Da; 4.0 resolves ~0.1 Da;
        # 5.3 resolves ~0.005 Da (mass defects: C2H4 vs CO, CH2 vs N). fp32_embed keeps the peak embedding out of fp16 autocast.
        super().__init__()
        self.fp32_embed = fp32_embed
        self.freq = nn.Parameter(torch.logspace(-1, fmax, nfreq)*2*math.pi/1000., requires_grad=False)
        self.peak = nn.Linear(4*nfreq+4, d); self.meta = nn.Linear(meta_dim, d); self.cls = nn.Parameter(torch.zeros(1, 1, d))
        enc = nn.TransformerEncoderLayer(d, heads, 4*d, dropout=dropout, activation='gelu', batch_first=True, norm_first=True)
        self.enc = nn.TransformerEncoder(enc, layers, enable_nested_tensor=False)
        self.head = nn.Sequential(nn.LayerNorm(d), nn.Linear(d, 1024), nn.GELU(), nn.Linear(1024, out_dim or NBITS))

    def forward(self, m, v, meta, prec):
        loss = prec[:, None]-m
        fm = m[..., None]*self.freq; fl = loss[..., None]*self.freq
        x = torch.cat([fm.sin(), fm.cos(), fl.sin(), fl.cos(), v[..., None], torch.log1p(v[..., None]*100), m[..., None]/1000, loss[..., None]/1000], -1)
        if self.fp32_embed:   # high-precision path for the unknown group: exact-mass phases and embedding in fp32
            with torch.autocast(device_type=m.device.type, enabled=False):
                pk = self.peak(x.float())
        else:
            pk = self.peak(x)
        tok = torch.cat([self.cls.expand(m.shape[0], -1, -1), self.meta(meta)[:, None], pk.to(self.cls.dtype) if self.fp32_embed else pk], 1)
        pad = torch.cat([torch.zeros(m.shape[0], 2, dtype=torch.bool, device=m.device), v <= 0], 1)
        return self.head(self.enc(tok, src_key_padding_mask=pad)[:, 0])


class SpecCNN(nn.Module):
    """1D CNN over a binned spectrum at a chosen zoom (bin width): channel 0 = fragment m/z, channel 1 = neutral-loss domain
    (precursor - m/z). Convolution is translation-equivariant, so local patterns (isotope spacing, common neutral losses) are
    recognised wherever they occur; dilated strided blocks widen the receptive field; global max+mean pooling, then meta."""
    def __init__(self, meta_dim, bin_w=.1, channels=64, depth=6, kernel=9, dropout=.1, max_mz=1500.):
        super().__init__()
        self.bin_w, self.n = bin_w, int(max_mz/bin_w)
        layers, c_in = [nn.Conv1d(2, channels, kernel, padding=kernel//2), nn.GELU()], channels
        for i in range(depth):
            layers += [nn.Conv1d(c_in, channels, kernel, stride=2, padding=(kernel//2)*min(2**(i % 3), 4), dilation=min(2**(i % 3), 4)),
                       nn.BatchNorm1d(channels), nn.GELU()]
        self.conv = nn.Sequential(*layers)
        self.head = nn.Sequential(nn.Linear(2*channels+meta_dim, 1024), nn.GELU(), nn.Dropout(dropout), nn.Linear(1024, NBITS))

    def forward(self, m, v, meta, prec):
        b = m.shape[0]; x = torch.zeros(b, 2, self.n, device=m.device, dtype=torch.float32); valid = (v > 0).float()
        fi = torch.clamp((m/self.bin_w).long(), 0, self.n-1); x[:, 0].scatter_reduce_(1, fi, v*valid, 'amax')
        loss = prec[:, None]-m; li = torch.clamp((loss/self.bin_w).long(), 0, self.n-1)
        x[:, 1].scatter_reduce_(1, li, v*valid*(loss > 0), 'amax')
        h = self.conv(x); h = torch.cat([h.amax(-1), h.mean(-1)], 1)
        return self.head(torch.cat([h, meta], 1))


def unpack(packed):  # uint8 [B,512] -> float [B,4096]
    bits = (packed[..., None] >> torch.arange(7, -1, -1, device=packed.device, dtype=torch.uint8)) & 1
    return bits.reshape(packed.shape[0], -1).float()


def prob_tanimoto(p, f):  # p [B,4096] probs, f [C,4096] bits -> [B,C]
    inter = p@f.T
    return inter/(p.sum(1, keepdim=True)+f.sum(1)[None]-inter+1e-6)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--train', type=Path, required=True); ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--models', default='mlp,tf'); ap.add_argument('--smoke', type=int, default=0)
    ap.add_argument('--epochs-mlp', type=int, default=12); ap.add_argument('--epochs-tf', type=int, default=6)
    ap.add_argument('--budget-min', type=float, default=150)
    ap.add_argument('--validation-manifest', type=Path, required=True); ap.add_argument('--audit-keys-json', required=True)
    ap.add_argument('--production', action='store_true', help='train on all identities (no harness exclusion); keep 3%% VAL for monitoring')
    ap.add_argument('--exclude-file', type=Path, default=None, help='JSON list of identities to exclude (e.g. harness v4 identities)')
    ap.add_argument('--nas-trials', type=int, default=0, help='automatic architecture search: random search + successive halving (0 = off)')
    ap.add_argument('--nas-family', default='mlp,tf'); ap.add_argument('--nas-eta', type=int, default=3)
    ap.add_argument('--nas-min-epochs', type=int, default=1); ap.add_argument('--nas-data-frac', type=float, default=1/9)
    ap.add_argument('--nas-budget-min', type=float, default=60, help='wall-clock budget for the search itself (final training separate)')
    ap.add_argument('--nas-seed', type=int, default=20261121, help='sampling seed; different per GPU shard on a multi-GPU server')
    ap.add_argument('--nas-only', action='store_true', help='stop after the search (multi-GPU launcher picks the global winner)')
    ap.add_argument('--arch-json', default=None, help='final training with given architectures, e.g. {"tf": {"d": 256, ..., "lr": 3e-4}}')
    ap.add_argument('--amp-dtype', choices=['fp16', 'bf16'], default='fp16', help='bf16 on Ampere/Ada GPUs (no GradScaler needed)')
    ap.add_argument('--epochs-wm', type=int, default=8, help='epochs of the JEPA-style world model (--models ...,wm)')
    ap.add_argument('--eval-only', action='store_true', help='no training: train-sample vs validation metrics of the checkpoints in --ckpt-dir')
    ap.add_argument('--ckpt-dir', type=Path, default=None)
    a = ap.parse_args(); a.out.mkdir(parents=True, exist_ok=True); t0 = time.monotonic()
    dev = 'cuda' if torch.cuda.is_available() and not a.smoke else 'cpu'
    AMP = torch.bfloat16 if a.amp_dtype == 'bf16' else torch.float16   # master weights and checkpoints stay fp32
    log = lambda **k: print(json.dumps({'t': round(time.monotonic()-t0), **k}), flush=True)
    torch.manual_seed(17); np.random.seed(17)

    schema = pq.read_schema(a.train).names
    cols = ['ingest_lib', 'normalized_smiles', 'inchikey14', 'molecular_formula', 'adduct', 'ionization_mode', 'precursor_mz']
    has_ce = 'collision_energy_ev' in schema
    meta = pl.read_parquet(a.train, columns=cols+(['collision_energy_ev'] if has_ce else [])).with_row_index('row_id')
    if has_ce and isinstance(meta.schema['collision_energy_ev'], (pl.List, pl.Array)):
        meta = meta.with_columns(pl.col('collision_energy_ev').list.mean())
    if a.exclude_file is not None:
        enveda_ids = set(json.loads(Path(a.exclude_file).read_text()))      # fold-safe for harness v4 (exact identity list)
    else:
        enveda_ids = set() if a.production else harness_identities(meta, a)   # fold-safe: all harness v3 identities + S1 + frozen-ranker sets
    (a.out/'fpnet_excluded_identities.json').write_text(json.dumps(sorted(enveda_ids)))
    meta = meta.filter(~pl.col('inchikey14').is_in(list(enveda_ids)))
    if a.smoke:
        keep = sorted(meta['inchikey14'].unique().to_list(), key=lambda k: h(k+'smoke'))[:a.smoke]
        meta = meta.filter(pl.col('inchikey14').is_in(keep))
    ids = meta.group_by('inchikey14', maintain_order=True).agg(pl.col('normalized_smiles').first(), pl.col('molecular_formula').first())
    log(stage='meta', rows=meta.height, identities=ids.height, enveda_identities_excluded=len(enveda_ids), device=dev)

    smiles = ids['normalized_smiles'].to_list(); chunks = [smiles[i:i+4096] for i in range(0, len(smiles), 4096)]
    with ProcessPoolExecutor(4) as pool:
        res = list(pool.map(fp_chunk, chunks))
    fps = np.concatenate([r[0] for r in res]); ok = np.concatenate([r[1] for r in res])
    ids = ids.with_columns(pl.Series('fp_ok', ok)).with_row_index('iid')
    log(stage='fingerprints', valid=int(ok.sum()))

    iid = dict(zip(ids['inchikey14'].to_list(), ids['iid'].to_list()))
    val_ids = {k for k in iid if h(k+'fpval') % 100 < 3}
    adducts = [x for x, _ in meta['adduct'].value_counts(sort=True).iter_rows()][:12]
    ad_index = {x: i for i, x in enumerate(adducts)}
    meta = meta.join(ids.select('inchikey14', 'iid', 'fp_ok'), on='inchikey14').filter(pl.col('fp_ok')).sort('row_id')
    rows = meta['row_id'].to_numpy().astype(np.int64); n = len(rows)
    M = np.zeros((n, NPEAK), np.float32); V = np.zeros((n, NPEAK), np.float32); P = meta['precursor_mz'].to_numpy().astype(np.float32)
    off = 0; j = 0
    for batch in pq.ParquetFile(a.train).iter_batches(batch_size=65536, columns=['ms2_mzs', 'ms2_normalized_intensities', 'precursor_mz']):
        lo, hi = np.searchsorted(rows, off), np.searchsorted(rows, off+len(batch))
        if hi > lo:
            b = batch.take(rows[lo:hi]-off)
            for m_, v_, p_ in zip(b.column(0).to_pylist(), b.column(1).to_pylist(), b.column(2).to_pylist()):
                pm, pv = peaks_of(m_, v_, p_); M[j, :len(pm)] = pm; V[j, :len(pv)] = pv; j += 1
        off += len(batch)
    assert j == n
    pol = (meta['ionization_mode'].cast(pl.String).str.to_lowercase() == 'positive').to_numpy().astype(np.float32)*2-1
    ce = (meta['collision_energy_ev'].cast(pl.Float64, strict=False).to_numpy() if has_ce else np.full(n, np.nan))
    ad = np.zeros((n, len(adducts)+1), np.float32)
    ad[np.arange(n), [ad_index.get(x, len(adducts)) for x in meta['adduct'].to_list()]] = 1
    META = np.c_[P/1000., pol, np.nan_to_num(ce/100.), np.isnan(ce).astype(np.float32), ad].astype(np.float32)
    has_peak = V.max(1) > 0
    is_val = np.isin(meta['inchikey14'].to_numpy(), list(val_ids)); target = meta['iid'].to_numpy().astype(np.int64)
    tr_idx = np.flatnonzero(has_peak & ~is_val); va_idx = np.flatnonzero(has_peak & is_val)
    log(stage='spectra', train_spectra=len(tr_idx), val_spectra=len(va_idx), val_identities=len(val_ids), meta_dim=META.shape[1])

    # bit-frequency baseline and isomer groups (all identities: train + val)
    tr_bits = np.unpackbits(fps[np.unique(target[tr_idx])], axis=1)
    freq = tr_bits.mean(0).astype(np.float32); del tr_bits
    formula = ids['molecular_formula'].to_list(); groups = {}
    for i, f in enumerate(formula):
        if ok[i]:
            groups.setdefault(f, []).append(i)
    rng = np.random.default_rng(17); ev = rng.choice(va_idx, min(6000, len(va_idx)), replace=False)
    ev = np.array([e for e in ev if len(groups.get(formula[target[e]], [])) >= 2])
    # train-vs-validation gap (owner 24-11): the same isomer metrics on a fixed sample of TRAIN spectra (seen in training), same size
    # and isomer rule as ev. A growing gap means memorisation/overfitting; a gap near zero or negative means validation is not
    # independent of training (leakage) or not comparable. Reported per epoch and at the selected checkpoint.
    ev_tr = np.random.default_rng(18).choice(tr_idx, min(6000, len(tr_idx)), replace=False)
    ev_tr = np.array([e for e in ev_tr if len(groups.get(formula[target[e]], [])) >= 2])
    random_mrr = float(np.mean([np.mean([1/r for r in range(1, min(25, len(groups[formula[target[e]]]))+1)])*min(25, len(groups[formula[target[e]]]))/len(groups[formula[target[e]]]) for e in ev]))
    log(stage='isomer_eval_set', spectra=len(ev), median_group=float(np.median([len(groups[formula[target[e]]]) for e in ev])), random_mrr=random_mrr)

    FP = torch.from_numpy(fps).to(dev); Mt, Vt, Pt, MT = (torch.from_numpy(x) for x in (M, V, P, META))
    if dev == 'cuda':
        Mt, Vt, Pt, MT = (x.pin_memory() for x in (Mt, Vt, Pt, MT))
    T = torch.from_numpy(target).long()

    # T3 experts per energy (owner 21-11): one prediction per spectrum, combined by mean (current), product of experts, max-margin
    # gate, cross-fitted learned gate (logistic on per-spectrum features), and the oracle (best single spectrum) as upper bound.
    def energy_experts(model, cap_ids=3000, cap_spec=6):
        by = {}
        for r in va_idx:
            by.setdefault(int(target[r]), []).append(int(r))
        ids_m = [i for i in sorted(by) if len(by[i]) >= 2 and len(groups.get(formula[i], [])) >= 2][:cap_ids]
        if not ids_m:
            return {'identities': 0}
        missing = np.array([i for i in ids_m if i not in nov])
        if len(missing):   # novelty (unknown vs known-analogue) for identities outside the isomer evaluation set
            nov.update(max_tanimoto(missing, np.unique(target[tr_idx])))
        rows = np.array([r for i in ids_m for r in by[i][:cap_spec]]); P = predict(model, rows)
        ce = MT[torch.from_numpy(rows), 2].numpy()*100; npk = (Vt[torch.from_numpy(rows)] > 0).sum(1).numpy()
        rec, k = [], 0
        for i in ids_m:
            rr_ = by[i][:cap_spec]; n = len(rr_); p = P[k:k+n]; k += n
            g = groups[formula[i]]; C = unpack(FP[g]); ti = g.index(i)
            S = prob_tanimoto(p, C)                                     # [n, G] per-spectrum candidate scores
            lp = torch.log(p.clamp(1e-6, 1-1e-6)); lq = torch.log((1-p).clamp(1e-6, 1-1e-6))
            LL = (C@lp.T + (1-C)@lq.T).T/C.shape[1]                     # [n, G] mean log-likelihood (product of experts)
            top2 = S.topk(min(2, S.shape[1]), dim=1).values; margin = (top2[:, 0]-(top2[:, 1] if S.shape[1] > 1 else 0)).cpu().numpy()
            ent = (-(p*torch.log2(p.clamp(1e-6))+(1-p)*torch.log2((1-p).clamp(1e-6)))).mean(1).cpu().numpy()
            own_rank = (S > S[:, ti:ti+1]).sum(1).cpu().numpy()+1
            rec.append({'iid': i, 'S': S.cpu(), 'LL': LL.cpu(), 'ti': ti, 'margin': margin, 'ent': ent, 'own_rank': own_rank,
                        'ce': ce[k-n:k], 'npk': npk[k-n:k], 'unknown': nov[i] < .7})
        X = np.concatenate([np.c_[r_['ce'], r_['npk'], r_['ent'], r_['margin']] for r_ in rec]).astype(float)
        y = np.concatenate([(r_['own_rank'] == 1).astype(float) for r_ in rec]); fold = np.concatenate([np.full(len(r_['ce']), h(str(r_['iid'])+'gate') % 2) for r_ in rec])
        w_learn = np.zeros(len(y))
        for f in (0, 1):   # cross-fit logistic gate (IRLS, L2) by identity
            tr_, te_ = fold != f, fold == f; mu, sd = X[tr_].mean(0), X[tr_].std(0)+1e-9; Z = np.c_[np.ones(tr_.sum()), (X[tr_]-mu)/sd]; b = np.zeros(Z.shape[1])
            for _ in range(30):
                pp = 1/(1+np.exp(-Z@b)); W = pp*(1-pp)+1e-9; Pn = np.eye(len(b)); Pn[0, 0] = 0
                b -= np.linalg.solve(Z.T@(Z*W[:, None])+Pn, Z.T@(pp-y[tr_])+Pn@b)
            w_learn[te_] = 1/(1+np.exp(-np.c_[np.ones(te_.sum()), (X[te_]-mu)/sd]@b))
        out, k = {m_: [] for m_ in ('single_random', 'mean', 'product', 'margin_gate', 'learned_gate', 'oracle')}, 0
        grp = {'all': [], 'unknown': [], 'known_analogue': []}
        for r_ in rec:
            n = len(r_['ce']); S, LL, ti = r_['S'], r_['LL'], r_['ti']; wl = torch.tensor(w_learn[k:k+n], dtype=torch.float32); k += n
            rank = lambda sc: int((sc > sc[ti]).sum())+1
            sc = {'single_random': S[h(str(r_['iid'])) % n], 'mean': S.mean(0), 'product': LL.sum(0), 'margin_gate': S[int(np.argmax(r_['margin']))],
                  'learned_gate': (wl[:, None]*S).sum(0)/wl.sum().clamp(min=1e-6)}
            rr_ = {m_: (1/rank(v) if rank(v) <= 25 else 0.) for m_, v in sc.items()}; rr_['oracle'] = max(1/x if x <= 25 else 0. for x in r_['own_rank'])
            for m_, v in rr_.items():
                out[m_].append(v)
            grp['all'].append(rr_); grp['unknown' if r_['unknown'] else 'known_analogue'].append(rr_)
        res = {'identities': len(rec), 'spectra': int(len(y)), 'gate_features': ['ce', 'n_peaks', 'bit_entropy', 'top2_margin'],
               'per_group': {g_: {m_: float(np.mean([x[m_] for x in L])) for m_ in out} for g_, L in grp.items() if L},
               'per_energy_top1': {str(int(e_)): float(y[np.round(X[:, 0]) == e_].mean()) for e_ in sorted(set(np.round(X[:, 0]).tolist())) if (np.round(X[:, 0]) == e_).sum() >= 30}}
        a_ = res['per_group']['all']; gapc = a_['oracle']-a_['mean']
        res['gate_closes_share_of_gap'] = float((a_['learned_gate']-a_['mean'])/gapc) if gapc > 0 else None
        log(stage='energy_experts', model=model.__class__.__name__, **{k_: v for k_, v in res.items() if k_ != 'per_energy_top1'})
        return res

    # known-analogue vs unknown group (21-11, owner): an evaluation identity is 'unknown' when no TRAIN identity has
    # Tanimoto >= 0.7 to it (the class-3 rule of the harness). The searched architecture is selected on the unknown group.
    @torch.no_grad()
    def max_tanimoto(q_iids, ref_iids, chunk=8192):
        dt = torch.float16 if dev == 'cuda' else torch.float32
        Q = unpack(FP[torch.from_numpy(q_iids).to(dev)]).to(dt); qs = Q.float().sum(1); best = torch.zeros(len(q_iids), device=dev)
        for s0 in range(0, len(ref_iids), chunk):
            R = unpack(FP[torch.from_numpy(ref_iids[s0:s0+chunk]).to(dev)]).to(dt)
            inter = (Q@R.T).float(); best = torch.maximum(best, (inter/(qs[:, None]+R.float().sum(1)[None]-inter+1e-6)).max(1).values)
        return dict(zip(q_iids.tolist(), best.cpu().numpy().tolist()))
    nov = max_tanimoto(np.unique(target[ev]), np.unique(target[tr_idx]))
    ev_unknown = np.array([e for e in ev if nov[int(target[e])] < .7]); ev_known = np.array([e for e in ev if nov[int(target[e])] >= .7])
    log(stage='groups', unknown_spectra=len(ev_unknown), known_analogue_spectra=len(ev_known),
        median_max_tanimoto=float(np.median([nov[int(target[e])] for e in ev])) if len(ev) else None)

    def batch(idx):
        ix = torch.from_numpy(np.asarray(idx))
        return (Mt[ix].to(dev, non_blocking=True), Vt[ix].to(dev, non_blocking=True), MT[ix].to(dev, non_blocking=True),
                Pt[ix].to(dev, non_blocking=True), FP[T[ix].to(dev)])

    @torch.no_grad()
    def predict(model, idx, half=False, bs=2048):
        model.eval(); out = []
        s = 0
        while s < len(idx):
            try:
                m, v, me, pr, _ = batch(idx[s:s+bs])
                with torch.autocast(dev, dtype=torch.float16, enabled=half and dev == 'cuda'):
                    out.append(torch.sigmoid(model(m, v, me, pr).float()))
                s += bs
            except torch.cuda.OutOfMemoryError:  # narrow trials (e.g. cnn bin_w 0.05) need smaller batches; results are identical
                torch.cuda.empty_cache()
                if bs <= 128:
                    raise
                bs = max(128, bs // 2)
        return torch.cat(out)

    def evaluate(model, half=False, eset=None):
        eset = ev if eset is None else eset
        p = predict(model, eset, half); rr = []
        for k, e in enumerate(eset):
            g = groups[formula[target[e]]]; s = prob_tanimoto(p[k:k+1], unpack(FP[g]))[0]
            rank = int((s > s[g.index(int(target[e]))]).sum())+1; rr.append(1/rank if rank <= 25 else 0.)
        bits = unpack(FP[torch.from_numpy(target[eset]).to(dev)]); fr = torch.from_numpy(freq).to(dev)
        rmse = float(torch.sqrt(((p-bits)**2).mean())); rmse0 = float(torch.sqrt(((fr[None]-bits)**2).mean()))
        hard = (p > .5).float(); inter = (hard*bits).sum(1)
        tani = float((inter/(hard.sum(1)+bits.sum(1)-inter+1e-6)).mean())
        return {'isomer_mrr25': float(np.mean(rr)), 'isomer_top1': float(np.mean([r == 1 for r in rr])), 'bit_rmse': rmse,
                'bit_rmse_freq_baseline': rmse0, 'brier': rmse**2, 'tanimoto_at_0.5': tani}, p

    def gap(tr, va):   # relative generalisation gap in %; positive = validation worse than train
        out = {k: {'train': tr[k], 'val': va[k], 'abs': tr[k]-va[k], 'rel_pct': 100*(tr[k]-va[k])/tr[k] if tr[k] else None}
               for k in ('isomer_mrr25', 'isomer_top1')}
        out['bit_rmse'] = {'train': tr['bit_rmse'], 'val': va['bit_rmse'], 'abs': va['bit_rmse']-tr['bit_rmse'],
                           'rel_pct': 100*(va['bit_rmse']-tr['bit_rmse'])/tr['bit_rmse'] if tr['bit_rmse'] else None}
        return out

    if a.eval_only:   # audit existing checkpoints (owner 24-11): train-sample vs validation metrics, no training
        cfg0 = json.loads((a.ckpt_dir/'fpnet_config.json').read_text()); arch0 = cfg0.get('arch') or {}
        assert cfg0['meta_dim'] == META.shape[1], (cfg0['meta_dim'], META.shape[1])
        res = {}
        for name, cls in (('mlp', MLP), ('tf', PeakTransformer), ('cnn', SpecCNN)):
            f = a.ckpt_dir/f'fpnet_{name}.pt'
            if not f.exists():
                continue
            mdl = cls(META.shape[1], **arch0.get(name, {})).to(dev); mdl.load_state_dict(torch.load(f, map_location=dev, weights_only=True)); mdl.eval()
            va, _ = evaluate(mdl); tr, _ = evaluate(mdl, eset=ev_tr)
            res[name] = {'sha256': hashlib.sha256(f.read_bytes()).hexdigest(), 'val': va, 'train_sample': tr, 'generalisation_gap': gap(tr, va)}
            log(stage='gap_audit', model=name, **{k: v['rel_pct'] for k, v in res[name]['generalisation_gap'].items()})
            del mdl; gc.collect()
        (a.out/'fpnet_gap_audit.json').write_text(json.dumps({'ckpt_dir': str(a.ckpt_dir), 'production_split': a.production,
            'exclude_file': str(a.exclude_file) if a.exclude_file else None, 'eval_spectra': len(ev), 'train_eval_spectra': len(ev_tr),
            'random_isomer_mrr': random_mrr, 'results': res, 'device': dev, 'seconds': round(time.monotonic()-t0),
            'definition': 'rel_pct = 100*(train-val)/train for MRR/top-1, 100*(val-train)/train for bit RMSE; train = fixed sample of TRAIN spectra'}, indent=1))
        log(stage='done', eval_only=True); return

    # ---- automatic architecture search (21-11): random search + successive halving (Hyperband/ASHA style) ----
    # Selection uses only the 'nassel' half of the isomer evaluation spectra; the other half ('rep') is never seen by the
    # search and gives the unbiased number for the chosen architecture. Every trial is logged (multiplicity record).
    SPACE = {'mlp': {'width': [1024, 2048, 3072], 'depth': [1, 2, 3, 4], 'dropout': [.1, .2, .3], 'lr': [5e-4, 1e-3, 2e-3]},
             'tf': {'d': [128, 192, 256, 384], 'layers': [2, 4, 6], 'heads': [4, 8], 'nfreq': [16, 32, 64], 'dropout': [.05, .1, .2], 'lr': [1e-4, 3e-4, 6e-4],
                    'fmax': [2.5, 4.0, 5.3], 'fp32_embed': [False, True]},
             'cnn': {'bin_w': [.05, .1, .5, 1.], 'channels': [32, 64, 96], 'depth': [4, 6, 8], 'kernel': [5, 9, 15], 'dropout': [.1, .2], 'lr': [5e-4, 1e-3]}}
    ARCH, LR, nas = {}, {}, None
    key_of = ids['inchikey14'].to_list()
    if a.nas_trials or a.arch_json:
        sel_all = np.array([e for e in ev if h(key_of[target[e]]+'nassel') % 2 == 0]); rep_set = np.array([e for e in ev if h(key_of[target[e]]+'nassel') % 2 == 1])
        sel_unk = np.array([e for e in sel_all if nov[int(target[e])] < .7])
        sel = sel_unk if len(sel_unk) >= 200 else sel_all   # select for the unknown group (fallback: all, logged)
        rep_unknown = np.array([e for e in rep_set if nov[int(target[e])] < .7]); rep_known = np.array([e for e in rep_set if nov[int(target[e])] >= .7])
        frac_hash = np.array([h(k+'nasfrac') % 10000 for k in key_of])/10000.

        def fit(family, arch, epochs, idx, lr, deadline):
            mdl = (MLP(META.shape[1], **arch) if family == 'mlp' else SpecCNN(META.shape[1], **arch) if family == 'cnn' else PeakTransformer(META.shape[1], **arch)).to(dev)
            bs_ = 1024 if family == 'mlp' else 512; steps_ = max(5, epochs*math.ceil(len(idx)/bs_))
            opt_ = torch.optim.AdamW(mdl.parameters(), lr=lr, weight_decay=.01)
            # short low-fidelity rungs: the warm-up must span > 1 step, else OneCycleLR divides by zero (smoke 21-11)
            sch_ = torch.optim.lr_scheduler.OneCycleLR(opt_, max_lr=lr, total_steps=steps_, pct_start=min(.3, max(.05, 2.5/steps_)))
            scl_ = torch.amp.GradScaler('cuda', enabled=dev == 'cuda' and AMP == torch.float16); best_ = 0.
            for ep_ in range(epochs):
                mdl.train(); perm_ = np.random.default_rng(1000+ep_).permutation(idx)
                for s_ in range(0, len(perm_), bs_):
                    m, v, me, pr, f = batch(perm_[s_:s_+bs_])
                    with torch.autocast(dev, dtype=AMP, enabled=dev == 'cuda'):
                        loss = F.binary_cross_entropy_with_logits(mdl(m, v, me, pr).float(), unpack(f))
                    opt_.zero_grad(set_to_none=True); scl_.scale(loss).backward(); scl_.unscale_(opt_)
                    nn.utils.clip_grad_norm_(mdl.parameters(), 1.); scl_.step(opt_); scl_.update(); sch_.step()
                    if time.monotonic() > deadline:
                        break
                best_ = max(best_, evaluate(mdl, eset=sel)[0]['isomer_mrr25'])
                if time.monotonic() > deadline:
                    break
            n_par = sum(q.numel() for q in mdl.parameters()); del mdl, opt_; gc.collect()
            if dev == 'cuda':
                torch.cuda.empty_cache()
            return best_, n_par

    if a.nas_trials:
        rng_n = np.random.default_rng(a.nas_seed); fams = a.nas_family.split(','); trials = []
        for t_ in range(a.nas_trials):
            fam = fams[t_ % len(fams)]; arch = {k: v[int(rng_n.integers(len(v)))] for k, v in SPACE[fam].items()}
            if fam == 'tf' and arch['d'] % arch['heads']:
                arch['heads'] = 4
            trials.append({'id': t_, 'family': fam, 'arch': arch, 'rungs': []})
        nas_deadline = time.monotonic()+a.nas_budget_min*60; ep_n, frac, rung = a.nas_min_epochs, a.nas_data_frac, 0
        alive = {fam: [t_ for t_ in trials if t_['family'] == fam] for fam in fams}
        while any(alive.values()) and time.monotonic() < nas_deadline:
            idx_r = tr_idx[frac_hash[target[tr_idx]] < frac]
            for fam in fams:
                for t_ in alive[fam]:
                    arch = {k: v for k, v in t_['arch'].items() if k != 'lr'}; ts = time.monotonic()
                    score, n_par = fit(fam, arch, ep_n, idx_r, t_['arch']['lr'], nas_deadline)
                    t_['rungs'].append({'rung': rung, 'epochs': ep_n, 'data_frac': round(frac, 4), 'isomer_mrr25_sel': score,
                                        'parameters': n_par, 'seconds': round(time.monotonic()-ts)})
                    log(stage='nas_trial', id=t_['id'], family=fam, rung=rung, score=round(score, 4), arch=t_['arch'])
                ranked = sorted(alive[fam], key=lambda x: -x['rungs'][-1]['isomer_mrr25_sel'])
                alive[fam] = ranked[:max(1, len(ranked)//a.nas_eta)] if len(ranked) > 1 else []
            if frac >= 1 and ep_n >= a.nas_min_epochs*a.nas_eta**2:
                break
            rung += 1; ep_n *= a.nas_eta; frac = min(1., frac*a.nas_eta)
        for fam in fams:
            done = [t_ for t_ in trials if t_['family'] == fam and t_['rungs']]
            if done:
                top = max(done, key=lambda x: (len(x['rungs']), x['rungs'][-1]['isomer_mrr25_sel']))
                ARCH[fam] = {k: v for k, v in top['arch'].items() if k != 'lr'}; LR[fam] = top['arch']['lr']
        nas = {'trials': trials, 'chosen': {f: {'arch': ARCH[f], 'lr': LR[f]} for f in ARCH}, 'nas_seed': a.nas_seed, 'selection_spectra': len(sel), 'selection_group': 'unknown' if sel is sel_unk else 'all (unknown < 200)',
               'report_spectra': len(rep_set), 'eta': a.nas_eta, 'space': SPACE}
        (a.out/'nas_report.json').write_text(json.dumps(nas, indent=1)); log(stage='nas_done', chosen=nas['chosen'])
        if a.nas_only:
            return
    if a.arch_json:   # final training of architectures chosen elsewhere (multi-GPU launcher); same unbiased reporting split
        given = json.loads(a.arch_json)
        ARCH = {f: {k: v for k, v in c.items() if k != 'lr'} for f, c in given.items()}; LR = {f: c['lr'] for f, c in given.items() if 'lr' in c}
        nas = {'given_arch': given}
    results = {}; budget_end = t0+a.budget_min*60
    for name in [x for x in a.models.split(',') if x != 'wm']:
        model = (MLP(META.shape[1], **ARCH.get('mlp', {})) if name == 'mlp' else SpecCNN(META.shape[1], **ARCH.get('cnn', {})) if name == 'cnn'
                 else PeakTransformer(META.shape[1], **ARCH.get('tf', {}))).to(dev)
        epochs = a.epochs_mlp if name in ('mlp', 'cnn') else a.epochs_tf; bs = 1024 if name == 'mlp' else 512
        if a.smoke:
            epochs = 1
        steps = epochs*math.ceil(len(tr_idx)/bs); lr = LR.get(name, 1e-3 if name in ('mlp', 'cnn') else 3e-4)
        opt = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=.01)
        sched = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=lr, total_steps=steps, pct_start=.05)
        scaler = torch.amp.GradScaler('cuda', enabled=dev == 'cuda' and AMP == torch.float16)
        best, hist = -1., []; params = sum(p.numel() for p in model.parameters())
        for epoch in range(epochs):
            model.train(); perm = np.random.default_rng(epoch).permutation(tr_idx); losses = []; te = time.monotonic()
            for s in range(0, len(perm), bs):
                m, v, me, pr, f = batch(perm[s:s+bs]); y = unpack(f)
                with torch.autocast(dev, dtype=AMP, enabled=dev == 'cuda'):
                    loss = F.binary_cross_entropy_with_logits(model(m, v, me, pr).float(), y)
                opt.zero_grad(set_to_none=True); scaler.scale(loss).backward(); scaler.unscale_(opt)
                nn.utils.clip_grad_norm_(model.parameters(), 1.); scaler.step(opt); scaler.update(); sched.step(); losses.append(float(loss.detach()))
                if time.monotonic() > budget_end:
                    break
            metrics, _ = evaluate(model); trm, _ = evaluate(model, eset=ev_tr); g_ = gap(trm, metrics)
            hist.append({'epoch': epoch, 'train_bce': float(np.mean(losses)), 'seconds': round(time.monotonic()-te), **metrics,
                         **{'train_'+k: trm[k] for k in ('isomer_mrr25', 'isomer_top1', 'bit_rmse')},
                         **{'gap_rel_pct_'+k: v['rel_pct'] for k, v in g_.items()}})
            log(stage='epoch', model=name, **hist[-1])
            if metrics['isomer_mrr25'] > best:
                best = metrics['isomer_mrr25']; torch.save({k: v.detach().float().cpu() for k, v in model.state_dict().items()}, a.out/f'fpnet_{name}.pt')
            if time.monotonic() > budget_end:
                log(stage='budget_stop', model=name); break
        model.load_state_dict(torch.load(a.out/f'fpnet_{name}.pt', map_location=dev))
        m32, p32 = evaluate(model, half=False)
        parity = None
        if dev == 'cuda':
            m16, p16 = evaluate(model, half=True)
            parity = {'max_abs_prob_diff_fp16_vs_fp32': float((p16-p32).abs().max()), 'isomer_mrr_fp16': m16['isomer_mrr25'], 'isomer_mrr_fp32': m32['isomer_mrr25']}
        results[name] = {'parameters': params, 'best_val': m32, 'history': hist, 'precision_parity': parity, 'arch': ARCH.get(name)}
        results[name]['train_sample'] = evaluate(model, eset=ev_tr)[0]; results[name]['generalisation_gap'] = gap(results[name]['train_sample'], m32)
        results[name]['groups'] = {g: evaluate(model, eset=es)[0] for g, es in (('unknown', ev_unknown), ('known_analogue', ev_known)) if len(es)}
        results[name]['energy_experts'] = energy_experts(model)   # T3 (owner 21-11): experts per spectrum/energy + gate
        if nas is not None:   # unbiased numbers for the searched architecture: the half the search never saw, per group
            results[name]['nas_report_half'] = {g: evaluate(model, eset=es)[0] for g, es in (('all', rep_set), ('unknown', rep_unknown), ('known_analogue', rep_known)) if len(es)}
            results[name]['nas_selection_half'] = evaluate(model, eset=sel)[0]
        torch.save(p32.cpu(), a.out/f'val_probs_{name}.pt'); del model, opt; gc.collect()
        if dev == 'cuda':
            torch.cuda.empty_cache()
    if 'wm' in a.models.split(','):   # JEPA-style world model (owner 21-11), see world_model.py
        results['wm'] = train_world_model(a, dev, AMP, META, NBITS, ARCH, tr_idx, ev, ev_unknown, ev_known, va_idx, batch, groups, formula, target,
                                          FP, unpack, ids, meta, MT, budget_end, log)
    if 'mlp' in results and 'tf' in results:   # ensemble of the two selected checkpoints
        pe = (torch.load(a.out/'val_probs_mlp.pt')+torch.load(a.out/'val_probs_tf.pt')).to(dev)/2; rr = []
        for k, e in enumerate(ev):
            g = groups[formula[target[e]]]; s = prob_tanimoto(pe[k:k+1], unpack(FP[g]))[0]
            rank = int((s > s[g.index(int(target[e]))]).sum())+1; rr.append(1/rank if rank <= 25 else 0.)
        results['ensemble'] = {'isomer_mrr25': float(np.mean(rr)), 'isomer_top1': float(np.mean([r == 1 for r in rr]))}
    cfg = {'nbits': NBITS, 'npeak': NPEAK, 'frag_bins': FRAG_BINS, 'loss_bins': LOSS_BINS, 'adducts': adducts, 'meta_dim': int(META.shape[1]),
           'morgan': {'radius': 2, 'fpSize': NBITS, 'includeChirality': False}, 'peaks': 'm<p-0.5, top64 by intensity, sqrt(v/max)',
           'excluded_identity_libraries': list(ENVEDA), 'val_rule': "sha256(inchikey14+'fpval')%100<3",
           'precision': 'train AMP fp16+GradScaler (CUDA) with fp32 master weights; checkpoints fp32; inference fp32 recommended',
           'arch': ARCH}
    (a.out/'fpnet_config.json').write_text(json.dumps(cfg, indent=1))
    report = {'production': a.production, 'device': dev, 'gpu': torch.cuda.get_device_name(0) if dev == 'cuda' else None, 'smoke': a.smoke,
              'random_isomer_mrr': random_mrr, 'eval_spectra': len(ev), 'eval_unknown_spectra': len(ev_unknown), 'eval_known_analogue_spectra': len(ev_known), 'train_eval_spectra': len(ev_tr), 'results': results, 'seconds': time.monotonic()-t0,
              'pandas_in_sys_modules': 'pandas' in sys.modules, 'torch': torch.__version__}
    (a.out/'fpnet_report.json').write_text(json.dumps(report, indent=1)); log(stage='done', **{k: v['best_val'] if 'best_val' in v else v for k, v in results.items()})



def train_world_model(a, dev, AMP, META, NBITS, ARCH, tr_idx, ev, ev_unknown, ev_known, va_idx, batch, groups, formula, target, FP, unpack, ids, meta, MT, budget_end, log):
    from world_model import WorldModel, shift_alignment
    arch = {**{'nfreq': 32, 'fmax': 4.0}, **ARCH.get('tf', {})}
    wm = WorldModel(META.shape[1], NBITS, lambda zd: PeakTransformer(META.shape[1], **arch, out_dim=zd)).to(dev)
    params = [q for q in wm.parameters() if q.requires_grad]; bs, lr = 512, 3e-4; epochs = 1 if a.smoke else a.epochs_wm
    steps = max(5, epochs*math.ceil(len(tr_idx)/bs)); opt = torch.optim.AdamW(params, lr=lr, weight_decay=.01)
    sched = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=lr, total_steps=steps, pct_start=min(.3, max(.05, 2.5/steps)))
    scaler = torch.amp.GradScaler('cuda', enabled=dev == 'cuda' and AMP == torch.float16)

    @torch.no_grad()
    def wm_eval(eset):
        wm.eval(); rr = []
        for s0 in range(0, len(eset), 256):
            ix = eset[s0:s0+256]; m, v, me, pr, _ = batch(ix); zs = F.normalize(wm.encode(m, v, me, pr).float(), dim=1)
            for k, e in enumerate(ix):
                g = groups[formula[target[e]]]; pz = F.normalize(wm.predict(unpack(FP[g]), me[k:k+1].expand(len(g), -1)).float(), dim=1)
                sc = pz@zs[k]; rank = int((sc > sc[g.index(int(target[e]))]).sum())+1; rr.append(1/rank if rank <= 25 else 0.)
        return {'isomer_mrr25': float(np.mean(rr)) if rr else None, 'isomer_top1': float(np.mean([r == 1 for r in rr])) if rr else None, 'n': len(rr)}
    hist, best = [], -1.
    for epoch in range(epochs):
        wm.train(); perm = np.random.default_rng(500+epoch).permutation(tr_idx); te = time.monotonic(); parts = []
        for s0 in range(0, len(perm), bs):
            m, v, me, pr, f = batch(perm[s0:s0+bs])
            with torch.autocast(dev, dtype=AMP, enabled=dev == 'cuda'):
                loss, part = wm.loss(m, v, me, pr, unpack(f))
            opt.zero_grad(set_to_none=True); scaler.scale(loss).backward(); scaler.unscale_(opt)
            nn.utils.clip_grad_norm_(params, 1.); scaler.step(opt); scaler.update(); sched.step(); wm.ema_update(); parts.append(part)
            if time.monotonic() > budget_end:
                break
        met = wm_eval(ev); hist.append({'epoch': epoch, 'seconds': round(time.monotonic()-te), **{k: float(np.mean([q[k] for q in parts])) for k in parts[0]}, **met})
        log(stage='wm_epoch', **hist[-1])
        if (met['isomer_mrr25'] or 0) > best:
            best = met['isomer_mrr25'] or 0; torch.save({k: x.detach().float().cpu() for k, x in wm.state_dict().items()}, a.out/'world_model.pt')
        if time.monotonic() > budget_end:
            break
    wm.load_state_dict(torch.load(a.out/'world_model.pt', map_location=dev)); wm.eval()
    res = {'best_val': wm_eval(ev), 'groups': {g: wm_eval(es) for g, es in (('unknown', ev_unknown), ('known_analogue', ev_known)) if len(es)},
           'history': hist, 'parameters': sum(q.numel() for q in wm.parameters()), 'arch': arch, 'world_tests': {}}
    # ---- world test 1: adduct shift ([M+H]+ vs [M+Na]+ of one validation identity; only the conditions differ) ----
    adducts = meta['adduct'].to_list(); by = {}
    for r in va_idx:
        by.setdefault(int(target[r]), {}).setdefault(adducts[r], r)
    pairs = [(d['[M+H]+'], d['[M+Na]+']) for d in by.values() if '[M+H]+' in d and '[M+Na]+' in d][:4000]
    with torch.no_grad():
        if pairs:
            A, B = np.array([x for x, _ in pairs]), np.array([y for _, y in pairs])
            ma, va_, mea, pra, fa = batch(A); mb, vb, meb, prb, fb = batch(B)
            res['world_tests']['adduct_shift'] = shift_alignment(wm.predict(unpack(fa), mea).float(), wm.predict(unpack(fb), meb).float(),
                                                                 wm.encode(ma, va_, mea, pra).float(), wm.encode(mb, vb, meb, prb).float())
        # ---- world test 3: energy shift (time-like axis): 20 eV vs 60 eV single-energy spectra of one validation identity and
        #      adduct; merged 20,40,60 spectra have mean 40 and are therefore never picked (owner 21-11: time aspect) ----
        ce_meta = MT[:, 2].numpy() if hasattr(MT, 'numpy') else np.asarray(MT[:, 2]); eby = {}
        for r in va_idx:
            ce = round(float(ce_meta[r])*100)
            if ce in (20, 60):
                eby.setdefault((int(target[r]), adducts[r]), {}).setdefault(ce, r)
        epairs = [(d[20], d[60]) for d in eby.values() if 20 in d and 60 in d][:4000]
        if epairs:
            A, B = np.array([x for x, _ in epairs]), np.array([y for _, y in epairs])
            ma, va_, mea, pra, fa = batch(A); mb, vb, meb, prb, fb = batch(B)
            res['world_tests']['energy_shift'] = shift_alignment(wm.predict(unpack(fa), mea).float(), wm.predict(unpack(fb), meb).float(),
                                                                 wm.encode(ma, va_, mea, pra).float(), wm.encode(mb, vb, meb, prb).float())
        # ---- world test 2: one tailoring step (parent -> product identities; product unseen in training) ----
        from rdkit import Chem
        from rdkit.Chem import AllChem
        rx = {'hydroxylation_ar': '[cH:1]>>[c:1]O', 'o_methylation': '[OX2H:1][#6:2]>>[#6:2][O:1]C', 'o_demethylation': '[CH3][OX2:1][c:2]>>[c:2][OX2H:1]',
              'o_glucosylation': '[OX2H:1][#6:2]>>[#6:2][O:1]C1OC(CO)C(O)C(O)C1O', 'o_acetylation': '[OX2H:1][#6:2]>>[#6:2][O:1]C(C)=O'}
        rx = {k: AllChem.ReactionFromSmarts(v) for k, v in rx.items()}

        def canon(smi):
            mol = Chem.MolFromSmiles(smi)
            if mol is None:
                return None
            Chem.RemoveStereochemistry(mol); return Chem.MolToSmiles(mol, isomericSmiles=False)
        smiles = ids['normalized_smiles'].to_list(); spec_of = {}
        for r in np.concatenate([tr_idx, va_idx]):
            spec_of.setdefault(int(target[r]), {}).setdefault(adducts[r], r)
        val_ids = sorted({int(target[r]) for r in va_idx}); can_val = {}
        for i in val_ids:
            c = canon(smiles[i])
            if c:
                can_val[c] = i
        tpairs = []
        for i in sorted(spec_of):
            if i in val_ids or len(tpairs) >= 3000:
                continue
            mol = Chem.MolFromSmiles(smiles[i])
            if mol is None:
                continue
            Chem.RemoveStereochemistry(mol)
            for name, rxn in rx.items():
                for prods in rxn.RunReactants((mol,), maxProducts=6):
                    try:
                        q = prods[0]; Chem.SanitizeMol(q); c = Chem.MolToSmiles(q, isomericSmiles=False)
                    except Exception:
                        continue
                    j = can_val.get(c)
                    if j is not None:
                        common = set(spec_of[i]) & set(spec_of.get(j, {}))
                        if common:
                            ad = sorted(common)[0]; tpairs.append((spec_of[i][ad], spec_of[j][ad], name))
        if tpairs:
            A, B = np.array([x for x, _, _ in tpairs]), np.array([y for _, y, _ in tpairs])
            ma, va_, mea, pra, fa = batch(A); mb, vb, meb, prb, fb = batch(B)
            out = shift_alignment(wm.predict(unpack(fa), mea).float(), wm.predict(unpack(fb), mea).float(),
                                  wm.encode(ma, va_, mea, pra).float(), wm.encode(mb, vb, meb, prb).float())
            out['by_reaction'] = {k: sum(1 for *_, n in tpairs if n == k) for k in rx}; res['world_tests']['tailoring_step'] = out
    log(stage='wm_done', best=res['best_val'], tests=res['world_tests'])
    return res


if __name__ == '__main__':
    main()
