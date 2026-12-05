"""S1b on all 400 visible molecules (Claude, 27-11): the parity run required by the S1 adoption rule (AUDIT aac7a93).
Base: the V0 rerun simulation (casmi26-v0-rerunsim-v24e-cpu, nb 4747cd7d = V24e with FULL_LIMIT_COMMIT=0, no profiler).
The only change is the S1b source patches from build_s1.patch_sources: pc_window predicate pushdown and pooled official_key.
Gate: submission.csv sha256 equals V0's af98df1d..., with degraded 0 and 400 molecules. It also measures the run time
against V0's 11,824 s. CPU, measurement only, never submitted. Usage: python build_s1_400.py"""
from __future__ import annotations
import hashlib, json
from pathlib import Path
from build_s1 import patch_sources

BASE = Path(__file__).resolve().parent; ROOT = BASE.parents[1]
SRC = ROOT/'experiments/t1cc_b5_20261126/kaggle/casmi26-v0-rerunsim-v24e-cpu'
raw = (SRC/'notebook.ipynb').read_bytes(); assert hashlib.sha256(raw).hexdigest().startswith('4747cd7d'), 'V0 source changed'
SLUG = 'casmi26-s1b-400-parity-cpu'
nb = json.loads(raw); meta = json.loads((SRC/'kernel-metadata.json').read_text())
new_sha = patch_sources(nb, True, ''.join(json.loads(raw)['cells'][1]['source']))
nb['cells'][0]['source'] = (''.join(nb['cells'][0]['source']).rstrip('\n') +
    '\n\n**S1b 400/400 parity (Claude, 27-11; measurement only, never submitted).** V0 plus pc_window predicate pushdown and '
    'official_key in the existing pool. submission.csv must equal V0 (af98df1d) byte for byte.\n').splitlines(True)
for k, c in enumerate(nb['cells']):
    if c['cell_type'] == 'code' and k != 1:
        compile(''.join(c['source']), f'cell{k}', 'exec')
meta.update(id=f'develuse/{SLUG}', title=SLUG.replace('-', ' '), enable_gpu=False)
out = BASE/'kaggle'/SLUG; out.mkdir(parents=True, exist_ok=True)
(out/'notebook.ipynb').write_text(json.dumps(nb, indent=1, ensure_ascii=False)); (out/'kernel-metadata.json').write_text(json.dumps(meta, indent=2))
print(SLUG, hashlib.sha256((out/'notebook.ipynb').read_bytes()).hexdigest()[:16], {f: hashlib.sha256(t.encode()).hexdigest()[:8] for f, t in new_sha.items()})
