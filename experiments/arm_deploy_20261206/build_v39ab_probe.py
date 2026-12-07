"""Build V39ab-V39s-LockOnly-PROBE (V39s + E5 dump + probe_step) as a CPU Kaggle kernel (Claude, 7 December 2026).

Decision object: PREREG_P1_P3.md addendum "V39ab decomposition probe" (07-12). Base: the V39s notebook (nb 0b50013f),
the version whose LB (0.385) the probe decomposes. Changes to V39s:
* cell 1: casmi_final.py replaced by the V39aa patched driver (patch_driver.py: adds --e5-dump only; without the flag the
  driver is unchanged; with it the output is unchanged too, V39aa v1/v2: top1_changed_vs_driver 0);
* cells 0/2/3: label only; cell 4 (registry, source policy): unchanged, no new source;
* cell 5: driver args gain --e5-dump; source_manifest gets the patched driver sha;
* one appended cell: probe_step.py (locked views keep the driver row, every other view gets 'C').
Usage: python build_v39ab_probe.py   (from a git checkout; writes kaggle/casmi26-v39ab-v39s-lockonly-probe/)
"""
from pathlib import Path
import ast, hashlib, json, subprocess, sys

HERE = Path(__file__).resolve().parent; REPO = HERE.parents[1]
LABEL = 'V39ab-V39s-LockOnly-PROBE'; SLUG = 'casmi26-v39ab-v39s-lockonly-probe'
V39S_NB = 'experiments/c10_library_all_20261205/kaggle/casmi26-v39s-v33a-library-hybrid'
git = lambda *a: subprocess.check_output(['git', *a], cwd=REPO, text=True)
sha = lambda t: hashlib.sha256(t.encode() if isinstance(t, str) else t).hexdigest()

probe = (HERE / 'probe_step.py').read_text()
nb = json.loads(git('show', f'origin/main:{V39S_NB}/notebook.ipynb')); v39s_meta = json.loads(git('show', f'origin/main:{V39S_NB}/kernel-metadata.json'))
v39s_registry = json.loads(git('show', f'origin/main:{V39S_NB}/source_registry.json'))
assert len(nb['cells']) == 6 and ''.join(nb['cells'][0]['source']).startswith('# CASMI26 V39s-V33a-LibHybrid')
# cell 1: patched driver (same as V39aa)
c1 = ''.join(nb['cells'][1]['source']); key = "(PROJECT/'casmi_final.py').write_text("
line = [l for l in c1.split('\n') if l.startswith(key)]; assert len(line) == 1
drv = ast.literal_eval(line[0][len(key):-1]); assert sha(drv).startswith('cec8cb82094c4d74')
tmp_src, tmp_dst = HERE / '_drv_src.py', HERE / '_drv_dst.py'
tmp_src.write_text(drv); subprocess.check_call([sys.executable, str(HERE / 'patch_driver.py'), str(tmp_src), str(tmp_dst)], stdout=subprocess.DEVNULL)
drv2 = tmp_dst.read_text(); tmp_src.unlink(); tmp_dst.unlink()
nb['cells'][1]['source'] = c1.replace(line[0], key + repr(drv2) + ')')
nb['cells'][0]['source'] = (f'# CASMI26 {LABEL}\n\nLABELLED PROBE, not a candidate. V39s-V33a-LibHybrid (nb 0b50013f) with one driver flag (--e5-dump), '
                            'then probe_step.py: views whose E0 top-1 has a structural library hit (dmax >= 0.7) keep the V39s list; every other '
                            "view gets the single SMILES 'C' (methane, cannot be an answer). The LB is then the locked views' share of V39s's 0.385. "
                            'Pre-registration: experiments/joint_matrix_20261206/PREREG_P1_P3.md (V39ab probe addendum); code: experiments/arm_deploy_20261206.\n')
for i in (2, 3):
    c = ''.join(nb['cells'][i]['source']); assert c.count("'candidate':'V39s-V33a-LibHybrid'") == 1
    nb['cells'][i]['source'] = c.replace("'candidate':'V39s-V33a-LibHybrid'", f"'candidate':'{LABEL}'")
c4 = ''.join(nb['cells'][4]['source'])
registry = ast.literal_eval(c4.split('\n', 1)[0].split('=', 1)[1].strip())
assert all(registry[k] == v for k, v in v39s_registry.items()) and set(registry) == set(v39s_registry)
pk = "(PROJECT/'source_policy.py').write_text("
pl_ = [l for l in c4.split('\n') if l.startswith(pk)]; assert len(pl_) == 1
policy = ast.literal_eval(pl_[0][len(pk):-1]); ns = {}; exec(policy, ns)
# cell 5: driver flag + manifest sha
c5 = ''.join(nb['cells'][5]['source'])
a_old = "'--pubchem-k2','300']"; assert c5.count(a_old) == 1
c5 = c5.replace(a_old, "'--pubchem-k2','300','--e5-dump',str(WORK/'e5_dump.parquet')]")
m_old = '"casmi_final.py": "cec8cb82094c4d742bebde16203ccbd8e9c61acb1cd3030bef083ea3a0f07706"'; assert c5.count(m_old) == 1
c5 = c5.replace(m_old, f'"casmi_final.py": "{sha(drv2)}"')
nb['cells'][5]['source'] = c5
cell6 = (f"# Probe step ({LABEL}): locked views keep the V39s list, every other view gets 'C'\n"
         "# Pre-registration: experiments/joint_matrix_20261206/PREREG_P1_P3.md; code: experiments/arm_deploy_20261206/probe_step.py\n"
         "import pathlib\n_pp=pathlib.Path('/tmp/probe_step/probe_step.py');_pp.parent.mkdir(parents=True,exist_ok=True);_pp.write_text(PROBE_SRC)\n"
         "_r=subprocess.run([sys.executable,str(_pp),'--work',str(WORK),'--dump',str(WORK/'e5_dump.parquet')],capture_output=True,text=True,timeout=1800)\n"
         "print(_r.stdout[-4000:]);print(_r.stderr[-3000:]);assert _r.returncode==0,'Probe step did not pass'\n"
         "_a=json.loads((WORK/'submission_audit.json').read_text());assert _a['status']=='passed' and _a['probe_step']['molecules']==_a['molecules']\n"
         "assert _a['submission_sha256']==hashlib.file_digest((WORK/'submission.csv').open('rb'),'sha256').hexdigest()\n"
         f"print(json.dumps({{'candidate':'{LABEL}','submission_sha256':_a['submission_sha256'],'locked_views':_a['probe_step']['locked_views'],'masked_views':_a['probe_step']['masked_views']}}))\n")
nb['cells'].append({'cell_type': 'code', 'execution_count': None, 'metadata': {}, 'outputs': [], 'source': 'PROBE_SRC=' + repr(probe) + '\n' + cell6})
for c in nb['cells']:
    if c['cell_type'] == 'code':
        c['outputs'] = []; c['execution_count'] = None
meta = {k: v39s_meta[k] for k in ('enable_internet', 'dataset_sources', 'kernel_sources', 'competition_sources')}
meta['title'] = 'CASMI26 V39ab V39s LockOnly PROBE'
refs = meta['dataset_sources'] + meta['kernel_sources'] + ['competition:' + c for c in meta['competition_sources']]
pol = ns['validate_sources'](refs, registry)
out = HERE / 'kaggle' / SLUG; out.mkdir(parents=True, exist_ok=True)
(out / 'notebook.ipynb').write_text(json.dumps(nb, indent=1) + '\n')
(out / 'source_registry.json').write_text(json.dumps(registry, indent=2, sort_keys=True) + '\n')
(out / 'kernel-metadata.json').write_text(json.dumps({'id': 'develuse/' + SLUG, 'code_file': 'notebook.ipynb', 'language': 'python', 'kernel_type': 'notebook',
                                                      'is_private': True, 'enable_gpu': False, **meta}, indent=2))
nbsha = hashlib.sha256((out / 'notebook.ipynb').read_bytes()).hexdigest()
(out / 'build_manifest.json').write_text(json.dumps({
    'builder': 'claude', 'kernel_slug': SLUG, 'notebook_sha256': nbsha, 'generated_notebook_sha256': nbsha, 'enable_gpu': False,
    'source_commit': git('rev-parse', 'HEAD').strip(), 'candidate': LABEL, 'probe': True, 'base': 'V39s nb 0b50013f', 'driver_patched_sha256': sha(drv2),
    'probe_step_sha256': sha(probe), 'source_policy_sha256': sha(policy), 'prereg': 'experiments/joint_matrix_20261206/PREREG_P1_P3.md',
    'registry_path': str((out / 'source_registry.json').relative_to(REPO)), 'registry_sha256': hashlib.sha256((out / 'source_registry.json').read_bytes()).hexdigest(),
    'expected_policy_registry_sha256': pol['registry_sha256'], 'source_policy': pol['source_policy']}, indent=2))
print(json.dumps({'nb': nbsha, 'policy': pol['source_policy'], 'driver': sha(drv2)[:12], 'probe_step': sha(probe)[:12]}))
