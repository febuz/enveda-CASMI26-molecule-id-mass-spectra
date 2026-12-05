#!/usr/bin/env python3
"""V27g = V27f (nb 8122c04a; V26e + F1a + N2 weights) with all five E5 rankers taken from R3 arm A2 (Claude, 30-11; AUDIT 'Pre-registration
V27g', issue #15). Changes on top of the exact V27f notebook, each asserted once:
  cell 3: RANKER / E5R4 / H2E resolve to the private dataset develuse/casmi26-r3-a2-rankers-20261130 (same layout as the frozen kernels);
  cell 4: embedded source_registry gains that dataset (dependencies = the panel/ranker lineage, all already registered);
  labels in cells 0/2/3; kernel metadata adds the dataset source. Driver code (cell 1) and arguments (cell 5) are byte-identical to V27f.
Guards: other cells identical; compile; source policy + snapshot guard on the new registry. Usage: python3 build_v27g.py [--push]"""
from __future__ import annotations
import ast, copy, hashlib, json, os, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; HERE = Path(__file__).resolve().parent
BASE_DIR = ROOT/'experiments/v27f_v26e_e5refit_20261130/kaggle/casmi26-v27f-v26e-e5refit-fast'
SLUG = 'casmi26-v27g-v27f-r3a2-rankers'; OUT_DIR = HERE/'kaggle'/SLUG; CAND = 'V27g-V27f-R3A2Rankers'; OLD = 'V27f-V26e-E5Refit-F1aFast'
DS = 'develuse/casmi26-r3-a2-rankers-20261130'; TAG = 'casmi26-r3-a2-rankers'; POLICY_DIR = ROOT/'experiments/final_notebook'
ENTRY = {'dependencies': ['competition:enveda-CASMI26-molecule-id-mass-spectra', 'develuse/casmi26-audit-v4-analysis', 'develuse/casmi26-h2e-rkfix',
                          'develuse/casmi26-h2g-regularized-ranker', 'develuse/casmi26-fragment-ablation-and-audit', 'develuse/casmi26-own-prior-fast',
                          'develuse/casmi26-quantized-np-library', 'develuse/casmi26-own-pubchem', 'develuse/casmi26-t9-expansion',
                          'develuse/casmi26-canonical-structure-cache', 'develuse/casmi26-fpnet-foldsafe-v5', 'develuse/casmi26-fpnet-v7-node2-a5000-20261128',
                          'develuse/casmi26-ensemble-assets'],
         'evidence': 'Own R3 arm A2 rankers (PROD Rplusfp + E_bal + E_spec + R4_extratrees bal/spec), unchanged recipes retrained on 1,110 fold-safe NP TRAIN '
                     'identities from competition train panels (harness_t9 with own assets); code experiments/r3_e5_scale_20261129/r3_e5_retrain.py --mode a2save; '
                     'read in reports via r3_a2save_report.json; issue #15; no external data.',
         'nist_status': 'excluded_by_documented_lineage'}
sha = lambda b: hashlib.sha256(b).hexdigest()


def sub1(s, old, new, what):
    assert s.count(old) == 1, (what, s.count(old)); return s.replace(old, new)


def main():
    raw = (BASE_DIR/'notebook.ipynb').read_bytes(); assert sha(raw).startswith('8122c04a'), 'V27f source changed'
    base = json.loads(raw); nb = copy.deepcopy(base); meta = json.loads((BASE_DIR/'kernel-metadata.json').read_text())
    c3 = ''.join(nb['cells'][3]['source'])
    VERIFY = ("# V27g: R3-A2 rankers (private dataset, nested layout as uploaded 30-11 18:24Z); verify every file hash against the manifest\n"
              f"_A2=next(p.parent for p in INPUT.rglob('r3_a2_manifest.json') if {TAG!r} in str(p)); _A2M=json.loads((_A2/'r3_a2_manifest.json').read_text())\n"
              "for _n,_h in _A2M['files'].items():\n"
              "    assert hashlib.file_digest((_A2/_n).open('rb'),'sha256').hexdigest()==_h,'A2 ranker hash mismatch: '+_n\n"
              "assert all(len(list((_A2/_v).glob('classmixed_ranker_seed*.txt')))==3 for _v in ('prod/rankers/Rplusfp','h2e/rankers/E_bal','h2e/rankers/E_spec','r4/rankers/R4_extratrees_bal','r4/rankers/R4_extratrees_spec'))\n")
    c3 = sub1(c3, "RANKERS=[p.parent for p in INPUT.rglob('final_config.json')]", VERIFY + "RANKERS=[_A2/'prod']", 'ranker')
    c3 = sub1(c3, "E5R4=next(p.parent for p in INPUT.rglob('h2g_regularized_report.json'))", "E5R4=_A2/'r4'", 'e5r4')
    c3 = sub1(c3, "H2E=next(p.parent for p in INPUT.rglob('h2e_report.json'))", "H2E=_A2/'h2e'", 'h2e')
    c3 = c3.replace(OLD, CAND); nb['cells'][3]['source'] = c3.splitlines(True)
    c4 = ''.join(nb['cells'][4]['source']); tree = ast.parse(c4)
    node = next(n for n in tree.body if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == 'source_registry' for t in n.targets))
    seg = ast.get_source_segment(c4, node.value); reg_emb = ast.literal_eval(node.value); assert DS not in reg_emb
    reg_emb[DS] = ENTRY; c4 = sub1(c4, seg, repr(reg_emb), 'registry literal')
    c4 = sub1(c4, "'develuse/casmi26-fpnet-v7-node2-a5000-20261128', 'competition:", f"'develuse/casmi26-fpnet-v7-node2-a5000-20261128', {DS!r}, 'competition:", 'in-run references')   # fix 30-11: in-run policy must cover the new dataset
    nb['cells'][4]['source'] = c4.splitlines(True)
    for k in (0, 2):
        s = ''.join(nb['cells'][k]['source'])
        if OLD in s:
            nb['cells'][k]['source'] = s.replace(OLD, CAND).splitlines(True)
    nb['cells'][0]['source'] = [f'# CASMI26 {CAND}\n', '\n', 'V27f (V26e + F1a fast path + cross-fitted E5 weights) with all five E5 rankers from R3 arm A2 '
                                '(retrained on 1,110 fold-safe NP TRAIN identities; A2+N2 vs V27f config: FRESHDEV +0.027, R3EVAL +0.032). Pools unchanged.\n']
    for i, (b, c) in enumerate(zip(base['cells'], nb['cells'])):
        if i not in (0, 2, 3, 4):
            assert c == b, f'cell {i} changed'
    for i, c in enumerate(nb['cells']):
        if c['cell_type'] == 'code':
            compile(''.join(c['source']), f'cell{i}', 'exec')
    meta.update(id=f'develuse/{SLUG}', title='CASMI26 V27g V27f R3A2 Rankers', is_private=True, enable_gpu=False, enable_internet=False)
    meta['dataset_sources'] = list(meta['dataset_sources']) + [DS]
    OUT_DIR.mkdir(parents=True, exist_ok=True); p = OUT_DIR/'notebook.ipynb'
    p.write_text(json.dumps(nb, indent=1, ensure_ascii=False) + '\n', encoding='utf-8'); (OUT_DIR/'kernel-metadata.json').write_text(json.dumps(meta, indent=2) + '\n')
    reg = json.loads((BASE_DIR/'source_registry.json').read_text()); reg[DS] = ENTRY; rp = OUT_DIR/'source_registry.json'; rp.write_text(json.dumps(reg, indent=1) + '\n')
    refs = list(meta['dataset_sources']) + list(meta.get('kernel_sources', [])) + [f'competition:{s}' for s in meta.get('competition_sources', [])]
    _call = next(n for n in ast.walk(ast.parse(c4)) if isinstance(n, ast.Call) and getattr(n.func, 'attr', '') == 'validate_sources')
    inrun = set(ast.literal_eval(_call.args[0])); assert inrun == set(refs), ('in-run references differ from kernel metadata', sorted(inrun ^ set(refs)))
    sys.path.insert(0, str(POLICY_DIR)); import source_policy as sp, submission_policy_snapshot as sps
    pol = sp.validate_sources(refs, reg); st = pol.get('source_policy'); assert st == 'passed', pol
    snap = sps.validate_snapshot_policy(p, refs, reg, pol); assert snap['matches_logged_snapshot'] and snap['reachable_approvals_unchanged'], snap
    man = {'candidate': CAND, 'kernel_slug': SLUG, 'notebook_sha256': sha(p.read_bytes()), 'registry_path': str(rp.relative_to(ROOT)), 'registry_sha256': sha(rp.read_bytes()),
           'base': 'V27f nb 8122c04a', 'rankers_dataset': DS, 'baseline_delta_guard': 'passed (cells 1,5+ identical to V27f; cell 3 asset paths, cell 4 registry, labels)',
           'source_policy': st, 'snapshot_guard': 'passed', 'inrun_references_equal_metadata': True, 'builder': 'claude'}
    (OUT_DIR/'build_manifest.json').write_text(json.dumps(man, indent=2) + '\n'); print(json.dumps(man, indent=1))
    if '--push' in sys.argv:
        tok = Path.home()/'.kaggle/access_token'
        if tok.exists() and not os.environ.get('KAGGLE_API_TOKEN'):
            os.environ['KAGGLE_API_TOKEN'] = tok.read_text().strip()
        from kaggle.api.kaggle_api_extended import KaggleApi
        a = KaggleApi(); a.authenticate(); r = a.kernels_push(str(OUT_DIR)); print('PUSHED', getattr(r, 'ref', None), getattr(r, 'version_number', None), getattr(r, 'error', None))


if __name__ == '__main__':
    main()
