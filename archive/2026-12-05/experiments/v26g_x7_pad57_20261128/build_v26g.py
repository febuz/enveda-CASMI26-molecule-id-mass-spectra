#!/usr/bin/env python3
"""V26g = the scored V26e (0.381, nb 62d3bbe7) with ONE change: the X7 PubChem channel selects its top-300 with the Pad57
TriModal fusion over the top-2000 of the H1 score (A2, Claude 28-11; FRESHDEV prefilter MRR@25 +0.045, lo90 +0.020,
recall@300 +0.081). Builder: Claude. Own code only (driver patch + the team's Pad57 overlay module and locked private asset).
Declared substitutions, guarded against V26e:
  cell 0: title; cells 2/3: candidate label;
  cell 1: embedded casmi_final.py -> V26g driver (make_driver_v26g.py; flag-gated, flag off = V26e), plus pad57_overlay.py written;
  cell 4: registry gains the Pad57 asset (+ its V6 dependency) exactly as in V26f; refs gain the Pad57 asset;
  cell 5: Pad57 asset located + hash-checked, driver args gain --pubchem-pad57/--pubchem-pad57-n 2000, source manifest hashes.
Usage: python3 build_v26g.py [--push]"""
from __future__ import annotations
import ast, copy, hashlib, json, os, re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; HERE = Path(__file__).resolve().parent
BASE_DIR = ROOT/'experiments/v26e_v26a_fpnetv7_20261128/kaggle/casmi26-v26e-v26a-fpnet-v7'
V26F_REG = ROOT/'experiments/pad57_v26e_trimodal_20261128/kaggle/casmi26-v26f-v26e-pad57-trimodal/source_registry.json'
OVERLAY = ROOT/'experiments/pad57_v26e_trimodal_20261128/pad57_overlay.py'; DRIVER = HERE/'casmi_final_v26g.py'
OUT_DIR = HERE/'kaggle/casmi26-v26g-v26e-x7-pad57'; SLUG = 'casmi26-v26g-v26e-x7-pad57-fusion'   # the slug Kaggle assigned on push (title-derived)
ASSET = 'develuse/casmi26-pad57-trimodal-node2-20261128'; V6_ID = 'develuse/casmi26-v24-fpnet-v6-highres-gpu'
CAND = 'V26g-V26e-X7Pad57Fusion-N2000'; POLICY_DIR = ROOT/'experiments/final_notebook'


def sha(b):
    return hashlib.sha256(b).hexdigest()


def once(s, o, n, what):
    assert s.count(o) == 1, f'{what}: {s.count(o)} matches'
    return s.replace(o, n, 1)


def main():
    raw = (BASE_DIR/'notebook.ipynb').read_bytes(); assert sha(raw).startswith('62d3bbe7'), 'V26e source changed'
    base = json.loads(raw); nb = copy.deepcopy(base); meta = json.loads((BASE_DIR/'kernel-metadata.json').read_text())
    drv = DRIVER.read_text(); ovl = OVERLAY.read_text(); drv_sha, ovl_sha = sha(drv.encode()), sha(ovl.encode())
    assert ovl_sha.startswith('380946d0'), 'Pad57 overlay source changed (must match V26f)'
    # cell 1: driver + overlay module
    c1 = ''.join(nb['cells'][1]['source']); t = ast.parse(c1); seg = None
    for node in ast.walk(t):
        if isinstance(node, ast.Call) and getattr(node.func, 'attr', '') == 'write_text' and node.args and isinstance(node.args[0], ast.Constant):
            tgt = ast.get_source_segment(c1, node.func.value)
            if tgt and "'casmi_final.py'" in tgt:
                assert sha(node.args[0].value.encode()).startswith('a0436cf7'), 'embedded V26e driver differs'
                seg = ast.get_source_segment(c1, node)
    assert seg is not None
    new_seg = f"(PROJECT/'casmi_final.py').write_text({drv!r})\n(PROJECT/'pad57_overlay.py').write_text({ovl!r})   # V26g (A2): Pad57 model classes for the X7 fused prefilter"
    nb['cells'][1]['source'] = once(c1, seg, new_seg, 'driver write').splitlines(True)
    # cell 4: registry + refs exactly as V26f for the Pad57 asset and its V6 dependency
    regf = json.loads(V26F_REG.read_text()); c4 = ''.join(nb['cells'][4]['source']); t4 = ast.parse(c4)
    rn = next(n for n in t4.body if isinstance(n, ast.Assign) and any(isinstance(x, ast.Name) and x.id == 'source_registry' for x in n.targets))
    reg = ast.literal_eval(rn.value); reg[V6_ID] = regf[V6_ID]; reg[ASSET] = regf[ASSET]
    pn = next(n for n in t4.body if isinstance(n, ast.Assign) and any(isinstance(x, ast.Name) and x.id == 'source_policy_report' for x in n.targets))
    refs = sorted(set(ast.literal_eval(pn.value.args[0])) | {ASSET})
    lines = c4.splitlines(True)
    i0 = next(i for i, l in enumerate(lines) if l.startswith('source_registry = ')); lines[i0] = 'source_registry = ' + repr(reg) + '\n'   # literal dict, as in V26e (the snapshot guard literal_evals it)
    i1 = next(i for i, l in enumerate(lines) if l.startswith('source_policy_report = sp.validate_sources(')); lines[i1] = 'source_policy_report = sp.validate_sources(' + repr(refs) + ', source_registry)\n'
    nb['cells'][4]['source'] = lines
    # cell 5: Pad57 asset + args + manifest hashes
    c5 = ''.join(nb['cells'][5]['source'])
    c5 = once(c5, "t=time.time()\n",
              "PAD57_ASSET=next(INPUT.rglob('pad57_asset_manifest.json')).parent   # V26g (A2): locked Pad57 checkpoints for the X7 fused prefilter\n"
              "for _n,_it in json.loads((PAD57_ASSET/'pad57_asset_manifest.json').read_text())['files'].items():\n"
              "    assert hashlib.file_digest((PAD57_ASSET/_n).open('rb'),'sha256').hexdigest()==_it['sha256'],'Pad57 asset hash mismatch: '+_n\n"
              "args+=['--pubchem-pad57',str(PAD57_ASSET),'--pubchem-pad57-n','2000']\n"
              "t=time.time()\n", 'pad57 args')
    c5 = once(c5, '"casmi_final.py": "a0436cf7452eefb684b5f1dcc2b340150dbb6f576dd76e79e3c8464c7e3ede2a"',
              f'"casmi_final.py": "{drv_sha}", "pad57_overlay.py": "{ovl_sha}"', 'source manifest')
    nb['cells'][5]['source'] = c5.splitlines(True)
    old_cand = {}
    for k in (2, 3):
        s = ''.join(nb['cells'][k]['source']); m = re.search(r"'candidate':'([^']+)'", s); old_cand[k] = m.group(1)
        nb['cells'][k]['source'] = re.sub(r"'candidate':'[^']*'", f"'candidate':'{CAND}'", s, count=1).splitlines(True)
    nb['cells'][0]['source'] = [f'# CASMI26 {CAND}\n', '\n',
        'V26e (public 0.381, nb 62d3bbe7) with one change: the X7 PubChem channel picks its top-300 by the Pad57 TriModal fusion '
        '(z(v7 fp) + 0.6 z(BiEnc) + 0.3 z(JEPA) + 0.4 z(ForwardMS2)) over the top-2000 of the H1 score, then + 0.3*pop; per-molecule fallback to H1. '
        'A2 evidence (FRESHDEV PubChem windows): prefilter MRR@25 +0.045 (lo90 +0.020), recall@300 +0.081. Development evidence only.\n']
    # baseline-delta guard
    assert len(base['cells']) == len(nb['cells']) and base.get('metadata') == nb.get('metadata')
    for i, (b, c) in enumerate(zip(base['cells'], nb['cells'])):
        assert {k: v for k, v in b.items() if k != 'source'} == {k: v for k, v in c.items() if k != 'source'}, i
        if i in (0, 1, 4, 5):
            continue
        cs = ''.join(c['source']); cs = cs.replace(CAND, old_cand[i]) if i in old_cand else cs
        assert cs == ''.join(b['source']), f'unexpected change in cell {i}'
    c1n = ''.join(nb['cells'][1]['source']); assert c1n.replace(new_seg, seg) == ''.join(base['cells'][1]['source']), 'cell 1 guard'
    for i, c in enumerate(nb['cells']):
        if c['cell_type'] == 'code':
            compile(''.join(c['source']), f'cell{i}', 'exec')
    meta.update(id=f'develuse/{SLUG}', title='CASMI26 V26g V26e X7 Pad57 Fusion', is_private=True, enable_gpu=False, enable_internet=False)
    meta['dataset_sources'] = list(dict.fromkeys([*meta.get('dataset_sources', []), ASSET]))
    OUT_DIR.mkdir(parents=True, exist_ok=True); p = OUT_DIR/'notebook.ipynb'
    p.write_text(json.dumps(nb, indent=1, ensure_ascii=False) + '\n', encoding='utf-8'); (OUT_DIR/'kernel-metadata.json').write_text(json.dumps(meta, indent=2) + '\n')
    (OUT_DIR/'source_registry.json').write_text(json.dumps(reg, indent=2, sort_keys=True) + '\n')
    refs_all = list(meta['dataset_sources']) + list(meta.get('kernel_sources', [])) + [f'competition:{s}' for s in meta.get('competition_sources', [])]
    sys.path.insert(0, str(POLICY_DIR)); import source_policy as sp, submission_policy_snapshot as sps
    pol = sp.validate_sources(refs_all, reg); st = pol.get('status') or pol.get('source_policy') or ('passed' if pol.get('ok', True) else 'failed'); assert st == 'passed', pol
    snap = sps.validate_snapshot_policy(p, refs_all, reg, pol); assert snap['matches_logged_snapshot'] and snap['reachable_approvals_unchanged'], snap
    nb_sha = sha(p.read_bytes())
    reg_path = OUT_DIR/'source_registry.json'
    man = {'candidate': CAND, 'kernel_slug': SLUG, 'notebook_sha256': nb_sha, 'registry_path': str(reg_path.relative_to(ROOT)), 'registry_sha256': sha(reg_path.read_bytes()), 'base': 'V26e nb 62d3bbe7 (public 0.381, ref 59042373)',
           'driver_sha256': drv_sha, 'overlay_sha256': ovl_sha, 'asset': ASSET, 'baseline_delta_guard': 'passed', 'source_policy': st,
           'snapshot_guard': 'passed', 'builder': 'claude', 'single_change': 'X7 H1 top-300 selection by Pad57 fusion over top-2000 (flag-gated)',
           'unit_test': 'node2 test_pad57_rescore_node2.py: 37 FRESHDEV windows, driver MRR@25 0.464 vs A2 fus 0.467 vs v7 0.403; failure path raises -> H1 fallback'}
    (OUT_DIR/'build_manifest.json').write_text(json.dumps(man, indent=2) + '\n'); print(json.dumps(man, indent=1))
    if '--push' in sys.argv:
        tok = Path.home()/'.kaggle/access_token'
        if tok.exists() and not os.environ.get('KAGGLE_API_TOKEN'):
            os.environ['KAGGLE_API_TOKEN'] = tok.read_text().strip()
        from kaggle.api.kaggle_api_extended import KaggleApi
        a = KaggleApi(); a.authenticate(); r = a.kernels_push(str(OUT_DIR)); print('PUSHED', getattr(r, 'ref', None), getattr(r, 'version_number', None), getattr(r, 'error', None))


if __name__ == '__main__':
    main()
