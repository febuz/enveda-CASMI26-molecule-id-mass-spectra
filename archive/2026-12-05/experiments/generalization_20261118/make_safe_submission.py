"""Package execution repair separately from unconfirmed model improvements."""
from pathlib import Path
import ast,hashlib,json
BASE=Path(__file__).parent;ROOT=BASE.parents[1];OLD=ROOT/'experiments/campaign_20261117'
def cell(kind,text):
    c={'cell_type':kind,'metadata':{},'source':text.splitlines(True),'id':hashlib.sha256(text.encode()).hexdigest()[:12]}
    if kind=='code':c.update(execution_count=None,outputs=[])
    return c
setup="from pathlib import Path\nimport sys,subprocess,json,hashlib,gc,html\nPROJECT=Path('/tmp/safe_fragment');PROJECT.mkdir(exist_ok=True)\n"
files={n:OLD/n for n in ['numeric_contract.py','fragment_contract.py','polars_catalogue_inference.py','isolated_catalog_runtime.py']}
files.update({n:BASE/n for n in ['competition_safe_inference.py','check_safe_inference.py']})
for n,p in files.items():
    text=p.read_text();ast.parse(text);setup+=f"(PROJECT/{n!r}).write_text({text!r})\n"
setup+='''INPUT=Path('/kaggle/input');PINNED=PROJECT/'pinned'
dirs=sorted({str(p.parent) for p in INPUT.rglob('rdkit-2026.3.3-*.whl')});assert dirs
subprocess.run([sys.executable,'-m','pip','install','--no-index','--no-deps',*[x for d in dirs for x in ['--find-links',d]],'--target',str(PINNED),'rdkit==2026.3.3'],check=True)
tests=list(INPUT.rglob('test.parquet'));assert len(tests)==1,'Competition test input ambiguous'
TEST=tests[0];ASSETS=next(INPUT.rglob('references.parquet')).parent
MODEL=next(p for p in INPUT.rglob('experimental_ranker.txt') if hashlib.file_digest(p.open('rb'),'sha256').hexdigest()=='e82e37753b61d1fc5a9ac1da665a25eac44fb7a97449e93ec30d9f0659a3c5ff')
CACHE=next(INPUT.rglob('structure_cache_manifest.json')).parent
OUT=Path('/kaggle/working')
def arguments(**values):return [x for n,v in values.items() for x in ['--'+n,str(v)]]
'''
for test in [True,False]:
    slug='casmi26-safe-fragment-contract' if test else 'casmi26-safe-fragment-submission'
    worker='check_safe_inference.py' if test else 'competition_safe_inference.py'
    budget=3000 if test else 31000
    run=f"subprocess.run([sys.executable,str(PROJECT/'isolated_catalog_runtime.py'),'--worker',str(PROJECT/{worker!r}),'--pinned',str(PINNED),'--extra-packages-json','[\"scipy\",\"lightgbm\"]','--timeout-seconds',{str(budget)!r},'--args-json',json.dumps(arguments(test=TEST,assets=ASSETS,model=MODEL,cache=CACHE,out=OUT))],check=True,timeout={budget+30})\n"
    run+="(OUT/'source_manifest.json').write_text(json.dumps({p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in PROJECT.glob('*.py')},indent=2))\ngc.collect()\n"
    display='''from IPython.display import display,HTML
audit=json.loads((OUT/REPORT).read_text())
display(HTML('<div style="background:#eef7f3;padding:20px;border-radius:12px;font-family:Arial"><b>Execution receipt</b><pre style="white-space:pre-wrap">'+html.escape(json.dumps({k:v for k,v in audit.items() if k not in ['queries','input_repairs','chemistry_repairs']},indent=2))+'</pre></div>'))
del audit;gc.collect()
'''.replace('REPORT',repr('safe_contract_report.json' if test else 'submission_audit.json'))
    for s in [setup,run,display]:ast.parse(s)
    cells=[cell('markdown','# CASMI26 · Safe frozen fragment inference\n\nExecution repair using the original frozen model. No new learned model or quality claim. Read every ID from the mounted input; release each candidate matrix after use. All data processing runs in a Polars/Arrow worker without pandas.\n'),
        cell('markdown','## Offline source and chemistry contract\n\nRDKit2026.03.3, verified frozen model hash and a structure-only memoization cache. No predictions or query identities are cached.\n'),cell('code',setup),
        cell('markdown','## Process the actual inputs\n\nNo fixed400-molecule assumption, no target labels, no fitting. Keep original SMILES for scoring, independently recompute metric keys, group repeated acquisitions and stream results. A timed degraded completion path is explicitly reported.\n'),cell('code',run),
        cell('markdown','## Review the execution receipt\n\nA public execution pass does not prove a hidden rerun pass or a leaderboard score. A separate official status check reads errorDescription as well as status.\n'),cell('code',display)]
    folder=BASE/'kaggle'/slug;folder.mkdir(exist_ok=True)
    (folder/'notebook.ipynb').write_text(json.dumps({'nbformat':4,'nbformat_minor':5,'metadata':{'kernelspec':{'name':'python3','language':'python','display_name':'Python 3'}},'cells':cells},indent=1))
    (folder/'kernel-metadata.json').write_text(json.dumps({'id':'develuse/'+slug,'title':slug.replace('-',' '),'code_file':'notebook.ipynb','language':'python','kernel_type':'notebook',
        'is_private':True,'enable_gpu':False,'enable_tpu':False,'enable_internet':False,'dataset_sources':['develuse/casmi26-ensemble-assets'],
        'competition_sources':['enveda-CASMI26-molecule-id-mass-spectra'],'kernel_sources':['develuse/casmi26-fragment-ablation-and-audit','develuse/casmi26-canonical-structure-cache']},indent=2))
    print(folder)
