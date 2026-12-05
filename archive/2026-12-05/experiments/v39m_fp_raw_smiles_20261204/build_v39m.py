#!/usr/bin/env python3
"""V39m (Claude, 04-12; owner: "zoek nog eens naar fouten"; issue #15). V33a (public 0.385, nb 746be0ac) with ONE defect fix.

Defect (bug sweep 04-12, experiments/bugsweep_v33a_20261204):
- FPNet v7 learns Morgan-4096 bits of the train `normalized_smiles` (fpnet_train.py).
- casmi_final.py scored candidates on the tautomer-canonical, stereo-stripped feature SMILES:
  `C = np.stack([_fp4096(r['smiles']) ...])`, line 376. That C also feeds the CSI log-odds blend.
- RDKit tautomer canonicalisation changes the Morgan-4096 bits for 5.7% of train identities.
  For 5.5% the Tanimoto(raw, canonical) falls below 0.8.
- So for those molecules even the true structure is scored against bits it was never trained on.

Fix: fingerprint the candidate's original structure (`r['output_smiles']`, the exact catalogue / PubChem input string, the same
representation family as FPNet's labels and as the PubChem prefilter). Nothing else changes: candidate pools, rankers,
weights, BIO5 and fusion are as V33a.
Usage: python3 build_v39m.py [--push]
"""
from __future__ import annotations
import argparse, copy, hashlib, json, os, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; HERE = Path(__file__).resolve().parent
BASE_DIR = ROOT/'experiments/v33_bio5_m23_20261201/kaggle/casmi26-v33a-v26e-bio5-m23'
POLICY_DIR = ROOT/'experiments/final_notebook'
SLUG, CAND, TITLE = 'casmi26-v39m-v33a-fp-raw-smiles', 'V39m-V33a-FP-RawSMILES', 'CASMI26 V39m V33a FP Raw SMILES'
OLD_CAND = 'V33a-V26e-BIO5-M23'
OLD_LINE = "C = np.stack([_fp4096(r['smiles']) for r in records])"
NEW_LINE = "C = np.stack([_fp4096(r['output_smiles']) for r in records])   # V39m: FPNet label space (raw structure), not the tautomer-canonical feature SMILES"
sha = lambda b: hashlib.sha256(b).hexdigest()
_ap = argparse.ArgumentParser(); _ap.add_argument('--push', action='store_true'); ARGS = _ap.parse_args()


def embedded(cell_src):
    import ast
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
    cf_old = files['casmi_final.py']; assert sha(cf_old.encode()).startswith('86e9fd54')
    cf_new = sub1(cf_old, OLD_LINE, NEW_LINE, 'fp line'); compile(cf_new, 'casmi_final', 'exec')
    c1 = sub1(c1, repr(cf_old), repr(cf_new), 'embedded casmi_final'); nb['cells'][1]['source'] = c1.splitlines(True)
    c5 = ''.join(nb['cells'][5]['source'])
    c5 = sub1(c5, f'"casmi_final.py": "{sha(cf_old.encode())}"', f'"casmi_final.py": "{sha(cf_new.encode())}"', 'manifest cf')
    nb['cells'][5]['source'] = c5.splitlines(True)
    for k in (2, 3):
        s = ''.join(nb['cells'][k]['source'])
        if OLD_CAND in s:
            nb['cells'][k]['source'] = s.replace(OLD_CAND, CAND).splitlines(True)
    nb['cells'][0]['source'] = [f'# CASMI26 {CAND}\n', '\n', 'V33a (public 0.385, nb 746be0ac) with one defect fix: FPNet probability-Tanimoto and CSI log-odds '
                                'are computed on the original candidate structure (FPNet label space) instead of the tautomer-canonical feature SMILES. '
                                'Candidate pools, rankers, weights, BIO5 and fusion unchanged.\n']
    for i, (b, c) in enumerate(zip(base['cells'], nb['cells'])):
        if i not in (0, 1, 2, 3, 5):
            assert c == b, f'cell {i} changed'
    for i, c in enumerate(nb['cells']):
        if c['cell_type'] == 'code':
            compile(''.join(c['source']), f'cell{i}', 'exec')
    chk = embedded(''.join(nb['cells'][1]['source'])); assert chk['casmi_final.py'] == cf_new
    assert all(chk[n] == files[n] for n in files if n != 'casmi_final.py'), 'other embedded file changed'
    d = [l for l in cf_new.splitlines() if l not in cf_old.splitlines()]; assert len(d) == 1 and 'output_smiles' in d[0], d
    meta.update(id=f'develuse/{SLUG}', title=TITLE, is_private=True, enable_gpu=False, enable_internet=False)
    out = HERE/'kaggle'/SLUG; out.mkdir(parents=True, exist_ok=True); p = out/'notebook.ipynb'
    p.write_text(json.dumps(nb, indent=1, ensure_ascii=False) + '\n', encoding='utf-8'); (out/'kernel-metadata.json').write_text(json.dumps(meta, indent=2) + '\n')
    (out/'source_registry.json').write_bytes((BASE_DIR/'source_registry.json').read_bytes()); reg = json.loads((BASE_DIR/'source_registry.json').read_text())
    refs = list(meta['dataset_sources']) + list(meta.get('kernel_sources', [])) + [f'competition:{s}' for s in meta.get('competition_sources', [])]
    import ast as _ast
    c4 = ''.join(nb['cells'][4]['source'])
    _call = next(n for n in _ast.walk(_ast.parse(c4)) if isinstance(n, _ast.Call) and getattr(n.func, 'attr', '') == 'validate_sources')
    assert set(_ast.literal_eval(_call.args[0])) == set(refs), 'in-run references differ from kernel metadata'
    sys.path.insert(0, str(POLICY_DIR)); import source_policy as sp, submission_policy_snapshot as sps
    pol = sp.validate_sources(refs, reg); st = pol.get('status') or pol.get('source_policy') or ('passed' if pol.get('ok', True) else 'failed'); assert st == 'passed', pol
    snap = sps.validate_snapshot_policy(p, refs, reg, pol); assert snap['matches_logged_snapshot'] and snap['reachable_approvals_unchanged'], snap
    rp = out/'source_registry.json'
    man = {'candidate': CAND, 'kernel_slug': SLUG, 'notebook_sha256': sha(p.read_bytes()), 'registry_path': str(rp.relative_to(ROOT)), 'registry_sha256': sha(rp.read_bytes()),
           'base': 'V33a nb 746be0ac (public 0.385)', 'casmi_final_sha256': sha(cf_new.encode()), 'diff': 'casmi_final.py line 376 only: _fp4096(r[smiles]) -> _fp4096(r[output_smiles])',
           'baseline_delta_guard': 'passed (cells 4 and 6+ identical; one casmi_final line; manifest hash; labels)', 'source_policy': st, 'snapshot_guard': 'passed', 'builder': 'claude'}
    (out/'build_manifest.json').write_text(json.dumps(man, indent=2) + '\n'); print(json.dumps(man, indent=1))
    if ARGS.push:
        tok = Path.home()/'.kaggle/access_token'
        if tok.exists() and not os.environ.get('KAGGLE_API_TOKEN'):
            os.environ['KAGGLE_API_TOKEN'] = tok.read_text().strip()
        from kaggle.api.kaggle_api_extended import KaggleApi
        a = KaggleApi(); a.authenticate(); r = a.kernels_push(str(out)); print('PUSHED', getattr(r, 'ref', None), getattr(r, 'version_number', None), getattr(r, 'error', None))


if __name__ == '__main__':
    main()
