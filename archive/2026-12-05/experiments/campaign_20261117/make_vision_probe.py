"""Package an offline official-model vision/text ablation, bounded T4 run."""
from pathlib import Path
import ast,json,hashlib,argparse
p=argparse.ArgumentParser();p.add_argument('--size',choices=['2b','4b'],default='2b');a=p.parse_args()
BASE=Path(__file__).parent
slug='casmi26-qwen3-vl-vision-t4' if a.size=='2b' else 'casmi26-qwen3-vl-4b-vision-t4'
model_ref='qwen-lm/qwen-3-vl/transformers/'+a.size+'-instruct/1'
folder=BASE/'kaggle'/slug;folder.mkdir(parents=True,exist_ok=True)
source="from pathlib import Path\nimport sys,subprocess,os,json,hashlib,shutil\nPROJECT=Path('/tmp/casmi26_vision_probe');PROJECT.mkdir(exist_ok=True)\n"
source+='MODEL_REF='+repr(model_ref)+'\n'
for name in ['vision_spectrum_probe.py','numeric_contract.py','fragment_contract.py','polars_catalogue_inference.py','isolated_catalog_runtime.py']:
    text=(BASE/name).read_text();ast.parse(text);source+=f"(PROJECT/{name!r}).write_text({text!r})\n"
source+='''INPUT=Path('/kaggle/input');WHEELS=next(INPUT.rglob('vision_wheels_manifest.json')).parent
manifest=json.loads((WHEELS/'vision_wheels_manifest.json').read_text())
for item in manifest['files']:assert hashlib.file_digest((WHEELS/item['name']).open('rb'),'sha256').hexdigest()==item['sha256']
dirs=sorted({str(p.parent) for p in INPUT.rglob('rdkit-2026.3.3-*.whl')}|{str(WHEELS)})
PINNED=PROJECT/'pinned'
subprocess.run([sys.executable,'-m','pip','install','--no-index',*[x for d in dirs for x in ['--find-links',d]],'--no-deps','--target',str(PINNED),
    'rdkit==2026.3.3',*manifest['packages']],check=True)
MODEL=next(p.parent for p in INPUT.rglob('config.json') if json.loads(p.read_text()).get('model_type')=='qwen3_vl')
BENCHMARK=next(INPUT.rglob('external_measured_queries.parquet')).parent
PREDICTIONS=next(p.parent/'inference/submission.csv' for p in INPUT.rglob('external_evaluation.json') if (p.parent/'inference/submission.csv').exists())
OUT=Path('/kaggle/working/vision_probe');OUT.mkdir(exist_ok=True)
arguments=[x for name,value in [('model',MODEL),('benchmark',BENCHMARK),('predictions',PREDICTIONS),('out',OUT)] for x in ['--'+name,str(value)]]
arguments+=['--model-ref',MODEL_REF]
packages=['scipy','torch','torchgen','functorch','nvidia','triton','sympy','mpmath','networkx','jinja2','markupsafe',
    'filelock','fsspec','yaml','PIL','torchvision','transformers','tokenizers','huggingface_hub','safetensors',
    'regex','requests','urllib3','certifi','charset_normalizer','idna','tqdm','psutil']
subprocess.run([sys.executable,str(PROJECT/'isolated_catalog_runtime.py'),'--worker',str(PROJECT/'vision_spectrum_probe.py'),'--pinned',str(PINNED),
    '--extra-packages-json',json.dumps(packages),'--timeout-seconds','1000','--gpu','--args-json',json.dumps(arguments)],check=True,timeout=1050,
    env={**os.environ,'HF_HUB_OFFLINE':'1','TRANSFORMERS_OFFLINE':'1','HF_HUB_DISABLE_TELEMETRY':'1'})
shutil.copyfile(PROJECT/'runtime_manifest.json',OUT/'runtime_manifest.json')
(OUT/'source_manifest.json').write_text(json.dumps({p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in PROJECT.glob('*.py')},indent=2))
print((OUT/'vision_probe_report.json').read_text())
'''
ast.parse(source)
def cell(kind,text):
    r={'cell_type':kind,'metadata':{},'source':text.splitlines(True),'id':hashlib.sha256(text.encode()).hexdigest()[:12]}
    if kind=='code':r.update(execution_count=None,outputs=[])
    return r
show='''from IPython.display import display,HTML,Image
import html,json
report=json.loads((OUT/'vision_probe_report.json').read_text())
display(HTML('<pre style="white-space:pre-wrap;background:#eef5f8;padding:16px">'+html.escape(json.dumps(report,indent=2))+'</pre>'))
first=next((OUT/'spectrum_images').glob('*.png'));display(Image(filename=str(first)))
del report
'''
nb={'nbformat':4,'nbformat_minor':5,'metadata':{'kernelspec':{'name':'python3','display_name':'Python 3','language':'python'},'accelerator':'GPU'},'cells':[
    cell('markdown','''# CASMI26 · Can a vision LLM help?

Use the official **Qwen3-VL-Instruct** Kaggle model, pinned at version 1,
offline on a real T4. This is a bounded, exploratory development experiment.
It is separate from the MIST/Synapse ensemble and fresh confirmation.
'''),cell('markdown','''## Paired experiment

Select 32 development identities by a fixed hash, without filtering on answers.
Rank the same five baseline candidates using (1) numerical peaks and SMILES,
and (2) exactly that text plus a spectrum plot. Candidate display order is
randomized identically in both modes. Average next-token candidate-letter
probabilities over two display permutations. Preserve original ranks 6–25.

The first free-generation version rarely produced a valid JSON ranking. This
version scores candidate labels directly and requires no generation parser.
Images contain only observed peaks, precursor and adduct. No true structures,
formulas or molecule names appear in them. Save every prediction before opening
development truth. Report MRR, top-1, validity, latency, memory and a paired
interval; this small reused set cannot establish a new holdout gain.
'''),cell('code',source),cell('markdown','''## Measured result and one input image

An offline CUDA pass proves that the model can process our images on Kaggle.
Only the paired identification results can show whether the image helped.
No production promotion or official submission is made by this notebook.
The isolated process exits and releases model/GPU memory before this display.
'''),cell('code',show)]}
(folder/'notebook.ipynb').write_text(json.dumps(nb,indent=1))
(BASE.parents[1]/('notebooks/'+slug.replace('-','_')+'.ipynb')).write_text(json.dumps(nb,indent=1))
(folder/'kernel-metadata.json').write_text(json.dumps({'id':'develuse/'+slug,'title':'CASMI26 Qwen3 VL '+('' if a.size=='2b' else '4B ')+'vision T4',
    'code_file':'notebook.ipynb','language':'python','kernel_type':'notebook','is_private':True,'enable_gpu':True,'enable_tpu':False,'enable_internet':False,
    'dataset_sources':['develuse/casmi26-ensemble-assets'],
    'model_sources':[model_ref],
    'kernel_sources':['develuse/casmi26-offline-vision-runtime-preparation','develuse/casmi26-independent-spectra-benchmark','develuse/casmi26-external-frozen-evaluation'],
    'competition_sources':[]},indent=2))
print(folder)
