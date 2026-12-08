"""Create remote benchmark curation, physics simulation and gallery notebook."""
from pathlib import Path
import hashlib,json,os
ROOT=Path(__file__).parent
REPO=ROOT if (ROOT/'src/pipeline.py').exists() else Path(os.environ.get('CASMI_BASE_REPO','/Users/develuse/Kaggle/CASMI/CASMI2026'))
def main():
 source="from pathlib import Path\nimport sys,os,json,subprocess,importlib.metadata\nWORK=Path('/kaggle/working');PROJECT=WORK/'project';PROJECT.mkdir(exist_ok=True)\n"
 for name,p in [('pipeline.py',REPO/'src/pipeline.py'),('isotope_simulation.py',ROOT/'src/isotope_simulation.py'),('build_external_benchmark.py',ROOT/'build_external_benchmark.py')]:
  source+=f"(PROJECT/{name!r}).write_text({p.read_text()!r})\n"
 bootstrap="""try:version=importlib.metadata.version('rdkit')
except importlib.metadata.PackageNotFoundError:version='0'
if tuple(map(int,version.split('.')))!=(2026,3,3):
 dirs=sorted({str(p.parent) for p in Path('/kaggle/input').rglob('rdkit-2026.3.3-*.whl')})
 subprocess.run([sys.executable,'-m','pip','install','--no-index',*[a for d in dirs for a in ['--find-links',d]],'rdkit==2026.3.3','--no-deps','--target',str(WORK/'pinned')],check=True)
os.environ['PYTHONPATH']=str(WORK/'pinned')+os.pathsep+str(PROJECT)
os.environ['OMP_NUM_THREADS']='2'
"""
 run="""SOURCE=next(Path('/kaggle/input').rglob('MassBank_2026_11.msp')).parent
TRAIN=next(Path('/kaggle/input').rglob('train.parquet'))
OUT=WORK/'independent_benchmark'
subprocess.run([sys.executable,str(PROJECT/'build_external_benchmark.py'),'--source',str(SOURCE),'--train',str(TRAIN),'--out',str(OUT),'--target','1000'],check=True)
report=json.loads((OUT/'benchmark_report.json').read_text());print(json.dumps(report,indent=2))
from IPython.display import display,Image
for image in sorted((OUT/'images').glob('*.png'))[:3]:display(Image(filename=str(image)))
"""
 texts=[('markdown','# Frozen external spectra dataset and gallery\n\nMeasured MassBank MS/MS, per-record attribution, structure/formula/precursor checks and competition-training identity/alias exclusion. Target: up to 1000 independent compounds, up to three measured spectra each. Separately simulates nominal MS1 isotope envelopes from known elemental compositions. These are theoretical spectra, not experimental MS/MS. No model is fitted or evaluated, no leaderboard tuning. Everything runs on Kaggle CPU; no local datasets.\n\nSource publication: https://doi.org/10.1093/nar/gkaf1193. Exact releases and hashes are retained.'),('code',source),('code',bootstrap),('code',run)]
 cells=[]
 for kind,text in texts:
  cell={'cell_type':kind,'id':hashlib.sha256(text.encode()).hexdigest()[:12],'metadata':{},'source':text.splitlines(True)}
  if kind=='code':cell.update(execution_count=None,outputs=[])
  cells.append(cell)
 folder=ROOT/'kaggle/casmi26-independent-spectra-benchmark';folder.mkdir(parents=True,exist_ok=True)
 (folder/'notebook.ipynb').write_text(json.dumps({'nbformat':4,'nbformat_minor':5,'metadata':{'kernelspec':{'display_name':'Python 3','language':'python','name':'python3'}},'cells':cells},indent=1))
 (folder/'kernel-metadata.json').write_text(json.dumps({'id':'develuse/casmi26-independent-spectra-benchmark','title':'CASMI26 independent spectra benchmark',
 'code_file':'notebook.ipynb','language':'python','kernel_type':'notebook','is_private':True,'enable_gpu':False,'enable_tpu':False,'enable_internet':False,
 'dataset_sources':['develuse/casmi26-ensemble-assets'],'kernel_sources':['develuse/casmi26-independent-spectra-source'],
 'competition_sources':['enveda-CASMI26-molecule-id-mass-spectra']},indent=2))
 print('Remote benchmark notebook generated; no local dataset processing or tests.')

if __name__=='__main__':main()
