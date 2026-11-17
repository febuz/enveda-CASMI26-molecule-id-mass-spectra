"""Generate source-only artifacts; actual fitting/scoring runs remotely."""
from pathlib import Path
import ast
import hashlib
import json

BASE=Path(__file__).parent
ROOT=BASE.parents[1]


def cell(kind,s):
    item={'cell_type':kind,'metadata':{},'id':hashlib.sha256(s.encode()).hexdigest()[:12],'source':s.splitlines(True)}
    if kind=='code':
        ast.parse(s);item.update(execution_count=None,outputs=[])
    return item


def main():
    source=(BASE/'nested_screen.py').read_text();ast.parse(source)
    setup="from pathlib import Path\nimport subprocess,sys,os,json,shutil\nWORK=Path('/kaggle/working') if Path('/kaggle/working').exists() else Path('/content/casmi26_nested')\nWORK.mkdir(exist_ok=True)\nPROJECT=WORK/'nested_project';PROJECT.mkdir(exist_ok=True)\n"
    setup+=f"(PROJECT/'nested_screen.py').write_text({source!r})\n"
    setup+='''INPUT=Path(os.environ.get('CASMI_INPUT_ROOT','/kaggle/input'))
ABLATION=next(p.parent for p in INPUT.rglob('pairs.parquet') if (p.parent/'experimental_ranker.txt').exists())
TRAIN=next(INPUT.rglob('train.parquet'))
hardware=subprocess.run(['nvidia-smi','--query-gpu=name,memory.total','--format=csv,noheader'],capture_output=True,text=True,check=True)
assert 'T4' in hardware.stdout,'This benchmark explicitly requires T4 hardware.'
print(hardware.stdout)
OUT=WORK/'nested_screen';OUT.mkdir(exist_ok=True)
subprocess.run([sys.executable,'-m','pip','install','--quiet','uv'],check=True)
uv=shutil.which('uv');assert uv
runtime=Path('/tmp/casmi26_nested_cpu')
subprocess.run([uv,'venv','--python','3.11',str(runtime)],check=True)
PYTHON=runtime/'bin/python'
subprocess.run([uv,'pip','install','--python',str(PYTHON),'numpy==1.26.4','polars==1.35.2','pyarrow==19.0.1','lightgbm==4.6.0','scikit-learn==1.6.1'],check=True)
print('Isolated no-pandas CPU fitter prepared. CUDA ranking runs in a separate native Torch worker.')
'''
    prepare='''env={**os.environ,'CUDA_VISIBLE_DEVICES':'','OMP_NUM_THREADS':'2','OPENBLAS_NUM_THREADS':'2'}
with (OUT/'prepare.log').open('w') as log:
    r=subprocess.run([str(PYTHON),str(PROJECT/'nested_screen.py'),'--stage','prepare','--ablation',str(ABLATION),'--train',str(TRAIN),'--out',str(OUT)],env=env,stdout=log,stderr=subprocess.STDOUT,timeout=2100)
if r.returncode:
    with (OUT/'prepare.log').open('rb') as log:
        log.seek(max(0,(OUT/'prepare.log').stat().st_size-5000));print(log.read().decode(errors='replace'))
assert r.returncode==0,'Preparation failed; preserve logs. No comparison is marked passed.'
print((OUT/'prepare_report.json').read_text())
'''
    run='''with (OUT/'evaluate.log').open('w') as log:
    r=subprocess.run([sys.executable,str(PROJECT/'nested_screen.py'),'--stage','evaluate','--out',str(OUT)],env={**os.environ,'OMP_NUM_THREADS':'2','OPENBLAS_NUM_THREADS':'2'},stdout=log,stderr=subprocess.STDOUT,timeout=500)
if r.returncode:
    with (OUT/'evaluate.log').open('rb') as log:
        log.seek(max(0,(OUT/'evaluate.log').stat().st_size-5000));print(log.read().decode(errors='replace'))
assert r.returncode==0,'GPU screening failed; preserve logs. No model promotion.'
print((OUT/'nested_screen_report.json').read_text())
'''
    nb={'nbformat':4,'nbformat_minor':5,'metadata':{'kernelspec':{'display_name':'Python 3','language':'python','name':'python3'},'accelerator':'GPU','colab':{'name':'CASMI26_1536_Nested_Comparison.ipynb','gpuType':'T4','provenance':[]}},'cells':[
        cell('markdown','''# CASMI26 · 1,536 configurations with nested identity validation

Six LightGBM ranker settings × four fusion families × eight scales × eight
specialist weights. These are configurations, not 1,536 novel techniques.
No external benchmark or hidden test labels are attached/read. Three outer
identity folds evaluate choices made exclusively on inner training OOF folds.
The existing frozen upstream analogue features are not rebuilt in each fold;
the nested claim applies to downstream model/fusion selection. A new external
confirmation is still required before promotion.

Theory: at most 288 small ranker fits. CUDA scores eight weights together for
one molecule at a time; no full config-by-all-candidates tensor. Cached feature
and model costs are shared. The 45-minute provider limit bounds GPU-hour use.
'''),cell('markdown','## 1 · Actual T4 and isolated workers\n\nThe parent imports no Torch. CPU LightGBM fitting and CUDA fusion/ranking are reported separately.'),cell('code',setup),
        cell('markdown','## 2 · Freeze the grid, fit inner/outer training folds and cache predictions\n\nPolars/Arrow/NumPy only, no pandas. Molecule identities stay together; all candidate rows and spectra follow that identity.'),cell('code',prepare),
        cell('markdown','## 3 · Score every configuration on CUDA and select within inner folds\n\nReport paired outer MRR/top1 differences, uncertainty, actual timings and CUDA memory. The best exploratory row is not a validated winner. Numerical parity checks do not establish spectral robustness.'),cell('code',run)]}
    folder=BASE/'kaggle/casmi26-1536-nested-gpu-comparison';folder.mkdir(parents=True,exist_ok=True)
    (folder/'notebook.ipynb').write_text(json.dumps(nb,indent=1))
    (ROOT/'notebooks/casmi26_1536_nested_gpu_comparison.ipynb').write_text(json.dumps(nb,indent=1))
    metadata={'id':'develuse/casmi26-1536-nested-gpu-configurations','title':'CASMI26 1536 nested GPU configurations','code_file':'notebook.ipynb','language':'python','kernel_type':'notebook','is_private':True,'enable_gpu':True,'enable_tpu':False,'enable_internet':True,'dataset_sources':[],'kernel_sources':['develuse/casmi26-fragment-ablation-and-audit'],'competition_sources':['enveda-CASMI26-molecule-id-mass-spectra']}
    (folder/'kernel-metadata.json').write_text(json.dumps(metadata,indent=2))
    write_manifest={'source_sha256':hashlib.sha256(source.encode()).hexdigest(),'notebook_sha256':hashlib.sha256((folder/'notebook.ipynb').read_bytes()).hexdigest(),'model_test_run_locally':False,'grid_count':1536}
    (BASE/'packaging_manifest.json').write_text(json.dumps(write_manifest,indent=2))
    print(folder)


if __name__=='__main__':main()
