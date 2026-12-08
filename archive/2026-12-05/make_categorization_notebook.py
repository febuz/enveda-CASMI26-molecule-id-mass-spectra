"""Package code only; all experiments execute remotely."""
from pathlib import Path
import hashlib, json
ROOT = Path(__file__).parent
REPO = Path('/Users/develuse/Kaggle/CASMI/CASMI2026')

def main():
    code = "from pathlib import Path\nimport subprocess,sys,os,json,importlib.metadata\nWORK=Path('/kaggle/working') if Path('/kaggle/input').exists() else Path('/content/casmi26')\nWORK.mkdir(exist_ok=True)\nPROJECT=WORK/'project';PROJECT.mkdir(exist_ok=True)\n"
    for name, path in [('pipeline.py', REPO/'src/pipeline.py'), ('fragment_features.py', REPO/'src/fragment_features.py'), ('categorization_experiment.py', ROOT/'categorization_experiment.py')]:
        code += f"(PROJECT/{name!r}).write_text({path.read_text()!r})\n"
    code += '''INPUT=Path(os.environ.get('CASMI_INPUT_ROOT','/kaggle/input'))
assert INPUT.exists(), 'On Colab mount or download the documented Kaggle inputs, then set CASMI_INPUT_ROOT.'
try: version=importlib.metadata.version('rdkit')
except importlib.metadata.PackageNotFoundError: version='0'
if tuple(map(int,version.split('.'))) != (2026,3,3):
 wheels=sorted({str(p.parent) for p in INPUT.rglob('rdkit-2026.3.3-*.whl')})
 subprocess.run([sys.executable,'-m','pip','install','--no-index',*[a for d in wheels for a in ['--find-links',d]],'rdkit==2026.3.3','--no-deps','--target',str(WORK/'pinned')],check=True)
os.environ['PYTHONPATH']=str(WORK/'pinned')+os.pathsep+str(PROJECT)
os.environ['OMP_NUM_THREADS']='2';os.environ['OPENBLAS_NUM_THREADS']='2'
ABLATION=next(p.parent for p in INPUT.rglob('pairs.parquet') if (p.parent/'experimental_ranker.txt').exists())
EXTERNAL=next(p.parent for p in INPUT.rglob('external_evaluation.json') if (p.parent/'inference/inference_features.parquet').exists())
BENCHMARK=next(INPUT.rglob('external_measured_queries.parquet')).parent
TRAIN=next(INPUT.rglob('train.parquet'))
subprocess.run([sys.executable,str(PROJECT/'categorization_experiment.py'),'--ablation',str(ABLATION),'--external',str(EXTERNAL),'--benchmark',str(BENCHMARK),'--train',str(TRAIN),'--out',str(WORK/'categorization')],check=True)
print((WORK/'categorization/categorization_report.json').read_text())
'''
    text = '''# CASMI26: spectrum categories, soft experts and Markov energy regimes

Preregistered CPU experiment with three development-only spectrum regimes. Compare the unchanged ensemble against a soft specialist mixture and a fixed sticky Markov alternative. Markov transitions require known collision energies, same ion and known instrument; no sequence is invented across unrelated molecules. Freeze all choices and the top1-confidence calibrator on 156 development identities before reading the 332 external labels.

Primary score: MRR@25. Secondary: top-k, candidate recall, paired bootstrap, top1-correctness ROC AUC, average precision, Brier, log loss and reliability bins. Regime posteriors are not chemical-class correctness probabilities. The external panel has previously been observed; fresh confirmation is required before promotion. No submission, no GPU and no local experiment execution. This notebook can also run on Colab with the documented inputs; Colab execution remains pending.
'''
    cells=[{'cell_type':'markdown','metadata':{},'source':text.splitlines(True)}, {'cell_type':'code','metadata':{},'execution_count':None,'outputs':[],'source':code.splitlines(True)}]
    for c in cells: c['id']=hashlib.sha256(''.join(c['source']).encode()).hexdigest()[:12]
    notebook={'nbformat':4,'nbformat_minor':5,'metadata':{'kernelspec':{'display_name':'Python 3','language':'python','name':'python3'}},'cells':cells}
    folder=ROOT/'kaggle/casmi26-spectrum-categories-markov-confidence';folder.mkdir(parents=True,exist_ok=True)
    (folder/'notebook.ipynb').write_text(json.dumps(notebook,indent=1))
    meta={'id':'develuse/casmi26-spectrum-categories-markov-confidence','title':'CASMI26 spectrum categories Markov confidence',
          'code_file':'notebook.ipynb','language':'python','kernel_type':'notebook','is_private':True,'enable_gpu':False,
          'enable_tpu':False,'enable_internet':False,'dataset_sources':['develuse/casmi26-ensemble-assets'],
          'kernel_sources':['develuse/casmi26-fragment-ablation-and-audit','develuse/casmi26-external-frozen-evaluation','develuse/casmi26-independent-spectra-benchmark'],
          'competition_sources':['enveda-CASMI26-molecule-id-mass-spectra']}
    (folder/'kernel-metadata.json').write_text(json.dumps(meta,indent=2))
    print(folder)

if __name__=='__main__': main()
