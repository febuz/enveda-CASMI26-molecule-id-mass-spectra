"""V24e variants (Claude, 26-11 22:30 UTC; AUDIT 'Pre-registration: V0 rerun simulation and V24e-GPU').
  casmi26-v0-rerunsim-v24e-cpu : V24e with FULL_LIMIT_COMMIT=0 -> the commit run takes the full path for all 400 visible test molecules, exactly
                                 like a competition rerun (budget 27,000 s, then tail fallback). Measurement only, never submitted.
  casmi26-v24e-gpu             : V24e with GPU=True and enable_gpu=true (driver unchanged; --gpu moves FPNet and library scoring to the GPU).
Source: V24e nb d16dd51f. Usage: python build_v24e_variants.py"""
from __future__ import annotations
import hashlib, json
from pathlib import Path

BASE = Path(__file__).resolve().parent; SRC = BASE/'kaggle/casmi26-v24e-h2h-e5-megastack'
raw = (SRC/'notebook.ipynb').read_bytes(); assert hashlib.sha256(raw).hexdigest().startswith('d16dd51f'), 'V24e source changed'
VARIANTS = {
    'casmi26-v0-rerunsim-v24e-cpu': ('GPU=False;FULL_LIMIT_COMMIT=0', False,
        '**V0 rerun simulation (Claude, 26-11, measurement only, never submitted):** FULL_LIMIT_COMMIT=0, so all 400 visible test molecules take the full path within the 27,000 s budget, as in a competition rerun. The done report gives the number of molecules that fall back to the library-only path on a CPU notebook.'),
    'casmi26-v24e-gpu': ('GPU=True;FULL_LIMIT_COMMIT=24', True,
        '**V24e-GPU (Claude, 26-11):** identical to V24e except GPU=True and the GPU accelerator. Paired probe against V24e-CPU: measures the effect of the GPU notebook on the public LB (owner thesis 26-11: CPU reruns lose score).'),
}
for slug, (line, gpu, note) in VARIANTS.items():
    nb = json.loads(raw); meta = json.loads((SRC/'kernel-metadata.json').read_text())
    c2 = ''.join(nb['cells'][2]['source']); assert c2.count('GPU=False;FULL_LIMIT_COMMIT=24') == 1
    nb['cells'][2]['source'] = c2.replace('GPU=False;FULL_LIMIT_COMMIT=24', line).splitlines(True)
    nb['cells'][0]['source'] = (''.join(nb['cells'][0]['source']).rstrip('\n') + '\n\n' + note + '\n').splitlines(True)
    for k, c in enumerate(nb['cells']):
        if c['cell_type'] == 'code' and k != 1:
            compile(''.join(c['source']), f'cell{k}', 'exec')
    meta.update(id=f'develuse/{slug}', title=slug.replace('-', ' '), enable_gpu=gpu)
    out = BASE/'kaggle'/slug; out.mkdir(parents=True, exist_ok=True)
    (out/'notebook.ipynb').write_text(json.dumps(nb, indent=1, ensure_ascii=False)); (out/'kernel-metadata.json').write_text(json.dumps(meta, indent=2))
    print(slug, hashlib.sha256((out/'notebook.ipynb').read_bytes()).hexdigest()[:16], 'gpu' if gpu else 'cpu')
