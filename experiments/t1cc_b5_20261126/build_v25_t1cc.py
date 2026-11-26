"""Build V25 = V24 mega-stack (Gemini, nb 629cf480) + T1-cc B5 (Claude, 26-11; chapter 115 § 6.3). Only to be pushed after the pre-registered
HOLDOUT rule passes; w is the DEV-chosen weight from t1cc_b5_report.json. Without --t1-dir the driver behaves exactly as V24 (T1C is None).
Usage: python build_v25_t1cc.py w=<weight>
"""
from __future__ import annotations
import ast, hashlib, json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]; EXP = ROOT/'experiments'; BASE = Path(__file__).resolve().parent
ARG = dict(x.split('=', 1) for x in sys.argv[1:] if '=' in x)
SRC = Path(ARG.get('src', str(EXP/'taxonomy_strategy_20261124/kaggle/casmi26-v24-t2x-a3-fp4'))); SHA = ARG.get('sha', '629cf480aeeca669')
W = float(next(x.split('=', 1)[1] for x in sys.argv[1:] if x.startswith('w=')))
SLUG = ARG.get('slug', f"casmi26-v25-t1cc-w{str(W).replace('.', 'p')}")
EXTRA = {'t1cc_feature.py': BASE/'t1cc_feature.py', 't1v3_model.py': EXP/'forward_t1v3/t1v3_model.py', 't1_fragments.py': EXP/'forward_t1/t1_fragments.py',
         't1_model.py': EXP/'forward_t1/t1_model.py'}


def once(t, old, new):
    assert t.count(old) == 1, f'expected exactly one occurrence: {old[:80]!r}'
    return t.replace(old, new)


raw = (SRC/'notebook.ipynb').read_bytes(); assert hashlib.sha256(raw).hexdigest().startswith(SHA), 'V24 source changed'
nb = json.loads(raw); meta = json.loads((SRC/'kernel-metadata.json').read_text())
c1 = ''.join(nb['cells'][1]['source']); lines = c1.splitlines(True)
i = next(k for k, l in enumerate(lines) if l.startswith("(PROJECT/'casmi_final.py').write_text("))
drv = ast.literal_eval(lines[i][len("(PROJECT/'casmi_final.py').write_text("):].rstrip().rstrip(')'))
drv = once(drv, "    ap.add_argument('--r1-theta',",
           "    ap.add_argument('--t1-dir', type=Path, default=None); ap.add_argument('--t1-train', type=Path, default=None); ap.add_argument('--t1-w', type=float, default=0.1)\n"
           "    ap.add_argument('--t1-k', type=int, default=50); ap.add_argument('--t1-pool', type=int, default=4)   # T1-cc B5 (chapter 115 § 6.3); off unless --t1-dir\n"
           "    ap.add_argument('--r1-theta',")
drv = once(drv, "    probs = fp_probabilities(",
           "    T1C = None\n    if a.t1_dir is not None:   # T1-cc B5: forward-model score on the top-K FPNet candidates\n"
           "        from t1cc_feature import T1CC\n        T1C = T1CC(a.t1_dir, a.t1_train, k=a.t1_k, pool=a.t1_pool, w=a.t1_w); log(stage='t1cc_loaded', k=a.t1_k, pool=a.t1_pool, w=a.t1_w, formulas=len(T1C.by_form))\n"
           "    probs = fp_probabilities(")
drv = once(drv, "                nexp.append(int(isexp.sum()))\n",
           "                if T1C is not None:\n                    score = T1C.adjust(score, records, spectra, panel.get('fp_ens', panel.get('fp_mlp')))\n"
           "                nexp.append(int(isexp.sum()))\n")
drv = once(drv, "    tmp.replace(a.out/'submission.csv')\n", "    tmp.replace(a.out/'submission.csv')\n    if T1C is not None:\n        log(stage='t1cc_stats', **T1C.stats)\n")
ast.parse(drv)
lines[i] = f"(PROJECT/'casmi_final.py').write_text({drv!r})\n"
lines[i+1:i+1] = [f"(PROJECT/{n!r}).write_text({p.read_text()!r})\n" for n, p in EXTRA.items()]
nb['cells'][1]['source'] = lines
c2 = ''.join(nb['cells'][2]['source']); c2 = re.sub(r"'candidate':'([^']*)'", lambda m: "'candidate':'" + m.group(1) + f"+T1cc-w{W:g}'", c2, count=1)
nb['cells'][2]['source'] = c2.splitlines(True)
c3 = ''.join(nb['cells'][3]['source'])
c3 = once(c3, "FPNET_V5T=", "T1D=next(p.parent for p in INPUT.rglob('t1v3_fold0.pt')); T1TRAIN=next(INPUT.rglob('train.parquet'))\nFPNET_V5T=")
nb['cells'][3]['source'] = c3.splitlines(True)
c5 = ''.join(nb['cells'][5]['source'])
c5 = once(c5, "'--fpnet-extra',str(FPNET_V5T),", f"'--fpnet-extra',str(FPNET_V5T),'--t1-dir',str(T1D),'--t1-train',str(T1TRAIN),'--t1-w','{W}',")
nb['cells'][5]['source'] = c5.splitlines(True)
nb['cells'][0]['source'] = (f"# CASMI26 V25: V24 mega-stack + T1-cc B5 (w = {W:g})\n\nV24 (nb 629cf480, Gemini) plus the T1-v3 chance-corrected forward score on the top-50 FPNet "
                            "candidates (chapter 115 § 6.3). Built by Claude; only pushed after the pre-registered HOLDOUT rule passes.\n").splitlines(True)
for k, c in enumerate(nb['cells']):
    if c['cell_type'] == 'code' and k != 1:
        compile(''.join(c['source']), f'cell{k}', 'exec')
meta.update(id=f'develuse/{SLUG}', title=SLUG.replace('-', ' '))
meta['kernel_sources'] = meta['kernel_sources'] + ['develuse/casmi26-t1v3-train']
assert not meta['enable_internet']
out = BASE/'kaggle'/SLUG; out.mkdir(parents=True, exist_ok=True)
(out/'notebook.ipynb').write_text(json.dumps(nb, indent=1, ensure_ascii=False)); (out/'kernel-metadata.json').write_text(json.dumps(meta, indent=2))
print(out, hashlib.sha256((out/'notebook.ipynb').read_bytes()).hexdigest())
