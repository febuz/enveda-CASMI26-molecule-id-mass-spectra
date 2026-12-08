"""Build V39z (V39s + UltraMS U-head channel) and its dry-run kernel (Claude, 06-12; PREREGISTRATION.md, RESULTS.md).

Inputs: develuse/casmi26-ultrams-unsup-fetch (COMPLETE: model.pt 33fee6cd + wheel ae28da50, receipt) and the dataset
develuse/casmi26-ultrams-head-20261206 (uhead.pt 68971f65 + head_config.json).
1. kaggle/casmi26-v39z-ultrams-dryrun: CPU, internet (pinned RDKit from PyPI); runs ums_channel.py on a copy of the V39s v1
   output -> the fused submission V39z must reproduce byte for byte.
2. kaggle/casmi26-v39z-v39s-ultrams: the V39s notebook, cells 1 and 5 byte-identical; cells 2/3 only the label; cell 4 gains the
   two UltraMS registry entries (both excluded_by_documented_lineage, so V39s's embedded source_policy.py is unchanged); one
   appended cell runs ums_channel.py offline with the pinned RDKit.
Base rule (PREREGISTRATION.md): V39s, because V39x has no LB score yet.
Usage: python build_v39z.py   (from a git checkout)
"""
from pathlib import Path
import ast, hashlib, json, subprocess

HERE = Path(__file__).resolve().parent; REPO = HERE.parents[1]
FETCH = 'develuse/casmi26-ultrams-unsup-fetch'; HEAD = 'develuse/casmi26-ultrams-head-20261206'
V39S = 'develuse/casmi26-v39s-v33a-library-hybrid'; COMP = 'competition:enveda-CASMI26-molecule-id-mass-spectra'
V39S_NB = 'experiments/c10_library_all_20261205/kaggle/casmi26-v39s-v33a-library-hybrid'
LABEL = 'V39z-V39s-UltraMS'
git = lambda *a: subprocess.check_output(['git', *a], cwd=REPO, text=True)
files = {'ums_channel.py': (HERE/'ums_channel.py').read_text(), 'ums_head_model.py': (HERE/'src/ums_head_model.py').read_text(),
         'build_pc_index.py': (REPO/'archive/2026-12-05/experiments/kaggle_ds/build_pc_index.py').read_text(),
         'fusion/fusion_cell.py': (REPO/'experiments/engine_fusion_20261205/fusion_cell.py').read_text()}
assert hashlib.sha256(files['build_pc_index.py'].encode()).hexdigest().startswith('5b94acf0'), 'build_pc_index.py differs from the pool-test copy'
WRITE = ("import pathlib\nUMS=pathlib.Path('/tmp/ums_step')\nfor _n,_t in UMS_FILES.items():\n"
         "    _p=UMS/_n;_p.parent.mkdir(parents=True,exist_ok=True);_p.write_text(_t)\n")
FIND = ("UDIR=next(p.parent for p in INPUT.rglob('ultrams_receipt.json') if 'casmi26-ultrams-unsup-fetch' in str(p))\n"
        "HDIR=next(p.parent for p in INPUT.rglob('head_config.json') if 'casmi26-ultrams-head-20261206' in str(p))\n")
ARGS = "['--test',str(TEST),'--work',str(WORK),'--ultrams',str(UDIR),'--head',str(HDIR),'--bpi',str(UMS/'build_pc_index.py'),'--fusion',str(UMS/'fusion')]"
v39s_registry = json.loads(git('show', f'origin/main:{V39S_NB}/source_registry.json'))
v39s_meta = json.loads(git('show', f'origin/main:{V39S_NB}/kernel-metadata.json'))
v39s_refs = v39s_meta['dataset_sources'] + v39s_meta['kernel_sources'] + ['competition:'+c for c in v39s_meta['competition_sources']]
REG = {FETCH: {'dependencies': [],
               'evidence': 'UltraMS-Unsupervised model.pt (HF dsadd4/UltraMS-Unsupervised, revision ecf8d5280f63, sha256 33fee6cd..., Apache-2.0) and the '
                           'ultrams 0.3.2.post1 wheel (PyPI, sha256 ae28da50...), downloaded byte-identical by experiments/ultrams_v39z_20261206/ums_fetch.py '
                           '(receipt ultrams_receipt.json). Pretraining (authors\' code and data cards): 160,641,162 MS/MS spectra from GNPS-labelled MassIVE '
                           'open-format files, label-free (masked peaks; RT and polarity from file metadata); the file list (Zenodo 10.5281/zenodo.23966050) '
                           'names raw experimental files only, no NIST or library files. Recorded gaps: the raw-file-to-shard code is not released; no '
                           'published corpus/test overlap check.',
               'nist_status': 'excluded_by_documented_lineage',
               'owner_decision': "06-12: 'ga voor de 4 hybride incl UltraMS voor inzending v39z'"},
       HEAD: {'dependencies': [COMP, FETCH],
              'evidence': 'Own U-head (uhead.pt sha256 68971f65...), trained on node2 only on the official CASMI26 train parquet (sha256 9423f90e...) with '
                          'the CAS9 fold-safe identity split (exclusions 0c1b5b28...), over frozen UltraMS embeddings; scripts in '
                          'experiments/ultrams_v39z_20261206/src (hashes in head_config.json); pre-registered pool proof passed (results/ums_pool_test.json).',
              'nist_status': 'excluded_by_documented_lineage'}}


def nb_doc(cells):
    return {'cells': [{'cell_type': t, 'metadata': {}, 'source': s, **({'execution_count': None, 'outputs': []} if t == 'code' else {})} for t, s in cells],
            'metadata': {'kernelspec': {'display_name': 'Python 3', 'language': 'python', 'name': 'python3'}, 'language_info': {'name': 'python'}},
            'nbformat': 4, 'nbformat_minor': 4}


def write_kernel(slug, nb, meta, extra, registry=None):
    out = HERE/'kaggle'/slug; out.mkdir(parents=True, exist_ok=True)
    (out/'notebook.ipynb').write_text(json.dumps(nb, indent=1) + '\n')
    if registry is not None:
        (out/'source_registry.json').write_text(json.dumps(registry, indent=2, sort_keys=True) + '\n')
        extra = {**extra, 'registry_path': str((out/'source_registry.json').relative_to(REPO)),
                 'registry_sha256': hashlib.sha256((out/'source_registry.json').read_bytes()).hexdigest(), 'source_policy': 'passed'}
    (out/'kernel-metadata.json').write_text(json.dumps({'id': 'develuse/'+slug, 'code_file': 'notebook.ipynb', 'language': 'python', 'kernel_type': 'notebook',
                                                         'is_private': True, 'enable_gpu': False, **meta}, indent=2))
    sha = hashlib.sha256((out/'notebook.ipynb').read_bytes()).hexdigest()
    (out/'build_manifest.json').write_text(json.dumps({'builder': 'claude', 'kernel_slug': slug, 'notebook_sha256': sha, 'generated_notebook_sha256': sha,
                                                        'enable_gpu': False, 'source_commit': git('rev-parse', 'HEAD').strip(), 'source_policy_ref': 'V39s embedded (unchanged)',
                                                        'ums_files': {k: hashlib.sha256(v.encode()).hexdigest() for k, v in files.items()}, **extra}, indent=2))
    return sha


dry = ("import subprocess,sys,shutil,pathlib,json,hashlib\n"
       "subprocess.run([sys.executable,'-m','pip','install','-q','rdkit==2026.3.3'],check=True)\n" + WRITE +
       "INPUT=pathlib.Path('/kaggle/input');TEST=next(INPUT.rglob('test.parquet'))\n" + FIND +
       "SRC=next(p.parent for p in INPUT.rglob('molecule_detail.jsonl') if 'v39s' in str(p))\n"
       "WORK=pathlib.Path('/kaggle/working');[shutil.copy(SRC/n,WORK/n) for n in ('submission.csv','molecule_detail.jsonl','submission_audit.json')]\n"
       f"r=subprocess.run([sys.executable,str(UMS/'ums_channel.py'),*{ARGS}],capture_output=True,text=True)\n"
       "print(r.stdout[-4000:]);print(r.stderr[-4000:]);assert r.returncode==0,'UltraMS dry run did not pass'\n"
       "print(json.dumps({'fused_submission_sha256':hashlib.sha256((WORK/'submission.csv').read_bytes()).hexdigest(),'main_submission_sha256':hashlib.sha256((WORK/'submission.main.csv').read_bytes()).hexdigest()}))\n")
sha_dry = write_kernel('casmi26-v39z-ultrams-dryrun', nb_doc([('markdown', '# V39z UltraMS dry run on the V39s output\nexperiments/ultrams_v39z_20261206/PREREGISTRATION.md; no submission.'),
                                                              ('code', 'UMS_FILES=' + repr(files) + '\n' + dry)]),
                       {'title': 'CASMI26 V39z UltraMS Dryrun', 'enable_internet': True, 'dataset_sources': [HEAD],
                        'kernel_sources': [V39S, FETCH], 'competition_sources': ['enveda-CASMI26-molecule-id-mass-spectra']},
                       {'purpose': 'dry run; fused output V39z must reproduce'})

nb = json.loads(git('show', f'origin/main:{V39S_NB}/notebook.ipynb')); meta = v39s_meta
assert len(nb['cells']) == 6 and ''.join(nb['cells'][0]['source']).startswith('# CASMI26 V39s-V33a-LibHybrid')
nb['cells'][0]['source'] = (f'# CASMI26 {LABEL}\n\nV39s-V33a-LibHybrid (nb 0b50013f) unchanged, then one UltraMS step: the frozen UltraMS-Unsupervised '
                            'encoder (develuse/casmi26-ultrams-unsup-fetch) plus our own U-head (develuse/casmi26-ultrams-head-20261206) score the 25 '
                            'candidates; scored candidates at ranks 2-25 reorder within their own slots (main top-1 frozen), fused with the fixed RRF '
                            'rule 7804457. Pre-registration, proof and replication: experiments/ultrams_v39z_20261206.\n')
for i in (2, 3):
    c = ''.join(nb['cells'][i]['source']); assert c.count("'candidate':'V39s-V33a-LibHybrid'") == 1
    nb['cells'][i]['source'] = c.replace("'candidate':'V39s-V33a-LibHybrid'", f"'candidate':'{LABEL}'")
c4 = ''.join(nb['cells'][4]['source'])
old_list = "'develuse/casmi26-library-asset-all', 'competition:enveda-CASMI26-molecule-id-mass-spectra'], source_registry)"
assert c4.count(old_list) == 1 and c4.startswith('source_registry = {')
c4 = c4.replace(old_list, f"'develuse/casmi26-library-asset-all', '{HEAD}', '{FETCH}', 'competition:enveda-CASMI26-molecule-id-mass-spectra'], source_registry)")
c4 = c4.replace('source_registry = {', 'source_registry = {' + ', '.join(f'{json.dumps(k)}: {json.dumps(v)}' for k, v in REG.items()) + ', ', 1)
nb['cells'][4]['source'] = c4
registry = ast.literal_eval(c4.split('\n', 1)[0].split('=', 1)[1].strip())
assert all(registry[k] == v for k, v in REG.items()) and all(registry[k] == v for k, v in v39s_registry.items())
embedded = [l for l in c4.split('\n') if l.startswith("(PROJECT/'source_policy.py').write_text(")]
assert len(embedded) == 1
POLICY = ast.literal_eval(embedded[0][len("(PROJECT/'source_policy.py').write_text("):-1]); ns = {}; exec(POLICY, ns)
cell6 = (f"# UltraMS step ({LABEL}): frozen UltraMS-Unsupervised + own U-head reorder scored candidates at ranks 2-25; fixed RRF fusion\n"
         "# Pre-registration and proof: experiments/ultrams_v39z_20261206 (PREREGISTRATION.md, RESULTS.md); generator: develuse/casmi26-ultrams-unsup-fetch\n" + WRITE + FIND +
         "import os as _os\n_env=dict(_os.environ);_env['PYTHONPATH']=str(PINNED)+(':'+_env['PYTHONPATH'] if _env.get('PYTHONPATH') else '')\n"
         f"_r=subprocess.run([sys.executable,str(UMS/'ums_channel.py'),*{ARGS}],capture_output=True,text=True,env=_env,timeout=5400)\n"
         "print(_r.stdout[-6000:]);print(_r.stderr[-3000:]);assert _r.returncode==0,'UltraMS step did not pass'\n"
         "_a=json.loads((WORK/'submission_audit.json').read_text());assert _a['status']=='passed'\n"
         "assert _a['submission_sha256']==hashlib.file_digest((WORK/'submission.csv').open('rb'),'sha256').hexdigest()\n"
         f"print(json.dumps({{'candidate':'{LABEL}','submission_sha256':_a['submission_sha256'],'fusion':_a['fusion']}}))\n")
nb['cells'].append({'cell_type': 'code', 'execution_count': None, 'metadata': {}, 'outputs': [], 'source': 'UMS_FILES=' + repr(files) + '\n' + cell6})
meta = {k: meta[k] for k in ('enable_internet', 'dataset_sources', 'kernel_sources', 'competition_sources')}
meta['dataset_sources'] = meta['dataset_sources'] + [HEAD]; meta['kernel_sources'] = meta['kernel_sources'] + [FETCH]; meta['title'] = 'CASMI26 V39z V39s UltraMS'
refs = meta['dataset_sources'] + meta['kernel_sources'] + ['competition:'+c for c in meta['competition_sources']]
policy = ns['validate_sources'](refs, registry)
listed = json.loads(c4[c4.index('validate_sources([')+len('validate_sources('):c4.index('], source_registry)')+1].replace("'", '"'))
assert sorted(refs) == sorted(listed), (sorted(set(refs) ^ set(listed)))
sha_full = write_kernel('casmi26-v39z-v39s-ultrams', nb, meta, {'candidate': LABEL, 'base': 'V39s nb 0b50013f', 'lb_window': [0.378, 0.405],
                         'prereg': 'experiments/ultrams_v39z_20261206/PREREGISTRATION.md', 'registry_added': sorted(REG),
                         'expected_policy_registry_sha256': policy['registry_sha256']}, registry=registry)
print(json.dumps({'dryrun_nb': sha_dry, 'v39z_nb': sha_full, 'policy': policy['source_policy']}))
