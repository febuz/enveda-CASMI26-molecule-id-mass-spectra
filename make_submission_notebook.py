"""Generate the first official submission candidate. Does not execute locally."""
from pathlib import Path
import hashlib,json,os
ROOT=Path(__file__).parent
REPO=ROOT if (ROOT/'src/pipeline.py').exists() else Path(os.environ.get('CASMI_BASE_REPO','/Users/develuse/Documents/CASMI2026'))
def md(s):return {'cell_type':'markdown','metadata':{},'source':s.splitlines(True)}
def code(s):return {'cell_type':'code','metadata':{},'execution_count':None,'outputs':[],'source':s.splitlines(True)}
def main():
 source="from pathlib import Path\nimport os,sys,json,subprocess,importlib.metadata\nWORK=Path('/kaggle/working');PROJECT=WORK/'project';PROJECT.mkdir(exist_ok=True)\n"
 for name,p in [('pipeline.py',REPO/'src/pipeline.py'),('fragment_features.py',REPO/'src/fragment_features.py'),('fragment_inference.py',ROOT/'src/fragment_inference.py')]:
  source+=f"(PROJECT/{name!r}).write_text({p.read_text()!r})\n"
 bootstrap="""try:version=importlib.metadata.version('rdkit')
except importlib.metadata.PackageNotFoundError:version='0'
if tuple(map(int,version.split('.')))!=(2026,3,3):
 dirs=sorted({str(p.parent) for p in Path('/kaggle/input').rglob('rdkit-2026.3.3-*.whl')})
 if not dirs:raise RuntimeError('Attach pinned offline RDKit wheels')
 subprocess.run([sys.executable,'-m','pip','install','--no-index',*[a for d in dirs for a in ['--find-links',d]],'rdkit==2026.3.3','--no-deps','--target',str(WORK/'pinned')],check=True)
os.environ['PYTHONPATH']=str(WORK/'pinned')+os.pathsep+str(PROJECT)
os.environ['OMP_NUM_THREADS']='2'
"""
 run="""candidates=list(Path('/kaggle/input').rglob('test.parquet'))
if len(candidates)!=1:raise RuntimeError('Ambiguous competition test path')
TEST=candidates[0]
ASSETS=next(Path('/kaggle/input').rglob('training_candidate_catalog.parquet')).parent
MODEL=next(Path('/kaggle/input').rglob('frozen_selection.json')).parent
subprocess.run([sys.executable,str(PROJECT/'fragment_inference.py'),'--test',str(TEST),'--assets',str(ASSETS),'--model-dir',str(MODEL),'--out',str(WORK)],check=True)
audit=json.loads((WORK/'submission_audit.json').read_text())
print({k:v for k,v in audit.items() if k not in ['queries','feature_order']})
assert (WORK/'submission.csv').is_file() and audit['status']=='passed'
"""
 cells=[md('# CASMI26 — frozen fragment ensemble submission v2\n\nOfficial competition candidate: 25% analogue retrieval and 75% fragment-feature LambdaRank, weights selected on grouped development OOF. Output-format repair preserves the original source SMILES for scoring while leaving canonical feature representations and learned weights unchanged. Every submitted candidate is checked with an uncached official metric implementation. No training or tuning occurs here. Internet disabled, CPU only, dynamic test IDs. The retrieval audit scored MRR@25 0.609316; official score remains separate. Colab parity remains pending.'),code(source),code(bootstrap),code(run)]
 for c in cells:c['id']=hashlib.sha256(''.join(c['source']).encode()).hexdigest()[:12]
 folder=ROOT/'kaggle/casmi26-fragment-ensemble-submission';folder.mkdir(parents=True,exist_ok=True)
 (folder/'notebook.ipynb').write_text(json.dumps({'nbformat':4,'nbformat_minor':5,'metadata':{'kernelspec':{'display_name':'Python 3','language':'python','name':'python3'}},'cells':cells},indent=1))
 (folder/'kernel-metadata.json').write_text(json.dumps({'id':'develuse/casmi26-fragment-ensemble-submission','title':'CASMI26 fragment ensemble submission',
  'code_file':'notebook.ipynb','language':'python','kernel_type':'notebook','is_private':True,'enable_gpu':False,'enable_tpu':False,'enable_internet':False,
  'dataset_sources':['develuse/casmi26-ensemble-assets'],'kernel_sources':['develuse/casmi26-fragment-ablation-and-audit'],
  'competition_sources':['enveda-CASMI26-molecule-id-mass-spectra']},indent=2))
 print('Frozen submission notebook generated; no local model/data execution.')

if __name__=='__main__':main()
