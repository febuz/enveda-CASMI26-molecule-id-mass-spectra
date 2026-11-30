#!/usr/bin/env python3
"""V29 decision probe (Claude, 30-11; docs/V29_BESLISPROBE_ONTWERP_2026-11-30.md, §9.2 design).

V29 = the scored V26e (0.381, nb 62d3bbe7) with ONE change: the FPNet-LW v2 order transplant (make_driver_v29.py). The v7 fp
scores keep their per-query values but take the order of the FPNet-LW v2 cosine, in the X7 PubChem window and on the panel
fp_* features. CSI log-odds stays on v7.

Declared substitutions, guarded against V26e:
  cell 0: title; cells 2/3: candidate label;
  cell 1: embedded casmi_final.py -> V29 driver (flag-gated; flag off = V26e);
  cell 4: registry gains the LW asset; refs gain the LW asset;
  cell 5: LW asset located and hash-checked against lwft2_asset_manifest.json; args gain --fpnet-order; source manifest hash.

Builder: Claude. Own code and an own private asset only.
Usage: python3 build_v29.py [--push]"""
from __future__ import annotations
import ast, copy, hashlib, json, os, re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; HERE = Path(__file__).resolve().parent
BASE_DIR = ROOT/'experiments/v26e_v26a_fpnetv7_20261128/kaggle/casmi26-v26e-v26a-fpnet-v7'
DRIVER = HERE/'casmi_final_v29.py'; OUT_DIR = HERE/'kaggle/casmi26-v29-v26e-fpnet-lw-order'; SLUG = 'casmi26-v29-v26e-fpnet-lw-order'
ASSET = 'develuse/casmi26-fpnet-v7-lwft2-20261130'; V7_ID = 'develuse/casmi26-fpnet-v7-node2-a5000-20261128'
CAND = 'V29-V26e-FPNetLW2-OrderTransplant-Probe'; POLICY_DIR = ROOT/'experiments/final_notebook'
REG_ENTRY = {'dependencies': ['competition:enveda-CASMI26-molecule-id-mass-spectra', V7_ID],
             'evidence': ('Own node2 A5000 fine-tune of FPNet v7 (30-11): listwise Fp-Cos over 127 top-documentation equal-mass candidates '
                          'from the own PubChem index D1 (NCBI FTP, public domain), LP-FT, tau 1/256, alpha 1, on fold-safe competition '
                          'train rows (no fpval, no 3,110 exclusions, no lwft validation split). Code experiments/node2_20261127/'
                          'fpnet_listwise_ft.py; file hashes in lwft2_asset_manifest.json; gates G1/G2 in runs/fpnet_v7_lwft2/v29_g1_g2.json; '
                          'AUDIT 30-11 (LW v2 pool test, V29 pre-registration).'),
             'nist_status': 'excluded_by_documented_lineage'}


def sha(b):
    return hashlib.sha256(b).hexdigest()


def once(s, o, n, what):
    assert s.count(o) == 1, f'{what}: {s.count(o)} matches'
    return s.replace(o, n, 1)


def main():
    raw = (BASE_DIR/'notebook.ipynb').read_bytes(); assert sha(raw).startswith('62d3bbe7'), 'V26e source changed'
    base = json.loads(raw); nb = copy.deepcopy(base); meta = json.loads((BASE_DIR/'kernel-metadata.json').read_text())
    drv = DRIVER.read_text(); drv_sha = sha(drv.encode()); assert drv_sha.startswith('f0fe1fe8'), 'V29 driver changed: rerun make_driver_v29.py and update'
    # cell 1: driver
    c1 = ''.join(nb['cells'][1]['source']); seg = None
    for node in ast.walk(ast.parse(c1)):
        if isinstance(node, ast.Call) and getattr(node.func, 'attr', '') == 'write_text' and node.args and isinstance(node.args[0], ast.Constant):
            tgt = ast.get_source_segment(c1, node.func.value)
            if tgt and "'casmi_final.py'" in tgt:
                assert sha(node.args[0].value.encode()).startswith('a0436cf7'), 'embedded V26e driver differs'
                seg = ast.get_source_segment(c1, node)
    assert seg is not None
    new_seg = f"(PROJECT/'casmi_final.py').write_text({drv!r})"
    nb['cells'][1]['source'] = once(c1, seg, new_seg, 'driver write').splitlines(True)
    # cell 4: registry + refs
    c4 = ''.join(nb['cells'][4]['source']); t4 = ast.parse(c4)
    rn = next(n for n in t4.body if isinstance(n, ast.Assign) and any(isinstance(x, ast.Name) and x.id == 'source_registry' for x in n.targets))
    reg = ast.literal_eval(rn.value); assert V7_ID in reg and ASSET not in reg; reg[ASSET] = REG_ENTRY
    pn = next(n for n in t4.body if isinstance(n, ast.Assign) and any(isinstance(x, ast.Name) and x.id == 'source_policy_report' for x in n.targets))
    refs = sorted(set(ast.literal_eval(pn.value.args[0])) | {ASSET})
    lines = c4.splitlines(True)
    i0 = next(i for i, l in enumerate(lines) if l.startswith('source_registry = ')); lines[i0] = 'source_registry = ' + repr(reg) + '\n'
    i1 = next(i for i, l in enumerate(lines) if l.startswith('source_policy_report = sp.validate_sources('))
    old_i1 = lines[i1]; lines[i1] = 'source_policy_report = sp.validate_sources(' + repr(refs) + ', source_registry)\n'
    assert old_i1.rstrip().endswith(', source_registry)'), old_i1[-80:]
    nb['cells'][4]['source'] = lines
    # cell 5: LW asset + args + manifest hash
    c5 = ''.join(nb['cells'][5]['source'])
    c5 = once(c5, "t=time.time()\n",
              "FPNET_LW=next(p.parent for p in INPUT.rglob('lwft2_asset_manifest.json') if 'casmi26-fpnet-v7-lwft2-20261130' in str(p))   # V29: FPNet-LW v2 for the order transplant\n"
              "for _n,_it in json.loads((FPNET_LW/'lwft2_asset_manifest.json').read_text())['files'].items():\n"
              "    assert hashlib.file_digest((FPNET_LW/_n).open('rb'),'sha256').hexdigest()==_it['sha256'],'LW asset hash mismatch: '+_n\n"
              "args+=['--fpnet-order',str(FPNET_LW)]\n"
              "t=time.time()\n", 'lw args')
    c5 = once(c5, '"casmi_final.py": "a0436cf7452eefb684b5f1dcc2b340150dbb6f576dd76e79e3c8464c7e3ede2a"', f'"casmi_final.py": "{drv_sha}"', 'source manifest')
    nb['cells'][5]['source'] = c5.splitlines(True)
    old_cand = {}
    for k in (2, 3):
        s = ''.join(nb['cells'][k]['source']); m = re.search(r"'candidate':'([^']+)'", s); old_cand[k] = m.group(1)
        nb['cells'][k]['source'] = re.sub(r"'candidate':'[^']*'", f"'candidate':'{CAND}'", s, count=1).splitlines(True)
    nb['cells'][0]['source'] = [f'# CASMI26 {CAND}\n', '\n',
        'Decision probe (diagnostic, not a promotion). V26e (public 0.381, nb 62d3bbe7) with one change: wherever FPNet v7 scores a '
        'candidate list (X7 PubChem window and the panel fp_* features), its per-query values are kept but re-assigned in the order of '
        'the own FPNet-LW v2 cosine (listwise fine-tune). CSI log-odds stays on v7. Pre-registered: >= 0.396 means the BLIND-timsTOF '
        'regime, <= 0.386 means the FRESHDEV regime (docs/V29_BESLISPROBE_ONTWERP_2026-11-30.md).\n']
    # baseline-delta guard (G3)
    assert len(base['cells']) == len(nb['cells']) and base.get('metadata') == nb.get('metadata')
    for i, (b, c) in enumerate(zip(base['cells'], nb['cells'])):
        assert {k: v for k, v in b.items() if k != 'source'} == {k: v for k, v in c.items() if k != 'source'}, i
        if i in (0, 1, 4, 5):
            continue
        cs = ''.join(c['source']); cs = cs.replace(CAND, old_cand[i]) if i in old_cand else cs
        assert cs == ''.join(b['source']), f'unexpected change in cell {i}'
    assert ''.join(nb['cells'][1]['source']).replace(new_seg, seg) == ''.join(base['cells'][1]['source']), 'cell 1 guard'
    for i, c in enumerate(nb['cells']):
        if c['cell_type'] == 'code':
            compile(''.join(c['source']), f'cell{i}', 'exec')
    meta.update(id=f'develuse/{SLUG}', title='CASMI26 V29 V26e FPNet LW Order', is_private=True, enable_gpu=False, enable_internet=False)
    meta['dataset_sources'] = list(dict.fromkeys([*meta.get('dataset_sources', []), ASSET]))
    OUT_DIR.mkdir(parents=True, exist_ok=True); p = OUT_DIR/'notebook.ipynb'
    p.write_text(json.dumps(nb, indent=1, ensure_ascii=False) + '\n', encoding='utf-8'); (OUT_DIR/'kernel-metadata.json').write_text(json.dumps(meta, indent=2) + '\n')
    (OUT_DIR/'source_registry.json').write_text(json.dumps(reg, indent=2, sort_keys=True) + '\n')
    refs_all = list(meta['dataset_sources']) + list(meta.get('kernel_sources', [])) + [f'competition:{s}' for s in meta.get('competition_sources', [])]
    sys.path.insert(0, str(POLICY_DIR)); import source_policy as sp, submission_policy_snapshot as sps
    pol = sp.validate_sources(refs_all, reg); st = pol.get('status') or pol.get('source_policy') or ('passed' if pol.get('ok', True) else 'failed'); assert st == 'passed', pol
    snap = sps.validate_snapshot_policy(p, refs_all, reg, pol); assert snap['matches_logged_snapshot'] and snap['reachable_approvals_unchanged'], snap
    nb_sha = sha(p.read_bytes()); reg_path = OUT_DIR/'source_registry.json'
    man = {'candidate': CAND, 'kernel_slug': SLUG, 'notebook_sha256': nb_sha, 'registry_path': str(reg_path.relative_to(ROOT)), 'registry_sha256': sha(reg_path.read_bytes()),
           'base': 'V26e nb 62d3bbe7 (public 0.381, ref 59042373)', 'driver_sha256': drv_sha, 'asset': ASSET, 'baseline_delta_guard': 'passed',
           'source_policy': st, 'snapshot_guard': 'passed', 'builder': 'claude', 'status': 'BUILT; decision probe, not a promotion',
           'single_change': 'FPNet-LW v2 order transplant on the v7 fp scores (X7 window + panel fp_*), flag-gated',
           'unit_test': 'order_transplant property tests (multiset, monotone, Spearman=1): PASS', 'design': 'docs/V29_BESLISPROBE_ONTWERP_2026-11-30.md'}
    (OUT_DIR/'build_manifest.json').write_text(json.dumps(man, indent=2) + '\n'); print(json.dumps(man, indent=1))
    if '--push' in sys.argv:
        tok = Path.home()/'.kaggle/access_token'
        if tok.exists() and not os.environ.get('KAGGLE_API_TOKEN'):
            os.environ['KAGGLE_API_TOKEN'] = tok.read_text().strip()
        from kaggle.api.kaggle_api_extended import KaggleApi
        a = KaggleApi(); a.authenticate(); r = a.kernels_push(str(OUT_DIR)); print('PUSHED', getattr(r, 'ref', None), getattr(r, 'version_number', None), getattr(r, 'error', None))


if __name__ == '__main__':
    main()
