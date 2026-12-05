"""Spectrum -> 4096-bit Morgan fingerprint networks on the full competition train set.

Two architectures on the same padded-peak representation, same identity-disjoint split:
  mlp  binned spectrum (1 Da fragments 0-1500 + 1 Da neutral losses 0-500, sqrt intensity) + meta -> 2x2048 -> 4096
  tf   peak-set transformer (Fourier m/z, log-intensity, loss), meta token + CLS, 4 layers d=256 -> 4096
Reserved metric identities and every shared scaffold are excluded before training.
Inner VAL uses 10% of eligible scaffolds by fixed hash. Historical exposure reconciliation
is still provisional; these training metrics are not untouched confirmation evidence.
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
    def __init__(self, meta_dim):
        super().__init__()
        self.net = nn.Sequential(nn.Linear(FRAG_BINS+LOSS_BINS+meta_dim, 2048), nn.GELU(), nn.LayerNorm(2048), nn.Dropout(.2),
                                 nn.Linear(2048, 2048), nn.GELU(), nn.LayerNorm(2048), nn.Dropout(.2), nn.Linear(2048, NBITS))

    def forward(self, m, v, meta, prec):
        b = m.shape[0]; x = torch.zeros(b, FRAG_BINS+LOSS_BINS, device=m.device, dtype=torch.float32)
        valid = v > 0
        fi = torch.clamp(m.long(), 0, FRAG_BINS-1); x.scatter_reduce_(1, fi, v*valid, 'amax')
        loss = prec[:, None]-m; li = FRAG_BINS+torch.clamp(loss.long(), 0, LOSS_BINS-1)
        x.scatter_reduce_(1, li, v*valid*(loss > 0)*(loss < LOSS_BINS), 'amax')
        return self.net(torch.cat([x, meta], 1))


class PeakTransformer(nn.Module):
    def __init__(self, meta_dim, d=256, layers=4, heads=8, nfreq=16):
        super().__init__()
        self.freq = nn.Parameter(torch.logspace(-1, 2.5, nfreq)*2*math.pi/1000., requires_grad=False)
        self.peak = nn.Linear(4*nfreq+4, d); self.meta = nn.Linear(meta_dim, d); self.cls = nn.Parameter(torch.zeros(1, 1, d))
        enc = nn.TransformerEncoderLayer(d, heads, 4*d, dropout=.1, activation='gelu', batch_first=True, norm_first=True)
        self.enc = nn.TransformerEncoder(enc, layers, enable_nested_tensor=False)
        self.head = nn.Sequential(nn.LayerNorm(d), nn.Linear(d, 1024), nn.GELU(), nn.Linear(1024, NBITS))

    def forward(self, m, v, meta, prec):
        loss = prec[:, None]-m
        fm = m[..., None]*self.freq; fl = loss[..., None]*self.freq
        x = torch.cat([fm.sin(), fm.cos(), fl.sin(), fl.cos(), v[..., None], torch.log1p(v[..., None]*100), m[..., None]/1000, loss[..., None]/1000], -1)
        tok = torch.cat([self.cls.expand(m.shape[0], -1, -1), self.meta(meta)[:, None], self.peak(x)], 1)
        pad = torch.cat([torch.zeros(m.shape[0], 2, dtype=torch.bool, device=m.device), v <= 0], 1)
        return self.head(self.enc(tok, src_key_padding_mask=pad)[:, 0])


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
    ap.add_argument('--identity-manifest-dir', type=Path, required=True)
    a = ap.parse_args(); a.out.mkdir(parents=True, exist_ok=True); t0 = time.monotonic()
    if not a.smoke and not torch.cuda.is_available(): raise RuntimeError('GPU required for strict retraining')
    dev = 'cuda' if torch.cuda.is_available() and not a.smoke else 'cpu'
    log = lambda **k: print(json.dumps({'t': round(time.monotonic()-t0), **k}), flush=True)
    torch.manual_seed(17); np.random.seed(17)

    schema = pq.read_schema(a.train).names
    cols = ['ingest_lib', 'normalized_smiles', 'inchikey14', 'molecular_formula', 'adduct', 'ionization_mode', 'precursor_mz']
    has_ce = 'collision_energy_ev' in schema
    meta = pl.read_parquet(a.train, columns=cols+(['collision_energy_ev'] if has_ce else [])).with_row_index('row_id')
    if has_ce and isinstance(meta.schema['collision_energy_ev'], (pl.List, pl.Array)):
        meta = meta.with_columns(pl.col('collision_energy_ev').list.mean())
    if a.production or a.exclude_file is not None:
        raise ValueError('Strict retraining requires the canonical scaffold manifest; legacy exclusion switches are disabled')
    from strict_split import strict_training_rows
    manifest_dir=a.identity_manifest_dir
    manifest_path=manifest_dir/'metric_identity_manifest.parquet'
    manifest_report=json.loads((manifest_dir/'identity_manifest_report.json').read_text())
    assert hashlib.sha256(manifest_path.read_bytes()).hexdigest()==manifest_report['manifest_sha256']
    with a.train.open('rb') as train_stream:
        assert hashlib.file_digest(train_stream,'sha256').hexdigest()==manifest_report['training_input_sha256'], 'Training input differs from identity manifest'
    mapping=pl.scan_parquet(str(manifest_dir/'identity_chunks/*.parquet')).collect()
    manifest=pl.read_parquet(manifest_path)
    meta, strict_val_ids, excluded_raw, split_report=strict_training_rows(meta,mapping,manifest)
    split_report['manifest_sha256']=manifest_report['manifest_sha256']
    (a.out/'strict_split_report.json').write_text(json.dumps(split_report,indent=2))
    (a.out/'fpnet_excluded_identities.json').write_text(json.dumps(excluded_raw))
    enveda_ids=set(excluded_raw)
    del mapping,manifest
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
    val_ids = set(iid) & strict_val_ids
    if not val_ids or len(val_ids)==len(iid): raise ValueError('Empty inner train or validation after filtering')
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
    random_mrr = float(np.mean([np.mean([1/r for r in range(1, min(25, len(groups[formula[target[e]]]))+1)])*min(25, len(groups[formula[target[e]]]))/len(groups[formula[target[e]]]) for e in ev]))
    log(stage='isomer_eval_set', spectra=len(ev), median_group=float(np.median([len(groups[formula[target[e]]]) for e in ev])), random_mrr=random_mrr)

    FP = torch.from_numpy(fps).to(dev); Mt, Vt, Pt, MT = (torch.from_numpy(x) for x in (M, V, P, META))
    if dev == 'cuda':
        Mt, Vt, Pt, MT = (x.pin_memory() for x in (Mt, Vt, Pt, MT))
    T = torch.from_numpy(target).long()

    def batch(idx):
        ix = torch.from_numpy(np.asarray(idx))
        return (Mt[ix].to(dev, non_blocking=True), Vt[ix].to(dev, non_blocking=True), MT[ix].to(dev, non_blocking=True),
                Pt[ix].to(dev, non_blocking=True), FP[T[ix].to(dev)])

    @torch.no_grad()
    def predict(model, idx, half=False, bs=2048):
        model.eval(); out = []
        for s in range(0, len(idx), bs):
            m, v, me, pr, _ = batch(idx[s:s+bs])
            with torch.autocast(dev, dtype=torch.float16, enabled=half and dev == 'cuda'):
                out.append(torch.sigmoid(model(m, v, me, pr).float()))
        return torch.cat(out)

    def evaluate(model, half=False):
        p = predict(model, ev, half); rr = []
        for k, e in enumerate(ev):
            g = groups[formula[target[e]]]; s = prob_tanimoto(p[k:k+1], unpack(FP[g]))[0]
            rank = int((s > s[g.index(int(target[e]))]).sum())+1; rr.append(1/rank if rank <= 25 else 0.)
        bits = unpack(FP[torch.from_numpy(target[ev]).to(dev)]); fr = torch.from_numpy(freq).to(dev)
        rmse = float(torch.sqrt(((p-bits)**2).mean())); rmse0 = float(torch.sqrt(((fr[None]-bits)**2).mean()))
        hard = (p > .5).float(); inter = (hard*bits).sum(1)
        tani = float((inter/(hard.sum(1)+bits.sum(1)-inter+1e-6)).mean())
        return {'isomer_mrr25': float(np.mean(rr)), 'isomer_top1': float(np.mean([r == 1 for r in rr])), 'bit_rmse': rmse,
                'bit_rmse_freq_baseline': rmse0, 'brier': rmse**2, 'tanimoto_at_0.5': tani}, p

    results = {}; budget_end = t0+a.budget_min*60
    for name in a.models.split(','):
        model = (MLP(META.shape[1]) if name == 'mlp' else PeakTransformer(META.shape[1])).to(dev)
        epochs = a.epochs_mlp if name == 'mlp' else a.epochs_tf; bs = 1024 if name == 'mlp' else 512
        if a.smoke:
            epochs = 1
        steps = epochs*math.ceil(len(tr_idx)/bs); lr = 1e-3 if name == 'mlp' else 3e-4
        opt = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=.01)
        sched = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=lr, total_steps=steps, pct_start=.05)
        scaler = torch.amp.GradScaler('cuda', enabled=dev == 'cuda')
        best, hist = -1., []; params = sum(p.numel() for p in model.parameters())
        for epoch in range(epochs):
            model.train(); perm = np.random.default_rng(epoch).permutation(tr_idx); losses = []; te = time.monotonic()
            for s in range(0, len(perm), bs):
                m, v, me, pr, f = batch(perm[s:s+bs]); y = unpack(f)
                with torch.autocast(dev, dtype=torch.float16, enabled=dev == 'cuda'):
                    loss = F.binary_cross_entropy_with_logits(model(m, v, me, pr).float(), y)
                opt.zero_grad(set_to_none=True); scaler.scale(loss).backward(); scaler.unscale_(opt)
                nn.utils.clip_grad_norm_(model.parameters(), 1.); scaler.step(opt); scaler.update(); sched.step(); losses.append(float(loss.detach()))
                if time.monotonic() > budget_end:
                    break
            metrics, _ = evaluate(model)
            hist.append({'epoch': epoch, 'train_bce': float(np.mean(losses)), 'seconds': round(time.monotonic()-te), **metrics})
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
        results[name] = {'parameters': params, 'best_val': m32, 'history': hist, 'precision_parity': parity}
        torch.save(p32.cpu(), a.out/f'val_probs_{name}.pt'); del model, opt; gc.collect()
        if dev == 'cuda':
            torch.cuda.empty_cache()
    if len(results) == 2:   # ensemble of the two selected checkpoints
        pe = (torch.load(a.out/'val_probs_mlp.pt')+torch.load(a.out/'val_probs_tf.pt')).to(dev)/2; rr = []
        for k, e in enumerate(ev):
            g = groups[formula[target[e]]]; s = prob_tanimoto(pe[k:k+1], unpack(FP[g]))[0]
            rank = int((s > s[g.index(int(target[e]))]).sum())+1; rr.append(1/rank if rank <= 25 else 0.)
        results['ensemble'] = {'isomer_mrr25': float(np.mean(rr)), 'isomer_top1': float(np.mean([r == 1 for r in rr]))}
    cfg = {'nbits': NBITS, 'npeak': NPEAK, 'frag_bins': FRAG_BINS, 'loss_bins': LOSS_BINS, 'adducts': adducts, 'meta_dim': int(META.shape[1]),
           'morgan': {'radius': 2, 'fpSize': NBITS, 'includeChirality': False}, 'peaks': 'm<p-0.5, top64 by intensity, sqrt(v/max)',
           'split_protocol': split_report, 'val_rule': "sha256('np-inner-v1|'+scaffold)%10==0 on eligible training structures",
           'precision': 'train AMP fp16+GradScaler (CUDA) with fp32 master weights; checkpoints fp32; inference fp32 recommended'}
    (a.out/'fpnet_config.json').write_text(json.dumps(cfg, indent=1))
    report = {'split_protocol': split_report, 'production': a.production, 'device': dev, 'gpu': torch.cuda.get_device_name(0) if dev == 'cuda' else None, 'smoke': a.smoke,
              'random_isomer_mrr': random_mrr, 'eval_spectra': len(ev), 'results': results, 'seconds': time.monotonic()-t0,
              'pandas_in_sys_modules': 'pandas' in sys.modules, 'torch': torch.__version__}
    (a.out/'fpnet_report.json').write_text(json.dumps(report, indent=1)); log(stage='done', **{k: v['best_val'] if 'best_val' in v else v for k, v in results.items()})


if __name__ == '__main__':
    main()
