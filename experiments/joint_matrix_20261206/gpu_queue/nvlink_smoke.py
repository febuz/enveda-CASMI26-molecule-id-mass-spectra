"""Two-GPU NVLink smoke test for node2 (Claude, 7 December 2026; owner: "de gradiëntpariteit en een korte smoke-run opnieuw
draaien, nu beide kaarten gezond zijn"; "elke tweekaartsrun starten via source nvlink_env.sh && torchrun").

Checks, in one torchrun with 2 ranks (rank 0 = A6000, rank 1 = A5000):
1. each rank is pinned to its GPU's NUMA socket (NUMA_CPUS_RANK0/1 from nvlink_env.sh);
2. NCCL all_reduce of 256 MiB fp32, 20 timed rounds: bus bandwidth must be >= MIN_BUSBW GB/s (PCIe/SHM fallback is far
   below that), and the result must be exact;
3. 50 DDP steps of a small MLP: after training, the parameters of both ranks must be bitwise identical.
NCCL_DEBUG=INFO in the launcher shows the transport ("via P2P/..."); the launcher greps it.
Usage: source nvlink_env.sh && torchrun --nproc_per_node=2 nvlink_smoke.py OUT_JSON
"""
import json, os, sys, time

import torch
import torch.distributed as dist

MIN_BUSBW = 15.0
r = int(os.environ['LOCAL_RANK']); W = int(os.environ['WORLD_SIZE'])
cpus = os.environ.get(f'NUMA_CPUS_RANK{r}')
if cpus:
    s = set()
    for part in cpus.split(','):
        a, _, b = part.partition('-'); s.update(range(int(a), int(b or a) + 1))
    os.sched_setaffinity(0, s)
torch.cuda.set_device(r); dev = torch.device('cuda', r)
dist.init_process_group('nccl', device_id=dev)
res = {'rank': r, 'gpu': torch.cuda.get_device_name(r), 'cpus': len(os.sched_getaffinity(0))}

n = 64 * 1024 * 1024   # 256 MiB fp32
x = torch.full((n,), float(r + 1), device=dev)
dist.all_reduce(x); torch.cuda.synchronize()
exact = bool((x == sum(range(1, W + 1))).all())
for _ in range(3):
    dist.all_reduce(x)
torch.cuda.synchronize(); t = time.perf_counter()
for _ in range(20):
    dist.all_reduce(x)
torch.cuda.synchronize(); dt = (time.perf_counter() - t) / 20
algbw = n * 4 / dt / 1e9; busbw = algbw * 2 * (W - 1) / W
res.update(allreduce_exact=exact, allreduce_ms=round(dt * 1e3, 2), algbw_gbs=round(algbw, 1), busbw_gbs=round(busbw, 1))

torch.manual_seed(0)
model = torch.nn.Sequential(torch.nn.Linear(512, 2048), torch.nn.GELU(), torch.nn.Linear(2048, 512)).to(dev)
ddp = torch.nn.parallel.DistributedDataParallel(model, device_ids=[r])
opt = torch.optim.AdamW(ddp.parameters(), lr=1e-3)
g = torch.Generator(device=dev).manual_seed(100 + r)   # different data per rank
t = time.perf_counter()
for _ in range(50):
    xb = torch.randn(256, 512, device=dev, generator=g)
    loss = (ddp(xb) - xb).square().mean(); opt.zero_grad(); loss.backward(); opt.step()
torch.cuda.synchronize()
flat = torch.cat([p.detach().reshape(-1) for p in model.parameters()])
other = flat.clone(); dist.broadcast(other, src=0)
res.update(ddp_steps=50, ddp_seconds=round(time.perf_counter() - t, 2), ddp_params_identical=bool(torch.equal(flat, other)),
           ddp_final_loss=round(float(loss), 5))

out = [None] * W; dist.all_gather_object(out, res)
if r == 0:
    ok = all(o['allreduce_exact'] and o['ddp_params_identical'] for o in out) and out[0]['busbw_gbs'] >= MIN_BUSBW
    rep = {'what': 'nvlink smoke', 'utc': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), 'min_busbw_gbs': MIN_BUSBW,
           'nccl_p2p_level': os.environ.get('NCCL_P2P_LEVEL'), 'torch': torch.__version__, 'nccl': '.'.join(map(str, torch.cuda.nccl.version())),
           'ranks': out, 'pass': ok}
    open(sys.argv[1], 'w').write(json.dumps(rep, indent=1)); print('SMOKE', json.dumps(rep), flush=True)
dist.destroy_process_group()
sys.exit(0)
