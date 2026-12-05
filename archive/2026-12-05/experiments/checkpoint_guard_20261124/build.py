from pathlib import Path
import ast,json,hashlib
BASE=Path(__file__).resolve().parent
folder=BASE/'kaggle/casmi26-checkpoint-safety-preflight';folder.mkdir(parents=True,exist_ok=True)
cells=[]
def add(kind,text):
 c={'cell_type':kind,'metadata':{},'source':text.splitlines(True),'id':hashlib.sha256(text.encode()).hexdigest()[:12]}
 if kind=='code':ast.parse(text);c.update(execution_count=None,outputs=[])
 cells.append(c)
add('markdown','# FPNet checkpoint safety audit\nNo spectra, labels, training or model inference. Tests the actual frozen v5 MLP bundle against production and accidental mixtures. This is checkpoint evidence only, not an independent model-quality evaluation. CPU suffices for hashing; no GPU quota is consumed.\n')
add('code',"from pathlib import Path\nimport sys,json,subprocess\nP=Path('/tmp/casmi_checkpoint_guard');P.mkdir(exist_ok=True)\n")
for name in ['checkpoint_guard.py','remote_preflight.py','foldsafe_v5_manifest.json']:
 s=(BASE/name).read_text()
 if name.endswith('.py'):ast.parse(s)
 add('markdown','## Source '+name+'\nFrozen integrity checker, with no machine learning execution.\n')
 add('code',f'(P/{name!r}).write_text({s!r})\n')
add('markdown','## Run isolated preflight\nPython -S prevents optional installed packages from affecting this metadata-only test. Unexpected old transformer checkpoints, changed weights, missing exclusions and ambiguous directories must fail.\n')
add('code',"subprocess.run([sys.executable,'-S',str(P/'remote_preflight.py')],check=True,timeout=180)\nprint(Path('/kaggle/working/checkpoint_preflight.json').read_text())\n")
(folder/'notebook.ipynb').write_text(json.dumps({'nbformat':4,'nbformat_minor':5,'metadata':{'kernelspec':{'name':'python3','display_name':'Python 3','language':'python'}},'cells':cells},indent=1))
meta={'id':'develuse/casmi26-checkpoint-safety-preflight','title':'casmi26 checkpoint safety preflight','code_file':'notebook.ipynb','language':'python','kernel_type':'notebook','is_private':True,'enable_gpu':False,'enable_tpu':False,'enable_internet':False,'dataset_sources':[],'competition_sources':[],'kernel_sources':['develuse/casmi26-fpnet-foldsafe-v5','develuse/casmi26-fpnet-production','develuse/casmi26-fresh-np-manifest']}
(folder/'kernel-metadata.json').write_text(json.dumps(meta,indent=2)+'\n')
print(folder)
