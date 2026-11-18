"""Prepare small offline wheels remotely; no model download on the laptop."""
from pathlib import Path
import ast,json
BASE=Path(__file__).parent;folder=BASE/'kaggle/casmi26-vision-runtime-preparation';folder.mkdir(parents=True,exist_ok=True)
source='''from pathlib import Path
import subprocess,sys,json,hashlib
OUT=Path('/kaggle/working/vision_wheels');OUT.mkdir(exist_ok=True)
packages=['transformers==4.57.6','tokenizers==0.22.2','huggingface-hub==0.36.0']
subprocess.run([sys.executable,'-m','pip','download','--only-binary=:all:','--no-deps','--dest',str(OUT),*packages],check=True,timeout=300)
manifest={'status':'prepared_offline_vision_runtime','packages':packages,'model_downloaded':False,
    'files':[{'name':p.name,'bytes':p.stat().st_size,'sha256':hashlib.file_digest(p.open('rb'),'sha256').hexdigest()} for p in sorted(OUT.glob('*.whl'))]}
(OUT/'vision_wheels_manifest.json').write_text(json.dumps(manifest,indent=2));print(json.dumps(manifest,indent=2))
'''
ast.parse(source)
(folder/'notebook.ipynb').write_text(json.dumps({'nbformat':4,'nbformat_minor':5,'metadata':{'kernelspec':{'name':'python3','display_name':'Python 3','language':'python'}},'cells':[
    {'cell_type':'markdown','metadata':{},'source':['# Offline vision runtime preparation\n','Download pinned Python wheels on Kaggle CPU only. Qwen weights will be mounted from the official Kaggle model, never copied to the laptop.\n']},
    {'cell_type':'code','metadata':{},'execution_count':None,'outputs':[],'source':source.splitlines(True)}]},indent=1))
(folder/'kernel-metadata.json').write_text(json.dumps({'id':'develuse/casmi26-offline-vision-runtime-preparation','title':'CASMI26 offline vision runtime preparation',
    'code_file':'notebook.ipynb','language':'python','kernel_type':'notebook','is_private':True,'enable_gpu':False,'enable_tpu':False,'enable_internet':True,
    'dataset_sources':[],'kernel_sources':[],'competition_sources':[]},indent=2))
print(folder)
