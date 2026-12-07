"""UltraMS v2 partial fine-tune on BOTH node2 GPUs over the NVLink bridge (Claude 06-12; ../PREREGISTRATION.md, addendum 'NVLink DDP').
Same model, data, loss and schedule as ums_ft_train.py, but the pre-registered global batch of 2,048 (1,024 random + 1,024 hard-isomer)
is split 0.6/0.4 over A6000/A5000. Contrastive negatives stay GLOBAL: spectrum embeddings and FP logits are all-gathered over NVLink
(differentiable), every rank computes the identical global loss, and trainable grads are all-reduced (averaged) once per step, which
gives exactly the single-device gradient. Batches come from one shared RNG, so all ranks agree on the global batch. Rank 0 evaluates
and saves. Launch: source /mnt/pmem1/casmi26/src/nvlink_env.sh && torchrun --nproc_per_node=2 ums_ft_train_ddp.py OUTDIR"""
import json, math, os, sys, time
from datetime import timedelta
from pathlib import Path
import torch, torch.distributed as dist
WORLD = int(os.environ.get('WORLD_SIZE', '1')); RANK = int(os.environ.get('RANK', '0')); LRANK = int(os.environ.get('LOCAL_RANK', '0'))
sys.path.insert(0, '/mnt/pmem1/casmi26/src')
if WORLD > 1:
    from numa_pin import pin; pin(LRANK); torch.cuda.set_device(LRANK)
    dist.init_process_group('nccl', timeout=timedelta(hours=3))
SRC = '/mnt/pmem1/casmi26/src'
_s = Path(SRC, 'cas9_pilot.py').read_text(); _cut = _s.rfind('\n# ====', 0, _s.index('# TRAIN 1: Pad 7a'))
exec(compile(_s[:_cut], 'cas9_prefix', 'exec'))
from torch.distributed.nn.functional import all_gather as ag_diff
from torch._utils import _flatten_dense_tensors, _unflatten_dense_tensors
torch.backends.cuda.matmul.allow_tf32 = True
W = Path('/media/knight2/claude-data/knight1/casmi26_ultrams'); sys.path[:0] = [str(W / 'src'), str(W / 'src_v2')]
import ums_load as U
from ums_head_model import make_uhead
OUT = Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True)
TOK = W / 'tok'; HEAD0 = W / 'runs/uhead_v1/uhead_ep04.pt'
SEED = 20261207; EPOCHS = 4; SAMPLES_EP = 1_000_000; BS = 2048; K_TOP = 4; LR_BB = 2e-5; LR_HEAD = 2e-4; WD = 0.01; WARM = 300
W_FPU = 0.3; TIMS_WU = 3.0
SPLIT = [float(x) for x in os.environ.get('UMS_SPLIT', '0.6,0.4' if WORLD == 2 else '1.0').split(',')]; assert len(SPLIT) == WORLD
SMOKE = int(os.environ.get('UMS_SMOKE', '0'))
if SMOKE:
    EPOCHS = 1
LOG = RANK == 0
torch.manual_seed(SEED + RANK); rng = np.random.default_rng(SEED)   # shared numpy RNG -> identical global batches on every rank
P = np.load(TOK / 'P.npy', mmap_mode='r'); NPK = np.load(TOK / 'NPK.npy'); PREC = np.load(TOK / 'PREC.npy')
PC = torch.from_numpy(np.ascontiguousarray(P[rows])).pin_memory(); NC = torch.from_numpy(NPK[rows].astype(np.int64)); QC = torch.from_numpy(PREC[rows])
okr = NPK[rows] > 0; del P
MTG = torch.from_numpy(META).to(DEV); TG = torch.from_numpy(target).long().to(DEV); TW = torch.from_numpy(np.where(TIMS, TIMS_WU, 1.0).astype(np.float32)).to(DEV)
tr = tr_idx[okr[tr_idx]]; tr_set = set(tr.tolist())
hard = {f: [r for r in rs if r in tr_set] for f, rs in tr_by_formula.items()}; hard = {f: rs for f, rs in hard.items() if len(rs) >= 4}; hard_f = sorted(hard)
if LOG:
    print(json.dumps({'stage': 'data', 'world': WORLD, 'split': SPLIT, 'rows': int(len(rows)), 'ok_rows': int(okr.sum()), 'train': int(len(tr)),
                      'dev_eids': len(dev_eids), 'hard_formulas': len(hard_f)}), flush=True)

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
PARAMS = bb_params + list(head.parameters())


def set_train(flag):
    ums.eval(); head.train(flag)
    for l in top:
        l.train(flag)


def uembed(bi):   # bi: CPU int64 tensor of prefix row indices
    n = int(NC[bi].max()); pk = PC[bi, :n].to(DEV, non_blocking=True); npk = NC[bi].to(DEV)
    am = (torch.arange(n, device=DEV)[None, :] < npk[:, None]).long()
    with torch.autocast('cuda', dtype=torch.bfloat16):
        e = ums(pk, am, QC[bi].to(DEV))
    return e.float()


def shares(total, unit):
    k = [int(round(total / unit * s)) for s in SPLIT]; k[-1] = total // unit - sum(k[:-1]); return [x * unit for x in k]


R_SH, H_SH = shares(BS // 2, 1), shares(BS // 2, 4)


def batches():
    perm = rng.permutation(tr)[:SAMPLES_EP]; half = BS // 2; nb = len(perm) // half
    for k in range(nb):
        fs = rng.choice(len(hard_f), half // 4, replace=False); hb = []
        for fi in fs:
            rs = hard[hard_f[fi]]; hb.extend(rng.choice(rs, 4, replace=False).tolist())
        rb, hb = perm[k * half:(k + 1) * half], np.asarray(hb, np.int64); parts = []; ro = ho = 0
        for r in range(WORLD):   # rank r gets a random slice and whole hard-isomer quadruples
            parts.append(np.concatenate([rb[ro:ro + R_SH[r]], hb[ho:ho + H_SH[r]]])); ro += R_SH[r]; ho += H_SH[r]
        yield parts


def gather_var(x, sizes):
    if WORLD == 1:
        return x
    m = max(sizes); xp = torch.cat([x, x.new_zeros((m - x.shape[0],) + x.shape[1:])]) if x.shape[0] < m else x
    return torch.cat([g[:s] for g, s in zip(ag_diff(xp), sizes)])


def loss_fn(parts):
    loc = parts[RANK]; sizes = [len(p) for p in parts]; glob = torch.from_numpy(np.concatenate(parts)).to(DEV)
    z, fpl = head.encode_uspec(uembed(torch.from_numpy(loc)), MTG[torch.from_numpy(loc).to(DEV)], with_fp=True)
    z, fpl = gather_var(z, sizes), gather_var(fpl.float(), sizes)
    t = TG[glob]; uniq, inv = torch.unique(t, return_inverse=True); zm = head.encode_mol(mol_vec_gpu(uniq))
    lg = head.logit_scale.exp().clamp(max=100) * z @ zm.T; w = TW[glob]
    l_s2m = (F.cross_entropy(lg, inv, reduction='none') * w).sum() / w.sum()
    lsm = torch.log_softmax(lg.T, dim=1); pos = torch.zeros_like(lsm); pos[inv, torch.arange(len(glob), device=DEV)] = w
    l_m2s = -((lsm * pos).sum(1) / pos.sum(1)).mean()
    fpt = unpack_gpu(FP_R2_G[t], NBITS_R2); l_fp = (F.binary_cross_entropy_with_logits(fpl, fpt, reduction='none').mean(1) * w).sum() / w.sum()
    return 0.5 * (l_s2m + l_m2s) + W_FPU * l_fp


def sync_grads():   # all_gather backward sums every rank's copy of the identical loss -> divide by WORLD = single-device gradient
    if WORLD == 1:
        return
    gs = [p_.grad for p_ in PARAMS]; flat = _flatten_dense_tensors(gs); dist.all_reduce(flat); flat /= WORLD
    for g, s in zip(gs, _unflatten_dense_tensors(flat, gs)):
        g.copy_(s)


@torch.no_grad()
def formula_mrr(eids, specs):
    set_train(False); allc = sorted({c for tid in eids for c in groups[formula[tid]]}); pos_ = {c: i for i, c in enumerate(allc)}
    ZM = torch.cat([head.encode_mol(mol_vec_gpu(torch.tensor(allc[i:i + 8192], device=DEV))) for i in range(0, len(allc), 8192)])
    rr = []
    for tid in eids:
        rs = [r for r in specs[tid] if okr[r]]
        if not rs:
            rr.append(0.); continue
        ri = torch.tensor(rs); zq = F.normalize(head.encode_uspec(uembed(ri), MTG[ri.to(DEV)]).mean(0, keepdim=True), dim=-1)
        cand = groups[formula[tid]]; s = (zq @ ZM[[pos_[c] for c in cand]].T)[0]
        rr.append(1. / (int((s > s[cand.index(tid)]).sum()) + 1))
    set_train(True); return float(np.mean(rr))


def barrier():
    if WORLD > 1:
        dist.barrier()


_trs = rng.choice(tr, min(60000, len(tr)), replace=False); _te, _ts = build_k3_eval(_trs, seed=20261206)
tr_eids = sorted(rng.choice(_te, min(len(dev_eids), len(_te)), replace=False).tolist()); tr_specs = {t: _ts[t] for t in tr_eids}
opt = torch.optim.AdamW([{'params': bb_params, 'lr': LR_BB}, {'params': list(head.parameters()), 'lr': LR_HEAD}], weight_decay=WD)
steps_ep = (min(SAMPLES_EP, len(tr)) // (BS // 2)) if not SMOKE else SMOKE; total = EPOCHS * steps_ep
sched = torch.optim.lr_scheduler.LambdaLR(opt, lambda s: (s + 1) / WARM if s < WARM else 0.5 * (1 + math.cos(math.pi * (s - WARM) / max(1, total - WARM))))
hist = []
if LOG:
    d0 = formula_mrr(dev_eids, dev_specs); hist.append({'epoch': 0, 'dev_sel_formula_mrr': d0})
    print(json.dumps({'stage': 'epoch0', 'dev_sel_formula_mrr': d0, 'note': 'v1 head on unmodified UltraMS (bf16)'}), flush=True)
barrier(); t0 = time.time(); step = 0
for ep in range(1, EPOCHS + 1):
    set_train(True); tl = []
    for kb, parts in enumerate(batches()):
        if SMOKE and kb >= SMOKE:
            break
        loss = loss_fn(parts); opt.zero_grad(set_to_none=True); loss.backward(); sync_grads()
        torch.nn.utils.clip_grad_norm_(PARAMS, 2.0); opt.step(); sched.step(); step += 1; tl.append(float(loss))
        if LOG and step % 50 == 0:
            print(json.dumps({'step': step, 'of': total, 'loss': round(float(np.mean(tl[-50:])), 4), 's': round(time.time() - t0),
                              'mem_gb': round(torch.cuda.max_memory_allocated() / 2**30, 1)}), flush=True)
    if LOG:
        d_mrr = formula_mrr(dev_eids, dev_specs); t_mrr = formula_mrr(tr_eids, tr_specs)
        rec = {'epoch': ep, 'steps': step, 'train_loss': float(np.mean(tl)), 'train_formula_mrr': t_mrr, 'dev_sel_formula_mrr': d_mrr,
               'gap_pct_mrr': round(100 * (t_mrr - d_mrr) / max(t_mrr, 1e-9), 2), 'scale': float(head.logit_scale.exp()), 's': round(time.time() - t0)}
        hist.append(rec); print(json.dumps(rec), flush=True)
        sd = dict(ums.named_parameters())
        torch.save({'backbone_top': {n: sd[n].detach().cpu() for n in TOP_NAMES}, 'head': {k: v.detach().cpu() for k, v in head.state_dict().items()}},
                   OUT / f'ft_ep{ep:02d}.pt')
        json.dump({'history': hist, 'config': {'epochs': EPOCHS, 'samples_per_epoch': SAMPLES_EP, 'global_bs': BS, 'world': WORLD, 'split': SPLIT,
                   'per_rank_bs': [R_SH[r] + H_SH[r] for r in range(WORLD)], 'k_top': K_TOP, 'lr_backbone': LR_BB, 'lr_head': LR_HEAD, 'wd': WD,
                   'warmup': WARM, 'w_fp': W_FPU, 'tims_w': TIMS_WU, 'seed': SEED, 'autocast': 'bf16', 'negatives': 'global (NVLink all_gather)',
                   'head_init': 'uhead_v1 ep04 68971f65', 'meta_dim': int(META_DIM), 'mol_dim': int(MOL_DIM), 'train_sha256_prefix': '9423f90e',
                   'exclusions_sha256_prefix': '0c1b5b28', 'ultrams_sha256': U.SHA, 'trainable': TOP_NAMES}}, open(OUT / 'epochs.json', 'w'), indent=1)
    barrier()
if LOG:
    best = max(hist[1:], key=lambda r: (r['dev_sel_formula_mrr'], -r['epoch'])); json.dump(best, open(OUT / 'selected.json', 'w'))
    print(json.dumps({'stage': 'selected', **best}), flush=True)
if WORLD > 1:
    dist.destroy_process_group()
