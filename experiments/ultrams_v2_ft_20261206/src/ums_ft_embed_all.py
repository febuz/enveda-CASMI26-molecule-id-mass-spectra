"""Re-embed every train row with the selected fine-tuned UltraMS (v2), row-aligned, in v1's table format (Claude 06-12;
../PREREGISTRATION.md): fp32 model + TF32 matmul (as v1), stored fp16, file names E_0_1480000.npy / E_1480000_2539608.npy and OK_*
so ums_pool_test.py reads it via UMS_EMB_DIR. Inputs: pre-tokenised peaks (ums_tok_all.py). The fine-tuned tensors are overlaid
onto the byte-identical model.pt with an exact key/shape check.
Usage: CUDA_VISIBLE_DEVICES=g python ums_ft_embed_all.py FT_CKPT OUTDIR"""
import json, os, sys, time
from pathlib import Path
import numpy as np, torch
W = Path('/media/knight2/claude-data/knight1/casmi26_ultrams'); sys.path[:0] = [str(W / 'src')]
import ums_load as U
torch.backends.cuda.matmul.allow_tf32 = True; torch.backends.cudnn.allow_tf32 = True
ck, out = Path(sys.argv[1]), Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)


def overlay(ums, top):
    sd = dict(ums.named_parameters()); assert set(top) <= set(sd), sorted(set(top) - set(sd))[:3]
    with torch.no_grad():
        for n, v in top.items():
            assert sd[n].shape == v.shape, n
            sd[n].copy_(v.to(sd[n].device, sd[n].dtype))
    return len(top)


ums = U.load('cuda'); n_ov = overlay(ums, torch.load(ck, map_location='cpu', weights_only=True)['backbone_top']); ums.eval()
TOK = W / 'tok'; P = np.load(TOK / 'P.npy', mmap_mode='r'); NPK = np.load(TOK / 'NPK.npy'); PREC = np.load(TOK / 'PREC.npy'); N = len(NPK)
t0 = time.time()
# Resume (owner 06-12: never lose more than an hour of GPU work): PROG_{lo}_{hi}.json holds the next batch start, written
# after an explicit memmap flush every 200 batches (~5 min); a finished part (OK_*.npy present) is skipped.
for lo, hi in ((0, 1480000), (1480000, N)):
    if (out / f'OK_{lo}_{hi}.npy').exists():
        print(json.dumps({'part': lo, 'skip': 'complete'}), flush=True); continue
    prog = out / f'PROG_{lo}_{hi}.json'; s0 = json.load(open(prog))['next'] if prog.exists() else 0
    E = np.lib.format.open_memmap(out / f'E_{lo}_{hi}.npy', 'r+' if s0 else 'w+', np.float16, (hi - lo, 1024)); OK = NPK[lo:hi] > 0
    idx = np.flatnonzero(OK) + lo
    if s0:
        print(json.dumps({'part': lo, 'resumed_at': s0}), flush=True)
    with torch.inference_mode():
        for s in range(s0, len(idx), 1024):
            ii = idx[s:s + 1024]; n = int(NPK[ii].max())
            pk = torch.from_numpy(np.ascontiguousarray(P[ii, :n])).cuda(); npk = torch.from_numpy(NPK[ii].astype(np.int64)).cuda()
            am = (torch.arange(n, device='cuda')[None, :] < npk[:, None]).long()
            E[ii - lo] = ums(pk, am, torch.from_numpy(PREC[ii]).cuda()).float().cpu().numpy().astype(np.float16)
            if (s // 1024) % 200 == 199:
                E.flush(); json.dump({'next': int(s + 1024)}, open(str(prog) + '.tmp', 'w')); os.replace(str(prog) + '.tmp', prog)
                print(json.dumps({'part': lo, 'done': int(s + 1024), 'of': int(len(idx)), 's': round(time.time() - t0)}), flush=True)
    E.flush(); np.save(out / f'OK_{lo}_{hi}.npy', OK)
json.dump({'ft_ckpt': str(ck), 'ft_sha256': U.sha256(ck), 'overlaid_tensors': n_ov, 'rows': int(N), 'ok': int((NPK > 0).sum()),
           'seconds': round(time.time() - t0), 'ultrams_sha256': U.SHA}, open(out / 'DONE.json', 'w'))
