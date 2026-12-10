#!/usr/bin/env python3
"""5mart v2: kernel folder (metadata, source registry with full dependency closure, build manifest) for a built notebook.

Sources = Safe-Max's sources + catalog-fp + tb-scorer-ltims + the tail datasets (V39ag models, the xgboost 3.0.0 runtime wheel).
Registry = Safe-Max's registry + entries for the new datasets; the closures of ishankarnick/casmi26-vt0
(catalog-fp's upstream) and of tb-scorer-ltims (fine-tuned from sanpier/casmi-spectrum-model-v1) are copied verbatim from the
Track B registries, so source_policy.validate_sources sees reviewed entries all the way down; the arm is then reported as
owner_exception_sanpier / track B (owner 10-12: accepted). E6 (develuse/casmi26-e6-ranker-5mart) is gone (PREREG_5MART amendment 1).
CPU kernel by default (Kaggle weekly GPU quota exhausted).
E1U is out (main session 10-12). Usage: make_5mart_kernel.py --notebook NB --profile safe|riskon --out DIR [--v39ag-dataset SLUG
  --v39ag-evidence TXT] [--gpu]
"""
import argparse, hashlib, json, shutil, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(HERE))
import v39ag_port as VP

MAX_DIR = REPO / 'experiments/finalists_20261208/kaggle/finalist-1-safe-max'
TB = Path('/Users/develuse/Kaggle/CASMI/CASMI2026_wt_claude/experiments/trackb_sanpier_20261207/kaggle')
RC_REG = Path('/Users/develuse/Kaggle/CASMI/CASMI2026_wt_claude/experiments/finalists_20261208/kaggle/finalist-2-riskon-rc9-10/source_registry.json')
NEW = {'develuse/casmi26-catalog-fp-20261207': {'dependencies': ['ishankarnick/casmi26-vt0'], 'nist_status': 'excluded_by_documented_lineage',
                                               'evidence': 'zcode stage-1 catalog experiment (PREREGISTRATION_CATALOG.md): deterministic mass-stratified 9,021,886-row subset (seed 20261205, cap 10M) of the allowlisted ishankarnick/casmi26-vt0 tier (owner 03-12); catalog_build_report.json no_test_data true; README Apache-2.0'}}


def closure(registry, refs):
    out, todo = {}, list(refs)
    while todo:
        r = todo.pop()
        if r in out or r not in registry:
            continue
        out[r] = registry[r]; todo += [d for d in registry[r].get('dependencies', []) if not d.startswith(('competition:', 'source:'))]
    return out


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--notebook', type=Path, required=True); ap.add_argument('--profile', choices=['safe', 'riskon'], required=True)
    ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--v39ag-dataset', default=VP.V39AG_DATASET); ap.add_argument('--v39ag-evidence', default=VP.V39AG_EVIDENCE)
    ap.add_argument('--gpu', action='store_true', help='GPU kernel (default CPU while the weekly GPU quota is exhausted)'); a = ap.parse_args()
    tail_reg = VP.registry(a.v39ag_dataset, a.v39ag_evidence)
    a.out.mkdir(parents=True, exist_ok=True)
    slug = 'v39cd-safe-5mart' if a.profile == 'safe' else 'v39ce-riskon-5mart'; title = 'V39cd-Safe-5mart' if a.profile == 'safe' else 'V39ce-RiskOn-5mart'
    md = json.load(open(MAX_DIR / 'kernel-metadata.json'))
    md.update({'id': f'develuse/{slug}', 'title': title, 'code_file': f'{slug}.ipynb'})
    if not a.gpu:   # Kaggle weekly GPU quota (45 h) reached 10-12 05:27Z: CPU kernel; notebook has CPU paths (8b torch cpu, V39ag CPU inference)
        md['enable_gpu'] = False; md.pop('machine_shape', None); md['keywords'] = [k for k in md.get('keywords', []) if k != 'gpu']
    md['dataset_sources'] = sorted(set(md['dataset_sources']) | {'develuse/casmi26-catalog-fp-20261207', 'develuse/casmi26-tb-scorer-ltims'} | set(tail_reg))
    reg = json.load(open(MAX_DIR / 'source_registry.json'))
    tb_all = {}
    for p in sorted(TB.glob('*/source_registry.json')):
        tb_all.update({k: v for k, v in json.load(open(p)).items() if k not in tb_all})
    reg.update(closure(tb_all, ['ishankarnick/casmi26-vt0', 'develuse/casmi26-tb-scorer-ltims']))
    reg.update(NEW); reg.update(tail_reg)
    if a.profile == 'riskon':
        reg['_policy_profile'] = json.load(open(RC_REG)).get('_policy_profile', reg.get('_policy_profile'))
    else:
        reg['_policy_profile'] = dict(reg.get('_policy_profile', {}), allow_precomputed_vt0=True)
    missing = [s for s in md['dataset_sources'] + md['kernel_sources'] if s not in reg]
    assert not missing, f'unregistered sources: {missing}'
    shutil.copy(a.notebook, a.out / f'{slug}.ipynb')
    (a.out / 'kernel-metadata.json').write_text(json.dumps(md, indent=2) + '\n'); (a.out / 'source_registry.json').write_text(json.dumps(reg, indent=2) + '\n')
    nbj = json.loads((a.out / f'{slug}.ipynb').read_text())
    bm = json.load(open(MAX_DIR / 'build_manifest.json'))
    bm.update({'enable_gpu': bool(a.gpu), 'candidate': title, 'kernel': md['id'], 'notebook_sha256': hashlib.sha256((a.out / f'{slug}.ipynb').read_bytes()).hexdigest(), 'cell_count': len(nbj['cells']),
               'code_cells': sum(c['cell_type'] == 'code' for c in nbj['cells']), 'markdown_cells': sum(c['cell_type'] == 'markdown' for c in nbj['cells']),
               'registry_sha256': hashlib.sha256((a.out / 'source_registry.json').read_bytes()).hexdigest(), 'policy_profile': 'SAFE_COMPLIANT' if a.profile == 'safe' else 'RISK_ON_MAX',
               'tail_arms': ['v39ag'], 'v39ag_dataset': a.v39ag_dataset, 'lib_shield_tau': 0.8, 'grok28_on': False,
               'changes': ['5mart v2: Safe-Max + catalog-fp channel (catalog_vt, K 1700) + PubChem K1500 with window sidecar + ltims (shared fps) + hub',
                           'E6 removed (bus #2170 class-3 pop_e1 leak, PREREG_5MART amendment 1)',
                           f'V39ag clean top-100 reranker, spec-driven ({a.v39ag_dataset}; CPU inference; xgboost 3.0.0 wheel; CatBoost in a child process) as the last ranking step: library shield (production rank-1 dmax >= 0.80 keeps the list), else production rank 1 locked and V39ag order for ranks 2-25, rest in production order; grok28 hook off',
                           'E1U out (leak family pop_e1, not a rank-1 gate; main session 10-12)',
                           'wall-clock time guard (30600 s): Stage 8b and Stage 10b skip when elapsed + estimate exceeds the budget; finalize always runs',
                           'track B label via vt0 (catalog-fp) and ltims (sanpier spectrum model) closures; owner 10-12 accepted'],
               'build': {'script': 'experiments/five_mart_20261210/build_5mart.py', 'tail': 'experiments/five_mart_20261210/v39ag_port.py',
                         'kernel_folder': 'experiments/five_mart_20261210/make_5mart_kernel.py'},
               'prereg': 'experiments/five_mart_20261210/PREREG_5MART.md'})
    (a.out / 'build_manifest.json').write_text(json.dumps(bm, indent=1) + '\n')
    print(json.dumps({'kernel': md['id'], 'sources': len(md['dataset_sources']) + len(md['kernel_sources']), 'registry_entries': len(reg), 'notebook_sha256': bm['notebook_sha256']}))


if __name__ == '__main__':
    main()
