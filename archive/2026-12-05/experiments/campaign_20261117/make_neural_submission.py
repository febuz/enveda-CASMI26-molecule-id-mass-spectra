"""Generate the general offline T4 submission; never embeds test predictions."""
from pathlib import Path
import ast,json,hashlib,argparse
BASE=Path(__file__).parent;ROOT=BASE.parents[1]
p=argparse.ArgumentParser();p.add_argument('--device',choices=['cpu','cuda'],default='cuda');a=p.parse_args()
slug='casmi26-mist-synapse-submission' if a.device=='cuda' else 'casmi26-mist-synapse-cpu-submission'
folder=BASE/'kaggle'/slug;folder.mkdir(parents=True,exist_ok=True)


def cell(kind,text):
    result={'cell_type':kind,'metadata':{},'source':text.splitlines(True),'id':hashlib.sha256(text.encode()).hexdigest()[:12]}
    if kind=='code':result.update(execution_count=None,outputs=[])
    return result


setup="from pathlib import Path\nimport sys,os,json,subprocess,hashlib,zipfile,importlib.metadata,time,html,gc\nWORK=Path('/kaggle/working');PROJECT=Path('/tmp/casmi26_submission');PROJECT.mkdir(exist_ok=True)\nSTART=time.monotonic()\n"
modules=['competition_panels.py','competition_mist_gpu.py','competition_fuse.py','prepare_mist_ranking_inputs.py',
    'score_mist_candidate_panels.py','neural_fusion.py','confirm_neural_ensemble.py','numeric_contract.py',
    'fragment_contract.py','polars_catalogue_inference.py','isolated_catalog_runtime.py']
files={name:BASE/name for name in modules}
files['chemistry_contract_adapter.py']=ROOT/'experiments/campaign_20261116/chemistry_contract_adapter.py'
for name,path in files.items():
    text=path.read_text();ast.parse(text);setup+=f"(PROJECT/{name!r}).write_text({text!r})\n"
setup+='''INPUT=Path('/kaggle/input')
SELECTION=next(INPUT.rglob('neural_ranker.txt')).parent
CONFIRMATION=json.loads(next(INPUT.rglob('confirmation_report.json')).read_text())
assert CONFIRMATION['eligible_for_full_inference'],'Frozen confirmation did not meet the predeclared promotion rule'
ASSETS=next(INPUT.rglob('training_candidate_catalog.parquet')).parent
MODEL=next(p for p in INPUT.rglob('experimental_ranker.txt') if hashlib.file_digest(p.open('rb'),'sha256').hexdigest()=='e82e37753b61d1fc5a9ac1da665a25eac44fb7a97449e93ec30d9f0659a3c5ff')
CATALOG=next(INPUT.rglob('pubchem_pure_shard_01.parquet')).parent.parent
TEST=next(INPUT.rglob('test.parquet'))
STRUCTURE_CACHE=next(INPUT.rglob('structure_cache_manifest.json')).parent
MIST_ASSETS=next(INPUT.rglob('mist_artifact_manifest.json')).parent
manifest=json.loads((MIST_ASSETS/'mist_artifact_manifest.json').read_text())
for name in ['mist_source.zip','mist_msg_noaug.ckpt']:
    item=next(i for i in manifest['files'] if i['name']==name)
    assert hashlib.file_digest((MIST_ASSETS/name).open('rb'),'sha256').hexdigest()==item['sha256']
SOURCE=Path('/tmp/casmi26_mist_publisher');SOURCE.mkdir(exist_ok=True)
with zipfile.ZipFile(MIST_ASSETS/'mist_source.zip') as archive:
    for name in archive.namelist():assert (SOURCE/name).resolve().is_relative_to(SOURCE.resolve())
    archive.extractall(SOURCE)
MIST=next(SOURCE.iterdir())/'src'
PINNED=PROJECT/'pinned'
try:version=importlib.metadata.version('rdkit')
except importlib.metadata.PackageNotFoundError:version='0'
if tuple(map(int,version.split('.')))!=(2026,3,3):
    dirs=sorted({str(p.parent) for p in INPUT.rglob('rdkit-2026.3.3-*.whl')})
    assert dirs
    subprocess.run([sys.executable,'-m','pip','install','--no-index',*[x for d in dirs for x in ['--find-links',d]],'rdkit==2026.3.3','--no-deps','--target',str(PINNED)],check=True)
def run(worker,arguments,packages,timeout,gpu=False):
    remaining=31000-(time.monotonic()-START)
    assert remaining>30,'Total runtime budget exhausted'
    seconds=int(min(timeout,remaining-20))
    command=[sys.executable,str(PROJECT/'isolated_catalog_runtime.py'),'--worker',str(PROJECT/worker),'--pinned',str(PINNED),
        '--extra-packages-json',json.dumps(packages),'--timeout-seconds',str(seconds),'--args-json',json.dumps(arguments)]
    if gpu:command+=['--gpu']
    subprocess.run(command,check=True,timeout=seconds+15,env={**os.environ,'PYTHONPATH':str(MIST)})
    gc.collect()
def args(**values):return [x for name,value in values.items() for x in ['--'+name,str(value)]]
def show(path):
    from IPython.display import display,HTML
    data=json.loads(path.read_text())
    display(HTML('<pre style="white-space:pre-wrap;background:#eef5f8;padding:16px;border-radius:10px">'+html.escape(json.dumps(data,indent=2))+'</pre>'))
    del data
print('Pinned assets verified. Every prediction will be calculated from the mounted input file.')
'''
chemistry='''PANELS=WORK/'chemistry';PANELS.mkdir(exist_ok=True)
chemistry_args=args(assets=ASSETS,model=MODEL,catalog=CATALOG,test=TEST,out=PANELS)+['--structure-cache',str(STRUCTURE_CACHE)]
run('competition_panels.py',chemistry_args,['scipy','lightgbm'],28000)
show(PANELS/'input_summary.json')
show(PANELS/'panels_report.json')
'''
features='''FEATURES=WORK/'neural_inputs';FEATURES.mkdir(exist_ok=True)
run('prepare_mist_ranking_inputs.py',args(development=PANELS,queries=PANELS/'prepared_queries.parquet',out=FEATURES,role='development'),['mist','h5py'],2400)
show(FEATURES/'mist_ranking_preparation_report.json')
'''
gpu='''SCORES=WORK/'neural_scores';SCORES.mkdir(exist_ok=True)
packages=['mist','torch','torchgen','functorch','nvidia','triton','sympy','mpmath','networkx','jinja2','markupsafe','filelock','fsspec','yaml','einops']
run('competition_mist_gpu.py',args(inputs=FEATURES/'development',checkpoint=MIST_ASSETS/'mist_msg_noaug.ckpt',out=SCORES,device=DEVICE),packages,1000,gpu=DEVICE=='cuda')
show(SCORES/'competition_model_report.json')
'''
setup+='DEVICE='+repr(a.device)+'\n'
fusion='''run('competition_fuse.py',args(panels=PANELS,scores=SCORES,selection=SELECTION,test=TEST,out=WORK),['scipy','lightgbm'],1200)
audit=json.loads((WORK/'submission_audit.json').read_text());audit['seconds']=time.monotonic()-START
assert audit['seconds']<32400 and audit['all_ids_once'] and audit['all_smiles_valid'] and audit['metric_unique_candidates']
(WORK/'submission_audit.json').write_text(json.dumps(audit,indent=2))
(WORK/'source_manifest.json').write_text(json.dumps({p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in PROJECT.glob('*.py')},indent=2))
show(WORK/'submission_audit.json')
del audit
gc.collect()
'''
for code in [setup,chemistry,features,gpu,fusion]:ast.parse(code)
nb={'nbformat':4,'nbformat_minor':5,'metadata':{'kernelspec':{'display_name':'Python 3','name':'python3','language':'python'}},'cells':[
    cell('markdown','''# CASMI26 · Chemistry, MIST and SynapseML

**Purpose:** identify atom connectivity from measured LC-MS/MS, ranked by MRR@25.
The model combines spectral analogue retrieval, simple bond-cut compatibility,
a publisher-trained MIST fingerprint transformer, and a SynapseML ranker.

Weights are selected by identity-grouped development OOF and frozen before a
separate confirmation. That confirmation is conditional catalogue retrieval,
not an official leaderboard result or proof of a medal. No hidden-test labels,
query truth formulae or precomputed per-query predictions are used.
'''),
    cell('markdown','''## 1 · Verify the offline contract

Verify source/model checksums and RDKit 2026.03.3. Query-derived formula hypotheses
come from mass-compatible candidate structures. Library and catalogue inputs
remain fixed; no fitting occurs in this notebook. Each data/model stage runs in
its own no-pandas process and releases its hardware when the process exits.
'''),cell('code',setup),
    cell('markdown','''## 2 · Inspect inputs and build chemistry features

The small summary below reports molecule/spectrum counts, polarity and precursor
range. Dataframes live in an isolated CPU worker, not in the presentation kernel.
Finish a complete legacy fallback first, then extend the catalogue from original
PubChem/COCONUT shards. Every input ID is processed dynamically. The expensive
unchanged chemical normalization is memoized by raw structure in a separate CPU
job; this cache stores no query IDs, spectra, query features or predictions.
Any structure missing from the cache uses the original normalizer.
'''),cell('code',chemistry),
    cell('markdown','''## 3 · Explain fragments with candidate formula hypotheses

Try up to 32 candidate parent formulae and retain at most eight using assigned
observed fragment intensity. No query target formula is read. The transformer
receives up to ten assigned fragments and one parent token per spectrum.
Candidate Morgan fingerprints are calculated from candidate structures.
'''),cell('code',features),
    cell('markdown','''## 4 · Run the validated fingerprint transformer

Use FP32 and strict checkpoint loading. In the T4 variant, compare a real-input
CPU fixture with CUDA before scoring. The CPU variant preserves GPU quota during
the long chemistry stage; the separate T4 candidate scorer verifies this model
and its CPU/CUDA numerical contract. Report the actual device used here.
Predict 4,096 fingerprint probabilities and compare candidate fingerprints by
soft Tanimoto and Bernoulli likelihood. Unsupported ions retain the frozen
fallback channel. The isolated model worker exits before final file construction.
'''),cell('code',gpu),
    cell('markdown','''## 5 · Apply frozen fusion and verify every output

The exported SynapseML model uses the feature order proven against JVM scoring.
Apply the already frozen reciprocal-rank fusion. Recompute final metric keys,
keep at most 25 distinct structures, and check all IDs and CSV readback.
The only competition artifact is `submission.csv`; this run contains no
accuracy calculation against hidden labels.
'''),cell('code',fusion)]}
(folder/'notebook.ipynb').write_text(json.dumps(nb,indent=1))
(ROOT/('notebooks/'+slug.replace('-','_')+'.ipynb')).write_text(json.dumps(nb,indent=1))
if a.device=='cuda':nb['metadata']['accelerator']='GPU';(folder/'notebook.ipynb').write_text(json.dumps(nb,indent=1))
(folder/'kernel-metadata.json').write_text(json.dumps({'id':'develuse/'+slug,'title':'CASMI26 MIST Synapse '+('submission' if a.device=='cuda' else 'CPU submission'),
    'code_file':'notebook.ipynb','language':'python','kernel_type':'notebook','is_private':True,'enable_gpu':a.device=='cuda','enable_tpu':False,'enable_internet':False,
    'dataset_sources':['develuse/casmi26-ensemble-assets','rishavae/casmi-2026-candidate-database'],
    'kernel_sources':['develuse/casmi26-fragment-ablation-and-audit','develuse/casmi26-msg-model-artifact-preparation','develuse/casmi26-mist-synapse-selection','develuse/casmi26-mist-frozen-confirmation','develuse/casmi26-canonical-structure-cache'],
    'competition_sources':['enveda-CASMI26-molecule-id-mass-spectra']},indent=2))
print(folder)
