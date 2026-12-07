"""UltraMS v2: partial fine-tune (Claude 06-12; ../PREREGISTRATION.md). UltraMS-Unsupervised (sha 33fee6cd) with only the top
K=4 of 16 BERT layers trainable, plus the U-head warm-started from v1 (uhead_ep04, sha 68971f65). Same data, split, loss and
hard-isomer batches as v1 (ums_head_train.py); inputs are the pre-tokenised peaks from ums_tok_all.py instead of frozen embeddings.
Frozen parts run in eval mode (no dropout); the top layers train with the package's dropout. bf16 autocast for the backbone.
Every epoch keeps the trainable backbone tensors + head (ft_epXX.pt); selection on dev_sel formula-MRR only.
Usage: CUDA_VISIBLE_DEVICES=g python ums_ft_train.py OUTDIR   (UMS_SMOKE=n: n steps, 1 epoch)"""
import json, math, os, sys, time
from pathlib import Path
SRC = '/mnt/pmem1/casmi26/src'
_s = Path(SRC, 'cas9_pilot.py').read_text(); _cut = _s.rfind('\n# ====', 0, _s.index('# TRAIN 1: Pad 7a'))
exec(compile(_s[:_cut], 'cas9_prefix', 'exec'))
torch.backends.cuda.matmul.allow_tf32 = True
W = Path('/media/knight2/claude-data/knight1/casmi26_ultrams'); sys.path[:0] = [str(W / 'src'), str(W / 'src_v2')]
import ums_load as U
from ums_head_model import make_uhead
OUT = Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True)
TOK = W / 'tok'; HEAD0 = W / 'runs/uhead_v1/uhead_ep04.pt'
SEED = 20261207; EPOCHS = 4; SAMPLES_EP = 1_000_000; BS = 1024; K_TOP = 4; LR_BB = 2e-5; LR_HEAD = 2e-4; WD = 0.01; WARM = 300
W_FPU = 0.3; TIMS_WU = 3.0
SMOKE = int(os.environ.get('UMS_SMOKE', '0'))
if SMOKE:
    EPOCHS = 1
torch.manual_seed(SEED); rng = np.random.default_rng(SEED)
P = np.load(TOK / 'P.npy', mmap_mode='r'); NPK = np.load(TOK / 'NPK.npy'); PREC = np.load(TOK / 'PREC.npy')
PG = torch.from_numpy(np.ascontiguousarray(P[rows])).to(DEV); NG = torch.from_numpy(NPK[rows].astype(np.int64)).to(DEV)
QG = torch.from_numpy(PREC[rows]).to(DEV); okr = NPK[rows] > 0; del P
MTG = torch.from_numpy(META).to(DEV); TG = torch.from_numpy(target).long().to(DEV); TW = torch.from_numpy(np.where(TIMS, TIMS_WU, 1.0).astype(np.float32)).to(DEV)
tr = tr_idx[okr[tr_idx]]; tr_set = set(tr.tolist())
hard = {f: [r for r in rs if r in tr_set] for f, rs in tr_by_formula.items()}; hard = {f: rs for f, rs in hard.items() if len(rs) >= 4}; hard_f = sorted(hard)
print(json.dumps({'stage': 'data', 'rows': int(len(rows)), 'ok_rows': int(okr.sum()), 'train': int(len(tr)), 'dev_eids': len(dev_eids), 'hard_formulas': len(hard_f)}), flush=True)

ums = U.load('cuda'); bb = ums.model.base if hasattr(ums.model, 'base') else ums.model
layers = bb.encoder.encoder.layer; assert len(layers) == 16
for p_ in ums.parameters():
    p_.requires_grad_(False)
top = list(layers[-K_TOP:])
for l in top:
    for p_ in l.parameters():
        p_.requires_grad_(True)
bb_params = [p_ for l in top for p_ in l.parameters()]
TOP_NAMES = [n for n, p_ in ums.named_parameters() if p_.requires_grad]
head = make_uhead(META_DIM, MOL_DIM, NBITS_R2, ResBlock).to(DEV); head.load_state_dict(torch.load(HEAD0, map_location='cpu', weights_only=True))


def set_train(flag):
    ums.eval(); head.train(flag)
    for l in top:
        l.train(flag)


def uembed(bi):
    n = int(NG[bi].max()); pk = PG[bi, :n]; am = (torch.arange(n, device=DEV)[None, :] < NG[bi][:, None]).long()
    with torch.autocast('cuda', dtype=torch.bfloat16):
        e = ums(pk, am, QG[bi])
    return e.float()


def batches():
    perm = rng.permutation(tr)[:SAMPLES_EP]; half = BS // 2; nb = len(perm) // half
    for k in range(nb):
        fs = rng.choice(len(hard_f), half // 4, replace=False); hb = []
        for fi in fs:
            rs = hard[hard_f[fi]]; hb.extend(rng.choice(rs, 4, replace=False).tolist())
        yield np.concatenate([perm[k * half:(k + 1) * half], np.asarray(hb, np.int64)])


def loss_fn(b):
    bi = torch.from_numpy(b).to(DEV); z, fpl = head.encode_uspec(uembed(bi), MTG[bi], with_fp=True)
    t = TG[bi]; uniq, inv = torch.unique(t, return_inverse=True); zm = head.encode_mol(mol_vec_gpu(uniq))
    lg = head.logit_scale.exp().clamp(max=100) * z @ zm.T; w = TW[bi]
    l_s2m = (F.cross_entropy(lg, inv, reduction='none') * w).sum() / w.sum()
    lsm = torch.log_softmax(lg.T, dim=1); pos = torch.zeros_like(lsm); pos[inv, torch.arange(len(b), device=DEV)] = w
    l_m2s = -((lsm * pos).sum(1) / pos.sum(1)).mean()
    fpt = unpack_gpu(FP_R2_G[t], NBITS_R2); l_fp = (F.binary_cross_entropy_with_logits(fpl.float(), fpt, reduction='none').mean(1) * w).sum() / w.sum()
    return 0.5 * (l_s2m + l_m2s) + W_FPU * l_fp


@torch.no_grad()
def formula_mrr(eids, specs):
    set_train(False); allc = sorted({c for tid in eids for c in groups[formula[tid]]}); pos_ = {c: i for i, c in enumerate(allc)}
    ZM = torch.cat([head.encode_mol(mol_vec_gpu(torch.tensor(allc[i:i + 8192], device=DEV))) for i in range(0, len(allc), 8192)])
    rr = []
    for tid in eids:
        rs = [r for r in specs[tid] if okr[r]]
        if not rs:
            rr.append(0.); continue
        ri = torch.tensor(rs, device=DEV); zq = F.normalize(head.encode_uspec(uembed(ri), MTG[ri]).mean(0, keepdim=True), dim=-1)
        cand = groups[formula[tid]]; s = (zq @ ZM[[pos_[c] for c in cand]].T)[0]
        rr.append(1. / (int((s > s[cand.index(tid)]).sum()) + 1))
    set_train(True); return float(np.mean(rr))


_trs = rng.choice(tr, min(60000, len(tr)), replace=False); _te, _ts = build_k3_eval(_trs, seed=20261206)
tr_eids = sorted(rng.choice(_te, min(len(dev_eids), len(_te)), replace=False).tolist()); tr_specs = {t: _ts[t] for t in tr_eids}
opt = torch.optim.AdamW([{'params': bb_params, 'lr': LR_BB}, {'params': list(head.parameters()), 'lr': LR_HEAD}], weight_decay=WD)
steps_ep = (min(SAMPLES_EP, len(tr)) // (BS // 2)) if not SMOKE else SMOKE; total = EPOCHS * steps_ep
sched = torch.optim.lr_scheduler.LambdaLR(opt, lambda s: (s + 1) / WARM if s < WARM else 0.5 * (1 + math.cos(math.pi * (s - WARM) / max(1, total - WARM))))
# Checkpoint/resume (owner 06-12: never lose more than an hour of GPU work). state_last.pt is written atomically after every
# epoch (~30 min) with the trainable tensors, optimizer, scheduler, numpy + torch RNG states and history; a restart continues
# at the next epoch with the identical batch stream (rng state restored after the deterministic start-up draws above).
STATE = OUT / 'state_last.pt'; start_ep = 1; t_prev = 0.0
if STATE.exists():
    st = torch.load(STATE, map_location='cpu', weights_only=False)
    sd_ = dict(ums.named_parameters())
    with torch.no_grad():
        for n, v in st['backbone_top'].items():
            sd_[n].copy_(v.to(DEV))
    head.load_state_dict(st['head']); opt.load_state_dict(st['opt']); sched.load_state_dict(st['sched'])
    rng.bit_generator.state = st['np_rng']; torch.set_rng_state(st['torch_rng']); torch.cuda.set_rng_state(st['cuda_rng'])
    hist, step, start_ep, t_prev = st['hist'], st['step'], st['epoch'] + 1, st['elapsed']
    print(json.dumps({'stage': 'resumed', 'from_epoch': st['epoch'], 'step': step}), flush=True)
else:
    d0 = formula_mrr(dev_eids, dev_specs); print(json.dumps({'stage': 'epoch0', 'dev_sel_formula_mrr': d0, 'note': 'v1 head on unmodified UltraMS (bf16)'}), flush=True)
    hist = [{'epoch': 0, 'dev_sel_formula_mrr': d0}]; step = 0
t0 = time.time() - t_prev
for ep in range(start_ep, EPOCHS + 1):
    set_train(True); tl = []
    for kb, b in enumerate(batches()):
        if SMOKE and kb >= SMOKE:
            break
        loss = loss_fn(b); opt.zero_grad(set_to_none=True); loss.backward()
        torch.nn.utils.clip_grad_norm_(bb_params + list(head.parameters()), 2.0); opt.step(); sched.step(); step += 1; tl.append(float(loss))
        if step % 100 == 0:
            print(json.dumps({'step': step, 'loss': round(float(np.mean(tl[-100:])), 4), 's': round(time.time() - t0)}), flush=True)
    d_mrr = formula_mrr(dev_eids, dev_specs); t_mrr = formula_mrr(tr_eids, tr_specs)
    rec = {'epoch': ep, 'steps': step, 'train_loss': float(np.mean(tl)), 'train_formula_mrr': t_mrr, 'dev_sel_formula_mrr': d_mrr,
           'gap_pct_mrr': round(100 * (t_mrr - d_mrr) / max(t_mrr, 1e-9), 2), 'scale': float(head.logit_scale.exp()), 's': round(time.time() - t0)}
    hist.append(rec); print(json.dumps(rec), flush=True)
    sd = dict(ums.named_parameters())
    torch.save({'backbone_top': {n: sd[n].detach().cpu() for n in TOP_NAMES}, 'head': {k: v.detach().cpu() for k, v in head.state_dict().items()}},
               OUT / f'ft_ep{ep:02d}.pt')
    json.dump({'history': hist, 'config': {'epochs': EPOCHS, 'samples_per_epoch': SAMPLES_EP, 'bs': BS, 'k_top': K_TOP, 'lr_backbone': LR_BB,
               'lr_head': LR_HEAD, 'wd': WD, 'warmup': WARM, 'w_fp': W_FPU, 'tims_w': TIMS_WU, 'seed': SEED, 'autocast': 'bf16',
               'head_init': 'uhead_v1 ep04 68971f65', 'meta_dim': int(META_DIM), 'mol_dim': int(MOL_DIM), 'train_sha256_prefix': '9423f90e',
               'exclusions_sha256_prefix': '0c1b5b28', 'ultrams_sha256': U.SHA, 'trainable': TOP_NAMES}}, open(OUT / 'epochs.json', 'w'), indent=1)
    tmp = OUT / 'state_last.pt.tmp'
    torch.save({'epoch': ep, 'step': step, 'elapsed': time.time() - t0, 'hist': hist,
                'backbone_top': {n: sd[n].detach().cpu() for n in TOP_NAMES}, 'head': {k: v.detach().cpu() for k, v in head.state_dict().items()},
                'opt': opt.state_dict(), 'sched': sched.state_dict(), 'np_rng': rng.bit_generator.state,
                'torch_rng': torch.get_rng_state(), 'cuda_rng': torch.cuda.get_rng_state()}, tmp)
    os.replace(tmp, STATE)
best = max(hist[1:], key=lambda r: (r['dev_sel_formula_mrr'], -r['epoch'])); json.dump(best, open(OUT / 'selected.json', 'w'))
print(json.dumps({'stage': 'selected', **best}), flush=True)
