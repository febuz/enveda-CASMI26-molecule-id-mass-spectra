"""Build the engine-2 ranker kernel (Claude, 05-12; issue #56) from the same environment cell as the CPU contract notebook.

CPU kernel (no GPU queue, no GPU quota): the ranker needs only fp32 forward passes of the two frozen FP models for ~8,000
query spectra, then LightGBM. Inputs: the prepare kernel (prepared root) and the training kernel output (single.pt, merged.pt,
bit_prior.npy). Launch only after the training kernel is COMPLETE and the code has an independent review (no self launch).
"""
from pathlib import Path
import json, hashlib, subprocess

HERE = Path(__file__).resolve().parent
TRAINING = 'develuse/casmi26-full-own-fp-training-20261205'
nb = json.loads((HERE/'kaggle/casmi26-engine2-contract-20261205/notebook.ipynb').read_text())
setup = ''.join(nb['cells'][1]['source']).split('\n', 1)[1]
old_run = "subprocess.run([python,str(src/'test_contract.py')],check=True,timeout=600)"
old_pip = "'rdkit==2026.03.3'],check=True)"
assert setup.count(old_run) == 1 and setup.count(old_pip) == 1
command = """prepared=list(pathlib.Path('/kaggle/input').rglob('preparation_receipt.json'))
assert len(prepared)==1,prepared
models=list(pathlib.Path('/kaggle/input').rglob('single.pt'))
assert len(models)==1,models
assert (models[0].parent/'merged.pt').is_file() and (models[0].parent/'bit_prior.npy').is_file(),'training output incomplete'
subprocess.run([python,str(src/'ranker.py'),'--prepared',str(prepared[0].parent),'--models',str(models[0].parent),'--out','/kaggle/working/engine2_ranker','--config',str(src/'recovered_prepare/config.json'),'--max-seconds','10800'],check=True,timeout=11000)"""
setup = setup.replace(old_run, command).replace(old_pip, "'rdkit==2026.03.3','lightgbm==4.6.0'],check=True)")
setup = setup.replace('engine2_contract_source', 'engine2_ranker_source').replace('engine2_contract_env', 'engine2_ranker_env')
files = {str(p.relative_to(HERE)): p.read_text() for p in [HERE/'ranker.py', HERE/'runtime_contract.py', HERE/'vendor/fpmodel.py',
         HERE/'vendor/NOTICE', HERE/'vendor/LICENSE-SOURCE', *sorted((HERE/'recovered_prepare').iterdir())] if p.is_file()}
commit = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=HERE, text=True).strip()
binding = {'source_commit_before_build': commit, 'training_kernel': TRAINING,
           'source_hashes': {k: hashlib.sha256(v.encode()).hexdigest() for k, v in files.items()},
           'competitor_checkpoints': False, 'official_submission': False}
files['ranker_source_binding.json'] = json.dumps(binding, indent=2)
setup = setup.replace("'/kaggle/working/engine2_contract_source_hashes.json'", "'/kaggle/working/engine2_ranker_source_hashes.json'")
setup += "\nprint('ENGINE2_RANKER_FINISHED',flush=True)\n"
nb['cells'][0]['source'] = ('# Engine-2 ranker (own FP models)\nLightGBM LambdaRank on the six frozen engine-2 features; ranker-role spectra only, '
                            'dev for selection, holdout once after the freeze; same-role 10 ppm pools; mass-only, unlearned-FP and '
                            'spectrum-shuffle controls; train/dev gap. CPU, fp32. No competition submission.')
nb['cells'][1]['source'] = 'FILES='+repr(files)+'\n'+setup
slug = 'casmi26-engine2-ranker-20261205'; out = HERE/'kaggle'/slug; out.mkdir(parents=True, exist_ok=True)
(out/'notebook.ipynb').write_text(json.dumps(nb, indent=1)+'\n')
(out/'kernel-metadata.json').write_text(json.dumps({'id': 'develuse/'+slug, 'title': 'CASMI26 Engine2 Ranker 20261205',
    'code_file': 'notebook.ipynb', 'language': 'python', 'kernel_type': 'notebook', 'is_private': True, 'enable_gpu': False,
    'enable_internet': True, 'dataset_sources': [], 'kernel_sources': ['develuse/casmi26-own-fp-prepare-20261204', TRAINING],
    'competition_sources': []}, indent=2))
manifest = {**binding, 'builder': 'claude', 'notebook_sha256': hashlib.sha256((out/'notebook.ipynb').read_bytes()).hexdigest(),
            'launch_requires': ['training kernel COMPLETE with single.pt/merged.pt/bit_prior.npy', 'independent review of ranker.py'],
            'prereg': 'PREREGISTRATION_ENGINE2_INFERENCE.md'}
(out/'build_manifest.json').write_text(json.dumps(manifest, indent=2))
print(json.dumps({'folder': str(out), 'notebook_sha256': manifest['notebook_sha256']}))
