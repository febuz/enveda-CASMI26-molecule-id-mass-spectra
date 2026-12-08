"""Create remote-only preparation and offline functional test notebooks.

No notebook execution occurs on the laptop. Model weights stay on Kaggle.
"""
from pathlib import Path
import hashlib,json,os
ROOT=Path(__file__).parent

def md(s):return {'cell_type':'markdown','metadata':{},'source':s.splitlines(True)}
def code(s):return {'cell_type':'code','execution_count':None,'metadata':{},'outputs':[],'source':s.splitlines(True)}
def save(slug,title,cells,internet=False,datasets=None,kernels=None):
 folder=ROOT/'kaggle'/slug;folder.mkdir(parents=True,exist_ok=True)
 nb={'nbformat':4,'nbformat_minor':5,'metadata':{'kernelspec':{'display_name':'Python 3','language':'python','name':'python3'}},'cells':cells}
 for c in cells:c['id']=hashlib.sha256(''.join(c['source']).encode()).hexdigest()[:12]
 (folder/'notebook.ipynb').write_text(json.dumps(nb,indent=1))
 (folder/'kernel-metadata.json').write_text(json.dumps({'id':'develuse/'+slug,'title':title,'code_file':'notebook.ipynb',
  'language':'python','kernel_type':'notebook','is_private':True,'enable_gpu':False,'enable_tpu':False,'enable_internet':internet,
  'dataset_sources':datasets or [],'kernel_sources':kernels or [],'competition_sources':['enveda-CASMI26-molecule-id-mass-spectra']},indent=2))

builder=r'''from pathlib import Path
import hashlib,json,requests,time,torch
OUT=Path('/kaggle/working');start=time.monotonic()
MODEL='roman-bushuiev/DreaMS';REV='c81a62766b10dd1d39fcda3edec5ef88623e5f6b'
NAME='DreaMS_embedding_model_torchscript.pt'
SHA='df69866990b194b27d5497e440f87f6ceca568ee512e7c22cb1f278721376f0c'
url=f'https://huggingface.co/{MODEL}/resolve/{REV}/{NAME}'
target=OUT/NAME;digest=hashlib.sha256()
with requests.get(url,stream=True,timeout=120) as r:
 r.raise_for_status()
 with target.open('wb') as f:
  for block in r.iter_content(8*1024*1024):
   if block:f.write(block);digest.update(block)
assert digest.hexdigest()==SHA,'Checkpoint differs from pinned official Hugging Face LFS SHA'
settings_url=f'https://huggingface.co/{MODEL}/resolve/{REV}/DreaMS_embedding_model_torchscript_settings.json'
r=requests.get(settings_url,timeout=60);r.raise_for_status();settings=r.json()
(OUT/'DreaMS_embedding_model_torchscript_settings.json').write_text(json.dumps(settings,indent=2))
torch.set_num_threads(2);model=torch.jit.load(str(target),map_location='cpu').eval()
schema=str(model.forward.schema)
report={'model':MODEL,'revision':REV,'file':NAME,'sha256':digest.hexdigest(),'bytes':target.stat().st_size,
 'source_url':url,'settings':settings,'forward_schema':schema,'torch':torch.__version__,
 'license':'Hugging Face model card MIT; upstream Zenodo weight attribution CC BY 4.0 retained',
 'host_permission':'https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/745604',
 'storage':'Kaggle versioned notebook output; no local model download',
 'seconds':time.monotonic()-start,'training':False,'quality_improvement_measured':False}
(OUT/'model_manifest.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
'''
save('casmi26-approved-model-preparation','CASMI26 approved model preparation',[
 md('# CASMI26: prepare approved model artifacts on Kaggle\n\nDownload pinned DreaMS weights from the official model publisher, verify SHA-256 and inspect the interface. This preparation run uses internet; the dependent functional test must disable internet. CPU only. No training, hidden-test predictions, leaderboard tuning or quality claims.'),code(builder)],internet=True)

def source_writer(files):
 s="from pathlib import Path\nimport sys,os,json,subprocess\nWORK=Path('/kaggle/working');PROJECT=WORK/'project';PROJECT.mkdir(exist_ok=True)\n"
 for name,path in files.items():
  s+=f"p=PROJECT/{name!r};p.parent.mkdir(parents=True,exist_ok=True);p.write_text({path.read_text()!r})\n"
 return s

repo=ROOT if (ROOT/'src/pipeline.py').exists() else Path(os.environ.get('CASMI_BASE_REPO','/Users/develuse/Kaggle/CASMI/CASMI2026'))
files={'src/pipeline.py':repo/'src/pipeline.py','src/fragment_features.py':ROOT/'src/fragment_features.py',
 'experiments/prepare_fragment_ablation.py':ROOT/'experiments/prepare_fragment_ablation.py',
 'experiments/evaluate_fragment_ablation.py':ROOT/'experiments/evaluate_fragment_ablation.py'}
bootstrap='''import importlib.metadata
try:version=importlib.metadata.version('rdkit')
except importlib.metadata.PackageNotFoundError:version='0'
if tuple(map(int,version.split('.')))!=(2026,3,3):
 dirs=sorted({str(p.parent) for p in Path('/kaggle/input').rglob('rdkit-2026.3.3-*.whl')})
 if not dirs:raise RuntimeError('Attach our private assets dataset with offline wheels')
 subprocess.run([sys.executable,'-m','pip','install','--no-index',*[a for d in dirs for a in ['--find-links',d]],'rdkit==2026.3.3','--no-deps','--target',str(WORK/'pinned')],check=True)
os.environ['PYTHONPATH']=str(WORK/'pinned')+os.pathsep+str(PROJECT/'src')
'''
run_ablation='''TRAIN=next(Path('/kaggle/input').rglob('train.parquet'))
ASSETS=next(Path('/kaggle/input').rglob('validation_manifest.parquet')).parent
OUT=WORK/'fragment_ablation'
subprocess.run([sys.executable,str(PROJECT/'experiments/prepare_fragment_ablation.py'),'--train',str(TRAIN),'--assets',str(ASSETS),'--out',str(OUT)],check=True)
subprocess.run([sys.executable,str(PROJECT/'experiments/evaluate_fragment_ablation.py'),'--out',str(OUT)],check=True,env={**os.environ,'OMP_NUM_THREADS':'2'})
print((OUT/'metrics.json').read_text())
'''
save('casmi26-fragment-ablation-and-audit','CASMI26 fragment ablation and audit',[
 md('# CASMI26: independent fragment-feature ablation\n\nRuns entirely on Kaggle CPU, offline. All 156 previously examined identities become development data. A new 120-identity audit is fixed before scoring. Development-only OOF selects model family and weights; audit is evaluated once afterwards. No GPU training. No production promotion. RMSE is not the competition metric.'),
 code(source_writer(files)),code(bootstrap),code(run_ablation)],datasets=['develuse/casmi26-ensemble-assets'])

smoke_files={'src/pipeline.py':repo/'src/pipeline.py','src/dreams_adapter.py':ROOT/'src/dreams_adapter.py',
             'src/fragment_features.py':ROOT/'src/fragment_features.py'}
smoke=r'''import time,hashlib,platform
import numpy as np,pandas as pd,polars as pl,pyarrow.parquet as pq
sys.path[:0]=[str(WORK/'pinned'),str(PROJECT/'src')]
from pipeline import predict,load_catalog,canonical_candidates,query_frame,identity,fp,rrf
from rdkit import DataStructs
from dreams_adapter import DreamsEmbedding,eligible,normalize,MODEL_SHA256
from fragment_features import sample_checks
start=time.monotonic()
ASSETS=next(Path('/kaggle/input').rglob('parity_fixture.parquet')).parent
CKPT=next(Path('/kaggle/input').rglob('DreaMS_embedding_model_torchscript.pt'))
fixture=pd.read_parquet(ASSETS/'parity_fixture.parquet')
baseline,records=predict(fixture,ASSETS,WORK/'baseline_fixture',budget_seconds=1800)
rows=[r for r in fixture.to_dict('records') if eligible(r)]
assert rows,'Fixture must include supported positive spectra'
encoder=DreamsEmbedding(CKPT);ts=time.monotonic();E=normalize(encoder.encode(rows));embedding_seconds=time.monotonic()-ts
repeat=normalize(encoder.encode(rows[:1]));assert np.allclose(repeat,E[:1],atol=1e-5)
assert np.allclose(np.linalg.norm(E,axis=1),1,atol=1e-5)
# This small same-fixture search checks plumbing only. It is deliberately NOT
# used for quality estimates or production weights: self matches are masked.
sim=E@E.T;np.fill_diagonal(sim,-np.inf);predictions=[]
for i,row in enumerate(rows):
 rec=records[row['molecule_id']];neighbors=np.argsort(-sim[i],kind='stable')[:min(3,len(rows)-1)]
 score=np.zeros(len(rec),np.float32);cfp=[fp(r['smiles']) for r in rec]
 for j in neighbors:
  neighbor=records[rows[j]['molecule_id']]
  proxy=max(neighbor,key=lambda r:r['analog'])['smiles']
  score+=max(float(sim[i,j]),0)*np.asarray(DataStructs.BulkTanimotoSimilarity(fp(proxy),cfp),np.float32)
 fused=.75*rrf([r['analog'] for r in rec])+.25*rrf(score)
 order=np.argsort(-fused,kind='stable')[:25];guesses=[rec[j]['smiles'] for j in order]
 assert len({identity(s)[0] for s in guesses})==len(guesses)
 predictions.append({'molecule_id':row['molecule_id'],'smiles':';'.join(guesses)})
pd.DataFrame(predictions).drop_duplicates('molecule_id').to_csv(WORK/'integration_fixture_predictions.csv',index=False)
shards=sorted(p for p in Path('/kaggle/input').rglob('pubchem_pure_shard_*.parquet'))
assert shards,'Attach the publicly available candidate database dataset'
scan_start=time.monotonic();schema=pl.scan_parquet(shards).collect_schema()
assert {'exact_mass','smiles','inchikey14'}<=set(schema.names()),schema
q=query_frame(fixture);masses=np.unique(q.query_mass.to_numpy());predicate=pl.lit(False)
for mass in masses:
 tolerance=max(.003,abs(mass)*30e-6)
 predicate=predicate|pl.col('exact_mass').is_between(mass-tolerance,mass+tolerance)
retrieved=pl.scan_parquet(shards).select('exact_mass','smiles','inchikey14').filter(predicate).collect(engine='streaming')
raw_count=sum(pq.ParquetFile(p).metadata.num_rows for p in shards)
scan_seconds=time.monotonic()-scan_start
retrieved.write_parquet(WORK/'fixture_external_candidates.parquet')
assert len(retrieved)>0
# Check metric normalization on a bounded sample, never trust raw IK14 labels
# to equal the competition's tautomer-canonicalized keys.
keys=[identity(s) for s in retrieved['smiles'].head(64).to_list()];valid=sum(k is not None for k in keys)
assert valid>0
report={'status':'passed','platform':'kaggle_cpu','internet_required_at_inference':False,'gpu_used':False,
 'model_sha256':MODEL_SHA256,'embedding_shape':list(E.shape),'embedding_seconds':embedding_seconds,
 'embedding_repeated_batch_consistent':True,'fixture_baseline_molecules':len(baseline),
 'fixture_fused_molecules':pd.DataFrame(predictions).molecule_id.nunique(),
 'external_candidate_raw_rows':raw_count,'external_shards':len(shards),'external_mass_window_rows':len(retrieved),
 'external_stream_scan_seconds':scan_seconds,'external_identity_sample_valid':valid,
 'fragment_checks':sample_checks(),'seconds':time.monotonic()-start,
 'quality_improvement_measured':False,'production_promoted':False,'colab_tested':False,
 'warning':'Functionality only. Same-fixture neighbors, fixed illustrative weights; no held-out performance or medal claim.'}
(WORK/'integration_report.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
'''
save('casmi26-approved-model-offline-functional-test','CASMI26 approved model offline functional test',[
 md('# CASMI26: offline integration functional test\n\nLoads pinned, host-approved DreaMS TorchScript from an attached versioned preparation output. Runs embeddings and a small illustrative rank fusion, the existing retrieval pipeline and streaming PubChem candidate selection. CPU only, internet disabled. Functionality is distinct from held-out quality. Colab and GPU compatibility remain pending. This is not the final submission notebook.'),
 code(source_writer(smoke_files)),code(bootstrap),code(smoke)],datasets=['develuse/casmi26-ensemble-assets','rishavae/casmi-2026-candidate-database'],kernels=['develuse/casmi26-approved-model-preparation'])

if __name__=='__main__':print('Remote artifact preparation notebook generated.')
