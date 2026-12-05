"""Shared resume-checkpoint helper (Claude 30-11): atomic full-state checkpoints so an interrupted
training continues at the next epoch/batch instead of restarting. Stdlib + torch only.

Usage:  st = load_ckpt(path)           -> dict or None (corrupt/missing -> falls back to .prev)
        save_ckpt(path, state_dict)    -> atomic write (tmp + fsync + rename), keeps previous as .prev
"""
import os, torch, random, numpy as np

def save_ckpt(path, state):
    path = str(path); tmp = path + '.tmp'
    with open(tmp, 'wb') as f:
        torch.save(state, f); f.flush(); os.fsync(f.fileno())
    if os.path.exists(path):
        os.replace(path, path + '.prev')
    os.replace(tmp, path)

def load_ckpt(path):
    for p in (str(path), str(path) + '.prev'):
        if os.path.exists(p):
            try:
                return torch.load(p, map_location='cpu', weights_only=False)
            except Exception as e:  # truncated by a kill mid-write -> try the previous one
                print(f'[ckpt] {p} unreadable ({e!r}); trying fallback', flush=True)
    return None

def rng_state():
    return {'py': random.getstate(), 'np': np.random.get_state(), 'torch': torch.get_rng_state(),
            'cuda': torch.cuda.get_rng_state_all() if torch.cuda.is_available() else None}

def set_rng_state(s):
    random.setstate(s['py']); np.random.set_state(s['np']); torch.set_rng_state(s['torch'])
    if s.get('cuda') is not None and torch.cuda.is_available():
        torch.cuda.set_rng_state_all(s['cuda'])
