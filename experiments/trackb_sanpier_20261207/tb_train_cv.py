"""TB-L: larger sanpier-kit scorer trained data-parallel on both node2 GPUs over NVLink (Claude, 7 December 2026).

Owner: "voorstel voor nvlink gebruik zoveel mogelijk ... elke tweekaartsrun starten via source nvlink_env.sh && torchrun".
A distinct model, not a copy of v80/adv:
* the kit's SpectrumCandidateModel, scaled: width 384, 6 layers, 6 heads, embedding 256 (kit: 192/3/6/192);
* global batch 384 = 2 ranks x 192. The retrieval softmax uses ALL 384 in-batch positives as candidate columns: each
  rank's molecule embeddings are all_gather'ed WITH gradient over NVLink (torch.distributed.nn), plus 16 per-query hard
  negatives as in the kit. The global batch is drawn by one shared RNG and sliced per rank, so no identity repeats across
  ranks (no false negatives among the columns);
* gradients: per-rank loss = mean over the rank's queries; grads all_reduce(SUM)/W in one flat bucket. With equal shards
  this equals the gradient of the global-batch loss. NOT the rule test_ddp_grad_parity.py tests (that is the CAS9
  global-batch formulation); equivalence here is by construction, untested (NVLink smoke 07-12 PASS covers transport only);
* data, features, adduct vocabulary (adv, 19 ids), validation candidates and diagnostic: the adv run's prepared cache and
  staged kit (s2_adv), read-only. lr 3e-4 (kit 2e-4 at batch 96), otherwise the kit's training rules (AMP, clip 1.0,
  pos-weighted FP auxiliary loss, patience 4, refit on all identities for best_epoch epochs);
* resumable: rank 0 writes a checkpoint (model, optimizer, scaler, RNG, history) after every epoch; a restart continues.
Usage: source nvlink_env.sh && python3 -m torch.distributed.run --nproc_per_node=2 tb_train_ddp.py OUTDIR
"""
import datetime, hashlib, json, os, sys, time
from pathlib import Path

import numpy as np
import torch
import torch.distributed as dist
import torch.distributed.nn.functional as DF
from torch.nn import functional as F
from torch._utils import _flatten_dense_tensors, _unflatten_dense_tensors

TB = Path('/media/knight2/claude-data/knight1/trackb_20261207')
BASE = TB / 's2_adv'   # adv prepared cache + staged kit (features with the adduct vocabulary fix)
OVR = dict(width=384, layers=6, heads=6, embedding=256, lr=3e-4, epochs=60, steps_per_epoch=500, batch_size=192)
# Family members (added 07-12 06:30 UTC): TB_L_OVR = JSON overrides (e.g. L2 width/layers), TB_L_SEED = training seed.
# The holdout split and candidate sets come from the s2_adv work dir, so they are the same for every member.
OVR.update(json.loads(os.environ.get('TB_L_OVR', '{}')))

r = int(os.environ['LOCAL_RANK']); W = int(os.environ['WORLD_SIZE'])
assert W == 2 or (W == 1 and os.environ.get('TB_L_SINGLE') == '1'), W   # 08-12: single-GPU runs (A5000 down) need TB_L_SINGLE=1
cpus = os.environ.get(f'NUMA_CPUS_RANK{r}')
if cpus:
    s = set()
    for part in cpus.split(','):
        a, _, b = part.partition('-'); s.update(range(int(a), int(b or a) + 1))
    os.sched_setaffinity(0, s)
torch.cuda.set_device(r); dev = torch.device('cuda', r)
dist.init_process_group('nccl', device_id=dev, timeout=datetime.timedelta(hours=3))   # rank 1 waits while rank 0 validates
log = lambda *a: print(time.strftime('%H:%M:%SZ', time.gmtime()), f'[r{r}]', *a, flush=True)
sys.path.insert(0, str(BASE / 'kit_staged'))
import train as K   # noqa: E402 - staged kit (adv)
from model import SpectrumCandidateModel   # noqa: E402


def allreduce_grads(params):
    gs = [p.grad for p in params]
    flat = _flatten_dense_tensors(gs); dist.all_reduce(flat); flat /= W
    for g, f in zip(gs, _unflatten_dense_tensors(flat, gs)):
        g.copy_(f)


def stage(data, cfg, out, refit, epochs):
    tag = 'refit' if refit else 'holdout'; ck = out / f'resume_{tag}.pt'
    K.seed_all(cfg['seed'] + (1 if refit else 0))
    rng = np.random.default_rng(cfg['seed'] + (1 if refit else 0))   # identical on both ranks: one global batch
    ids = np.arange(len(data.mol)) if refit else data.train
    pools = K.hard_pools(data.mol, ids, cfg['negative_pool'])
    model = SpectrumCandidateModel(cfg).to(dev); params = list(model.parameters())
    opt = torch.optim.AdamW(params, lr=cfg['lr'], weight_decay=cfg['weight_decay']); scaler = torch.amp.GradScaler('cuda')
    counts = np.zeros(cfg['fp_bits'], np.float64)
    for st in range(0, len(ids), 4096):
        counts += np.asarray(data.fp[ids[st:st + 4096]]).sum(0)
    pos_weight = torch.tensor(np.clip((len(ids) - counts) / (counts + 1), 1, 20), device=dev, dtype=torch.float32)
    candidates = None if refit else K.candidate_sets(data, cfg)
    st = dict(ep=0, best=-1., best_epoch=0, bad=0, history=[])
    if ck.exists():
        o = torch.load(ck, map_location='cpu', weights_only=False)
        model.load_state_dict(o['model']); opt.load_state_dict(o['opt']); scaler.load_state_dict(o['scaler'])
        rng.bit_generator.state = o['rng']; st = o['st']; log('RESUME', tag, 'after epoch', st['ep'])
        if not refit and st['bad'] >= cfg['patience']:   # resume guard (08-12): this stage had already stopped by patience
            log('RESUME_STAGE_ALREADY_STOPPED', tag, 'best_epoch', st['best_epoch']); return st
    torch.manual_seed(cfg['seed'] + 7 * r + 1000 * st['ep'])   # augmentation noise differs per rank
    B = cfg['batch_size']; GB = B * W; lo = r * B
    for ep in range(st['ep'] + 1, epochs + 1):
        model.train(); losses = []; t0 = time.monotonic()
        for _ in range(cfg['steps_per_epoch']):
            gids = rng.choice(ids, GB, replace=False)
            gneg = np.stack([rng.choice(pools[int(i)], cfg['hard_negatives'], replace=len(pools[int(i)]) < cfg['hard_negatives']) for i in gids])
            gsr = np.array([rng.choice(data.by_mol[int(i)]) for i in gids])
            bid, neg, sr = gids[lo:lo + B], gneg[lo:lo + B], gsr[lo:lo + B]
            fp = torch.tensor(np.asarray(data.fp[bid]), device=dev, dtype=torch.float32)
            negfp = torch.tensor(np.asarray(data.fp[neg.reshape(-1)]), device=dev, dtype=torch.float32)
            dup = np.isin(neg, gids)
            for q in range(len(neg)):
                seen = set()
                for j, k in enumerate(neg[q]):
                    if int(k) in seen:
                        dup[q, j] = True
                    seen.add(int(k))
            opt.zero_grad(set_to_none=True)
            with torch.autocast(device_type='cuda', dtype=torch.float16):
                z, pred = model.encode_spectra(*data.batch(sr, dev, augment=True))
                m = model.encode_molecules(fp); nm = model.encode_molecules(negfp).reshape(B, cfg['hard_negatives'], -1)
                mg = torch.cat(DF.all_gather(m.float().contiguous()), 0)   # 384 positives, gradient flows back per rank
                positive = z.float() @ mg.T / cfg['temperature']
                negative = torch.einsum('bd,bkd->bk', z.float(), nm.float()) / cfg['temperature']
                negative = negative.masked_fill(torch.tensor(dup, device=dev), float('-inf'))
                retrieval = F.cross_entropy(torch.cat([positive, negative], 1), torch.arange(lo, lo + B, device=dev))
                auxiliary = F.binary_cross_entropy_with_logits(pred, fp, pos_weight=pos_weight)
                loss = retrieval + cfg['aux_weight'] * auxiliary
            if not torch.isfinite(loss):
                raise RuntimeError('Nonfinite loss')
            scaler.scale(loss).backward(); allreduce_grads(params)
            scaler.unscale_(opt); torch.nn.utils.clip_grad_norm_(params, 1.); scaler.step(opt); scaler.update()
            losses.append(float(loss.detach()))
        rec = dict(epoch=ep, loss=float(np.mean(losses)), steps=len(losses), seconds=round(time.monotonic() - t0, 1))
        stop = torch.zeros(1, device=dev)
        if r == 0:
            cp = dict(state_dict={k: v.detach().cpu() for k, v in model.state_dict().items()}, epoch=ep, stage='full_refit' if refit else 'holdout')
            if refit:
                K.atomic_save(cp, out / 'final_model.pt')
            else:
                score, frame = K.validate(model, data, candidates, dev, cfg); rec.update(diagnostic_mrr25=score, top1=float(frame.top1.mean()))
                K.atomic_save(cp, out / 'last_validation_model.pt')
                if score > st['best']:
                    st.update(best=score, best_epoch=ep, bad=0); K.atomic_save(cp, out / 'best_validation_model.pt')
                    frame.to_csv(out / 'validation_predictions.csv', index=False)
                else:
                    st['bad'] += 1
            st['history'].append(rec); st['ep'] = ep
            (out / f'{tag}_history.json').write_text(json.dumps(st['history'], indent=2))
            K.atomic_save(dict(model=model.state_dict(), opt=opt.state_dict(), scaler=scaler.state_dict(), rng=rng.bit_generator.state, st=st), ck)
            log(tag.upper(), rec)
            stop[0] = float(not refit and st['bad'] >= cfg['patience'])
        dist.broadcast(stop, 0)
        obj = [st]; dist.broadcast_object_list(obj, 0); st = obj[0]
        if stop.item():
            break
    return st


def main():
    out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
    cfg = json.loads((TB / 'kit_dl' / 'casmi_spectrum_model_v1' / 'config.json').read_text())   # kit config, as tb_train.py
    cfg.update(n_adduct_ids=19)   # adv vocabulary (staged features.py of s2_adv)
    cfg.update(OVR, work=os.environ['TB_CV_WORK'], output=str(out), trackb_variant='L_ddp_adv_cv5', world_size=W, global_batch=OVR['batch_size'] * W)
    cfg['cv'] = dict(k=5, fold=int(os.environ['TB_CV_FOLD']), work=os.environ['TB_CV_WORK'], salt='casmi26-cv5-20261208|')   # CV5 (PREREG 11:35)
    if os.environ.get('TB_L_SEED'):
        cfg['seed'] = int(os.environ['TB_L_SEED'])   # training only: split/candidates are fixed by the work dir
    while not ((BASE / 'work' / 'data_audit.json').exists() and (BASE / 'work' / 'spectra.parquet').exists()):
        log('WAIT adv prepare'); time.sleep(120)
    if (out / 'final_model.pt').exists() and (out / 'training_result.json').exists():
        log('DONE_ALREADY'); dist.destroy_process_group(); return
    torch.set_num_threads(4); data = K.Data(cfg)
    log('CFG', json.dumps({k: cfg[k] for k in ('width', 'layers', 'heads', 'embedding', 'batch_size', 'global_batch', 'lr', 'epochs', 'n_adduct_ids', 'seed')}))
    h = stage(data, cfg, out, False, cfg['epochs'])
    res = dict(best_epoch=h['best_epoch'], best_diagnostic_mrr25=h['best'], completed_epochs=len(h['history']))
    if False:   # CV5 (PREREG 11:35): the fold model is the holdout-stage model; no refit
        f = stage(data, cfg, out, True, h['best_epoch']); res['refit_epochs'] = len(f['history'])
    if r == 0:
        res['final_model_training'] = 'CV5 fold model: holdout stage only on the fold work dir; final_model.pt = best_validation_model.pt'; res['cv'] = cfg['cv']
        (out / 'final_model.pt').write_bytes((out / 'best_validation_model.pt').read_bytes())
        (out / 'training_result.json').write_text(json.dumps(res, indent=2))
        (out / 'config.json').write_text(json.dumps(cfg, indent=2)); (out / 'config_used.json').write_text(json.dumps(cfg, indent=2))
        for name in ('model.py', 'features.py', 'inference.py'):
            (out / name).write_bytes((BASE / 'kit_staged' / name).read_bytes())
        (out / 'data_audit.json').write_bytes((BASE / 'work' / 'data_audit.json').read_bytes())
        shas = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(out.iterdir()) if p.is_file() and not p.name.startswith('resume_')}
        (out / 'sha256.json').write_text(json.dumps(shas, indent=2)); log('TB_L_DONE', json.dumps(res))
    dist.barrier(); dist.destroy_process_group()


if __name__ == '__main__':
    main()
