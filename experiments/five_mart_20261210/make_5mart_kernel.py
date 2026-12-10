#!/usr/bin/env python3
"""5mart phase 4: kernel folder (metadata, source registry with full dependency closure, build manifest) for a built notebook.

Sources = Safe-Max's sources + catalog-fp + tb-scorer-ltims + the E6 dataset. Registry = Safe-Max's registry + entries for the
new datasets; the closures of ishankarnick/casmi26-vt0 (catalog-fp's upstream) and of tb-scorer-ltims (fine-tuned from
sanpier/casmi-spectrum-model-v1) are copied verbatim from the Track B registries, so source_policy.validate_sources sees
reviewed entries all the way down; the arm is then reported as owner_exception_sanpier / track B (owner 10-12: accepted).
Usage: make_5mart_kernel.py --notebook NB --profile safe|riskon --e6-dataset develuse/SLUG --out DIR [--registry-extra extra.json]
"""
import argparse, hashlib, json, shutil
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
MAX_DIR = REPO / 'experiments/finalists_20261208/kaggle/finalist-1-safe-max'
TB = Path('/Users/develuse/Kaggle/CASMI/CASMI2026_wt_claude/experiments/trackb_sanpier_20261207/kaggle')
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
    ap.add_argument('--e6-dataset', required=True); ap.add_argument('--e6-evidence', required=True); ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--gpu', action='store_true', help='GPU kernel (default CPU while the weekly GPU quota is exhausted)'); a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    slug = 'finalist-1-safe-5mart' if a.profile == 'safe' else 'finalist-2-riskon-5mart'; title = 'Finalist-1-Safe-5mart' if a.profile == 'safe' else 'Finalist-2-RiskOn-5mart'
    md = json.load(open(MAX_DIR / 'kernel-metadata.json'))
    md.update({'id': f'develuse/{slug}', 'title': title, 'code_file': f'{slug}.ipynb'})
    if not a.gpu:   # Kaggle weekly GPU quota (45 h) reached 10-12 05:27Z: CPU kernel; notebook has CPU fallbacks (8b, E6 xgboost-cpu)
        md['enable_gpu'] = False; md.pop('machine_shape', None); md['keywords'] = [k for k in md.get('keywords', []) if k != 'gpu']
    md['dataset_sources'] = sorted(set(md['dataset_sources']) | {'develuse/casmi26-catalog-fp-20261207', 'develuse/casmi26-tb-scorer-ltims', a.e6_dataset})
    reg = json.load(open(MAX_DIR / 'source_registry.json'))
    tb_all = {}
    for p in sorted(TB.glob('*/source_registry.json')):
        tb_all.update({k: v for k, v in json.load(open(p)).items() if k not in tb_all})
    reg.update(closure(tb_all, ['ishankarnick/casmi26-vt0', 'develuse/casmi26-tb-scorer-ltims']))
    reg.update(NEW)
    reg[a.e6_dataset] = {'dependencies': ['competition:enveda-CASMI26-molecule-id-mass-spectra', 'develuse/casmi26-e5full-foldsafe'], 'nist_status': 'excluded_by_documented_lineage',
                         'evidence': a.e6_evidence}
    if a.profile == 'riskon':
        rc = json.load(open('/Users/develuse/Kaggle/CASMI/CASMI2026_wt_claude/experiments/finalists_20261208/kaggle/finalist-2-riskon-rc9-10/source_registry.json'))
        reg['_policy_profile'] = rc.get('_policy_profile', reg.get('_policy_profile'))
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
               'changes': ['5mart: Safe-Max + catalog-fp channel (catalog_vt, K 1700) + PubChem K1500 with window sidecar + E6 stage (feature factory + own xgboost) + ltims (shared fps) + hub',
                           'track B label via vt0 (catalog-fp) and ltims (sanpier spectrum model) closures; owner 10-12 accepted'],
               'build': {'script': 'experiments/five_mart_20261210/build_5mart.py', 'kernel_folder': 'experiments/five_mart_20261210/make_5mart_kernel.py'},
               'prereg': 'experiments/five_mart_20261210/PREREG_5MART.md'})
    (a.out / 'build_manifest.json').write_text(json.dumps(bm, indent=1) + '\n')
    print(json.dumps({'kernel': md['id'], 'sources': len(md['dataset_sources']) + len(md['kernel_sources']), 'registry_entries': len(reg), 'notebook_sha256': bm['notebook_sha256']}))


if __name__ == '__main__':
    main()
