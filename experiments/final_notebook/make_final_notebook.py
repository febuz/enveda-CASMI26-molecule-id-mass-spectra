"""Generate the final CASMI26 competition notebook (GPU, offline) around casmi_final.py.

Every cell maps to a block of chapter 45 of the monograph. Mode: KAGGLE_IS_COMPETITION_RERUN env or a test
file differing from the visible placeholder (sha256 below) -> full run; otherwise a commit run that pushes the
first 24 molecules through the full chain and the rest through the fallback path (valid file, low quota use).
Usage: python make_final_notebook.py <slug>   (inputs: library asset, fpnet, v3 analysis kernels must exist)
"""
from pathlib import Path
import ast, hashlib, json
from source_policy import validate_sources
BASE = Path(__file__).parent; ROOT = BASE.parents[1]
OLD, AUD, FPN = ROOT/'experiments/campaign_20261117', ROOT/'experiments/audit_20261119', ROOT/'experiments/fpnet_20261119'
GEN = ROOT/'experiments/generalization_20261118'
VISIBLE_SHA = '2fa29c4aa06e93b48e0cd6619fd2de3f4e956f0019d242141678b7287f2b43e0'   # visible test.parquet (400 mol / 1213 spectra)
FILES = {'numeric_contract.py': OLD, 'fragment_contract.py': OLD, 'polars_catalogue_inference.py': OLD, 'isolated_catalog_runtime.py': OLD,
         'competition_safe_inference.py': GEN, 'fragment_contract_v2.py': AUD, 'fragment_contract_v3.py': AUD, 'entropy_similarity.py': AUD, 'query_features.py': AUD,
         'fpnet_train.py': FPN, 'gpu_kernels.py': BASE, 'casmi_final.py': BASE}
TORCH = ["scipy", "lightgbm", "torch", "sympy", "mpmath", "networkx", "jinja2", "markupsafe", "filelock", "fsspec", "nvidia", "triton", "functorch", "torchgen"]


def cell(kind, text):
    c = {'cell_type': kind, 'metadata': {}, 'source': text.splitlines(True), 'id': hashlib.sha256(text.encode()).hexdigest()[:12]}
    if kind == 'code':
        c.update(execution_count=None, outputs=[])
    return c


def main(slug, fpnet_kernel='develuse/casmi26-fpnet-production', ranker_kernel='develuse/casmi26-audit-v4-analysis', gpu=True, full_limit_commit=24, own_only=False, pop_kernel=None, winner=None, expansion_kernel=None, expansion_gate=None, pubchem_kernel=None, pubchem_k=150, pubchem_popw=0., pubchem_k2=0, r1_theta=None, formula_reorder=False, t2_k=0):
    sources = "from pathlib import Path\nimport sys,os,subprocess,json,hashlib,time\nPROJECT=Path('/tmp/casmi_final');PROJECT.mkdir(exist_ok=True)\n"
    manifest = {}
    files = dict(FILES, **({'t2_regen.py': ROOT/'experiments/candidate_expansion'} if t2_k else {}))
    for name, folder in files.items():
        text = (folder/name).read_text(); ast.parse(text); manifest[name] = hashlib.sha256(text.encode()).hexdigest()
        sources += f"(PROJECT/{name!r}).write_text({text!r})\n"
    block0 = f'''# Block 0: configuration and mode detection
GPU={gpu!r};FULL_LIMIT_COMMIT={full_limit_commit!r}
INPUT,WORK=Path('/kaggle/input'),Path('/kaggle/working')
TEST=next(INPUT.rglob('test.parquet'))
TEST_SHA=hashlib.file_digest(TEST.open('rb'),'sha256').hexdigest()
IS_RERUN=bool(os.getenv('KAGGLE_IS_COMPETITION_RERUN')) or TEST_SHA!={VISIBLE_SHA!r}
FULL_LIMIT=0 if IS_RERUN else FULL_LIMIT_COMMIT
GPU_FLAG=['--gpu'] if GPU else []
print(json.dumps({{'rerun':IS_RERUN,'full_limit':FULL_LIMIT,'test_sha256':TEST_SHA}}))
'''
    block1 = '''# Block 1: offline software and integrity (RDKit pinned for the competition metric)
PINNED=PROJECT/'pinned'
dirs=sorted({str(p.parent) for p in INPUT.rglob('rdkit-2026.3.3-*.whl')});assert dirs
subprocess.run([sys.executable,'-m','pip','install','--no-index','--no-deps',*[x for d in dirs for x in ['--find-links',d]],'--target',str(PINNED),'rdkit==2026.3.3'],check=True)
ASSETS=next(INPUT.rglob('references.parquet')).parent
MODEL=next(p for p in INPUT.rglob('experimental_ranker.txt') if hashlib.file_digest(p.open('rb'),'sha256').hexdigest()=='e82e37753b61d1fc5a9ac1da665a25eac44fb7a97449e93ec30d9f0659a3c5ff')
CACHE=next(INPUT.rglob('structure_cache_manifest.json')).parent
LIB=next(INPUT.rglob('library_manifest.json')).parent
lib_manifest=json.loads((LIB/'library_manifest.json').read_text())
for name,item in lib_manifest['files'].items():
    assert hashlib.file_digest((LIB/name).open('rb'),'sha256').hexdigest()==item['sha256'],'library asset hash mismatch: '+name
FPNET=next(INPUT.rglob('fpnet_config.json')).parent
POPF=[p for p in INPUT.rglob('pool_popularity.csv')]
OWN_POPF=sorted(INPUT.rglob('own_pool_popularity.csv'), key=lambda p: 'prior-fast' not in str(p))   # prefer casmi26-own-prior-fast (v2, rule passed)
PCLD=sorted({str(p.parent) for p in INPUT.rglob('pubchem_own_0*.parquet')})
EXPS=sorted({str(p.parent) for p in INPUT.rglob('np_expansion_*.parquet')}); assert len(EXPS)<=1, f'ambiguous expansion inputs: {EXPS}'
PPF=sorted(INPUT.rglob('own_pool_popularity.parquet'), key=lambda p: 'prior-fast' not in str(p))
OWN_ONLY=__OWN_ONLY__   # zero-trust (owner 21-11): only own datasets/kernels + competition data may be attached
if OWN_ONLY:
    foreign=sorted({str(p) for p in INPUT.glob('*/*') if p.is_dir() and p.parent.name in ('datasets','notebooks','models') and p.name!='develuse'})
    assert not POPF and not foreign, f'zero-trust violation: {POPF} {foreign}'
RANKERS=[p.parent for p in INPUT.rglob('final_config.json')]
RANKER=RANKERS[0] if RANKERS else None      # no selected ranker attached -> driver default (V4 scoring)
print(json.dumps({'library_rows':lib_manifest['rows'],'fpnet':sorted(p.name for p in FPNET.glob('fpnet_*.pt')),'winner':json.loads((RANKER/'final_config.json').read_text())['winner'] if RANKER else 'V4 (default)'}))
'''
    run = f'''# Blocks 2-10: casmi_final.py (one isolated, pandas-free worker; CUDA visible)
args=['--test',str(TEST),'--assets',str(ASSETS),'--model',str(MODEL),'--cache',str(CACHE),'--library',str(LIB),
      '--fpnet',str(FPNET),'--out',str(WORK),'--budget','27000','--full-limit',str(FULL_LIMIT)]+(['--ranker-dir',str(RANKER)] if RANKER else [])+(['--pop',str(POPF[0])] if POPF else ['--pop',str(OWN_POPF[0])] if OWN_POPF else [])+__WINNER__+((['--expansion',EXPS[0]]+(['--parent-prior',str(PPF[0])] if PPF else [])) if EXPS else [])+__GATE__+((['--pubchem-layer',PCLD[0]]+__PCK__) if PCLD else [])+__R1T4__
t=time.time()
subprocess.run([sys.executable,str(PROJECT/'isolated_catalog_runtime.py'),'--worker',str(PROJECT/'casmi_final.py'),'--pinned',str(PINNED),*GPU_FLAG,
    '--extra-packages-json',{json.dumps(json.dumps(TORCH))},'--timeout-seconds','30000','--args-json',json.dumps(args)],check=True,timeout=30600)
audit=json.loads((WORK/'submission_audit.json').read_text());audit['wall_seconds']=time.time()-t
(WORK/'source_manifest.json').write_text(json.dumps({json.dumps(manifest)},indent=1))
print(json.dumps(audit,indent=1))
assert (WORK/'submission.csv').exists()
'''
    block1 = block1.replace('__OWN_ONLY__', repr(bool(own_only)))
    run = run.replace('__PCK__', repr(['--pubchem-k', str(pubchem_k)]+(['--pubchem-popw', str(pubchem_popw), '--pubchem-k2', str(pubchem_k2)] if pubchem_popw and pubchem_k2 else [])))
    run = run.replace('__R1T4__', repr((['--r1-theta', str(r1_theta)] if r1_theta is not None else [])+(['--formula-reorder'] if formula_reorder else [])+(['--t2-k', str(t2_k)] if t2_k else [])))
    run = run.replace('__WINNER__', repr(['--winner', winner] if winner else [])).replace('__GATE__', repr(['--expansion-gate', str(expansion_gate)] if expansion_gate is not None else []))
    for s in (sources, block0, block1, run):
        ast.parse(s)
    md = ('# CASMI26: class-validated library, fragment and fingerprint ranking\n\n'
          'Blocks follow chapter 45 of the project monograph. Offline, GPU (T4) for library search and the fingerprint network, '
          'CPU processes for RDKit work. Commit run: full chain for 24 molecules (validity check); scoring rerun: full chain for all.\n')
    chlog = (BASE/'CHANGELOG_DRIVER.md').read_text() if (BASE/'CHANGELOG_DRIVER.md').exists() else ''
    rows = [l for l in chlog.splitlines() if l.startswith('| 20')]
    flags = {'own_only': own_only, 'winner': winner, 'pop_kernel': pop_kernel, 'expansion_kernel': expansion_kernel, 'expansion_gate': expansion_gate,
             'pubchem_kernel': pubchem_kernel, 'pubchem_k': pubchem_k if pubchem_kernel else None, 'pubchem_popw': pubchem_popw if pubchem_kernel else None,
             'pubchem_k2': pubchem_k2 if pubchem_kernel else None, 'r1_theta': r1_theta, 'formula_reorder': formula_reorder, 't2_k': t2_k, 'gpu': gpu, 'full_limit_commit': full_limit_commit}
    attrib = ('## Attributie en wijzigingslog\n\nGegenereerd door `make_final_notebook.py`. Volledige bron: `experiments/final_notebook/CHANGELOG_DRIVER.md` '
              '(git). Actieve configuratie van dit notebook:\n\n' + '\n'.join(f'- `{k}` = `{v}`' for k, v in flags.items() if v not in (None, False)) +
              '\n\n| Datum | Auteur/agent | Wijziging | Waarom | Prereg | Bewijs |\n|---|---|---|---|---|---|\n' + '\n'.join(rows[-12:]) +
              '\n\nBronhashes van alle ingebedde bestanden staan in `source_manifest.json` (uitvoer).\n')
    cells = [cell('markdown', md), cell('markdown', attrib), cell('code', sources), cell('code', block0), cell('code', block1), cell('code', run)]
    folder = BASE/'kaggle'/slug; folder.mkdir(parents=True, exist_ok=True)
    (folder/'notebook.ipynb').write_text(json.dumps({'nbformat': 4, 'nbformat_minor': 5, 'metadata': {'kernelspec': {'name': 'python3', 'language': 'python',
        'display_name': 'Python 3'}, **({'accelerator': 'GPU'} if gpu else {})}, 'cells': cells}, indent=1))
    (folder/'kernel-metadata.json').write_text(json.dumps({'id': 'develuse/'+slug, 'title': slug.replace('-', ' '), 'code_file': 'notebook.ipynb',
        'language': 'python', 'kernel_type': 'notebook', 'is_private': True, 'enable_gpu': gpu, 'enable_tpu': False, 'enable_internet': False,
        'dataset_sources': ['develuse/casmi26-ensemble-assets']+([] if own_only else ['dmitriigluzdov/casmi26-pubchem-popularity-prior']), 'competition_sources': ['enveda-CASMI26-molecule-id-mass-spectra'],
        'kernel_sources': ['develuse/casmi26-fragment-ablation-and-audit', 'develuse/casmi26-canonical-structure-cache', 'develuse/casmi26-library-asset',
                           fpnet_kernel]+([ranker_kernel] if ranker_kernel else [])+([pop_kernel] if pop_kernel else [])+([expansion_kernel] if expansion_kernel else [])+([pubchem_kernel] if pubchem_kernel else [])}, indent=2))
    metadata = json.loads((folder/'kernel-metadata.json').read_text())
    registry = json.loads((BASE/'source_registry.json').read_text())
    refs = metadata['dataset_sources'] + metadata['kernel_sources'] + ['competition:'+c for c in metadata['competition_sources']]
    policy_report = validate_sources(refs, registry)
    policy_code = (BASE/'source_policy.py').read_text()
    policy_cell = "(PROJECT/'source_policy.py').write_text("+repr(policy_code)+")\n"
    policy_cell += "sys.path.insert(0,str(PROJECT))\nfrom source_policy import validate_sources\n"
    policy_cell += 'source_registry = '+repr(registry)+'\n'
    policy_cell += 'source_policy_report = validate_sources('+repr(refs)+', source_registry)\n'
    policy_cell += "print(json.dumps(source_policy_report))\n"
    policy_cell += "(WORK/'source_policy_audit.json').write_text(json.dumps(source_policy_report,indent=2))\n"
    ast.parse(policy_cell)
    notebook_path = folder/'notebook.ipynb'
    notebook = json.loads(notebook_path.read_text())
    notebook['cells'].insert(4, cell('code', policy_cell))
    notebook['cells'][0]['source'].append('\nDeclared input lineage is checked before inference. NIST-derived or unreviewed inputs are blocked. CASMI2022 is not enabled as a training or candidate source. Public data release receipts and source licenses are maintained separately.\n')
    notebook_path.write_text(json.dumps(notebook,indent=1))
    (folder/'source_policy_audit.json').write_text(json.dumps(policy_report,indent=2))
    print(folder)


if __name__ == '__main__':
    import argparse
    ap = argparse.ArgumentParser(); ap.add_argument('slug', nargs='?', default='casmi26-final-classvalidated')
    ap.add_argument('--fpnet-kernel', default='develuse/casmi26-fpnet-production'); ap.add_argument('--ranker-kernel', default='develuse/casmi26-audit-v4-analysis')
    ap.add_argument('--no-ranker', action='store_true'); ap.add_argument('--cpu', action='store_true'); ap.add_argument('--full-limit-commit', type=int, default=24)
    ap.add_argument('--pop-kernel', default=None, help='own prior kernel, e.g. develuse/casmi26-own-pubchem'); ap.add_argument('--winner', default=None)
    ap.add_argument('--expansion-kernel', default=None); ap.add_argument('--expansion-gate', type=float, default=None)
    ap.add_argument('--pubchem-kernel', default=None); ap.add_argument('--pubchem-k', type=int, default=150)
    ap.add_argument('--pubchem-popw', type=float, default=0., help='H1 amendment: top --pubchem-k2 by z(fp) + popw*pop (0 = FP-only top K)'); ap.add_argument('--pubchem-k2', type=int, default=0)
    ap.add_argument('--r1-theta', type=float, default=None); ap.add_argument('--formula-reorder', action='store_true'); ap.add_argument('--t2-k', type=int, default=0)
    ap.add_argument('--own-only', action='store_true', help='zero-trust: no third-party inputs (no documentation prior)')
    a = ap.parse_args()
    main(a.slug, a.fpnet_kernel, None if a.no_ranker else a.ranker_kernel, not a.cpu, a.full_limit_commit, a.own_only, a.pop_kernel, a.winner, a.expansion_kernel, a.expansion_gate, a.pubchem_kernel, a.pubchem_k, a.pubchem_popw, a.pubchem_k2, a.r1_theta, a.formula_reorder, a.t2_k)
