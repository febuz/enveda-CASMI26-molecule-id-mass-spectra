"""Gradient parity of the CAS9 data-parallel rule (toy, CPU, gloo): 1 process on the full batch == 2 ranks on uneven shards.
Rule: spectrum embeddings are all_gather'ed WITH grad (torch.distributed.nn), the molecule tower + CLIP loss are computed on the global batch by every rank
and scaled by 1/W; shard-local terms (jepa, fp) are summed locally and divided by the GLOBAL batch size; then all_reduce(SUM) of the grads, no division."""
import os, sys, torch, torch.nn as nn, torch.nn.functional as F, torch.distributed as dist, torch.multiprocessing as mp
import torch.distributed.nn.functional as DF
B, D = 20, 6; SPLIT = (12, 8)

def gather_rows(z, sizes):
    """all_gather with grad for UNEVEN shards (NCCL/gloo need equal sizes): pad to the max, gather, cut the pad rows off again."""
    mx = max(sizes); pad = torch.cat([z, z.new_zeros(mx - z.shape[0], z.shape[1])], 0) if z.shape[0] < mx else z
    return torch.cat([g[:n] for g, n in zip(DF.all_gather(pad.contiguous()), sizes)], 0)

def build():
    torch.manual_seed(0)
    return nn.ModuleDict(dict(spec=nn.Linear(8, D), mol=nn.Linear(5, D), jepa=nn.Linear(D, D), fp=nn.Linear(D, 3))), nn.Parameter(torch.tensor(2.0))

def data():
    g = torch.Generator().manual_seed(1)
    x = torch.randn(B, 8, generator=g); mols = torch.randn(7, 5, generator=g); t = torch.randint(0, 7, (B,), generator=g); fp = (torch.rand(B, 3, generator=g) > .5).float()
    return x, mols, t, fp

def loss_full(m, ls):
    x, mols, t, fp = data(); u, inv = torch.unique(t, return_inverse=True)
    zs = F.normalize(m['spec'](x), dim=-1); zmu = F.normalize(m['mol'](mols[u]), dim=-1); zm = zmu[inv]
    clip = F.cross_entropy(ls.exp() * zs @ zmu.T, inv)
    jep = (1 - (F.normalize(m['jepa'](zm), dim=-1) * zs.detach()).sum(-1)).mean(); fpl = F.binary_cross_entropy_with_logits(m['fp'](zs), fp)
    return clip + .3 * jep + .5 * fpl

def loss_rank(m, ls, r, W):
    x, mols, t, fp = data(); lo = sum(SPLIT[:r]); hi = lo + SPLIT[r]; sl = slice(lo, hi); u, inv = torch.unique(t, return_inverse=True)   # dedup on the GLOBAL batch
    zs_loc = F.normalize(m['spec'](x[sl]), dim=-1)
    zs = gather_rows(zs_loc, SPLIT)                      # differentiable gather, rank order == shard order
    zmu = F.normalize(m['mol'](mols[u]), dim=-1); zm = zmu[inv]
    clip = F.cross_entropy(ls.exp() * zs @ zmu.T, inv)                         # identical on every rank
    n = hi - lo
    jep = (1 - (F.normalize(m['jepa'](zm[sl]), dim=-1) * zs_loc.detach()).sum(-1)).mean() * n / B
    fpl = F.binary_cross_entropy_with_logits(m['fp'](zs_loc), fp[sl]) * n / B
    return clip / W + .3 * jep + .5 * fpl

def worker(r, W, q):
    os.environ.update(MASTER_ADDR='127.0.0.1', MASTER_PORT='29533'); dist.init_process_group('gloo', rank=r, world_size=W)
    try:
        _run(r, W, q)
    except Exception:
        import traceback; traceback.print_exc(); q.put(None)
    dist.destroy_process_group()

def _run(r, W, q):
    m, ls = build(); ps = list(m.parameters()) + [ls]
    loss_rank(m, ls, r, W).backward()
    for p in ps:
        dist.all_reduce(p.grad, op=dist.ReduceOp.SUM)
    if r == 0:
        q.put([p.grad.detach().numpy().copy() for p in ps])

if __name__ == '__main__':
    m, ls = build(); ps = list(m.parameters()) + [ls]; loss_full(m, ls).backward(); ref = [p.grad.clone() for p in ps]
    q = mp.get_context('spawn').Queue(); procs = [mp.get_context('spawn').Process(target=worker, args=(r, 2, q)) for r in range(2)]
    [p.start() for p in procs]; got = q.get(timeout=90); assert got is not None, 'worker failed'; [p.join() for p in procs]
    err = max(float(abs(a.numpy() - b).max()) for a, b in zip(ref, got)); print('max abs grad diff 1-proc vs 2-rank:', err)
    sys.exit(0 if err < 1e-5 else 1)
