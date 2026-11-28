#!/usr/bin/env python3
"""V26e = the scored V26a (0.377, nb 97fbd740) with only FPNet V6 -> V7 (Claude, 28-11; bus #804, AUDIT 05:00 UTC).

The swap follows Codex's build_v26c_fpnetv7.py exactly:
  - the FPNet mount filter moves from 'v6-highres' to the private V7 dataset;
  - FPNET_V6 -> FPNET_V7 in the code cells;
  - the embedded source_registry is replaced by V26c's registry copy (V7 entry in, V6 asset out);
  - the validate_sources reference moves from V6 to V7;
  - metadata gains the V7 dataset and loses the V6 kernel source.
A baseline-delta guard proves every other cell is byte-identical to V26a (after normalising these substitutions).
Evidence: FRESHDEV S1d-v7 - S1d-V6 = +0.0065 (lo90 +0.0013), the same formula as V26a. Window: V26e - V26a in [-0.006, +0.012].
Usage: python3 build_v26e.py [--push]"""
from __future__ import annotations
import ast, copy, hashlib, json, os, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASE_DIR = ROOT/'experiments/s1_bayesian_scoring_20261127/kaggle/casmi26-v26a-v25c-csi-logodds-blend'
V26C_REG = ROOT/'experiments/v26c_s2a1_fpnetv7_20261128/kaggle/casmi26-v26c-s2a1-fpnet-v7/source_registry.json'
OUT_DIR = ROOT/'experiments/v26e_v26a_fpnetv7_20261128/kaggle/casmi26-v26e-v26a-fpnet-v7'
SLUG = 'casmi26-v26e-v26a-csi-logodds-fpnet-v7'
ASSET = 'develuse/casmi26-fpnet-v7-node2-a5000-20261128'; OLD = 'develuse/casmi26-v24-fpnet-v6-highres-gpu'
CAND = 'V26e-V26a-CSIBayesLogOdds50-FPNetV7-Node2-A5000'
POLICY_DIR = ROOT/'experiments/final_notebook'


def once(s, o, n, what):
    assert s.count(o) == 1, f'{what}: {s.count(o)} matches'
    return s.replace(o, n, 1)


def reg_span(src):
    t = ast.parse(src); m = [n for n in t.body if isinstance(n, ast.Assign) and any(isinstance(x, ast.Name) and x.id == 'source_registry' for x in n.targets)]
    assert len(m) == 1; return m[0].lineno-1, m[0].end_lineno


def main():
    raw = (BASE_DIR/'notebook.ipynb').read_bytes(); assert hashlib.sha256(raw).hexdigest().startswith('97fbd740'), 'V26a source changed'
    base = json.loads(raw); nb = copy.deepcopy(base); meta = json.loads((BASE_DIR/'kernel-metadata.json').read_text())
    assert 'FULL_LIMIT_COMMIT=0' in ''.join(nb['cells'][2]['source']).replace(' ', '')
    old_cand = {k: re.search(r"'candidate':'([^']+)'", ''.join(base['cells'][k]['source'])).group(1) for k in (2, 3)}   # cell 2 carries a stale V25c label
    for i, c in enumerate(nb['cells']):
        if c['cell_type'] != 'code':
            continue
        s = ''.join(c['source']).replace('FPNET_V6', 'FPNET_V7')
        if "if 'v6-highres' in str(p)" in s:
            s = once(s, "if 'v6-highres' in str(p)", f"if '{ASSET.split('/')[1]}' in str(p)", 'mount')
        nb['cells'][i]['source'] = s.splitlines(True)
    reg = json.loads(V26C_REG.read_text()); assert ASSET in reg and OLD not in reg
    c4 = ''.join(nb['cells'][4]['source']); lines = c4.splitlines(True); a0, a1 = reg_span(c4)
    lines[a0:a1] = ['source_registry = ' + repr(reg) + '\n']; c4 = once(''.join(lines), OLD, ASSET, 'validate_sources ref')
    nb['cells'][4]['source'] = c4.splitlines(True)
    for k in (2, 3):
        s = ''.join(nb['cells'][k]['source']); s = re.sub(r"'candidate':'[^']*'", f"'candidate':'{CAND}'", s, count=1); nb['cells'][k]['source'] = s.splitlines(True)
    nb['cells'][0]['source'] = [f'# CASMI26 {CAND}\n', '\n',
        'V26a (public 0.377, nb 97fbd740) with only the FPNet checkpoints swapped from V6 to the node2 A5000 V7 retrain '
        '(TF 12 epochs; paired fpval isomer MRR@25 +0.0227 vs V6; FRESHDEV S1d-v7 vs S1d-V6 +0.0065, lo90 +0.0013). '
        'Development evidence only; pre-registered window V26e - V26a in [-0.006, +0.012].\n']
    # baseline-delta guard: everything except the declared substitutions equals V26a
    assert len(base['cells']) == len(nb['cells']) and base.get('metadata') == nb.get('metadata')
    for i, (b, c) in enumerate(zip(base['cells'], nb['cells'])):
        assert {k: v for k, v in b.items() if k != 'source'} == {k: v for k, v in c.items() if k != 'source'}, i
        if i == 0:
            continue
        bs, cs = ''.join(b['source']), ''.join(c['source'])
        n = (cs.replace(CAND, old_cand[i]) if i in old_cand else cs).replace('FPNET_V7', 'FPNET_V6').replace(f"'{ASSET.split('/')[1]}' in str(p)", "'v6-highres' in str(p)")
        if i == 4:
            n = n.replace(ASSET, OLD); nl = n.splitlines(True); bl = bs.splitlines(True); x0, x1 = reg_span(n); y0, y1 = reg_span(bs); nl[x0:x1] = bl[y0:y1]; n = ''.join(nl)
        assert n == bs, f'unexpected change in cell {i}'
    meta.update(id=f'develuse/{SLUG}', title='CASMI26 V26e V26a CSI LogOdds + FPNet V7', is_private=True, enable_gpu=False, enable_internet=False)
    meta['dataset_sources'] = list(dict.fromkeys([*meta.get('dataset_sources', []), ASSET]))
    meta['kernel_sources'] = [k for k in meta.get('kernel_sources', []) if k != OLD]
    for i, c in enumerate(nb['cells']):
        if c['cell_type'] == 'code':
            compile(''.join(c['source']), f'cell{i}', 'exec')
    OUT_DIR.mkdir(parents=True, exist_ok=True); p = OUT_DIR/'notebook.ipynb'
    p.write_text(json.dumps(nb, indent=1, ensure_ascii=False) + '\n', encoding='utf-8'); (OUT_DIR/'kernel-metadata.json').write_text(json.dumps(meta, indent=2) + '\n')
    (OUT_DIR/'source_registry.json').write_text(json.dumps(reg, indent=2, sort_keys=True) + '\n')
    refs = list(meta['dataset_sources']) + list(meta['kernel_sources']) + [f'competition:{s}' for s in meta.get('competition_sources', [])]
    sys.path.insert(0, str(POLICY_DIR)); import source_policy as sp, submission_policy_snapshot as sps
    pol = sp.validate_sources(refs, reg); st = pol.get('status') or pol.get('source_policy') or ('passed' if pol.get('ok', True) else 'failed'); assert st == 'passed', pol
    snap = sps.validate_snapshot_policy(p, refs, reg, pol); assert snap['matches_logged_snapshot'] and snap['reachable_approvals_unchanged'], snap
    sha = hashlib.sha256(p.read_bytes()).hexdigest()
    man = {'candidate': CAND, 'notebook_sha256': sha, 'base': 'V26a nb 97fbd740 (public 0.377, ref 59019327)', 'asset': ASSET, 'removed': OLD,
           'baseline_delta_guard': 'passed', 'source_policy': st, 'snapshot_guard': 'passed', 'builder': 'claude', 'registry_from': str(V26C_REG.relative_to(ROOT))}
    (OUT_DIR/'build_manifest.json').write_text(json.dumps(man, indent=2) + '\n'); print(json.dumps(man, indent=1))
    if '--push' in sys.argv:
        tok = Path.home()/'.kaggle/access_token'
        if tok.exists() and not os.environ.get('KAGGLE_API_TOKEN'):
            os.environ['KAGGLE_API_TOKEN'] = tok.read_text().strip()
        from kaggle.api.kaggle_api_extended import KaggleApi
        a = KaggleApi(); a.authenticate(); r = a.kernels_push(str(OUT_DIR)); print('PUSHED', getattr(r, 'ref', None), getattr(r, 'version_number', None), getattr(r, 'error', None))


if __name__ == '__main__':
    main()
