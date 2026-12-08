"""Prepare all eligible measured acquisitions, alongside the frozen 3/spectrum panel."""
from pathlib import Path
import json,hashlib,os
ROOT=Path(__file__).parent;REPO=ROOT if (ROOT/'src/pipeline.py').exists() else Path(os.environ.get('CASMI_BASE_REPO','/Users/develuse/Kaggle/CASMI/CASMI2026'))
def main():
 source="from pathlib import Path\nimport os,sys,json,subprocess,importlib.metadata\nWORK=Path('/kaggle/working');PROJECT=WORK/'project';PROJECT.mkdir(exist_ok=True)\n"
 for name,p in [('pipeline.py',REPO/'src/pipeline.py'),('isotope_simulation.py',ROOT/'src/isotope_simulation.py'),('build_external_benchmark.py',ROOT/'build_external_benchmark.py')]:
  source+=f"(PROJECT/{name!r}).write_text({p.read_text()!r})\n"
 source+='''try:version=importlib.metadata.version('rdkit')
except importlib.metadata.PackageNotFoundError:version='0'
if tuple(map(int,version.split('.')))!=(2026,3,3):
 dirs=sorted({str(p.parent) for p in Path('/kaggle/input').rglob('rdkit-2026.3.3-*.whl')})
 subprocess.run([sys.executable,'-m','pip','install','--no-index',*[a for d in dirs for a in ['--find-links',d]],'rdkit==2026.3.3','--no-deps','--target',str(WORK/'pinned')],check=True)
os.environ['PYTHONPATH']=str(WORK/'pinned')+os.pathsep+str(PROJECT);os.environ['OMP_NUM_THREADS']='2'
SOURCE=next(Path('/kaggle/input').rglob('MassBank_2026_11.msp')).parent
TRAIN=next(Path('/kaggle/input').rglob('train.parquet'))
OUT=WORK/'independent_full_library'
subprocess.run([sys.executable,str(PROJECT/'build_external_benchmark.py'),'--source',str(SOURCE),'--train',str(TRAIN),'--out',str(OUT),'--target','1000','--max-spectra-per-compound','0'],check=True)
print((OUT/'benchmark_report.json').read_text())
'''
 title='# Independent full measured-spectra library\n\nRetains all eligible acquisitions of the independently selected compounds, without the three-spectra cap used in the frozen primary evaluation panel. Same chemistry, licence and training-identity checks. Multiple spectra of one molecule are not additional independent molecules. This data-preparation job does not fit or evaluate a model.'
 cells=[{'cell_type':'markdown','metadata':{},'source':title.splitlines(True)},{'cell_type':'code','metadata':{},'execution_count':None,'outputs':[],'source':source.splitlines(True)}]
 for c in cells:c['id']=hashlib.sha256(''.join(c['source']).encode()).hexdigest()[:12]
 folder=ROOT/'kaggle/casmi26-independent-full-spectra-library';folder.mkdir(parents=True,exist_ok=True)
 (folder/'notebook.ipynb').write_text(json.dumps({'nbformat':4,'nbformat_minor':5,'metadata':{'kernelspec':{'display_name':'Python 3','language':'python','name':'python3'}},'cells':cells},indent=1))
 (folder/'kernel-metadata.json').write_text(json.dumps({'id':'develuse/casmi26-independent-full-spectra-library','title':'CASMI26 independent full spectra library',
 'code_file':'notebook.ipynb','language':'python','kernel_type':'notebook','is_private':True,'enable_gpu':False,'enable_tpu':False,'enable_internet':False,
 'dataset_sources':['develuse/casmi26-ensemble-assets'],'kernel_sources':['develuse/casmi26-independent-spectra-source'],
 'competition_sources':['enveda-CASMI26-molecule-id-mass-spectra']},indent=2))
 print('Full remote spectra library notebook generated.')

if __name__=='__main__':main()
