"""Weight-space average of CAS9 state dicts (Claude 2-12). Usage: make_soup.py OUT.pt ckpt1:w1 ckpt2:w2 ...  (weights are normalised). All float tensors, no BatchNorm buffers (checked)."""
import sys, torch
out = sys.argv[1]; parts = [(a.rsplit(':', 1)[0], float(a.rsplit(':', 1)[1])) for a in sys.argv[2:]]
tot = sum(w for _, w in parts); acc = None
for p, w in parts:
    sd = torch.load(p, map_location='cpu', weights_only=True)
    if acc is None:
        acc = {k: v.double() * (w / tot) for k, v in sd.items()}; keys = set(sd)
    else:
        assert set(sd) == keys, f'key mismatch in {p}'
        for k, v in sd.items():
            assert v.shape == acc[k].shape, (p, k)
            acc[k] += v.double() * (w / tot)
ref = torch.load(parts[0][0], map_location='cpu', weights_only=True)
torch.save({k: acc[k].to(ref[k].dtype) for k in acc}, out); print('wrote', out, [(p.split('/')[-3], round(w / tot, 3)) for p, w in parts])
