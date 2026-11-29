"""FPNet v7 listwise contrastive fine-tune (Claude 29-11). See docs/ONDERZOEK_METHODIEK_MODELLEN_2026-11-29.md #2 and the AUDIT
pre-registration.

Evidence: De Waele et al. (NeurIPS 2026, arXiv 2602.16507). On Enveda-180, with equal-mass PubChem candidates (+-10 ppm, <= 256),
contrastive Fp-Cos beats BCE on HR@1: MLP 44.2 vs 35.4, transformer 63.1 vs 53.0. FPNet v7 is BCE-trained and scored with
probability-Tanimoto.

Recipe:
  f(x)   = 0.5 * (sigmoid(tf) + sigmoid(mlp)), the production ensemble
  s(x,c) = cos(f(x), c)
  loss   = CE over {truth} + up to K = 127 equal-mass candidates from the own PubChem index D1 (+-10 ppm). Candidates with a
           fingerprint identical to the truth are masked.
  LP-FT  : phase 1 trains only the heads (tf.head[-1], mlp.net[-1]); phase 2 trains everything at a low lr (Kumar et al. 2022).
  WiSE-FT: theta_a = (1 - a) * v7 + a * ft, with a in {0, .25, .5, .75, 1}.
  tau grid {1/256, 1/64, 1/16}.

Selection of tau and alpha uses an internal validation split of train identities only (sha256(ik14 + 'lwft') % 100 < 2). Never
fpval or holdout.
Data and folds come from the cas9_pilot prefix (/dev/shm prep cache): train rows exclude the fpval cohort (%100 < 3) and the 3,110
excluded identities, exactly as v7.
Output: runs/fpnet_v7_lwft/out in v6/v7 format (fpnet_tf.pt, fpnet_mlp.pt, fpnet_config.json, fpnet_excluded_identities.json)
plus lwft_report.json.
Usage: CUDA_VISIBLE_DEVICES=1 python3 -u fpnet_listwise_ft.py"""
import hashlib, json, os, shutil, sys, time
from multiprocessing import Pool
from pathlib import Path
import numpy as np
import polars as pl
import torch
import torch.nn.functional as F

SRC = '/mnt/pmem1/casmi26/src'
_s = Path(SRC, 'cas9_pilot.py').read_text(); _cut = _s.rfind('\n# ====', 0, _s.index('# TRAIN 1: Pad 7a'))
exec(compile(_s[:_cut], 'cas9_prefix', 'exec'))   # data, prep cache, splits (tr_idx excludes fpval and exclusions), unpack_gpu, ids, target, fp_r2
sys.path.insert(0, SRC); import fpnet_train as FT
V7 = Path('/home/knight2/casmi26/runs/fpnet_v7/out'); OUTL = Path(os.environ.get('LW_OUT', '/home/knight2/casmi26/runs/fpnet_v7_lwft/out')); OUTL.mkdir(parents=True, exist_ok=True)
cfg7 = json.loads((V7 / 'fpnet_config.json').read_text())
assert cfg7['meta_dim'] == META_DIM and cfg7['npeak'] == M.shape[1], (cfg7['meta_dim'], META_DIM, cfg7['npeak'], M.shape)
assert cfg7.get('adducts') == v6_cfg.get('adducts'), 'meta adduct order differs from the prep cache'
K = int(os.environ.get('LW_K', '127')); BS = int(os.environ.get('LW_BS', '256')); TAUS = [float(t) for t in os.environ.get('LW_TAUS', '0.00390625,0.015625,0.0625').split(',')]
P1_FRAC = float(os.environ.get('LW_P1', '0.25')); P2_EP = float(os.environ.get('LW_P2', '1.0')); LR1, LR2 = 1e-3, 3e-5
T0 = time.monotonic(); log = lambda **k: print(json.dumps({'t': round(time.monotonic() - T0), **k}), flush=True)

# --- internal validation split (train identities only) ---
ik = ids['inchikey14'].to_list()
lw_val = np.array([int.from_bytes(hashlib.sha256((k + 'lwft').encode()).digest()[:8], 'big') % 100 < 2 for k in ik])
tr_rows = tr_idx[~lw_val[target[tr_idx]]]; lv_rows = tr_idx[lw_val[target[tr_idx]]]
rng = np.random.default_rng(20261129); lv_eval = rng.choice(lv_rows, min(6000, len(lv_rows)), replace=False)
log(stage='split', train_rows=len(tr_rows), lwval_rows=len(lv_rows), lwval_eval=len(lv_eval))

# --- identity masses (RDKit, neutral monoisotopic) ---
def _mw(chunk):
    from rdkit import Chem, RDLogger
    from rdkit.Chem.Descriptors import ExactMolWt
    RDLogger.DisableLog('rdApp.*'); out = []
    for s in chunk:
        m = Chem.MolFromSmiles(s) if s else None; out.append(ExactMolWt(m) if m is not None else np.nan)
    return out
smis = ids['normalized_smiles'].to_list()
with Pool(48) as pool:
    idm = np.array([x for part in pool.map(_mw, [smis[i:i + 4000] for i in range(0, len(smis), 4000)]) for x in part], np.float64)
log(stage='masses', identities=len(idm), nan=int(np.isnan(idm).sum()))

# --- D1 equal-mass candidates ---
D1 = Path('/mnt/pmem1/casmi26/kaggle_ds/casmi26-pc-index'); man = json.loads((D1 / 'MANIFEST.json').read_text())['shards']
ms_, ln_, vl_, pp_ = [], [], [], []; NEG = os.environ.get('LW_NEG', 'random')
for n in sorted(man, key=lambda n: man[n]['mass_min']):
    d = pl.read_parquet(D1 / f'{n}.parquet', columns=['mono_mass', 'r2_on', 'pop']); on = d['r2_on']; pp_.append(d['pop'].fill_null(0).to_numpy().astype(np.float64))
    ms_.append(d['mono_mass'].to_numpy()); ln_.append(on.list.len().fill_null(0).to_numpy().astype(np.int64)); vl_.append(on.explode().drop_nulls().to_numpy().astype(np.int64))
pop_all = np.concatenate(pp_); mass_all = np.concatenate(ms_); lens = np.concatenate(ln_); vals = np.concatenate(vl_); offs = np.r_[0, np.cumsum(lens)[:-1]]; del ms_, ln_, vl_
assert np.all(np.diff(mass_all) >= 0) and lens.sum() == len(vals)
lo = np.searchsorted(mass_all, idm * (1 - 10e-6)); hi = np.searchsorted(mass_all, idm * (1 + 10e-6), 'right'); hi[np.isnan(idm)] = lo[np.isnan(idm)]
cand = np.full((len(idm), K), -1, np.int64)
for i in np.flatnonzero(hi > lo):
    w = hi[i] - lo[i]; k = min(K, w)
    if NEG == 'toppop':   # prior-matched: the K most documented candidates of the window (production prefilter = documentation top), so the prior cannot separate truth from negatives
        cand[i, :k] = lo[i] + np.argsort(-pop_all[lo[i]:hi[i]], kind='stable')[:k]
    else:
        cand[i, :k] = lo[i] + rng.choice(w, k, replace=False)
U = np.unique(cand[cand >= 0]); log(stage='d1_windows', d1_rows=len(mass_all), ids_with_cands=int((hi > lo).sum()), median_window=float(np.median((hi - lo)[hi > lo])), unique_cand_rows=len(U))
packed = np.zeros((len(U), 512), np.uint8); CH = 1 << 20
for s in range(0, len(U), CH):
    r = U[s:s + CH]; L_ = lens[r]; tot = int(L_.sum()); rowi = np.repeat(np.arange(len(r)), L_)
    pos = np.repeat(offs[r] - np.r_[0, np.cumsum(L_)[:-1]], L_) + np.arange(tot); B_ = np.zeros((len(r), 4096), bool); B_[rowi, vals[pos]] = True
    packed[s:s + len(r)] = np.packbits(B_, axis=1)
del vals, offs, lens, mass_all, pop_all
CAND = torch.from_numpy(np.where(cand >= 0, np.searchsorted(U, np.maximum(cand, 0)), -1).astype(np.int64)); PACK = torch.from_numpy(packed).pin_memory()
log(stage='packed', gb=round(packed.nbytes / 1e9, 2))

# --- models ---
def load_v7():
    tf = FT.PeakTransformer(cfg7['meta_dim'], **cfg7['arch']['tf']); tf.load_state_dict(torch.load(V7 / 'fpnet_tf.pt', map_location='cpu', weights_only=True))
    mlp = FT.MLP(cfg7['meta_dim'], **cfg7['arch']['mlp']); mlp.load_state_dict(torch.load(V7 / 'fpnet_mlp.pt', map_location='cpu', weights_only=True))
    return tf.to(DEV), mlp.to(DEV)
def f_ens(tf, mlp, ix):
    m, v, x, p = Mt[ix].to(DEV, non_blocking=True), Vt[ix].to(DEV, non_blocking=True), MT[ix].to(DEV, non_blocking=True), Pt[ix].to(DEV, non_blocking=True)
    with torch.autocast('cuda', dtype=torch.bfloat16):
        a, b = tf(m, v, x, p), mlp(m, v, x, p)
    return 0.5 * (torch.sigmoid(a.float()) + torch.sigmoid(b.float()))
def cand_bits(tids):
    c = CAND[tids]; valid = c >= 0; rows = PACK[c.clamp(min=0).reshape(-1)].to(DEV, non_blocking=True)
    return unpack_gpu(rows, 4096).float().reshape(len(tids), K, 4096), valid.to(DEV)
def scores(pr, y, C, valid):
    pn = pr.norm(dim=1, keepdim=True) + 1e-6
    sp = (pr * y).sum(1, keepdim=True) / (pn * (y.sum(1, keepdim=True).sqrt() + 1e-6))
    sn = torch.einsum('bkd,bd->bk', C, pr) / (pn * (C.sum(2).sqrt() + 1e-6))
    same = (C == y[:, None, :]).all(2); valid = valid & ~same
    return sp, sn, valid
@torch.inference_mode()
def evaluate(tf, mlp, rows, ptan=False):
    tf.eval(); mlp.eval(); rr = []
    for s in range(0, len(rows), 512):
        ix = rows[s:s + 512]; tids = torch.from_numpy(target[ix]); pr = f_ens(tf, mlp, ix); y = unpack_gpu(FP_R2_G[tids.to(DEV)], 4096).float(); C, valid = cand_bits(tids)
        if ptan:
            it = (pr * y).sum(1, keepdim=True); sp = it / (pr.sum(1, keepdim=True) + y.sum(1, keepdim=True) - it + 1e-6)
            itn = torch.einsum('bkd,bd->bk', C, pr); sn = itn / (pr.sum(1, keepdim=True) + C.sum(2) - itn + 1e-6); valid = valid & ~(C == y[:, None, :]).all(2)
        else:
            sp, sn, valid = scores(pr, y, C, valid)
        rk = 1 + ((sn > sp) & valid).sum(1); rr.append(torch.where(rk <= 25, 1.0 / rk.float(), torch.zeros_like(rk, dtype=torch.float)).cpu())
    return float(torch.cat(rr).mean())

def train(tau):
    tf, mlp = load_v7(); hist = []
    for phase, frac, lr in ((1, P1_FRAC, LR1), (2, P2_EP, LR2)):
        for p_ in list(tf.parameters()) + list(mlp.parameters()):
            p_.requires_grad_(phase == 2)
        if phase == 1:
            for p_ in list(tf.head[-1].parameters()) + list(mlp.net[-1].parameters()):
                p_.requires_grad_(True)
        params = [p_ for p_ in list(tf.parameters()) + list(mlp.parameters()) if p_.requires_grad]
        opt = torch.optim.AdamW(params, lr=lr, weight_decay=1e-4); steps = int(frac * len(tr_rows) / BS)
        sch = torch.optim.lr_scheduler.LambdaLR(opt, lambda s_: min(1., (s_ + 1) / 200) * 0.5 * (1 + np.cos(np.pi * min(1., s_ / max(1, steps)))))
        order = np.random.default_rng(int(tau * 1e6) + phase).permutation(tr_rows); tf.train(); mlp.train(); tl, te = 0., time.monotonic()
        for st in range(steps):
            ix = np.sort(order[st * BS:(st + 1) * BS]); tids = torch.from_numpy(target[ix]); pr = f_ens(tf, mlp, ix)
            y = unpack_gpu(FP_R2_G[tids.to(DEV)], 4096).float(); C, valid = cand_bits(tids); sp, sn, valid = scores(pr, y, C, valid)
            lg = torch.cat([sp, sn.masked_fill(~valid, -1e4)], 1) / tau; loss = F.cross_entropy(lg, torch.zeros(len(ix), dtype=torch.long, device=DEV))
            opt.zero_grad(set_to_none=True); loss.backward(); torch.nn.utils.clip_grad_norm_(params, 1.0); opt.step(); sch.step(); tl += float(loss)
            if (st + 1) % 2000 == 0:
                log(stage='train', tau=tau, phase=phase, step=st + 1, of=steps, loss=round(tl / 2000, 4), sec=round(time.monotonic() - te)); tl = 0.
        hist.append({'phase': phase, 'steps': steps, 'lwval_mrr_cos': evaluate(tf, mlp, lv_eval)}); log(stage='phase_done', tau=tau, **hist[-1])
    return {k: v.detach().cpu().clone() for k, v in tf.state_dict().items()}, {k: v.detach().cpu().clone() for k, v in mlp.state_dict().items()}, hist

tf0, mlp0 = load_v7(); sd_tf0 = {k: v.detach().cpu().clone() for k, v in tf0.state_dict().items()}; sd_mlp0 = {k: v.detach().cpu().clone() for k, v in mlp0.state_dict().items()}
base = {'v7_ptan': evaluate(tf0, mlp0, lv_eval, ptan=True), 'v7_cos': evaluate(tf0, mlp0, lv_eval)}; log(stage='baseline', **base)
mix = lambda a, s0, s1: {k: (1 - a) * s0[k].float() + a * s1[k].float() if s0[k].is_floating_point() else s1[k] for k in s0}
grid, best = [], None
for tau in TAUS:
    sd_tf, sd_mlp, hist = train(tau)
    for a in (0., .25, .5, .75, 1.):
        tf0.load_state_dict(mix(a, sd_tf0, sd_tf)); mlp0.load_state_dict(mix(a, sd_mlp0, sd_mlp))
        r = {'tau': tau, 'alpha': a, 'lwval_mrr_cos': evaluate(tf0, mlp0, lv_eval), 'lwval_mrr_ptan': evaluate(tf0, mlp0, lv_eval, ptan=True)}; grid.append(r); log(stage='wise', **r)
        if best is None or r['lwval_mrr_cos'] > best[0]['lwval_mrr_cos']:
            best = (r, mix(a, sd_tf0, sd_tf), mix(a, sd_mlp0, sd_mlp))
    torch.save(sd_tf, OUTL.parent / f'ft_tau{tau:.6f}_tf.pt'); torch.save(sd_mlp, OUTL.parent / f'ft_tau{tau:.6f}_mlp.pt')
r, s_tf, s_mlp = best
torch.save(s_tf, OUTL / 'fpnet_tf.pt'); torch.save(s_mlp, OUTL / 'fpnet_mlp.pt'); shutil.copy(V7 / 'fpnet_excluded_identities.json', OUTL)
cfg_out = dict(cfg7); cfg_out.update(lwft={'base': str(V7), 'objective': f'listwise Fp-Cos CE over D1 equal-mass +-10ppm candidates (negatives: {NEG})', 'K': K, 'tau': r['tau'], 'alpha': r['alpha'],
                                         'scoring': 'cosine(p_ens, candidate bits)', 'selection': "internal lwft split sha256(ik14+'lwft')%100<2 of train identities"})
(OUTL / 'fpnet_config.json').write_text(json.dumps(cfg_out, indent=1))
(OUTL / 'lwft_report.json').write_text(json.dumps({'baseline': base, 'grid': grid, 'chosen': r, 'K': K, 'bs': BS, 'p1_frac': P1_FRAC, 'p2_epochs': P2_EP,
                                                    'lr': [LR1, LR2], 'sec': round(time.monotonic() - T0)}, indent=1))
log(stage='done', chosen=r, baseline=base)
