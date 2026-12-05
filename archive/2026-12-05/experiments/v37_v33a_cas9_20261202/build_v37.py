#!/usr/bin/env python3
"""V37a (Claude, 02-12; issue #15; pre-registered AUDIT 5cb9922): V33a (public 0.385, nb 746be0ac) + the V28b CAS9 X7 change.
The five make_driver_v28b patches are applied verbatim to V33a's embedded driver (only the a0436cf7 base-sha assertion is swapped for V33a's 86e9fd54);
the CAS9 asset (develuse/casmi26-cas9-30m-ep8-20261201, ckpt 7687da0f) is added to metadata, registry, in-run refs and cell-5 args exactly as in build_v28b.
Everything else is V33a: BIO5 M2+M3 at 0.28, F1a fast path, V26e E5 weights. CPU, internet off.
Usage: python3 build_v37.py [--push]"""
from __future__ import annotations
import ast, copy, hashlib, json, os, re, subprocess, sys, tempfile
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; HERE = Path(__file__).resolve().parent
BASE_DIR = ROOT/'experiments/v33_bio5_m23_20261201/kaggle/casmi26-v33a-v26e-bio5-m23'
V28B = ROOT/'experiments/v28b_cas9_x7_20261201'
sys.path.insert(0, str(V28B)); import build_v28b as B28   # ASSET, ASSET_ENTRY (no side effects at import)
SLUG = 'casmi26-v37a-v33a-x7-cas9'; CAND = 'V37a-V33a-X7CAS9-N2000'; OLD_CAND = 'V33a-V26e-BIO5-M23'
OUT_DIR = HERE/'kaggle'/SLUG; POLICY_DIR = ROOT/'experiments/final_notebook'
V33A_DRV = '86e9fd548e7e9fa1d97feea3809eef43c82ba41e3358cf9bc7c4f69245a82541'
sha = lambda b: hashlib.sha256(b).hexdigest()


def once(s, o, n, what):
    assert s.count(o) == 1, f'{what}: {s.count(o)} matches'
    return s.replace(o, n, 1)


def patch_driver(drv):
    """Run make_driver_v28b.py unchanged except for its base-driver sha assertion."""
    src = (V28B/'make_driver_v28b.py').read_text()
    src = once(src, "startswith('a0436cf7'), 'embedded V26e driver changed'", f"startswith('{V33A_DRV[:8]}'), 'embedded V33a driver changed'", 'make_driver sha')
    with tempfile.TemporaryDirectory() as td:
        td = Path(td); (td/'in.py').write_text(drv); (td/'mk.py').write_text(src)
        r = subprocess.run([sys.executable, '-I', str(td/'mk.py'), str(td/'in.py'), str(td/'out.py')], capture_output=True, text=True)
        assert r.returncode == 0, r.stderr[-2000:]
        return (td/'out.py').read_text()


def main():
    raw = (BASE_DIR/'notebook.ipynb').read_bytes(); assert sha(raw).startswith('746be0ac'), 'V33a source changed'
    base = json.loads(raw); nb = copy.deepcopy(base); meta = json.loads((BASE_DIR/'kernel-metadata.json').read_text())
    # cell 1: embedded driver (V33a) -> + CAS9 patches
    c1 = ''.join(nb['cells'][1]['source']); seg = None
    for node in ast.walk(ast.parse(c1)):
        if isinstance(node, ast.Call) and getattr(node.func, 'attr', '') == 'write_text' and node.args and isinstance(node.args[0], ast.Constant):
            tgt = ast.get_source_segment(c1, node.func.value)
            if tgt and "'casmi_final.py'" in tgt:
                old_drv = node.args[0].value; assert sha(old_drv.encode()) == V33A_DRV, 'embedded V33a driver differs'; seg = ast.get_source_segment(c1, node)
    assert seg is not None
    drv = patch_driver(old_drv); drv_sha = sha(drv.encode()); compile(drv, 'casmi_final', 'exec')
    new_seg = seg.replace(repr(old_drv), repr(drv)); assert new_seg != seg
    nb['cells'][1]['source'] = once(c1, seg, new_seg, 'driver write').splitlines(True)
    # cell 4: registry + in-run refs (+ CAS9 asset)
    c4 = ''.join(nb['cells'][4]['source']); t4 = ast.parse(c4)
    rn = next(n for n in t4.body if isinstance(n, ast.Assign) and any(isinstance(x, ast.Name) and x.id == 'source_registry' for x in n.targets))
    reg = ast.literal_eval(rn.value); reg[B28.ASSET] = B28.ASSET_ENTRY
    pn = next(n for n in t4.body if isinstance(n, ast.Assign) and any(isinstance(x, ast.Name) and x.id == 'source_policy_report' for x in n.targets))
    refs = sorted(set(ast.literal_eval(pn.value.args[0])) | {B28.ASSET})
    lines = c4.splitlines(True)
    i0 = next(i for i, l in enumerate(lines) if l.startswith('source_registry = ')); lines[i0] = 'source_registry = ' + repr(reg) + '\n'
    i1 = next(i for i, l in enumerate(lines) if l.startswith('source_policy_report = sp.validate_sources(')); lines[i1] = 'source_policy_report = sp.validate_sources(' + repr(refs) + ', source_registry)\n'
    nb['cells'][4]['source'] = lines
    # cell 5: CAS9 asset + args (verbatim from build_v28b) + driver manifest hash
    c5 = ''.join(nb['cells'][5]['source'])
    c5 = once(c5, "t=time.time()\n",
              "CAS9_ASSET=next(INPUT.rglob('cas9_asset_manifest.json')).parent   # V28b: CAS9 30M ep8 + own overlay for the X7 channel\n"
              "for _n,_it in json.loads((CAS9_ASSET/'cas9_asset_manifest.json').read_text())['files'].items():\n"
              "    assert hashlib.file_digest((CAS9_ASSET/_n).open('rb'),'sha256').hexdigest()==_it['sha256'],'CAS9 asset hash mismatch: '+_n\n"
              "assert hashlib.file_digest((CAS9_ASSET/'cas9.pt').open('rb'),'sha256').hexdigest().startswith('7687da0f'),'CAS9 checkpoint is not ep8'\n"
              "args+=['--pubchem-cas9',str(CAS9_ASSET),'--pubchem-cas9-n','2000']\n"
              "t=time.time()\n", 'cas9 args')
    c5 = once(c5, f'"casmi_final.py": "{V33A_DRV}"', f'"casmi_final.py": "{drv_sha}"', 'source manifest')
    nb['cells'][5]['source'] = c5.splitlines(True)
    for k in (2, 3):
        s = ''.join(nb['cells'][k]['source']); assert s.count(OLD_CAND) >= 1, f'cell {k} label'
        nb['cells'][k]['source'] = s.replace(OLD_CAND, CAND).splitlines(True)
    nb['cells'][0]['source'] = [f'# CASMI26 {CAND}\n', '\n',
        'V33a (public 0.385, nb 746be0ac: V26e + BIO5 M2/M3 at 0.28) with the V28b change: the X7 PubChem channel picks its top-300 by z(v7 fp) + 1.0 z(CAS9 30M ep8) '
        'over the top-2000 of the H1 score, then + 0.3*pop; per-molecule fallback to H1. Pre-registered AUDIT 5cb9922.\n']
    # baseline-delta guard against V33a
    assert len(base['cells']) == len(nb['cells']) and base.get('metadata') == nb.get('metadata')
    for i, (b, c) in enumerate(zip(base['cells'], nb['cells'])):
        assert {k: v for k, v in b.items() if k != 'source'} == {k: v for k, v in c.items() if k != 'source'}, i
        if i in (0, 1, 4, 5):
            continue
        assert ''.join(c['source']).replace(CAND, OLD_CAND) == ''.join(b['source']), f'unexpected change in cell {i}'
    assert ''.join(nb['cells'][1]['source']).replace(new_seg, seg) == ''.join(base['cells'][1]['source']), 'cell 1 guard'
    for i, c in enumerate(nb['cells']):
        if c['cell_type'] == 'code':
            compile(''.join(c['source']), f'cell{i}', 'exec')
    meta.update(id=f'develuse/{SLUG}', title='CASMI26 V37a V33a X7 CAS9', is_private=True, enable_gpu=False, enable_internet=False)
    meta['dataset_sources'] = list(dict.fromkeys([*meta.get('dataset_sources', []), B28.ASSET]))
    OUT_DIR.mkdir(parents=True, exist_ok=True); p = OUT_DIR/'notebook.ipynb'
    p.write_text(json.dumps(nb, indent=1, ensure_ascii=False) + '\n', encoding='utf-8'); (OUT_DIR/'kernel-metadata.json').write_text(json.dumps(meta, indent=2) + '\n')
    (OUT_DIR/'source_registry.json').write_text(json.dumps(reg, indent=2, sort_keys=True) + '\n')
    refs_all = list(meta['dataset_sources']) + list(meta.get('kernel_sources', [])) + [f'competition:{s}' for s in meta.get('competition_sources', [])]
    assert set(refs_all) == set(refs), ('in-run refs differ from metadata', set(refs_all) ^ set(refs))
    sys.path.insert(0, str(POLICY_DIR)); import source_policy as sp, submission_policy_snapshot as sps
    pol = sp.validate_sources(refs_all, reg); st = pol.get('status') or pol.get('source_policy') or ('passed' if pol.get('ok', True) else 'failed'); assert st == 'passed', pol
    snap = sps.validate_snapshot_policy(p, refs_all, reg, pol); assert snap['matches_logged_snapshot'] and snap['reachable_approvals_unchanged'], snap
    reg_path = OUT_DIR/'source_registry.json'
    man = {'candidate': CAND, 'kernel_slug': SLUG, 'notebook_sha256': sha(p.read_bytes()), 'registry_path': str(reg_path.relative_to(ROOT)), 'registry_sha256': sha(reg_path.read_bytes()),
           'base': 'V33a nb 746be0ac (public 0.385, ref 59219019)', 'base_driver_sha256': V33A_DRV, 'driver_sha256': drv_sha, 'asset': B28.ASSET,
           'baseline_delta_guard': 'passed (vs V33a: cells 0-5 only; cell 1 driver only; cells 2/3 label only)', 'source_policy': st, 'snapshot_guard': 'passed', 'builder': 'claude',
           'single_change': 'V28b CAS9 X7 patches (make_driver_v28b.py verbatim) on the V33a driver', 'prereg': 'AUDIT 5cb9922'}
    (OUT_DIR/'build_manifest.json').write_text(json.dumps(man, indent=2) + '\n'); print(json.dumps(man, indent=1))
    if '--push' in sys.argv:
        tok = Path.home()/'.kaggle/access_token'
        if tok.exists() and not os.environ.get('KAGGLE_API_TOKEN'):
            os.environ['KAGGLE_API_TOKEN'] = tok.read_text().strip()
        from kaggle.api.kaggle_api_extended import KaggleApi
        a = KaggleApi(); a.authenticate(); r = a.kernels_push(str(OUT_DIR)); print('PUSHED', getattr(r, 'ref', None), getattr(r, 'version_number', None), getattr(r, 'error', None))


if __name__ == '__main__':
    main()
