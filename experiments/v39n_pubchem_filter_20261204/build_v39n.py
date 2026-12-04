#!/usr/bin/env python3
"""V39n (Claude, 04-12; owner: "Fix de pubchem venster filter"; issue #15). V39m (nb 91978cb9) + PubChem window filter fix.

The X7 PubChem channel shortlists a +-10 ppm PubChem window (median ~4-11k structures) to 300 candidates. In V33a/V39m it was
knownness-weighted twice:
  1. windows above 30,000 rows were cut to the 30,000 best-documented rows (sort by `pop` = ln SID + ln PMID)
     BEFORE any spectrum evidence was looked at;
  2. the 300 survivors were chosen by z(FPNet prob-Tanimoto) + 0.3 * pop.
Evidence that this is wrong for the hidden test:
  - V39e/V39f (03-12): adding a knownness term cost -0.031 on the public LB.
  - FRESHDEV, on which popw 0.3 was chosen (V14 DEV +0.016, LB +0.003 = noise), is biased towards well-documented
    reference-standard truths (AUDIT 03-12 12:50 UTC).
  - The FP-only shortlist (P2) was withdrawn on 30-11 only because its premise rested on visible-test locks. It was never tested
    on the LB.
Fix (selection only, same budget):
  - shortlist by FPNet probability-Tanimoto alone: --pubchem-popw 0 --pubchem-k 300, so K stays 300;
  - the pre-FP cap rises from 30,000 to 150,000 rows, so obscure structures in dense windows are no longer dropped by pop.
Unchanged: the final ranking (E5 rankers, w_pop 0.15 on the pop of every candidate), BIO5, the catalogue and expansion
pools, the V39m FP fix. Usage: python3 build_v39n.py [--push]
"""
from __future__ import annotations
import argparse, copy, hashlib, json, os, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; HERE = Path(__file__).resolve().parent
BASE_DIR = ROOT/'experiments/v39m_fp_raw_smiles_20261204/kaggle/casmi26-v39m-v33a-fp-raw-smiles'
POLICY_DIR = ROOT/'experiments/final_notebook'
SLUG, CAND, TITLE = 'casmi26-v39n-v39m-pubchem-fp-filter', 'V39n-V39m-PubChem-FPFilter', 'CASMI26 V39n V39m PubChem FP Filter'
OLD_CAND = 'V39m-V33a-FP-RawSMILES'
CAP_OLD = "if w.height > 30000:   # memory/time bound for extreme windows: keep the best-documented 30k\n                        w = w.sort('pop', descending=True).head(30000)"
CAP_NEW = ("if w.height > 150000:   # V39n: bound only truly extreme windows (was 30k by pop, which dropped obscure truths before any FP evidence)\n"
           "                        w = w.sort('pop', descending=True).head(150000)")
ARG_OLD = "'--pubchem-k','150','--pubchem-popw','0.3','--pubchem-k2','300'"
ARG_NEW = "'--pubchem-k','300','--pubchem-popw','0','--pubchem-k2','0'"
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
    raw = (BASE_DIR/'notebook.ipynb').read_bytes(); assert sha(raw).startswith('91978cb9'), 'V39m source changed'
    base = json.loads(raw); nb = copy.deepcopy(base); meta = json.loads((BASE_DIR/'kernel-metadata.json').read_text())
    c1 = ''.join(nb['cells'][1]['source']); files = embedded(c1)
    cf_old = files['casmi_final.py']; assert sha(cf_old.encode()).startswith('c9d60b15')
    cf_new = sub1(cf_old, CAP_OLD, CAP_NEW, 'cap'); compile(cf_new, 'casmi_final', 'exec')
    c1 = sub1(c1, repr(cf_old), repr(cf_new), 'embedded casmi_final'); nb['cells'][1]['source'] = c1.splitlines(True)
    c5 = ''.join(nb['cells'][5]['source'])
    c5 = sub1(c5, ARG_OLD, ARG_NEW, 'pubchem args')
    c5 = sub1(c5, f'"casmi_final.py": "{sha(cf_old.encode())}"', f'"casmi_final.py": "{sha(cf_new.encode())}"', 'manifest cf')
    nb['cells'][5]['source'] = c5.splitlines(True)
    for k in (2, 3):
        s = ''.join(nb['cells'][k]['source'])
        if OLD_CAND in s:
            nb['cells'][k]['source'] = s.replace(OLD_CAND, CAND).splitlines(True)
    nb['cells'][0]['source'] = [f'# CASMI26 {CAND}\n', '\n', 'V39m (V33a + FP raw-SMILES fix) with the PubChem window filter fixed: the 300-candidate shortlist '
                                'is chosen by FPNet probability-Tanimoto only (no popularity term), and dense windows are no longer cut to the 30k best-documented '
                                'rows before FP scoring (cap 150k). Final ranking, rankers, weights and BIO5 unchanged.\n']
    for i, (b, c) in enumerate(zip(base['cells'], nb['cells'])):
        if i not in (0, 1, 2, 3, 5):
            assert c == b, f'cell {i} changed'
    for i, c in enumerate(nb['cells']):
        if c['cell_type'] == 'code':
            compile(''.join(c['source']), f'cell{i}', 'exec')
    chk = embedded(''.join(nb['cells'][1]['source'])); assert chk['casmi_final.py'] == cf_new
    assert all(chk[n] == files[n] for n in files if n != 'casmi_final.py'), 'other embedded file changed'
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
           'base': 'V39m nb 91978cb9 (= V33a 0.385 + FP raw-SMILES fix)', 'casmi_final_sha256': sha(cf_new.encode()),
           'diff': "args --pubchem-k 300 --pubchem-popw 0 --pubchem-k2 0 (was 150/0.3/300); pre-FP window cap 30000 -> 150000",
           'baseline_delta_guard': 'passed (cells 4 and 6+ identical; one cap line; one args substring; manifest hash; labels)', 'source_policy': st, 'snapshot_guard': 'passed', 'builder': 'claude'}
    (out/'build_manifest.json').write_text(json.dumps(man, indent=2) + '\n'); print(json.dumps(man, indent=1))
    if ARGS.push:
        tok = Path.home()/'.kaggle/access_token'
        if tok.exists() and not os.environ.get('KAGGLE_API_TOKEN'):
            os.environ['KAGGLE_API_TOKEN'] = tok.read_text().strip()
        from kaggle.api.kaggle_api_extended import KaggleApi
        a = KaggleApi(); a.authenticate(); r = a.kernels_push(str(out)); print('PUSHED', getattr(r, 'ref', None), getattr(r, 'version_number', None), getattr(r, 'error', None))


if __name__ == '__main__':
    main()
