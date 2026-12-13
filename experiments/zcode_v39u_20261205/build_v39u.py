#!/usr/bin/env python3
"""V39u (zcode, 05-12; issue #15). V33a (nb 746be0ac, public 0.385) + the PubChem window filter fix, measured on the clean base.

The X7 PubChem channel shortlists a +-10 ppm window (median ~4-11k structures) to candidates. In V33a that was
knownness-weighted twice (diagnosis: Claude, experiments/v39n_pubchem_filter_20261204/PREREGISTRATION.md, 04-12):
  1. windows above 30,000 rows were cut to the 30,000 best-documented rows (sort by pop = ln SID + ln PMID) BEFORE any
     spectrum evidence;
  2. the 300 survivors were chosen by z(FPNet prob-Tanimoto) + 0.3*pop.
LB evidence that this hurts the hidden test: knownness cost -0.031 (V39e/V39f, 03-12); FRESHDEV, on which popw 0.3 was
chosen, is biased towards well-documented reference standards; the FP-only shortlist was never measured on the LB.
V39n built exactly this fix on the raw-FP base V39m, which itself regressed -0.009 (V39m 0.376, V39l 0.376), so the
filter was never measured cleanly. V39u applies the same two edits to frozen V33a instead:
  - args '--pubchem-k','300','--pubchem-popw','0','--pubchem-k2','0' (shortlist by FPNet prob-Tanimoto only);
  - pre-FP window cap 30000 -> 150000 (pop sort only beyond 150k).
Unchanged: E5 rankers, w_pop 0.15, BIO5 0.28, catalogue/expansion pools, canonical fingerprints, everything else byte-equal.
Pre-registered window [0.375, 0.415] (point +0.006 = 0.391), decision rule as V39n. Usage: python3 build_v39u.py
"""
from __future__ import annotations
import ast, copy, hashlib, json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; HERE = Path(__file__).resolve().parent
BASE_DIR = ROOT/'experiments/v33_bio5_m23_20261201/kaggle/casmi26-v33a-v26e-bio5-m23'
POLICY_DIR = ROOT/'experiments/final_notebook'
SLUG, CAND, TITLE = 'casmi26-v39u-v33a-pubchem-fp-filter', 'V39u-V33a-PubChem-FPFilter', 'CASMI26 V39u V33a PubChem FP Filter'
OLD_CAND = 'V33a-V26e-BIO5-M23'
CAP_OLD = "if w.height > 30000:   # memory/time bound for extreme windows: keep the best-documented 30k\n                        w = w.sort('pop', descending=True).head(30000)"
CAP_NEW = ("if w.height > 150000:   # V39u: bound only truly extreme windows (was 30k by pop, which dropped obscure truths before any FP evidence)\n"
           "                        w = w.sort('pop', descending=True).head(150000)")
ARG_OLD = "'--pubchem-k','150','--pubchem-popw','0.3','--pubchem-k2','300'"
ARG_NEW = "'--pubchem-k','300','--pubchem-popw','0','--pubchem-k2','0'"
BUILD_NOTE = 'zcode own build 05-12 on frozen V33a 746be0ac: PubChem window filter fix (FP-only shortlist k300/popw0/k2 0, cap 150k), nothing else changed'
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
    cf_old = files['casmi_final.py']; cf_new = sub1(cf_old, CAP_OLD, CAP_NEW, 'cap'); compile(cf_new, 'casmi_final', 'exec')
    c1 = sub1(c1, repr(cf_old), repr(cf_new), 'embedded casmi_final'); nb['cells'][1]['source'] = c1.splitlines(True)
    c5 = ''.join(nb['cells'][5]['source'])
    c5 = sub1(c5, ARG_OLD, ARG_NEW, 'pubchem args')
    c5 = sub1(c5, f'"casmi_final.py": "{sha(cf_old.encode())}"', f'"casmi_final.py": "{sha(cf_new.encode())}"', 'manifest cf')
    nb['cells'][5]['source'] = c5.splitlines(True)
    c2 = ''.join(nb['cells'][2]['source'])
    c2 = sub1(c2, f"'candidate':'{OLD_CAND}'", f"'candidate':'{CAND}','build_note':{BUILD_NOTE!r}", 'candidate label + build note')
    nb['cells'][2]['source'] = c2.splitlines(True)
    for i in (0, 3):
        s = ''.join(nb['cells'][i]['source'])
        if OLD_CAND in s:
            nb['cells'][i]['source'] = s.replace(OLD_CAND, CAND).splitlines(True)
    nb['cells'][0]['source'] = [f'# CASMI26 {CAND}\n', '\n',
        'V33a (public 0.385, nb 746be0ac) with the PubChem window filter fixed: the 300-candidate shortlist is chosen by '
        'FPNet probability-Tanimoto only (no popularity term), and dense windows are no longer cut to the 30k best-documented '
        'rows before FP scoring (cap 150k). Final ranking, rankers, weights and BIO5 unchanged. Same two edits as Claude\'s '
        'V39n, measured on the clean V33a base instead of the regressing raw-FP base.\n']
    touched = {0, 1, 2, 3, 5}
    for i, (b, c) in enumerate(zip(base['cells'], nb['cells'])):
        if i not in touched:
            assert c == b, f'cell {i} changed'
        elif i in (1, 5):
            assert sum(1 for x, y in zip(b['source'], c['source']) if x != y) <= 3 or len(b['source']) != len(c['source']), f'cell {i} changed too much'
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
    man = {'candidate': CAND, 'kernel_slug': SLUG, 'generated_notebook_sha256': sha(p.read_bytes()), 'notebook_sha256': sha(p.read_bytes()), 'registry_path': f'experiments/zcode_v39u_20261205/kaggle/{SLUG}/source_registry.json',   # the copy shipped with this candidate
           'registry_sha256': sha((BASE_DIR/'source_registry.json').read_bytes()),
           'base': 'V33a nb 746be0ac (public 0.385, ref 59219019)', 'casmi_final_sha256': sha(cf_new.encode()),
           'diff': "args --pubchem-k 300 --pubchem-popw 0 --pubchem-k2 0 (was 150/0.3/300); pre-FP window cap 30000 -> 150000",
           'same_edits_as': "experiments/v39n_pubchem_filter_20261204 (CAP_NEW/ARG_NEW byte-equal), applied to frozen V33a instead of V39m",
           'window_preregistered': '[0.375, 0.415], point 0.391 (+0.006 vs V33a), decision rule as V39n PREREGISTRATION.md',
           'baseline_delta_guard': 'passed (cells 4, 6+ identical; one cap line; one args substring; manifest hash; labels; build note)', 'source_policy': st, 'snapshot_guard': 'passed', 'builder': 'zcode'}
    (out/'build_manifest.json').write_text(json.dumps(man, indent=2) + '\n'); print(json.dumps(man, indent=1))
    # cross-check against Claude's V39n build: only the raw-FP part of the embedded driver and the labels may differ
    vn = ROOT/'experiments/v39n_pubchem_filter_20261204/kaggle/casmi26-v39n-v39m-pubchem-fp-filter/notebook.ipynb'
    if vn.is_file():
        other = json.loads(vn.read_text())
        mine, theirs = embedded(''.join(nb['cells'][1]['source']))['casmi_final.py'], embedded(''.join(other['cells'][1]['source']))['casmi_final.py']
        cap_and_args = (CAP_NEW in mine) and (ARG_NEW in mine) and (CAP_NEW in theirs) and (ARG_NEW in theirs)
        print(json.dumps({'v39n_crosscheck': {'cap_and_args_present_in_both': cap_and_args,
                              'driver_differs_only_by_raw_fp': sum(1 for a, b in zip(mine.split('\n'), theirs.split('\n')) if a != b)}}))


if __name__ == '__main__':
    main()
