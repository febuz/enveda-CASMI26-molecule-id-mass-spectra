"""Package a non-learning, CPU data-steward characterization notebook."""
from pathlib import Path
import ast,hashlib,json
BASE=Path(__file__).parent;ROOT=BASE.parents[1];OLD=ROOT/'experiments/campaign_20261117'
slug='casmi26-strict-novelty-characterization'
s="from pathlib import Path\nimport sys,subprocess,json,hashlib\nPROJECT=Path('/tmp/strict_novelty');PROJECT.mkdir(exist_ok=True)\n"
for n,p in {'characterize_strict_novelty.py':BASE/'characterize_strict_novelty.py','isolated_catalog_runtime.py':OLD/'isolated_catalog_runtime.py'}.items():
    text=p.read_text();ast.parse(text);s+=f"(PROJECT/{n!r}).write_text({text!r})\n"
s+='''INPUT=Path('/kaggle/input');PINNED=PROJECT/'pinned'
dirs=sorted({str(p.parent) for p in INPUT.rglob('rdkit-2026.3.3-*.whl')});assert dirs
subprocess.run([sys.executable,'-m','pip','install','--no-index','--no-deps',*[x for d in dirs for x in ['--find-links',d]],'--target',str(PINNED),'rdkit==2026.3.3'],check=True)
TRAIN=next(INPUT.rglob('train.parquet'));PRIOR=next(INPUT.rglob('external_labels.parquet')).parent;CONSUMED=next(INPUT.rglob('sealed_fresh_labels.parquet')).parent
SPLIT=next(INPUT.rglob('strict_split_report.json')).parent;OUT=Path('/kaggle/working/strict_novelty');OUT.mkdir(exist_ok=True)
arguments=[x for n,v in [('train',TRAIN),('prior',PRIOR),('consumed',CONSUMED),('split',SPLIT),('out',OUT)] for x in ['--'+n,str(v)]]
subprocess.run([sys.executable,str(PROJECT/'isolated_catalog_runtime.py'),'--worker',str(PROJECT/'characterize_strict_novelty.py'),'--pinned',str(PINNED),
    '--timeout-seconds','1600','--args-json',json.dumps(arguments)],check=True,timeout=1650)
(OUT/'source_manifest.json').write_text(json.dumps({p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in PROJECT.glob('*.py')},indent=2))
'''
ast.parse(s);cells=[{'cell_type':'markdown','metadata':{},'source':['# Strict panel novelty characterization\n',
    'Separate data steward: compare project-pool Morgan similarity and nonempty Murcko scaffolds. No predictions, accuracy, model fitting or selection. Raw target structures remain remote.\n']},
    {'cell_type':'code','metadata':{},'execution_count':None,'outputs':[],'source':s.splitlines(True)}]
for c in cells:c['id']=hashlib.sha256(''.join(c['source']).encode()).hexdigest()[:12]
out=BASE/'kaggle'/slug;out.mkdir(exist_ok=True)
(out/'notebook.ipynb').write_text(json.dumps({'nbformat':4,'nbformat_minor':5,'metadata':{'kernelspec':{'name':'python3','language':'python','display_name':'Python 3'}},'cells':cells},indent=1))
(out/'kernel-metadata.json').write_text(json.dumps({'id':'develuse/'+slug,'title':slug.replace('-',' '),'code_file':'notebook.ipynb','language':'python','kernel_type':'notebook',
    'is_private':True,'enable_gpu':False,'enable_tpu':False,'enable_internet':False,'dataset_sources':['develuse/casmi26-ensemble-assets'],
    'competition_sources':['enveda-CASMI26-molecule-id-mass-spectra'],'kernel_sources':['develuse/casmi26-independent-spectra-benchmark','develuse/casmi26-fresh-catalogue-confirmation','develuse/casmi26-strict-locked-panel']},indent=2))
print(out)
