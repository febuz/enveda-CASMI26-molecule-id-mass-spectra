from pathlib import Path
import ast,hashlib,json
BASE=Path(__file__).parent;ROOT=BASE.parents[1];OLD=ROOT/'experiments/campaign_20261117'

def write(slug,source,inputs,datasets,gpu=False,description='',competition=False):
    ast.parse(source);folder=BASE/'kaggle'/slug;folder.mkdir(parents=True,exist_ok=True)
    cells=[{'cell_type':'markdown','metadata':{},'source':['# '+slug.replace('-',' ')+'\n',description+'\n']},
        {'cell_type':'code','metadata':{},'execution_count':None,'outputs':[],'source':source.splitlines(True)}]
    for c in cells:c['id']=hashlib.sha256(''.join(c['source']).encode()).hexdigest()[:12]
    (folder/'notebook.ipynb').write_text(json.dumps({'nbformat':4,'nbformat_minor':5,'metadata':{'kernelspec':{'name':'python3','display_name':'Python 3','language':'python'},**({'accelerator':'GPU'} if gpu else {})},'cells':cells},indent=1))
    (folder/'kernel-metadata.json').write_text(json.dumps({'id':'develuse/'+slug,'title':slug.replace('-',' '),'code_file':'notebook.ipynb','language':'python','kernel_type':'notebook','is_private':True,
        'enable_gpu':gpu,'enable_tpu':False,'enable_internet':False,'dataset_sources':datasets,'kernel_sources':inputs,'competition_sources':['enveda-CASMI26-molecule-id-mass-spectra'] if competition else []},indent=2));print(folder)

known=json.loads((BASE/'kaggle/casmi26-fiora-native-t4/notebook.ipynb').read_text());code=''.join(known['cells'][1]['source'])
s=code.split("TRAINING=next(INPUT.rglob('train_spectra.parquet'))")[0]
worker=(BASE/'fiora_rank_probe.py').read_text();ast.parse(worker);s+=f"(PROJECT/'fiora_rank_probe.py').write_text({worker!r})\n"
packages=next(ast.literal_eval(n.value) for n in ast.parse(code).body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='packages' for t in n.targets))
s+='''EXTERNAL=next(INPUT.rglob('external_measured_queries.parquet')).parent
EXPANDED=next(INPUT.rglob('ranking_quality_report.json')).parent
CONSUMED=next(INPUT.rglob('sealed_fresh_labels.parquet')).parent
OUT=Path('/kaggle/working/fiora_rerank');OUT.mkdir(exist_ok=True)
(OUT/'visualization_import_patch.json').write_text(json.dumps(patches,indent=2))
arguments=[x for n,v in [('source',SOURCE),('artifacts',ARTIFACTS),('external',EXTERNAL),('expanded',EXPANDED),('consumed',CONSUMED),('out',OUT)] for x in ['--'+n,str(v)]]
'''
s+=f"packages={packages!r}\n"
s+='''subprocess.run([sys.executable,str(PROJECT/'isolated_catalog_runtime.py'),'--worker',str(PROJECT/'fiora_rank_probe.py'),'--pinned',str(PINNED),'--extra-packages-json',json.dumps(packages),'--gpu','--timeout-seconds','1000','--args-json',json.dumps(arguments)],
    check=True,timeout=1050,env={**os.environ,'PYTHONPATH':str(SOURCE)+os.pathsep+str(PINNED)})
shutil.copyfile(PROJECT/'runtime_manifest.json',OUT/'runtime_manifest.json')
(OUT/'source_manifest.json').write_text(json.dumps({p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in PROJECT.glob('*.py')},indent=2))
'''
write('casmi26-fiora-forward-rerank',s,['develuse/casmi26-fiora-open-artifact-prep','develuse/casmi26-independent-spectra-benchmark','develuse/casmi26-expanded-catalogue-ranking','develuse/casmi26-fresh-catalogue-confirmation'],
      ['develuse/casmi26-ensemble-assets'],gpu=True,description='Fixed development-only test:48 hash-selected supported queries across two consumed cohorts. Simulate20 baseline candidates at3 native HCD CE values, remove precursor, compare spectral matches,9 small residual variants and9 permuted-score controls. New locked sets are not attached.')
s="from pathlib import Path\nimport sys,subprocess,json,hashlib,shutil,importlib.metadata\nPROJECT=Path('/tmp/casmi26_strict_locked');PROJECT.mkdir(exist_ok=True)\n"
for name,path in {'build_strict_locked_panel.py':BASE/'build_strict_locked_panel.py',**{n:OLD/n for n in ['numeric_contract.py','fragment_contract.py','polars_catalogue_inference.py','isolated_catalog_runtime.py']}}.items():
    text=path.read_text();ast.parse(text);s+=f"(PROJECT/{name!r}).write_text({text!r})\n"
s+=f"(PROJECT/'reserved_public_identity_hashes.json').write_text({(OLD/'reserved_public_identity_hashes.json').read_text()!r})\n"
s+='''INPUT=Path('/kaggle/input');PINNED=PROJECT/'pinned'
try:version=importlib.metadata.version('rdkit')
except importlib.metadata.PackageNotFoundError:version='0'
if tuple(map(int,version.split('.')))!=(2026,3,3):
    dirs=sorted({str(p.parent) for p in INPUT.rglob('rdkit-2026.3.3-*.whl')});assert dirs
    subprocess.run([sys.executable,'-m','pip','install','--no-index',*[x for d in dirs for x in ['--find-links',d]],'rdkit==2026.3.3','--no-deps','--target',str(PINNED)],check=True)
TRAIN=next(INPUT.rglob('train.parquet'));ASSETS=next(INPUT.rglob('references.parquet')).parent
PRIOR=next(INPUT.rglob('external_labels.parquet')).parent;CONSUMED=next(INPUT.rglob('sealed_fresh_labels.parquet')).parent
OUT=Path('/kaggle/working/strict_locked');OUT.mkdir(exist_ok=True)
arguments=[x for n,v in [('train',TRAIN),('assets',ASSETS),('prior',PRIOR),('consumed',CONSUMED),('out',OUT)] for x in ['--'+n,str(v)]]
subprocess.run([sys.executable,str(PROJECT/'isolated_catalog_runtime.py'),'--worker',str(PROJECT/'build_strict_locked_panel.py'),'--pinned',str(PINNED),
    '--extra-packages-json','["scipy"]','--timeout-seconds','3300','--args-json',json.dumps(arguments)],check=True,timeout=3400)
shutil.copyfile(PROJECT/'runtime_manifest.json',OUT/'runtime_manifest.json')
(OUT/'source_manifest.json').write_text(json.dumps({p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in PROJECT.glob('*.py')},indent=2))
'''
write('casmi26-strict-locked-panel',s,['develuse/casmi26-independent-spectra-benchmark','develuse/casmi26-fresh-catalogue-confirmation'],['develuse/casmi26-ensemble-assets'],competition=True,
      description='Prepare256 new locked real-spectrum identities, excluding conservative supersets of old14000 neural selections and8192 augmentation preselection plus all consumed evaluation identities. Do not open the earlier augmentation locked file. Create reference exclusion mask for blinded inference. No model evaluation, no label values printed.')
