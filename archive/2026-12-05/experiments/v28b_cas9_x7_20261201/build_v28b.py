#!/usr/bin/env python3
"""V28b = the scored V26e (0.381, nb 62d3bbe7) with ONE change: the X7 PubChem channel selects its top-300 by z(v7 fp) + 1.0 z(CAS9)
over the top-2000 of the H1 score, then + 0.3*pop (Claude, 01-12; owner: V28b vandaag proberen; issue #15). CAS9 30M ep8 (sha 7687da0f),
own inference overlay (model classes verbatim from cas9_pilot.py, MHA fast path off), K1 parity vs the training path: Pearson 0.99999
(cas9_k1_parity.json). Evidence: CAS9 pool test #1d (FRESHDEV +0.020 lo90 +0.002, NP-DEV +0.020). Structure follows V26g (X7 Pad57 fusion, LB -0.009).
Declared substitutions, guarded against V26e: cell 0 title; cells 2/3 label; cell 1 driver (make_driver_v28b.py; flag off = V26e);
cell 4 registry + refs gain the CAS9 asset; cell 5 CAS9 asset located + hash-checked, args --pubchem-cas9/--pubchem-cas9-n 2000, manifest hash.
Usage: python3 build_v28b.py [--push]"""
from __future__ import annotations
import ast, copy, hashlib, json, os, re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; HERE = Path(__file__).resolve().parent
BASE_DIR = ROOT/'experiments/v26e_v26a_fpnetv7_20261128/kaggle/casmi26-v26e-v26a-fpnet-v7'
DRIVER = HERE/'casmi_final_v28b.py'
OUT_DIR = HERE/'kaggle/casmi26-v28b-v26e-x7-cas9'; SLUG = 'casmi26-v28b-v26e-x7-cas9'
ASSET = 'develuse/casmi26-cas9-30m-ep8-20261201'
ASSET_ENTRY = {'dependencies': ['competition:enveda-CASMI26-molecule-id-mass-spectra'], 'evidence': 'Own CAS9 30M dual-tower model (checkpoint ep8, sha256 7687da0f) trained on node2 on competition train spectra with the enveda/fpval identities excluded (experiments/cas9, cas9_pilot.py; AUDIT 28-30 Nov), plus own inference overlay cas9_overlay.py (sha256 30cc40ff; model classes verbatim from cas9_pilot.py; MHA fast path off). No external data, no NIST. Issue #15.', 'nist_status': 'excluded_by_documented_lineage'}
CAND = 'V28b-V26e-X7CAS9-N2000'; POLICY_DIR = ROOT/'experiments/final_notebook'


def sha(b):
    return hashlib.sha256(b).hexdigest()


def once(s, o, n, what):
    assert s.count(o) == 1, f'{what}: {s.count(o)} matches'
    return s.replace(o, n, 1)


def main():
    raw = (BASE_DIR/'notebook.ipynb').read_bytes(); assert sha(raw).startswith('62d3bbe7'), 'V26e source changed'
    base = json.loads(raw); nb = copy.deepcopy(base); meta = json.loads((BASE_DIR/'kernel-metadata.json').read_text())
    drv = DRIVER.read_text(); drv_sha = sha(drv.encode())
    # cell 1: driver + overlay module
    c1 = ''.join(nb['cells'][1]['source']); t = ast.parse(c1); seg = None
    for node in ast.walk(t):
        if isinstance(node, ast.Call) and getattr(node.func, 'attr', '') == 'write_text' and node.args and isinstance(node.args[0], ast.Constant):
            tgt = ast.get_source_segment(c1, node.func.value)
            if tgt and "'casmi_final.py'" in tgt:
                assert sha(node.args[0].value.encode()).startswith('a0436cf7'), 'embedded V26e driver differs'
                seg = ast.get_source_segment(c1, node)
    assert seg is not None
    new_seg = f"(PROJECT/'casmi_final.py').write_text({drv!r})"
    nb['cells'][1]['source'] = once(c1, seg, new_seg, 'driver write').splitlines(True)
    # cell 4: registry + refs exactly as V26f for the Pad57 asset and its V6 dependency
    c4 = ''.join(nb['cells'][4]['source']); t4 = ast.parse(c4)
    rn = next(n for n in t4.body if isinstance(n, ast.Assign) and any(isinstance(x, ast.Name) and x.id == 'source_registry' for x in n.targets))
    reg = ast.literal_eval(rn.value); reg[ASSET] = ASSET_ENTRY
    pn = next(n for n in t4.body if isinstance(n, ast.Assign) and any(isinstance(x, ast.Name) and x.id == 'source_policy_report' for x in n.targets))
    refs = sorted(set(ast.literal_eval(pn.value.args[0])) | {ASSET})
    lines = c4.splitlines(True)
    i0 = next(i for i, l in enumerate(lines) if l.startswith('source_registry = ')); lines[i0] = 'source_registry = ' + repr(reg) + '\n'   # literal dict, as in V26e (the snapshot guard literal_evals it)
    i1 = next(i for i, l in enumerate(lines) if l.startswith('source_policy_report = sp.validate_sources(')); lines[i1] = 'source_policy_report = sp.validate_sources(' + repr(refs) + ', source_registry)\n'
    nb['cells'][4]['source'] = lines
    # cell 5: Pad57 asset + args + manifest hashes
    c5 = ''.join(nb['cells'][5]['source'])
    c5 = once(c5, "t=time.time()\n",
              "CAS9_ASSET=next(INPUT.rglob('cas9_asset_manifest.json')).parent   # V28b: CAS9 30M ep8 + own overlay for the X7 channel\n"
              "for _n,_it in json.loads((CAS9_ASSET/'cas9_asset_manifest.json').read_text())['files'].items():\n"
              "    assert hashlib.file_digest((CAS9_ASSET/_n).open('rb'),'sha256').hexdigest()==_it['sha256'],'CAS9 asset hash mismatch: '+_n\n"
              "assert hashlib.file_digest((CAS9_ASSET/'cas9.pt').open('rb'),'sha256').hexdigest().startswith('7687da0f'),'CAS9 checkpoint is not ep8'\n"
              "args+=['--pubchem-cas9',str(CAS9_ASSET),'--pubchem-cas9-n','2000']\n"
              "t=time.time()\n", 'cas9 args')
    c5 = once(c5, '"casmi_final.py": "a0436cf7452eefb684b5f1dcc2b340150dbb6f576dd76e79e3c8464c7e3ede2a"',
              f'"casmi_final.py": "{drv_sha}"', 'source manifest')
    nb['cells'][5]['source'] = c5.splitlines(True)
    old_cand = {}
    for k in (2, 3):
        s = ''.join(nb['cells'][k]['source']); m = re.search(r"'candidate':'([^']+)'", s); old_cand[k] = m.group(1)
        nb['cells'][k]['source'] = re.sub(r"'candidate':'[^']*'", f"'candidate':'{CAND}'", s, count=1).splitlines(True)
    nb['cells'][0]['source'] = [f'# CASMI26 {CAND}\n', '\n',
        'V26e (public 0.381, nb 62d3bbe7) with one change: the X7 PubChem channel picks its top-300 by z(v7 fp) + 1.0 z(CAS9 30M ep8) '
        'over the top-2000 of the H1 score, then + 0.3*pop; per-molecule fallback to H1. CAS9 pool evidence #1d: FRESHDEV +0.020, NP-DEV +0.020. Development evidence only.\n']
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
    meta.update(id=f'develuse/{SLUG}', title='CASMI26 V28b V26e X7 CAS9', is_private=True, enable_gpu=False, enable_internet=False)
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
           'driver_sha256': drv_sha, 'asset': ASSET, 'baseline_delta_guard': 'passed', 'source_policy': st,
           'snapshot_guard': 'passed', 'builder': 'claude', 'single_change': 'X7 H1 top-300 selection by z(v7)+1.0 z(CAS9) over top-2000 (flag-gated)',
           'k1_parity': 'cas9_k1_parity.json: Pearson 0.99999 vs training path (abl_A3 reference, same code path)'}
    (OUT_DIR/'build_manifest.json').write_text(json.dumps(man, indent=2) + '\n'); print(json.dumps(man, indent=1))
    if '--push' in sys.argv:
        tok = Path.home()/'.kaggle/access_token'
        if tok.exists() and not os.environ.get('KAGGLE_API_TOKEN'):
            os.environ['KAGGLE_API_TOKEN'] = tok.read_text().strip()
        from kaggle.api.kaggle_api_extended import KaggleApi
        a = KaggleApi(); a.authenticate(); r = a.kernels_push(str(OUT_DIR)); print('PUSHED', getattr(r, 'ref', None), getattr(r, 'version_number', None), getattr(r, 'error', None))


if __name__ == '__main__':
    main()
