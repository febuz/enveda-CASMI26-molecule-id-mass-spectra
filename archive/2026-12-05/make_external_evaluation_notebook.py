"""Generate the independent evaluation run; never executes data work locally."""
from pathlib import Path
import hashlib,json,os
ROOT=Path(__file__).parent;REPO=ROOT if (ROOT/'src/pipeline.py').exists() else Path(os.environ.get('CASMI_BASE_REPO','/Users/develuse/Kaggle/CASMI/CASMI2026'))
def main():
 source="from pathlib import Path\nimport os,sys,json,subprocess,importlib.metadata\nWORK=Path('/kaggle/working');PROJECT=WORK/'project';PROJECT.mkdir(exist_ok=True)\n"
 for name,p in [('pipeline.py',REPO/'src/pipeline.py'),('fragment_features.py',REPO/'src/fragment_features.py'),('fragment_inference.py',ROOT/'src/fragment_inference.py'),('evaluate_external_benchmark.py',ROOT/'evaluate_external_benchmark.py')]:
  source+=f"(PROJECT/{name!r}).write_text({p.read_text()!r})\n"
 source+='''try:version=importlib.metadata.version('rdkit')
except importlib.metadata.PackageNotFoundError:version='0'
if tuple(map(int,version.split('.')))!=(2026,3,3):
 dirs=sorted({str(p.parent) for p in Path('/kaggle/input').rglob('rdkit-2026.3.3-*.whl')})
 subprocess.run([sys.executable,'-m','pip','install','--no-index',*[a for d in dirs for a in ['--find-links',d]],'rdkit==2026.3.3','--no-deps','--target',str(WORK/'pinned')],check=True)
os.environ['PYTHONPATH']=str(WORK/'pinned')+os.pathsep+str(PROJECT);os.environ['OMP_NUM_THREADS']='2'
BENCHMARK=next(Path('/kaggle/input').rglob('external_measured_queries.parquet')).parent
ASSETS=next(Path('/kaggle/input').rglob('training_candidate_catalog.parquet')).parent
MODEL=next(Path('/kaggle/input').rglob('frozen_selection.json')).parent
subprocess.run([sys.executable,str(PROJECT/'evaluate_external_benchmark.py'),'--benchmark',str(BENCHMARK),'--assets',str(ASSETS),'--model',str(MODEL),'--out',str(WORK/'external_evaluation')],check=True)
print((WORK/'external_evaluation/external_evaluation.json').read_text())
'''
 title='# Independent measured MS/MS evaluation\n\nOne frozen evaluation of the exact submitted model on anonymous measured inputs from the separately curated MassBank benchmark. No training, no weight selection, no answer injection into the candidate catalog. Labels are read only after inference. Simulated MS1 spectra are excluded from this MS/MS quality score.'
 cells=[{'cell_type':'markdown','metadata':{},'source':title.splitlines(True)},{'cell_type':'code','execution_count':None,'outputs':[],'metadata':{},'source':source.splitlines(True)}]
 for c in cells:c['id']=hashlib.sha256(''.join(c['source']).encode()).hexdigest()[:12]
 folder=ROOT/'kaggle/casmi26-external-frozen-evaluation';folder.mkdir(parents=True,exist_ok=True)
 (folder/'notebook.ipynb').write_text(json.dumps({'nbformat':4,'nbformat_minor':5,'metadata':{'kernelspec':{'display_name':'Python 3','language':'python','name':'python3'}},'cells':cells},indent=1))
 (folder/'kernel-metadata.json').write_text(json.dumps({'id':'develuse/casmi26-external-frozen-evaluation','title':'CASMI26 external frozen evaluation',
 'code_file':'notebook.ipynb','language':'python','kernel_type':'notebook','is_private':True,'enable_gpu':False,'enable_tpu':False,'enable_internet':False,
 'dataset_sources':['develuse/casmi26-ensemble-assets'],'kernel_sources':['develuse/casmi26-independent-spectra-benchmark','develuse/casmi26-fragment-ablation-and-audit'],
 'competition_sources':[]},indent=2))
 print('Independent external evaluation notebook generated.')

if __name__=='__main__':main()
