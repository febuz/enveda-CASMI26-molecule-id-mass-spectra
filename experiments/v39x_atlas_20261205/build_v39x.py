"""Build V39x (V39s + ICEBERG/GLACIER atlas fusion) and its dry-run kernel (Claude, 05-12; PREREGISTRATION_V39X.md).

Run only after develuse/casmi26-atlas-fetch-20261205 is COMPLETE (its output is a kernel source of both kernels).
1. kaggle/casmi26-v39x-atlas-dryrun: CPU, internet; runs atlas_rerank.py on a copy of the V39s v1 output -> the fused
   submission V39x must reproduce byte for byte.
2. kaggle/casmi26-v39x-v39s-atlas-fusion: the V39s notebook, cells 1 and 5 byte-identical; cells 2/3 only the label;
   cell 4 gains the atlas + V39s registry entries and the PR #65 source_policy.py (new nist_status for host-permitted
   NIST-trained predictions); one appended cell runs atlas_rerank.py offline with the pinned RDKit.
Usage: python build_v39x.py   (from a git checkout)
"""
from pathlib import Path
import ast, hashlib, json, subprocess, sys

HERE = Path(__file__).resolve().parent; REPO = HERE.parents[1]
FETCH = 'develuse/casmi26-atlas-fetch-20261205'; V39S = 'develuse/casmi26-v39s-v33a-library-hybrid'; COMP = 'competition:enveda-CASMI26-molecule-id-mass-spectra'
V39S_NB = 'experiments/c10_library_all_20261205/kaggle/casmi26-v39s-v33a-library-hybrid'
git = lambda *a: subprocess.check_output(['git', *a], cwd=REPO, text=True)
files = {n: (HERE/n).read_text() for n in ('atlas_lib.py', 'atlas_rerank.py')}
files['fusion/fusion_cell.py'] = (REPO/'experiments/engine_fusion_20261205/fusion_cell.py').read_text()
for ref in ('origin/main', 'origin/claude/source-policy-nist-predictions'):
    POLICY_NEW = git('show', f'{ref}:experiments/final_notebook/source_policy.py')
    if 'host_permitted_nist_trained_predictions' in POLICY_NEW:
        POLICY_REF = ref; break
else:
    raise SystemExit('PR #65 source_policy.py not found')
WRITE = ("import pathlib\nATL=pathlib.Path('/tmp/atlas_step')\nfor _n,_t in ATLAS_FILES.items():\n"
         "    _p=ATL/_n;_p.parent.mkdir(parents=True,exist_ok=True);_p.write_text(_t)\n")
v39s_registry = json.loads(git('show', f'origin/main:{V39S_NB}/source_registry.json'))
v39s_meta = json.loads(git('show', f'origin/main:{V39S_NB}/kernel-metadata.json'))
v39s_refs = v39s_meta['dataset_sources'] + v39s_meta['kernel_sources'] + ['competition:'+c for c in v39s_meta['competition_sources']]
REG = {FETCH: {'dependencies': [COMP, V39S],
               'evidence': 'Per-structure ICEBERG and GLACIER PubChem-atlas predictions for the V39s top-25 candidates, retrieved by '
                           'experiments/v39x_atlas_20261205/atlas_fetch.py from the public /api/query_smiles (iceberg-atlas-webui, MIT); '
                           'raw JSON bodies with sha256 in atlas_receipt.json. Authors: ICEBERG 2.1 trained on NIST23; GLACIER beta, training data '
                           'not stated; licensed NIST structures are not served.',
               'nist_status': 'host_permitted_nist_trained_predictions',
               'owner_exception': 'ICEBERG atlas: host ruling relayed by the owner 04-12 (retrieval code included); GLACIER atlas: owner 05-12, on the owner\'s responsibility',
               'retrieval_code': 'experiments/v39x_atlas_20261205/atlas_lib.py + atlas_fetch.py (embedded in develuse/casmi26-atlas-fetch-20261205)'},
       V39S: {'dependencies': v39s_refs, 'evidence': 'V39s-V33a-LibHybrid kernel output (nb 0b50013f, LB 0.385); used only to select which candidate '
                                                    'structures the atlas retrieval asks for', 'nist_status': 'excluded_by_documented_lineage'}}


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
                                                        'enable_gpu': False, 'source_commit': git('rev-parse', 'HEAD').strip(), 'source_policy_ref': POLICY_REF,
                                                        'atlas_files': {k: hashlib.sha256(v.encode()).hexdigest() for k, v in files.items()}, **extra}, indent=2))
    return sha


dry = ("import subprocess,sys,shutil,pathlib,json,hashlib\n"
       "subprocess.run([sys.executable,'-m','pip','install','-q','rdkit==2026.3.3'],check=True)\n" + WRITE +
       "INP=pathlib.Path('/kaggle/input');TEST=next(INP.rglob('test.parquet'))\n"
       "ATLAS=next(p.parent for p in INP.rglob('atlas_receipt.json') if 'atlas-fetch' in str(p))\n"
       "SRC=next(p.parent for p in INP.rglob('molecule_detail.jsonl') if 'v39s' in str(p))\n"
       "WORK=pathlib.Path('/kaggle/working');[shutil.copy(SRC/n,WORK/n) for n in ('submission.csv','molecule_detail.jsonl','submission_audit.json')]\n"
       "r=subprocess.run([sys.executable,str(ATL/'atlas_rerank.py'),'--test',str(TEST),'--work',str(WORK),'--atlas',str(ATLAS)],capture_output=True,text=True)\n"
       "print(r.stdout[-4000:]);print(r.stderr[-4000:]);assert r.returncode==0,'atlas dry run did not pass'\n"
       "print(json.dumps({'fused_submission_sha256':hashlib.sha256((WORK/'submission.csv').read_bytes()).hexdigest(),'main_submission_sha256':hashlib.sha256((WORK/'submission.main.csv').read_bytes()).hexdigest()}))\n")
sha_dry = write_kernel('casmi26-v39x-atlas-dryrun', nb_doc([('markdown', '# V39x atlas dry run on the V39s output\nPREREGISTRATION_V39X.md; no submission.'),
                                                            ('code', 'ATLAS_FILES=' + repr(files) + '\n' + dry)]),
                       {'title': 'CASMI26 V39x Atlas Dryrun', 'enable_internet': True, 'dataset_sources': [],
                        'kernel_sources': [V39S, FETCH], 'competition_sources': ['enveda-CASMI26-molecule-id-mass-spectra']},
                       {'purpose': 'dry run; fused output V39x must reproduce'})

nb = json.loads(git('show', f'origin/main:{V39S_NB}/notebook.ipynb')); meta = v39s_meta
assert len(nb['cells']) == 6 and ''.join(nb['cells'][0]['source']).startswith('# CASMI26 V39s-V33a-LibHybrid')
nb['cells'][0]['source'] = ('# CASMI26 V39x-V39s-AtlasFusion\n\nV39s-V33a-LibHybrid (nb 0b50013f) unchanged, then one atlas step: per candidate the ICEBERG and '
                            'GLACIER PubChem-atlas predictions (retrieved by develuse/casmi26-atlas-fetch-20261205, code in experiments/v39x_atlas_20261205) '
                            'are compared with the query spectra (greedy cosine), scored candidates reorder within their own slots, fused with the fixed '
                            'RRF rule 7804457. Pre-registration and replication: experiments/v39x_atlas_20261205.\n')
for i in (2, 3):
    c = ''.join(nb['cells'][i]['source']); assert c.count("'candidate':'V39s-V33a-LibHybrid'") == 1
    nb['cells'][i]['source'] = c.replace("'candidate':'V39s-V33a-LibHybrid'", "'candidate':'V39x-V39s-AtlasFusion'")
c4 = ''.join(nb['cells'][4]['source'])
old_list = "'develuse/casmi26-library-asset-all', 'competition:enveda-CASMI26-molecule-id-mass-spectra'], source_registry)"
POLICY_OLD = git('show', 'origin/main:experiments/final_notebook/source_policy.py') if POLICY_REF != 'origin/main' else None
assert c4.count(old_list) == 1 and c4.startswith('source_registry = {')
c4 = c4.replace(old_list, f"'develuse/casmi26-library-asset-all', '{FETCH}', 'competition:enveda-CASMI26-molecule-id-mass-spectra'], source_registry)")
c4 = c4.replace('source_registry = {', 'source_registry = {' + ', '.join(f'{json.dumps(k)}: {json.dumps(v)}' for k, v in REG.items()) + ', ', 1)
embedded = [l for l in c4.split('\n') if l.startswith("(PROJECT/'source_policy.py').write_text(")]
assert len(embedded) == 1
old_txt = ast.literal_eval(embedded[0][len("(PROJECT/'source_policy.py').write_text("):-1])
assert 'host_permitted' not in old_txt
c4 = c4.replace(embedded[0], "(PROJECT/'source_policy.py').write_text(" + repr(POLICY_NEW) + ")")
nb['cells'][4]['source'] = c4
registry = ast.literal_eval(c4.split('\n', 1)[0].split('=', 1)[1].strip())
assert all(registry[k] == v for k, v in REG.items()) and all(registry[k] == v for k, v in v39s_registry.items())
ns = {}; exec(POLICY_NEW, ns)
cell6 = ("# Atlas step (V39x): ICEBERG + GLACIER PubChem-atlas predictions reorder scored candidates; fixed RRF fusion (PREREGISTRATION_V39X.md)\n"
         "# Replication: develuse/casmi26-atlas-fetch-20261205 (atlas_fetch.py, atlas_lib.py) -> atlas_receipt.json (sha256 per body)\n" + WRITE +
         "ATLAS=next(p.parent for p in INPUT.rglob('atlas_receipt.json') if 'casmi26-atlas-fetch-20261205' in str(p))\n"
         "import os as _os\n_env=dict(_os.environ);_env['PYTHONPATH']=str(PINNED)+(':'+_env['PYTHONPATH'] if _env.get('PYTHONPATH') else '')\n"
         "_r=subprocess.run([sys.executable,str(ATL/'atlas_rerank.py'),'--test',str(TEST),'--work',str(WORK),'--atlas',str(ATLAS)],capture_output=True,text=True,env=_env,timeout=5400)\n"
         "print(_r.stdout[-6000:]);print(_r.stderr[-3000:]);assert _r.returncode==0,'atlas step did not pass'\n"
         "_a=json.loads((WORK/'submission_audit.json').read_text());assert _a['status']=='passed'\n"
         "assert _a['submission_sha256']==hashlib.file_digest((WORK/'submission.csv').open('rb'),'sha256').hexdigest()\n"
         "print(json.dumps({'candidate':'V39x-V39s-AtlasFusion','submission_sha256':_a['submission_sha256'],'fusion':_a['fusion']}))\n")
nb['cells'].append({'cell_type': 'code', 'execution_count': None, 'metadata': {}, 'outputs': [], 'source': 'ATLAS_FILES=' + repr(files) + '\n' + cell6})
meta = {k: meta[k] for k in ('enable_internet', 'dataset_sources', 'kernel_sources', 'competition_sources')}
meta['kernel_sources'] = meta['kernel_sources'] + [FETCH]; meta['title'] = 'CASMI26 V39x V39s Atlas Fusion'
refs = meta['dataset_sources'] + meta['kernel_sources'] + ['competition:'+c for c in meta['competition_sources']]
policy = ns['validate_sources'](refs, registry); assert policy['host_permitted_nist_trained_predictions'] == [FETCH]
listed = json.loads(c4[c4.index('validate_sources([')+len('validate_sources('):c4.index('], source_registry)')+1].replace("'", '"'))
assert sorted(refs) == sorted(listed)
sha_full = write_kernel('casmi26-v39x-v39s-atlas-fusion', nb, meta, {'candidate': 'V39x-V39s-AtlasFusion', 'base': 'V39s nb 0b50013f', 'lb_window': [0.375, 0.435],
                         'prereg': 'experiments/v39x_atlas_20261205/PREREGISTRATION_V39X.md', 'registry_added': sorted(REG),
                         'expected_policy_registry_sha256': policy['registry_sha256']}, registry=registry)
print(json.dumps({'dryrun_nb': sha_dry, 'v39x_nb': sha_full, 'policy_ref': POLICY_REF}))
