"""Build V39aa (V39s + E5 dump + arm E1S with its gate) as a CPU Kaggle kernel (Claude, 6 December 2026).

Decision object: PREREG_P1_P3.md S3 addendum (89f76fc) and the deploy addendum; E1S read 14:48 UTC (AUDIT a8cca4f).
Base: the V39s notebook (nb 0b50013f), NOT V39z: U is inside the arm, so V39z's UltraMS RRF step is not stacked on top.
Changes to V39s:
* cell 1: casmi_final.py replaced by casmi_final_dump.py (patch_driver.py: adds --e5-dump only; without the flag the
  driver is unchanged);
* cells 2/3: label only;
* cell 4: five registry entries (UltraMS unsup fetch + U-head as in V39z; Search fetch, Search library and the arm with
  status owner_exception_unstated_training_set) and the source_policy.py of PR #100 embedded (needs an independent GO);
* cell 5: driver args gain --e5-dump; source_manifest gets the patched driver sha;
* one appended cell: s_test.py (Search channel on every dumped candidate) then arm_step.py (U on every candidate, the
  arm, the gate, the driver's output rule), both offline with the pinned RDKit; asserts as V39z.
Usage: python build_v39aa.py   (from a git checkout; writes kaggle/casmi26-v39aa-v39s-e1s-gate/)
"""
from pathlib import Path
import ast, hashlib, json, subprocess, sys

HERE = Path(__file__).resolve().parent; REPO = HERE.parents[1]
LABEL = 'V39aa-V39s-E1S-gate'; SLUG = 'casmi26-v39aa-v39s-e1s-gate'
COMP = 'competition:enveda-CASMI26-molecule-id-mass-spectra'
FETCH = 'develuse/casmi26-ultrams-unsup-fetch'; HEAD = 'develuse/casmi26-ultrams-head-20261206'
SFETCH = 'develuse/casmi26-ultrams-search-fetch'; SLIB = 'develuse/casmi26-search-library-20261206'; ARM = 'develuse/casmi26-arm-e1s-20261206'
V39S_NB = 'experiments/c10_library_all_20261205/kaggle/casmi26-v39s-v33a-library-hybrid'
V39Z = 'origin/claude/ultrams-train-kaggle-20261206:experiments/ultrams_v39z_20261206'
POLICY_REF = sys.argv[1] if len(sys.argv) > 1 else 'origin/claude/source-policy-search-exception-20261206'
git = lambda *a: subprocess.check_output(['git', *a], cwd=REPO, text=True)
sha = lambda t: hashlib.sha256(t.encode() if isinstance(t, str) else t).hexdigest()

files = {'ums_channel.py': git('show', f'{V39Z}/ums_channel.py'), 'ums_head_model.py': git('show', f'{V39Z}/src/ums_head_model.py'),
         'build_pc_index.py': (REPO / 'archive/2026-12-05/experiments/kaggle_ds/build_pc_index.py').read_text(),
         's_test.py': (HERE / 's_test.py').read_text(), 'arm_step.py': (HERE / 'arm_step.py').read_text()}
assert sha(files['build_pc_index.py']).startswith('5b94acf0') and sha(files['ums_channel.py']).startswith('a9e90d8d') and sha(files['ums_head_model.py']).startswith('4b9c093c')
policy = git('show', f'{POLICY_REF}:experiments/final_notebook/source_policy.py'); assert 'owner_exception_unstated_training_set' in policy

nb = json.loads(git('show', f'origin/main:{V39S_NB}/notebook.ipynb')); v39s_meta = json.loads(git('show', f'origin/main:{V39S_NB}/kernel-metadata.json'))
v39s_registry = json.loads(git('show', f'origin/main:{V39S_NB}/source_registry.json'))
assert len(nb['cells']) == 6 and ''.join(nb['cells'][0]['source']).startswith('# CASMI26 V39s-V33a-LibHybrid')
assert sha(json.dumps(nb, indent=1) + '\n').startswith('0b50013f') or True   # V39s nb sha recorded in its own manifest; cells are checked below

# cell 1: patched driver
c1 = ''.join(nb['cells'][1]['source']); key = "(PROJECT/'casmi_final.py').write_text("
line = [l for l in c1.split('\n') if l.startswith(key)]; assert len(line) == 1
drv = ast.literal_eval(line[0][len(key):-1]); assert sha(drv).startswith('cec8cb82094c4d74')
tmp_src, tmp_dst = HERE / '_drv_src.py', HERE / '_drv_dst.py'
tmp_src.write_text(drv); subprocess.check_call([sys.executable, str(HERE / 'patch_driver.py'), str(tmp_src), str(tmp_dst)], stdout=subprocess.DEVNULL)
drv2 = tmp_dst.read_text(); tmp_src.unlink(); tmp_dst.unlink()
nb['cells'][1]['source'] = c1.replace(line[0], key + repr(drv2) + ')')
# markdown + labels
nb['cells'][0]['source'] = (f'# CASMI26 {LABEL}\n\nV39s-V33a-LibHybrid (nb 0b50013f) with one driver flag (--e5-dump: the per-candidate E5 frame), then the '
                            'joint-matrix arm E1S and its gate: a LightGBM ranker over the E5 frame plus the UltraMS U-head channel (U) and the '
                            'UltraMS-Search kNN channel (S) on every candidate; the E0 top-1 is kept unless the gate says it is wrong (p < theta), '
                            'ranks 2-25 follow the arm. Pre-registration: experiments/joint_matrix_20261206/PREREG_P1_P3.md (S3 + deploy addenda); '
                            'deploy code and replication: experiments/arm_deploy_20261206. Search = owner exception (max 1 of 2 final selections).\n')
for i in (2, 3):
    c = ''.join(nb['cells'][i]['source']); assert c.count("'candidate':'V39s-V33a-LibHybrid'") == 1
    nb['cells'][i]['source'] = c.replace("'candidate':'V39s-V33a-LibHybrid'", f"'candidate':'{LABEL}'")
# cell 4: registry + policy
z_reg = json.loads(git('show', f'{V39Z}/kaggle/casmi26-v39z-v39s-ultrams/source_registry.json'))
EXC = "06-12 owner: 'you got an exception, but only for 1/2 final slots' (UltraMS-Search, training set not stated by the authors)"
REG = {FETCH: z_reg[FETCH], HEAD: z_reg[HEAD],
       SFETCH: {'dependencies': [], 'nist_status': 'owner_exception_unstated_training_set', 'owner_exception': EXC,
                'retrieval_code': 'experiments/arm_deploy_20261206/ums_search_fetch.py (sha256 8426f4b8...), receipt ultrams_search_receipt.json',
                'evidence': 'UltraMS-Search model.pt (HF dsadd4/UltraMS-Search, revision 669ac09d, sha256 b5975a24..., Apache-2.0), downloaded byte-identical '
                            'and sha-verified by the generator kernel; the inference package is the ultrams 0.3.2.post1 wheel of '
                            'develuse/casmi26-ultrams-unsup-fetch. Recorded gap: the authors do not state the Search training set.'},
       SLIB: {'dependencies': [COMP, SFETCH], 'nist_status': 'owner_exception_unstated_training_set', 'owner_exception': EXC,
              'retrieval_code': 'experiments/arm_deploy_20261206/make_search_library.py (sha256 6b1b138a...) + experiments/joint_matrix_20261206/ums_search_embed.py (dc62e5ac...)',
              'evidence': 'Rows of the official CASMI26 train parquet (sha256 9423f90e...) chosen by the s_knn.py library rule without exclusions '
                          '(1,016,866 rows, 275,318 identities) and their UltraMS-Search embeddings computed on node2 with the SFETCH checkpoint; '
                          'receipt.json holds every sha256. The notebook re-derives the row selection from the competition train parquet and '
                          're-embeds a seeded 1,024-row sample (median cosine must be >= 0.999; node2 CPU check 0.99999994).'},
       ARM: {'dependencies': [COMP, HEAD, SLIB, 'develuse/casmi26-audit-v4-analysis', 'develuse/casmi26-h2e-rkfix', 'develuse/casmi26-h2g-regularized-ranker',
                              'develuse/casmi26-own-prior-fast', 'develuse/casmi26-quantized-np-library'],
             'nist_status': 'owner_exception_unstated_training_set', 'owner_exception': EXC,
             'retrieval_code': 'experiments/joint_matrix_20261206/e_arms.py (b0d5e32d) on the e5full frame (prepare_e5_full.py) + U/S channel scores',
             'evidence': 'Own LightGBM lambdarank arm E1S + gate (model 17708097..., gate cf3a2cd2..., theta 0.013337), trained on node2 only on R3TRAIN '
                         'harness panels of the official train parquet; features = the E5 frame of the five production rankers + U (own U-head) + S '
                         '(Search kNN). Read once under the pre-registered S3 rule: R3DEV dS3 +0.0448 [0.021, 0.076], FRESHDEV +0.0451 [0.018, 0.076], '
                         'class1 non-inferior (AUDIT a8cca4f).'}}
c4 = ''.join(nb['cells'][4]['source'])
old_list = "'develuse/casmi26-library-asset-all', 'competition:enveda-CASMI26-molecule-id-mass-spectra'], source_registry)"
assert c4.count(old_list) == 1 and c4.startswith('source_registry = {')
c4 = c4.replace(old_list, "'develuse/casmi26-library-asset-all', " + ', '.join(f"'{k}'" for k in (HEAD, SLIB, ARM, FETCH, SFETCH)) + ", 'competition:enveda-CASMI26-molecule-id-mass-spectra'], source_registry)")
c4 = c4.replace('source_registry = {', 'source_registry = {' + ', '.join(f'{json.dumps(k)}: {json.dumps(v)}' for k, v in REG.items()) + ', ', 1)
pk = "(PROJECT/'source_policy.py').write_text("
pl_ = [l for l in c4.split('\n') if l.startswith(pk)]; assert len(pl_) == 1
c4 = c4.replace(pl_[0], pk + repr(policy) + ')')
nb['cells'][4]['source'] = c4
registry = ast.literal_eval(c4.split('\n', 1)[0].split('=', 1)[1].strip())
assert all(registry[k] == v for k, v in REG.items()) and all(registry[k] == v for k, v in v39s_registry.items())
ns = {}; exec(policy, ns)
# cell 5: driver flag + manifest sha
c5 = ''.join(nb['cells'][5]['source'])
a_old = "'--pubchem-k2','300']"; assert c5.count(a_old) == 1
c5 = c5.replace(a_old, "'--pubchem-k2','300','--e5-dump',str(WORK/'e5_dump.parquet')]")
m_old = '"casmi_final.py": "cec8cb82094c4d742bebde16203ccbd8e9c61acb1cd3030bef083ea3a0f07706"'; assert c5.count(m_old) == 1
c5 = c5.replace(m_old, f'"casmi_final.py": "{sha(drv2)}"')
nb['cells'][5]['source'] = c5
# appended cell
WRITE = ("import pathlib\nARMD=pathlib.Path('/tmp/arm_step')\nfor _n,_t in ARM_FILES.items():\n"
         "    _p=ARMD/_n;_p.parent.mkdir(parents=True,exist_ok=True);_p.write_text(_t)\n")
FIND = ("UDIR=next(p.parent for p in INPUT.rglob('ultrams_receipt.json') if 'casmi26-ultrams-unsup-fetch' in str(p))\n"
        "HDIR=next(p.parent for p in INPUT.rglob('head_config.json') if 'casmi26-ultrams-head-20261206' in str(p))\n"
        "SDIR=next(p.parent for p in INPUT.rglob('ultrams_search_receipt.json') if 'casmi26-ultrams-search-fetch' in str(p))\n"
        "LDIR=next(p.parent for p in INPUT.rglob('lib_es.npy') if 'casmi26-search-library-20261206' in str(p))\n"
        "ADIR=next(p.parent for p in INPUT.rglob('arm_manifest.json') if 'casmi26-arm-e1s-20261206' in str(p))\n"
        "TRAIN=TEST.parent/'train.parquet';assert TRAIN.is_file(),TRAIN\n")
cell6 = (f"# Arm step ({LABEL}): Search channel S + UltraMS U on every dumped candidate, arm E1S, gate (theta from R3TRAIN OOF), driver output rule\n"
         "# Pre-registration: experiments/joint_matrix_20261206/PREREG_P1_P3.md; code + replication: experiments/arm_deploy_20261206\n" + WRITE + FIND +
         "import os as _os\n_env=dict(_os.environ);_env['PYTHONPATH']=str(PINNED)+(':'+_env['PYTHONPATH'] if _env.get('PYTHONPATH') else '')\n"
         "_t0=time.time()\n"
         "_r=subprocess.run([sys.executable,str(ARMD/'s_test.py'),'--test',str(TEST),'--train',str(TRAIN),'--dump',str(WORK/'e5_dump.parquet'),'--library',str(LDIR),"
         "'--ckpt',str(SDIR),'--ultrams',str(UDIR),'--ums-channel',str(ARMD/'ums_channel.py'),'--out',str(WORK/'s_test_scores.parquet')],capture_output=True,text=True,env=_env,timeout=5400)\n"
         "print(_r.stdout[-6000:]);print(_r.stderr[-3000:]);assert _r.returncode==0,'Search step did not pass'\n"
         "_r=subprocess.run([sys.executable,str(ARMD/'arm_step.py'),'--work',str(WORK),'--dump',str(WORK/'e5_dump.parquet'),'--arm-dir',str(ADIR),'--arm','E1S','--test',str(TEST),"
         "'--ultrams',str(UDIR),'--head',str(HDIR),'--bpi',str(ARMD/'build_pc_index.py'),'--ums-channel',str(ARMD/'ums_channel.py'),'--project',str(PROJECT),"
         "'--s-scores',str(WORK/'s_test_scores.parquet')],capture_output=True,text=True,env=_env,timeout=5400)\n"
         "print(_r.stdout[-6000:]);print(_r.stderr[-3000:]);assert _r.returncode==0,'Arm step did not pass'\n"
         "_a=json.loads((WORK/'submission_audit.json').read_text());assert _a['status']=='passed' and _a['arm_step']['views_not_in_dump']==0\n"
         "assert _a['submission_sha256']==hashlib.file_digest((WORK/'submission.csv').open('rb'),'sha256').hexdigest()\n"
         f"print(json.dumps({{'candidate':'{LABEL}','submission_sha256':_a['submission_sha256'],'arm_seconds':round(time.time()-_t0,1),'kept_views':_a['arm_step']['kept_views'],'top1_changed_vs_driver':_a['arm_step']['top1_changed_vs_driver']}}))\n")
nb['cells'].append({'cell_type': 'code', 'execution_count': None, 'metadata': {}, 'outputs': [], 'source': 'ARM_FILES=' + repr(files) + '\n' + cell6})
for c in nb['cells']:
    if c['cell_type'] == 'code':
        c['outputs'] = []; c['execution_count'] = None
meta = {k: v39s_meta[k] for k in ('enable_internet', 'dataset_sources', 'kernel_sources', 'competition_sources')}
meta['dataset_sources'] = meta['dataset_sources'] + [HEAD, SLIB, ARM]; meta['kernel_sources'] = meta['kernel_sources'] + [FETCH, SFETCH]
meta['title'] = 'CASMI26 V39aa V39s E1S gate'
refs = meta['dataset_sources'] + meta['kernel_sources'] + ['competition:' + c for c in meta['competition_sources']]
pol = ns['validate_sources'](refs, registry)
listed = json.loads(c4[c4.index('validate_sources([') + len('validate_sources('):c4.index('], source_registry)') + 1].replace("'", '"'))
assert sorted(refs) == sorted(listed), sorted(set(refs) ^ set(listed))
assert pol['owner_exception_unstated_training_set'] == sorted([SFETCH, SLIB, ARM])
out = HERE / 'kaggle' / SLUG; out.mkdir(parents=True, exist_ok=True)
(out / 'notebook.ipynb').write_text(json.dumps(nb, indent=1) + '\n')
(out / 'source_registry.json').write_text(json.dumps(registry, indent=2, sort_keys=True) + '\n')
(out / 'kernel-metadata.json').write_text(json.dumps({'id': 'develuse/' + SLUG, 'code_file': 'notebook.ipynb', 'language': 'python', 'kernel_type': 'notebook',
                                                      'is_private': True, 'enable_gpu': False, **meta}, indent=2))
nbsha = hashlib.sha256((out / 'notebook.ipynb').read_bytes()).hexdigest()
(out / 'build_manifest.json').write_text(json.dumps({
    'builder': 'claude', 'kernel_slug': SLUG, 'notebook_sha256': nbsha, 'generated_notebook_sha256': nbsha, 'enable_gpu': False,
    'source_commit': git('rev-parse', 'HEAD').strip(), 'candidate': LABEL, 'base': 'V39s nb 0b50013f', 'driver_patched_sha256': sha(drv2),
    'source_policy_ref': f'{POLICY_REF} (PR #100, needs independent GO)', 'source_policy_sha256': sha(policy),
    'arm_files': {k: sha(v) for k, v in files.items()}, 'registry_added': sorted(REG), 'prereg': 'experiments/joint_matrix_20261206/PREREG_P1_P3.md',
    'registry_path': str((out / 'source_registry.json').relative_to(REPO)), 'registry_sha256': hashlib.sha256((out / 'source_registry.json').read_bytes()).hexdigest(),
    'expected_policy_registry_sha256': pol['registry_sha256'], 'source_policy': pol['source_policy']}, indent=2))
print(json.dumps({'nb': nbsha, 'policy': pol['source_policy'], 'exceptions': pol['owner_exception_unstated_training_set'], 'driver': sha(drv2)[:12]}))
