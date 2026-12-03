"""Trajectory (checkpoint) averaging of the GROK per-epoch EMA weights (Claude 2-12). Same idea as make_soup.py (float64 state-dict average,
identical key set, original dtype restored), but over a contiguous epoch range with equal weights.
Usage: trajectory_average.py START END [--dir WORK_OUT] [--out DIR]   -> DIR/TRAJ_<START>_<END>.pt  (epochs START..END inclusive, files cas9_ep<k>_ema.pt)"""
import argparse, sys
from pathlib import Path
import torch

ap = argparse.ArgumentParser(); ap.add_argument('start', type=int); ap.add_argument('end', type=int)
ap.add_argument('--dir', default='/home/knight2/casmi26/runs/cas9_30M_abl_GROK/out'); ap.add_argument('--out', default='/media/knight2/eds1/casmi26_runs/soups')
a = ap.parse_args()
files = [Path(a.dir) / f'cas9_ep{k}_ema.pt' for k in range(a.start, a.end + 1)]
missing = [str(f) for f in files if not f.exists()]
if missing:
    sys.exit(f'missing epoch files: {missing}')
acc, keys, ref = None, None, None
for f in files:
    sd = torch.load(f, map_location='cpu', weights_only=True)
    if acc is None:
        keys = set(sd); ref = {k: v.dtype for k, v in sd.items()}; acc = {k: v.double() / len(files) for k, v in sd.items()}
    else:
        assert set(sd) == keys, f'key mismatch in {f}'
        for k, v in sd.items():
            assert v.shape == acc[k].shape, (f, k)
            acc[k] += v.double() / len(files)
Path(a.out).mkdir(parents=True, exist_ok=True)
out = Path(a.out) / f'TRAJ_{a.start}_{a.end}.pt'
torch.save({k: acc[k].to(ref[k]) for k in acc}, out); print('wrote', out, f'mean of {len(files)} epochs ({a.start}..{a.end})')
