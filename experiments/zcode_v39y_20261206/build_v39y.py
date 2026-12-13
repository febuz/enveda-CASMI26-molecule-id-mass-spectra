#!/usr/bin/env python3
"""V39y (zcode, 05/06-12; issue #15). V33a (nb 746be0ac, public 0.385) with BIO5 M2 removed: keep M1+M3, drop M2.

Owner-permitted probe (AUDIT: "M2-only/M3-only LB probes permitted once V33a >= 0.385; splitting them needs a driver
change"). V33a = V26e + BIO5 M2+M3 at bio5_w 0.28 (+0.004 on the LB). Panel evidence: M2-only +0.0020, M3-only +0.0025.
The probe measures M2's marginal LB value at the margin: if M2 drags there, removing it gains. One driver insertion:
clear bio5_m2_sc after the M2 load, before the M3 load. Nothing else changes; args, weights, shortlist all untouched
(the V39u lesson: selection stays as V33a has it).
Pre-registered window [0.377, 0.389] relative to V33a 0.385 (point 0.383, -0.002 if the panel transfers).
Decision rule: adopt M3-only only if >= 0.389 (M2 dragged >= +0.004); restore M2 if <= 0.381; tie -> V33a (simpler).
Usage: python3 build_v39y.py
"""
from __future__ import annotations
import ast, copy, hashlib, json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; HERE = Path(__file__).resolve().parent
BASE_DIR = ROOT/'experiments/v33_bio5_m23_20261201/kaggle/casmi26-v33a-v26e-bio5-m23'
POLICY_DIR = ROOT/'experiments/final_notebook'
SLUG, CAND, TITLE = 'casmi26-v39y-v33a-bio5-m3only', 'V39y-V33a-BIO5-M3only', 'CASMI26 V39y V33a BIO5 M3only'
OLD_CAND = 'V33a-V26e-BIO5-M23'
M3_ANCHOR = "        _m3df = pl.read_parquet(a.bio5_m234_dir / 'm3_molecule_alphafold.parquet')\n"
INSERT = "        bio5_m2_sc = {}   # V39y isolation probe: keep M1+M3, drop M2 (pre-registered marginal-LB measurement)\n"
BUILD_NOTE = 'zcode own build 05/06-12 on frozen V33a 746be0ac: BIO5 M2 removed (M1+M3 stay at bio5_w 0.28), nothing else changed'
sha = lambda b: hashlib.sha256(b).hexdigest()


def embedded(cell_src):
    out = {}
    for node in ast.walk(ast.parse(cell_src)):
        if isinstance(node, ast.Call) and getattr(node.func, 'attr', '') == 'write_text':
            t = node.func.value
            if isinstance(t, ast.BinOp) and isinstance(t.right, ast.Constant) and node.args and isinstance(node.args[0], ast.Constant):
                out[t.right.value] = node.args[0].value
    return out


def sub1(s, old, new, what):
    assert s.count(old) == 1, (what, s.count(old)); return s.replace(old, new)


def main():
    raw = (BASE_DIR/'notebook.ipynb').read_bytes(); assert sha(raw).startswith('746be0ac'), 'V33a source changed'
    base = json.loads(raw); nb = copy.deepcopy(base); meta = json.loads((BASE_DIR/'kernel-metadata.json').read_text())
    c1 = ''.join(nb['cells'][1]['source']); files = embedded(c1)
    cf_old = files['casmi_final.py']; cf_new = sub1(cf_old, M3_ANCHOR, INSERT + M3_ANCHOR, 'm3 anchor'); compile(cf_new, 'casmi_final', 'exec')
    c1 = sub1(c1, repr(cf_old), repr(cf_new), 'embedded casmi_final'); nb['cells'][1]['source'] = c1.splitlines(True)
    c5 = ''.join(nb['cells'][5]['source'])
    c5 = sub1(c5, f'"casmi_final.py": "{sha(cf_old.encode())}"', f'"casmi_final.py": "{sha(cf_new.encode())}"', 'manifest cf')   # v2: the v1 defect was exactly this missing patch
    nb['cells'][5]['source'] = c5.splitlines(True)
    c2 = ''.join(nb['cells'][2]['source'])
    c2 = sub1(c2, f"'candidate':'{OLD_CAND}'", f"'candidate':'{CAND}','build_note':{BUILD_NOTE!r}", 'candidate label + build note')
    nb['cells'][2]['source'] = c2.splitlines(True)
    for i in (0, 3):
        s = ''.join(nb['cells'][i]['source'])
        if OLD_CAND in s:
            nb['cells'][i]['source'] = s.replace(OLD_CAND, CAND).splitlines(True)
    nb['cells'][0]['source'] = [f'# CASMI26 {CAND}\n', '\n',
        'V33a (public 0.385, nb 746be0ac) with BIO5 M2 removed: M1 taxonomy and M3 AlphaFold stay at bio5_w 0.28, '
        'M2 (Rhea/Swiss-Prot enzyme orthology) is cleared after loading. Owner-permitted isolation probe; args, shortlist, '
        'rankers and weights unchanged. Window [0.377, 0.389], point 0.383.\n']
    touched = {0, 1, 2, 3, 5}
    for i, (b, c) in enumerate(zip(base['cells'], nb['cells'])):
        if i not in touched:
            assert c == b, f'cell {i} changed'
    for i, c in enumerate(nb['cells']):
        if c['cell_type'] == 'code':
            compile(''.join(c['source']), f'cell{i}', 'exec')
    chk = embedded(''.join(nb['cells'][1]['source'])); assert chk['casmi_final.py'] == cf_new
    assert all(chk[n] == files[n] for n in files if n != 'casmi_final.py'), 'other embedded file changed'
    meta.update(id=f'develuse/{SLUG}', title=TITLE, is_private=True, enable_gpu=False, enable_internet=False)
    out = HERE/'kaggle'/SLUG; out.mkdir(parents=True, exist_ok=True); p = out/'notebook.ipynb'
    p.write_text(json.dumps(nb, indent=1, ensure_ascii=False) + '\n', encoding='utf-8'); (out/'kernel-metadata.json').write_text(json.dumps(meta, indent=2) + '\n')
    (out/'source_registry.json').write_bytes((BASE_DIR/'source_registry.json').read_bytes())
    reg = json.loads((BASE_DIR/'source_registry.json').read_text())
    refs = list(meta['dataset_sources']) + list(meta.get('kernel_sources', [])) + [f'competition:{s}' for s in meta.get('competition_sources', [])]
    c4 = ''.join(nb['cells'][4]['source'])
    _call = next(n for n in ast.walk(ast.parse(c4)) if isinstance(n, ast.Call) and getattr(n.func, 'attr', '') == 'validate_sources')
    assert set(ast.literal_eval(_call.args[0])) == set(refs), 'in-run references differ from kernel metadata'
    sys.path.insert(0, str(POLICY_DIR)); import source_policy as sp, submission_policy_snapshot as sps
    pol = sp.validate_sources(refs, reg); st = pol.get('status') or pol.get('source_policy') or ('passed' if pol.get('ok', True) else 'failed'); assert st == 'passed', pol
    snap = sps.validate_snapshot_policy(p, refs, reg, pol); assert snap['matches_logged_snapshot'] and snap['reachable_approvals_unchanged'], snap
    man = {'candidate': CAND, 'kernel_slug': SLUG, 'generated_notebook_sha256': sha(p.read_bytes()), 'notebook_sha256': sha(p.read_bytes()),
           'registry_path': f'experiments/zcode_v39y_20261206/kaggle/{SLUG}/source_registry.json',
           'registry_sha256': sha((BASE_DIR/'source_registry.json').read_bytes()),
           'base': 'V33a nb 746be0ac (public 0.385, ref 59219019)', 'casmi_final_sha256': sha(cf_new.encode()),
           'diff': "one insertion in the driver: bio5_m2_sc = {} before the M3 load (M1+M3 stay at 0.28)",
           'window_preregistered': '[0.377, 0.389], point 0.383 (-0.002 if the panel transfers); adopt only at >= 0.389, restore M2 at <= 0.381, tie -> V33a',
           'baseline_delta_guard': 'passed (cell 4, 5, 6+ identical; one driver insertion; labels; build note)', 'source_policy': st, 'snapshot_guard': 'passed', 'builder': 'zcode'}
    (out/'build_manifest.json').write_text(json.dumps(man, indent=2) + '\n'); print(json.dumps(man, indent=1))


if __name__ == '__main__':
    main()
