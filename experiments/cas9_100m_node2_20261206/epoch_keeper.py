#!/usr/bin/env python3
"""Keep every epoch of a CAS9 run (Claude, 06-12; PREREGISTRATION.md). cas9_pilot_ddp.py overwrites WORK/resume_bienc.pt after each
epoch (atomic write via ckpt_resume.save_ckpt). This watcher copies the model weights of each new epoch to OUT/epoch_XX.pt (fp32) and
writes the per-epoch history (clip loss, train/dev_sel MRR@25, gap %) to OUT/epochs.json. Read-only on the training files.
Usage: python3 epoch_keeper.py WORK OUT DONE_FLAG"""
import json, sys, time
from pathlib import Path
import torch
work, out, done = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]); out.mkdir(parents=True, exist_ok=True)
ck, seen = work/'resume_bienc.pt', None
while True:
    if ck.exists() and ck.stat().st_mtime != seen:
        time.sleep(30)   # let the atomic rename settle
        seen = ck.stat().st_mtime
        try:
            c = torch.load(ck, map_location='cpu', weights_only=False)   # own checkpoint (optimizer + rng state inside)
        except Exception as e:
            print(f'load retry: {e}', flush=True); seen = None; time.sleep(60); continue
        ep = int(c['ep']); f = out/f'epoch_{ep:02d}.pt'
        if not f.exists():
            torch.save({k: v.detach().float().cpu() for k, v in c['model'].items()}, f.with_suffix('.tmp')); f.with_suffix('.tmp').rename(f)
        (out/'epochs.json').write_text(json.dumps({'epochs': c['epochs'], 'hist': c.get('hist', [])}, indent=1))
        print(json.dumps({'kept': f.name, **(c.get('hist') or [{}])[-1]}), flush=True)
    if done.exists():
        break
    time.sleep(120)
