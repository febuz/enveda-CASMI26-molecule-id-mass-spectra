"""Build V39w (V39s + engine-2 single-model fusion) and its dry-run kernel (Claude, 05-12; PREREGISTRATION_V39W.md).

1. kaggle/casmi26-v39w-engine2-dryrun: CPU, internet; reads the V39s kernel output and the test file, runs
   engine2_single_rerank.py on a copy -> the fused submission V39w must reproduce byte for byte. Fast (minutes).
2. kaggle/casmi26-v39w-v39s-engine2-fusion: the V39s notebook byte-identical in cells 0-5 except
   (a) the source registry + validate_sources list gain the own single-model dataset (zero-trust develuse/*),
   (b) one appended cell that runs engine2_single_rerank.py with the pinned RDKit after the driver, offline.
Usage: python build_v39w.py   (from a git checkout; reads the V39s notebook from git main)
"""
from pathlib import Path
import hashlib, json, subprocess

HERE = Path(__file__).resolve().parent; REPO = HERE.parents[1]; E2 = REPO/'experiments/own_engine2_recovery_20261205'
SINGLE = 'develuse/casmi26-own-fp-single-20261205'; PREP = 'develuse/casmi26-own-fp-prepare-20261204'
V39S_NB = 'experiments/c10_library_all_20261205/kaggle/casmi26-v39s-v33a-library-hybrid'
git = lambda *a: subprocess.check_output(['git', *a], cwd=REPO, text=True)
files = {name: (E2/name).read_text() for name in ('engine2_single_rerank.py', 'runtime_contract.py', 'recovered_prepare/common.py',
                                                  'recovered_prepare/__init__.py', 'vendor/fpmodel.py', 'vendor/NOTICE', 'vendor/LICENSE-SOURCE')
         if (E2/name).is_file()}
files.setdefault('recovered_prepare/__init__.py', ''); files.setdefault('vendor/__init__.py', '')
files['fusion/fusion_cell.py'] = (REPO/'experiments/engine_fusion_20261205/fusion_cell.py').read_text()
WRITE = ("import pathlib\nE2=pathlib.Path('/tmp/engine2')\nfor _n,_t in E2_FILES.items():\n"
         "    _p=E2/_n;_p.parent.mkdir(parents=True,exist_ok=True);_p.write_text(_t)\n")
REG = {SINGLE: {'dependencies': [PREP], 'evidence': 'Own engine-2 single FPNet checkpoint: random initialization, own prepared official-train data only; step 18,000 of develuse/casmi26-full-own-fp-training-20261205 v1 (issue #56); dataset made by zcode (bus #1719)', 'nist_status': 'excluded_by_documented_lineage'},
       PREP: {'dependencies': ['competition:enveda-CASMI26-molecule-id-mass-spectra'], 'evidence': 'Own engine-2 preparation from the official train.parquet only (experiments/own_engine2_recovery_20261205/recovered_prepare, RECOVERY_MANIFEST.json)', 'nist_status': 'excluded_by_documented_lineage'}}


def nb_doc(cells):
    return {'cells': [{'cell_type': t, 'metadata': {}, 'source': s, **({'execution_count': None, 'outputs': []} if t == 'code' else {})} for t, s in cells],
            'metadata': {'kernelspec': {'display_name': 'Python 3', 'language': 'python', 'name': 'python3'}, 'language_info': {'name': 'python'}},
            'nbformat': 4, 'nbformat_minor': 4}


def write_kernel(slug, nb, meta, extra, registry=None):
    out = HERE/'kaggle'/slug; out.mkdir(parents=True, exist_ok=True)
    (out/'notebook.ipynb').write_text(json.dumps(nb, indent=1) + '\n')
    if registry is not None:   # frozen registry for the guard (submit_own: registry_path + registry_sha256 in the manifest)
        (out/'source_registry.json').write_text(json.dumps(registry, indent=2, sort_keys=True) + '\n')
        extra = {**extra, 'registry_path': str((out/'source_registry.json').relative_to(REPO)),
                 'registry_sha256': hashlib.sha256((out/'source_registry.json').read_bytes()).hexdigest(), 'source_policy': 'passed'}
    (out/'kernel-metadata.json').write_text(json.dumps({'id': 'develuse/'+slug, 'code_file': 'notebook.ipynb', 'language': 'python', 'kernel_type': 'notebook',
                                                         'is_private': True, 'enable_gpu': False, **meta}, indent=2))
    sha = hashlib.sha256((out/'notebook.ipynb').read_bytes()).hexdigest()
    (out/'build_manifest.json').write_text(json.dumps({'builder': 'claude', 'kernel_slug': slug, 'notebook_sha256': sha, 'generated_notebook_sha256': sha,
                                                        'enable_gpu': False, 'source_commit': git('rev-parse', 'HEAD').strip(),
                                                        'engine2_files': {k: hashlib.sha256(v.encode()).hexdigest() for k, v in files.items()}, **extra}, indent=2))
    return sha


# 1. dry run on the V39s output
dry = ("import subprocess,sys,shutil,pathlib,json,hashlib\n"
       "subprocess.run([sys.executable,'-m','pip','install','-q','rdkit==2026.3.3'],check=True)\n" + WRITE +
       "INP=pathlib.Path('/kaggle/input');TEST=next(INP.rglob('test.parquet'));MOD=next(INP.rglob('single.pt')).parent\n"
       "SRC=next(p.parent for p in INP.rglob('molecule_detail.jsonl') if 'v39s' in str(p))\n"
       "WORK=pathlib.Path('/kaggle/working');[shutil.copy(SRC/n,WORK/n) for n in ('submission.csv','molecule_detail.jsonl','submission_audit.json')]\n"
       "r=subprocess.run([sys.executable,str(E2/'engine2_single_rerank.py'),'--test',str(TEST),'--work',str(WORK),'--models',str(MOD)],capture_output=True,text=True)\n"
       "print(r.stdout[-4000:]);print(r.stderr[-4000:]);assert r.returncode==0,'engine-2 dry run did not pass'\n"
       "print(json.dumps({'fused_submission_sha256':hashlib.sha256((WORK/'submission.csv').read_bytes()).hexdigest(),'main_submission_sha256':hashlib.sha256((WORK/'submission.main.csv').read_bytes()).hexdigest()}))\n")
sha_dry = write_kernel('casmi26-v39w-engine2-dryrun', nb_doc([('markdown', '# V39w engine-2 dry run on the V39s output\nPREREGISTRATION_V39W.md; no submission.'),
                                                                ('code', 'E2_FILES=' + repr(files) + '\n' + dry)]),
                       {'title': 'CASMI26 V39w Engine2 Dryrun', 'enable_internet': True, 'dataset_sources': [SINGLE],
                        'kernel_sources': ['develuse/casmi26-v39s-v33a-library-hybrid'], 'competition_sources': ['enveda-CASMI26-molecule-id-mass-spectra']},
                       {'purpose': 'dry run; fused output V39w must reproduce'})

# 2. the full V39w notebook
nb = json.loads(git('show', f'origin/main:{V39S_NB}/notebook.ipynb')); meta = json.loads(git('show', f'origin/main:{V39S_NB}/kernel-metadata.json'))
assert len(nb['cells']) == 6
c0 = ''.join(nb['cells'][0]['source']); assert c0.startswith('# CASMI26 V39s-V33a-LibHybrid')
nb['cells'][0]['source'] = ('# CASMI26 V39w-V39s-Engine2Fusion\n\nV39s-V33a-LibHybrid (nb 0b50013f) unchanged, then one engine-2 step: the own single FPNet '
                            '(random init, own official-train data) reorders each molecule\'s 25 candidates by the contract LLR, fused with the fixed RRF rule '
                            '7804457. Pre-registration and replication: experiments/v39w_engine2_fusion_20261205.\n')
c2 = ''.join(nb['cells'][2]['source']); assert c2.count("'candidate':'V39s-V33a-LibHybrid'") == 1
nb['cells'][2]['source'] = c2.replace("'candidate':'V39s-V33a-LibHybrid'", "'candidate':'V39w-V39s-Engine2Fusion'")
c3 = ''.join(nb['cells'][3]['source']); assert c3.count("'candidate':'V39s-V33a-LibHybrid'") == 1
nb['cells'][3]['source'] = c3.replace("'candidate':'V39s-V33a-LibHybrid'", "'candidate':'V39w-V39s-Engine2Fusion'")
c4 = ''.join(nb['cells'][4]['source']); old_list = "'develuse/casmi26-library-asset-all', 'competition:enveda-CASMI26-molecule-id-mass-spectra'], source_registry)"
assert c4.count(old_list) == 1 and c4.startswith('source_registry = {')
c4 = c4.replace(old_list, f"'develuse/casmi26-library-asset-all', '{SINGLE}', 'competition:enveda-CASMI26-molecule-id-mass-spectra'], source_registry)")
c4 = c4.replace('source_registry = {', 'source_registry = {' + ', '.join(f'{json.dumps(k)}: {json.dumps(v)}' for k, v in REG.items()) + ', ', 1)
nb['cells'][4]['source'] = c4
import ast, sys
sys.path.insert(0, str(REPO/'experiments/final_notebook')); from source_policy import validate_sources
registry = ast.literal_eval(c4.split('\n', 1)[0].split('=', 1)[1].strip())   # the literal the notebook validates against
assert all(registry[k] == v for k, v in REG.items())
cell6 = ("# Engine-2 step (V39w): own single FPNet reorders the 25 candidates; fixed RRF fusion (PREREGISTRATION_V39W.md)\n" + WRITE +
         "E2_MODELS=next(p.parent for p in INPUT.rglob('single.pt') if 'casmi26-own-fp-single-20261205' in str(p))\n"
         "import os as _os\n_env=dict(_os.environ);_env['PYTHONPATH']=str(PINNED)+(':'+_env['PYTHONPATH'] if _env.get('PYTHONPATH') else '')\n"
         "_r=subprocess.run([sys.executable,str(E2/'engine2_single_rerank.py'),'--test',str(TEST),'--work',str(WORK),'--models',str(E2_MODELS)],capture_output=True,text=True,env=_env,timeout=3600)\n"
         "print(_r.stdout[-6000:]);print(_r.stderr[-3000:]);assert _r.returncode==0,'engine-2 step did not pass'\n"
         "_a=json.loads((WORK/'submission_audit.json').read_text());assert _a['status']=='passed' and _a['fusion']['short_lists']==0\n"
         "assert _a['submission_sha256']==hashlib.file_digest((WORK/'submission.csv').open('rb'),'sha256').hexdigest()\n"
         "print(json.dumps({'candidate':'V39w-V39s-Engine2Fusion','submission_sha256':_a['submission_sha256'],'fusion':_a['fusion']}))\n")
nb['cells'].append({'cell_type': 'code', 'execution_count': None, 'metadata': {}, 'outputs': [], 'source': 'E2_FILES=' + repr(files) + '\n' + cell6})
meta = {k: meta[k] for k in ('enable_internet', 'dataset_sources', 'kernel_sources', 'competition_sources')}
meta['dataset_sources'] = meta['dataset_sources'] + [SINGLE]; meta['title'] = 'CASMI26 V39w V39s Engine2 Fusion'
refs = meta['dataset_sources'] + meta['kernel_sources'] + ['competition:'+c for c in meta['competition_sources']]
policy = validate_sources(refs, registry); assert SINGLE in policy['checked_sources'] and PREP in policy['checked_sources']
assert sorted(refs) == sorted(json.loads(c4[c4.index('validate_sources([')+len('validate_sources('):c4.index('], source_registry)')+1].replace("'", '"')))
sha_full = write_kernel('casmi26-v39w-v39s-engine2-fusion', nb, meta, {'candidate': 'V39w-V39s-Engine2Fusion', 'base': 'V39s nb 0b50013f', 'lb_window': [0.380, 0.430],
                         'prereg': 'experiments/v39w_engine2_fusion_20261205/PREREGISTRATION_V39W.md', 'registry_added': sorted(REG),
                         'expected_policy_registry_sha256': policy['registry_sha256']}, registry=registry)
print(json.dumps({'dryrun_nb': sha_dry, 'v39w_nb': sha_full}))
