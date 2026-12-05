"""Build the single authorized full GPU campaign from CPU-verified source."""
from pathlib import Path
import json, hashlib, subprocess

HERE=Path(__file__).resolve().parent
cpu=HERE/'kaggle/casmi26-engine2-contract-20261205'
nb=json.loads((cpu/'notebook.ipynb').read_text())
old=''.join(nb['cells'][1]['source'])
setup=old.split('\n',1)[1]
assert setup.count("subprocess.run([python,str(src/'test_contract.py')],check=True,timeout=600)")==1
command="""prepared=list(pathlib.Path('/kaggle/input').rglob('preparation_receipt.json'))
assert len(prepared)==1,prepared
subprocess.run([python,'-c','import torch; assert torch.cuda.is_available(); print({"torch":str(torch.__version__),"cuda":torch.version.cuda,"device_count":torch.cuda.device_count(),"gpu":torch.cuda.get_device_name()})'],check=True)
subprocess.run([python,str(src/'train.py'),'--prepared',str(prepared[0].parent),'--out','/kaggle/working/own_fp_models','--config',str(src/'recovered_prepare/config.json')],check=True,timeout=16500)"""
setup=setup.replace("subprocess.run([python,str(src/'test_contract.py')],check=True,timeout=600)",command)
setup=setup.replace('engine2_contract_source','engine2_training_source').replace('engine2_contract_env','engine2_training_env')
files={str(p.relative_to(HERE)):p.read_text() for p in [HERE/'train.py',HERE/'runtime_contract.py',
       HERE/'vendor/fpmodel.py',HERE/'vendor/NOTICE',HERE/'vendor/LICENSE-SOURCE',
       *sorted((HERE/'recovered_prepare').iterdir())] if p.is_file()}
# Pre-launch gate (Claude 05-12, owner: 'werk de preventies uit'): the 05-12 GPU run died on a routine fp16 GradScaler overflow
# (train.py raised on the first nonfinite gradient). Refuse to build a GPU campaign from an unhardened trainer.
_train_src=files['train.py']
assert "raise FloatingPointError('nonfinite gradient')" not in _train_src,'pre-launch gate: train.py must let GradScaler skip overflowed steps'
for _marker in ('MAX_CONSECUTIVE_SKIPS',"RUN_STATS['forward_overflow_batches']","RUN_STATS['validation_fp32_fallbacks']"):
    assert _marker in _train_src,'pre-launch gate: overflow hardening missing: '+_marker
commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=HERE,text=True).strip()
binding={'source_commit_before_gpu_build':commit,'cpu_contract':'develuse/casmi26-engine2-contract-20261205/1',
         'source_hashes':{k:hashlib.sha256(v.encode()).hexdigest() for k,v in files.items()},
         'own_initialization':True,'competitor_checkpoints':False,'official_submission':False}
files['training_source_binding.json']=json.dumps(binding,indent=2)
setup += "\nprint('FULL_FP_TRAINING_FINISHED',flush=True)\n"
nb['cells'][0]['source']='# Full own FPNet GPU training\nTwo full-width512/six-layer models: single and merged. Own prepared official-train data and random weights. No competitor checkpoints, holdout-quality selection, duplicate Colab replay or competition submission. CPU contracts passed. Intended targets24,000/50,000steps, per-phase7,200s and total16,200s cap; actual steps must be read from the report. Ranker/inference integration is separate.\n'
nb['cells'][1]['source']='FILES='+repr(files)+'\n'+setup
slug='casmi26-own-fp-train-20261205';out=HERE/'kaggle'/slug;out.mkdir(parents=True,exist_ok=True)
(out/'notebook.ipynb').write_text(json.dumps(nb,indent=1)+'\n')
(out/'kernel-metadata.json').write_text(json.dumps({'id':'develuse/'+slug,'title':'CASMI26 Full Own FP Training 20261205',
    'code_file':'notebook.ipynb','language':'python','kernel_type':'notebook','is_private':True,'enable_gpu':True,
    'enable_internet':True,'dataset_sources':[],'kernel_sources':['develuse/casmi26-own-fp-prepare-20261204'],
    'competition_sources':[]},indent=2))
manifest={**binding,'builder':'codex','model':'full512width/6layer/8head own single+merged FPNet',
          'notebook_sha256':hashlib.sha256((out/'notebook.ipynb').read_bytes()).hexdigest(),
          'full_training_config':json.loads((HERE/'recovered_prepare/config.json').read_text()),
          'launch_authorization':'Owner: Train de volledige modellen asap op de gpus van kaggle of colab',
          'gpu_campaign_limit_seconds':16200,'ranker_trained':False,'gpu_tested':False,
          'overflow_hardening':'experiments/engine2_overflow_hardening_20261205 (zcode skip + Claude forward/dev hardening; CPU-twin tests G/F/V/D)'}
(out/'build_manifest.json').write_text(json.dumps(manifest,indent=2))
print(json.dumps({'folder':str(out),'notebook_sha256':manifest['notebook_sha256']}))
