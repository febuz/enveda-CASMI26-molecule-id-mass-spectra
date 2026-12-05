"""DreaMS-B parity test and batch benchmark on both node2 GPUs (Claude, 28-11). No pandas; Polars/PyArrow data.
1. Parity: the vendored encoder (SDPA + s_i-s_j bias + padded-row rule) against the original DreaMS maths (explicit 4-D
   Graphormer tensor, einsum, masked_fill on query rows) on 256 real train spectra, fp32, eval mode. Reports the max abs
   difference and cosine of the precursor embedding.
2. Sanity: cosine of embeddings of two spectra of the same identity against random pairs (AUROC).
3. Throughput per GPU (A6000 = cuda:0, A5000 = cuda:1) of a training step: bf16 autocast, layers 0-3 frozen, head
   1024->4096 BCE, AdamW. Batch sizes 256/512/1024; also the original attention path at bs 256, and short buckets (N=33).
4. PCIe transfer cuda:0 -> cuda:1 for 38M bf16 parameters (DDP all-reduce estimate).
Output: /mnt/pmem0/casmi26/runs/dreams_b/bench.json"""
from __future__ import annotations
import json, sys, time
from pathlib import Path
import numpy as np
import polars as pl
import torch
import torch.nn.functional as F
sys.path.insert(0, str(Path(__file__).resolve().parent))
import dreams_b_core as C
assert 'pandas' not in sys.modules
OUT = Path('/mnt/pmem0/casmi26/runs/dreams_b'); OUT.mkdir(parents=True, exist_ok=True)
STATE = Path('/mnt/pmem0/casmi26/data/dreams/dreams_backbone_state.pt'); TRAIN = Path('/home/knight2/casmi26/data/train.parquet')


def prep(mz, it, prec, n=C.N_PEAKS, floor=0.):
    mz = np.asarray(mz if mz is not None else [], np.float64); it = np.asarray(it if it is not None else [], np.float64)
    ok = np.isfinite(mz) & np.isfinite(it) & (mz > 0) & (it > 0); mz, it = mz[ok], it[ok]
    out = np.zeros((n+1, 2), np.float32); out[0] = [prec, C.PREC_INTENS]
    if len(it):
        it = it/it.max(); keep = it >= floor; mz, it = mz[keep], it[keep]
        if len(it) > n:
            ix = np.argsort(it)[-n:]; mz, it = mz[ix], it[ix]
        o = np.argsort(mz); out[1:len(mz)+1, 0] = mz[o]; out[1:len(mz)+1, 1] = it[o]/it.max()
    return out


def main():
    rep = {}; torch.manual_seed(0)
    df = pl.scan_parquet(TRAIN).select('inchikey14', 'precursor_mz', 'ms2_mzs', 'ms2_normalized_intensities').head(400000).collect()
    g = df.group_by('inchikey14').agg(pl.len().alias('n'), pl.col('precursor_mz'), pl.col('ms2_mzs'), pl.col('ms2_normalized_intensities')).filter(pl.col('n') >= 2).head(256)
    A = np.stack([prep(m[0], i[0], p[0]) for m, i, p in zip(g['ms2_mzs'], g['ms2_normalized_intensities'], g['precursor_mz'])])
    Bp = np.stack([prep(m[1], i[1], p[1]) for m, i, p in zip(g['ms2_mzs'], g['ms2_normalized_intensities'], g['precursor_mz'])])
    state = torch.load(STATE, map_location='cpu', weights_only=True)
    m = C.DreaMSBackbone(n_frozen=0); m.load_backbone(state); m.eval().to('cuda:0')
    x0 = torch.from_numpy(A).to('cuda:0')
    with torch.no_grad():
        ours = m(x0)
        enc = m.transformer_encoder; pad = x0[:, :, 0] == 0
        f = m.ff_fourier(m.fourier_enc(x0[..., [0]])); x = torch.cat([m.ff_peak(x0/torch.tensor([C.MAX_MZ, 1.], device='cuda:0')), f], -1)
        for i in range(enc.n):
            x = C.reference_layer_original(enc, i, x, pad, f)
        ref = enc.scales[-1](x)[:, 0]
        d = (ours-ref).abs().max().item(); cs = F.cosine_similarity(ours, ref).min().item()
        rep['parity'] = {'max_abs_diff': d, 'min_cosine': cs, 'pass': bool(cs > 0.99999)}
        eb = m(torch.from_numpy(Bp).to('cuda:0')); ea = F.normalize(ours, dim=-1); eb = F.normalize(eb, dim=-1)
        same = (ea*eb).sum(-1).cpu().numpy(); rnd = (ea*eb.roll(1, 0)).sum(-1).cpu().numpy()
        auc = float((same[:, None] > rnd[None, :]).mean())
        rep['sanity_same_identity_vs_random'] = {'mean_cos_same': float(same.mean()), 'mean_cos_random': float(rnd.mean()), 'auroc': auc}
    print(json.dumps(rep), flush=True); del m; torch.cuda.empty_cache()
    big = np.concatenate([A, Bp]*8)   # 4096 real spectra for throughput
    bench = {}
    for dev in ('cuda:0', 'cuda:1'):
        name = torch.cuda.get_device_name(int(dev[-1])); res = {}
        net = C.DreaMSBackbone(n_frozen=4); net.load_backbone(state); net.train().to(dev)
        head = torch.nn.Sequential(torch.nn.Linear(1024, 2048), torch.nn.GELU(), torch.nn.Linear(2048, 4096)).to(dev)
        params = [p for p in net.parameters() if p.requires_grad]+list(head.parameters())
        rep['trainable_params'] = int(sum(p.numel() for p in params))
        opt = torch.optim.AdamW(params, lr=1e-5)
        for bs, ntok, label in [(256, 61, 'sdpa_bs256'), (512, 61, 'sdpa_bs512'), (1024, 61, 'sdpa_bs1024'), (1024, 33, 'sdpa_bs1024_N33')]:
            X = torch.from_numpy(big[:bs, :ntok]).to(dev); Y = (torch.rand(bs, 4096, device=dev) < .01).float()
            try:
                torch.cuda.reset_peak_memory_stats(dev)
                for it in range(13):
                    if it == 3:
                        torch.cuda.synchronize(dev); t0 = time.perf_counter()
                    with torch.autocast('cuda', dtype=torch.bfloat16):
                        loss = F.binary_cross_entropy_with_logits(head(net(X)).float(), Y)
                    opt.zero_grad(set_to_none=True); loss.backward(); opt.step()
                torch.cuda.synchronize(dev); dt = (time.perf_counter()-t0)/10
                res[label] = {'spectra_per_s': round(bs/dt, 1), 'step_ms': round(dt*1000, 1), 'peak_mem_GB': round(torch.cuda.max_memory_allocated(dev)/1e9, 2)}
            except torch.cuda.OutOfMemoryError:
                res[label] = 'OOM'; torch.cuda.empty_cache()
            print(dev, label, res[label], flush=True)
        # the original attention path (einsum + explicit 4-D Graphormer tensor) at bs 256 for the speed-up factor
        X = torch.from_numpy(big[:256]).to(dev); Y = (torch.rand(256, 4096, device=dev) < .01).float()
        try:
            torch.cuda.reset_peak_memory_stats(dev)
            for it in range(8):
                if it == 3:
                    torch.cuda.synchronize(dev); t0 = time.perf_counter()
                with torch.autocast('cuda', dtype=torch.bfloat16):
                    with torch.no_grad():
                        pad = X[:, :, 0] == 0; f = net.ff_fourier(net.fourier_enc(X[..., [0]])); x = torch.cat([net.ff_peak(X/torch.tensor([C.MAX_MZ, 1.], device=dev)), f], -1)
                        for i in range(4):
                            x = C.reference_layer_original(net.transformer_encoder, i, x, pad, f)
                    for i in range(4, 7):
                        x = C.reference_layer_original(net.transformer_encoder, i, x, pad, f)
                    loss = F.binary_cross_entropy_with_logits(head(net.transformer_encoder.scales[-1](x)[:, 0]).float(), Y)
                opt.zero_grad(set_to_none=True); loss.backward(); opt.step()
            torch.cuda.synchronize(dev); dt = (time.perf_counter()-t0)/5
            res['original_path_bs256'] = {'spectra_per_s': round(256/dt, 1), 'step_ms': round(dt*1000, 1), 'peak_mem_GB': round(torch.cuda.max_memory_allocated(dev)/1e9, 2)}
        except torch.cuda.OutOfMemoryError:
            res['original_path_bs256'] = 'OOM'
        print(dev, 'original', res['original_path_bs256'], flush=True)
        bench[f'{dev} {name}'] = res; del net, head, opt; torch.cuda.empty_cache()
    rep['throughput'] = bench
    t = torch.randn(int(rep['trainable_params']), dtype=torch.bfloat16, device='cuda:0'); torch.cuda.synchronize()
    t0 = time.perf_counter()
    for _ in range(5):
        u = t.to('cuda:1'); torch.cuda.synchronize('cuda:1')
    dt = (time.perf_counter()-t0)/5; rep['pcie_copy_trainable_bf16'] = {'MB': round(t.numel()*2/1e6, 1), 'ms': round(dt*1000, 2), 'GB_per_s': round(t.numel()*2/dt/1e9, 2),
                                                                       'p2p_access': bool(torch.cuda.can_device_access_peer(0, 1))}
    (OUT/'bench.json').write_text(json.dumps(rep, indent=1)); print(json.dumps(rep, indent=1))


if __name__ == '__main__':
    main()
