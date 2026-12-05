"""Port E5_specR4 (V23b, LB 0.359) into the V24 mega-stack (Claude, 26-11; AUDIT 'Pre-registration: E5 confirmation on HOLDOUT').
Driver edits (anchored, each asserted once): --e5-r4-dir; R4 loading exactly as casmi_final_v23.py lines 287-298; in the H2e branch the score
0.40 z(PROD) + 0.30 z(E_bal) + 0.30 z(E_spec) becomes 0.40 z(PROD) + 0.20 z(E_bal) + 0.15 z(E_spec) + 0.10 z(R4_bal) + 0.15 z(R4_spec) when R4 is
loaded (V23 lines 402-407). Notebook: E5R4 resolved as in V23b, '--e5-r4-dir' arg, kernel source casmi26-h2g-regularized-ranker.
Without --e5-r4-dir the driver is V24 unchanged. Usage: python build_v24_e5.py [src=<kernel folder>] [slug=<new slug>]
"""
from __future__ import annotations
import ast, hashlib, json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]; EXP = ROOT/'experiments'; BASE = Path(__file__).resolve().parent
arg = dict(x.split('=', 1) for x in sys.argv[1:] if '=' in x)
SRC = Path(arg.get('src', str(EXP/'taxonomy_strategy_20261124/kaggle/casmi26-v24-t2x-a3-fp4')))
SLUG = arg.get('slug', 'casmi26-v24b-e5-t2x-a3-fp4')


def once(t, old, new):
    assert t.count(old) == 1, f'expected exactly one occurrence: {old[:90]!r}'
    return t.replace(old, new)


nb = json.loads((SRC/'notebook.ipynb').read_text()); meta = json.loads((SRC/'kernel-metadata.json').read_text())
lines = ''.join(nb['cells'][1]['source']).splitlines(True)
i = next(k for k, l in enumerate(lines) if l.startswith("(PROJECT/'casmi_final.py').write_text("))
drv = ast.literal_eval(lines[i][len("(PROJECT/'casmi_final.py').write_text("):].rstrip().rstrip(')'))
drv = once(drv, "    ap.add_argument('--h2e-ranker-dir',",
           "    ap.add_argument('--e5-r4-dir', type=Path, default=None, help='H2g R4_extratrees ranker dir for E5_specR4 (0.40 PROD + 0.20 H2e_bal + 0.15 H2e_spec + 0.10 R4_bal + 0.15 R4_spec)')\n"
           "    ap.add_argument('--h2e-ranker-dir',")
drv = once(drv, "        log(stage='h2e_loaded', bal_feats=len(h2b_bal_feats), spec_feats=len(h2b_nc_feats))\n",
           "        log(stage='h2e_loaded', bal_feats=len(h2b_bal_feats), spec_feats=len(h2b_nc_feats))\n"
           "    e5_r4b_models, e5_r4b_feats, e5_r4s_models, e5_r4s_feats = [], [], [], []\n"
           "    if a.e5_r4_dir is not None:   # E5_specR4 (V23b): as casmi_final_v23.py\n"
           "        import lightgbm as lgb\n"
           "        _r4bd = next(q.parent for q in a.e5_r4_dir.rglob('features.json') if q.parent.name == 'R4_extratrees_bal')\n"
           "        _r4sd = next(q.parent for q in a.e5_r4_dir.rglob('features.json') if q.parent.name == 'R4_extratrees_spec')\n"
           "        e5_r4b_feats = json.loads((_r4bd / 'features.json').read_text())\n"
           "        e5_r4s_feats = json.loads((_r4sd / 'features.json').read_text())\n"
           "        e5_r4b_models = [lgb.Booster(model_file=str(p)) for p in sorted(_r4bd.glob('classmixed_ranker_seed*.txt'))]\n"
           "        e5_r4s_models = [lgb.Booster(model_file=str(p)) for p in sorted(_r4sd.glob('classmixed_ranker_seed*.txt'))]\n"
           "        assert len(e5_r4b_models) == 3 and len(e5_r4s_models) == 3, 'expected 3 R4 seed models each'\n"
           "        ranker_mode = 'E5_specR4'\n"
           "        log(stage='e5_r4_loaded', r4b_feats=len(e5_r4b_feats), r4s_feats=len(e5_r4s_feats))\n")
drv = once(drv, "                        score = 0.40 * _zn(rank) + 0.30 * _zn(_rb) + 0.30 * _zn(_rn) + float(cfg.get('w_pop', 0.)) * pop\n",
           "                        if e5_r4b_models and e5_r4s_models:   # E5_specR4 (V23b)\n"
           "                            _xr4b = np.stack([panel[c] for c in e5_r4b_feats], 1).astype(np.float32)\n"
           "                            _xr4s = np.stack([panel[c] for c in e5_r4s_feats], 1).astype(np.float32)\n"
           "                            _r4b = np.mean([mdl.predict(_xr4b) for mdl in e5_r4b_models], axis=0)\n"
           "                            _r4s = np.mean([mdl.predict(_xr4s) for mdl in e5_r4s_models], axis=0)\n"
           "                            score = 0.40 * _zn(rank) + 0.20 * _zn(_rb) + 0.15 * _zn(_rn) + 0.10 * _zn(_r4b) + 0.15 * _zn(_r4s) + float(cfg.get('w_pop', 0.)) * pop\n"
           "                        else:\n"
           "                            score = 0.40 * _zn(rank) + 0.30 * _zn(_rb) + 0.30 * _zn(_rn) + float(cfg.get('w_pop', 0.)) * pop\n")
ast.parse(drv)
lines[i] = f"(PROJECT/'casmi_final.py').write_text({drv!r})\n"; nb['cells'][1]['source'] = lines
OLD_DRV_SHA = hashlib.sha256(ast.literal_eval(''.join(json.loads((SRC/'notebook.ipynb').read_text())['cells'][1]['source']).splitlines(True)[i][len("(PROJECT/'casmi_final.py').write_text("):].rstrip().rstrip(')')).encode()).hexdigest()
NEW_DRV_SHA = hashlib.sha256(drv.encode()).hexdigest()
c5m = ''.join(nb['cells'][5]['source'])
if OLD_DRV_SHA in c5m:   # keep the recorded source manifest honest
    nb['cells'][5]['source'] = c5m.replace(OLD_DRV_SHA, NEW_DRV_SHA).splitlines(True)
print('driver sha', OLD_DRV_SHA[:12], '->', NEW_DRV_SHA[:12], 'manifest updated:', OLD_DRV_SHA in c5m)
c4 = ''.join(nb['cells'][4]['source'])
m4 = re.search(r"source_policy_report = validate_sources\((\[.*?\])", c4)
if 'casmi26-h2g-regularized-ranker' not in m4.group(1):   # the in-notebook policy must cover the added kernel source (submit_own: source_policy_matches_inputs)
    c4 = c4.replace(m4.group(1), m4.group(1)[:-1] + ", 'develuse/casmi26-h2g-regularized-ranker']", 1)
nb['cells'][4]['source'] = c4.splitlines(True)
c3 = ''.join(nb['cells'][3]['source']); c3 = once(c3, "H2E=", "E5R4=next(p.parent for p in INPUT.rglob('h2g_regularized_report.json'))\nH2E=")
nb['cells'][3]['source'] = c3.splitlines(True)
c5 = ''.join(nb['cells'][5]['source']); c5 = once(c5, "'--h2e-ranker-dir',str(H2E),", "'--h2e-ranker-dir',str(H2E),'--e5-r4-dir',str(E5R4),")
nb['cells'][5]['source'] = c5.splitlines(True)
c2 = ''.join(nb['cells'][2]['source']); c2 = re.sub(r"'candidate':'([^']*)'", lambda m: "'candidate':'" + m.group(1) + "+E5'", c2, count=1)
nb['cells'][2]['source'] = c2.splitlines(True)
nb['cells'][0]['source'] = (''.join(nb['cells'][0]['source']).rstrip('\n') + "\n\n**+ E5_specR4** (V23b, public 0.359): 0.40 PROD + 0.20 E_bal + 0.15 E_spec + 0.10 R4_bal + 0.15 R4_spec, "
                            "ported from casmi_final_v23.py by Claude after the pre-registered HOLDOUT confirmation.\n").splitlines(True)
for k, c in enumerate(nb['cells']):
    if c['cell_type'] == 'code' and k != 1:
        compile(''.join(c['source']), f'cell{k}', 'exec')
meta.update(id=f'develuse/{SLUG}', title=SLUG.replace('-', ' '))
if 'develuse/casmi26-h2g-regularized-ranker' not in meta['kernel_sources']:
    meta['kernel_sources'].append('develuse/casmi26-h2g-regularized-ranker')
out = BASE/'kaggle'/SLUG; out.mkdir(parents=True, exist_ok=True)
(out/'notebook.ipynb').write_text(json.dumps(nb, indent=1, ensure_ascii=False)); (out/'kernel-metadata.json').write_text(json.dumps(meta, indent=2))
print(out, hashlib.sha256((out/'notebook.ipynb').read_bytes()).hexdigest())
