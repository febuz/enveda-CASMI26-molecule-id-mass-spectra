"""Build one distinct full MARINA model notebook. Never launches a GPU or submits."""
import ast,copy,hashlib,json,subprocess
from pathlib import Path

base=Path(__file__).resolve().parent; root=base.parents[1]; out=root/'reports/marina_apply_20261204'
receipt=json.loads((out/'archive_receipt.json').read_text())
assert receipt['status']=='ARCHIVE_VERIFIED' and receipt['is_private'] and receipt['version']==1
base_source=next((out/'base_source').glob('*.ipynb')); notebook=json.loads(base_source.read_text())
assert len(notebook['cells'])==6,'Pinned V39o/v1 must have six original cells'
notebook['cells'][0]['source']=[
 '# CASMI26 MARINA-V39o integrated — experimental full model variant\n',
 '\nBase: published develuse/casmi26-v39o-v39n-pubchem-csi-logodds-k600/1.\n',
 '\nMARINA-DB: Tong et al., Zenodo23467495, DOI10.5281/zenodo.23467495, data CC BY-NC4.0.\n',
 'External simulated spectra are actively consumed in the marina_apply cell, with exact-byte checks and replication references.\n',
 'No full GPU run or quality validation has been completed for this new variant.\n']
for cell in notebook['cells']:
    if cell['cell_type']=='code': cell.update(outputs=[],execution_count=None)
code=''.join(notebook['cells'][2]['source']);assert code.count('GPU=False')==1
notebook['cells'][2]['source']=code.replace('GPU=False','GPU=True',1).splitlines(keepends=True)
dataset=receipt['dataset']; db_sha=receipt['files_sha256_verified']['marina_spectra.sqlite']
source=(base/'marina_score.py').read_text(); source_sha=hashlib.sha256(source.encode()).hexdigest()
source_commit='9b1bd1b9fd2ba5cce0ba32f78dadf2450d682623'
replicator_sha=hashlib.sha256((base/'prepare_marina.ipynb').read_bytes()).hexdigest()
assert hashlib.sha256(subprocess.check_output(['git','show',source_commit+':experiments/marina_apply_20261204/prepare_marina.ipynb'],cwd=root)).hexdigest()==replicator_sha
marina_entry={'source':dataset+'/1','origin':'https://zenodo.org/records/23467495',
 'doi':'10.5281/zenodo.23467495','attribution':'Tong et al., MARINA dataset, benchmark and checkpoints',
 'license':'CC BY-NC 4.0','license_url':'https://creativecommons.org/licenses/by-nc/4.0/',
 'synthetic':True,'reported_spectral_predictor':'ICEBERG 2.1',
 'model_training_lineage':'not independently checkpoint-verified',
 'owner_authorization':'Prima zorg voor vermelding in ons notebook en pas het toe.',
 'replication_notebook':'experiments/marina_apply_20261204/prepare_marina.ipynb',
 'replication_git_commit':source_commit,'replication_notebook_sha256':replicator_sha,
 'source_archive_sha256':'12087760193b0fe107eb123046c53da2deea15695c28167d4e736665a7863c1a',
 'files_sha256':{'marina_spectra.sqlite':db_sha,'marina_score.py':source_sha},
 'consuming_cell':'marina_apply','validation':'private archive and exact adapter bytes verified; no quality metric'}
assert source_sha==receipt['files_sha256_verified']['marina_score.py'],'Notebook must use exactly the tested adapter'
citation=f'''# MARINA-DB application (distinct full model variant, not a platform replay)

Tong et al., **MARINA: Dataset, Benchmark, and Checkpoints for Natural Products
Dereplication and Annotation**, Zenodo record **23467495**, DOI
**10.5281/zenodo.23467495**, https://zenodo.org/records/23467495 .
Data: **CC BY-NC 4.0**, https://creativecommons.org/licenses/by-nc/4.0/ .
Derived SQLite mass index and auxiliary scores; original terms and attribution
retained. MS/MS is ICEBERG2.1-predicted, not a measured spectral library.
No NMR or external checkpoints are loaded here. No CASMI quality gain established.

Replication: experiments/marina_apply_20261204/prepare_marina.ipynb and
prepare_asset.py in the private project repository (issue55, PR53); exact executed
source is also bundled in **{dataset}/1**. The download URL and verified source
archive hash are in marina_provenance.json. Original raw archive:
https://zenodo.org/records/23467495/files/MARINA-DB-raw.zip?download=1 .
Replication source Git commit: **{source_commit}**; replication notebook SHA256:
**{replicator_sha}**, cells marina_replication_source / marina_cpu_build_apply_archive.
The next cell verifies the exact SQLite/adapter hashes before **actively** calling
marina_apply. Missing coverage, measured-library locks and unknown collision
energy are recorded in marina_application.json. Fusion is fixed at0.25 within
same-formula covered slots; candidate availability is unchanged.

Owner authorization: "Prima zorg voor vermelding in ons notebook en pas het toe."
The original baseline source policy is retained for its original inputs. This
explicitly authorized MARINA extension has its own source/byte validation; it
does not claim that upstream ICEBERG training lineage was independently audited.
'''
notebook['cells'].append({'cell_type':'markdown','id':'marina_attribution','metadata':{},'source':citation.splitlines(keepends=True)})
runner='''from pathlib import Path
import hashlib,json,importlib.util
from marina_score import marina_apply
assert importlib.util.find_spec('pandas') is None
database=Path(DB_PATH)
digest=hashlib.sha256()
with database.open('rb') as handle:
    for block in iter(lambda:handle.read(8*1024**2),b''):digest.update(block)
assert digest.hexdigest()==DB_SHA,'MARINA index hash mismatch'
report=marina_apply(Path(WORK_PATH),Path(TEST_PATH),database)
assert report['counters']['scored_candidates']>0,'MARINA input present but no candidate was scored'
print(json.dumps({k:v for k,v in report.items() if k!='molecules'}),flush=True)
'''
code='''# Consuming cell: MARINA attribution and replication references are directly above.
# No network download at inference; the exact private source asset is mounted.
_marina_databases=list(INPUT.rglob('marina_spectra.sqlite'))
assert len(_marina_databases)==1,'Required MARINA source missing or ambiguous'
_marina_db=_marina_databases[0]
'''
code='# MARINA-DB: Tong et al.; DOI10.5281/zenodo.23467495; CC BY-NC4.0\n'+code
code='# Replication: prepare_marina.ipynb, git '+source_commit+', SHA256 '+replicator_sha+'\n'+code
code+='(PROJECT/"marina_score.py").write_text('+repr(source)+')\n'
code+='assert hashlib.sha256((PROJECT/"marina_score.py").read_bytes()).hexdigest()=='+repr(source_sha)+'\n'
code+='(PROJECT/"marina_runner.py").write_text("DB_PATH="+repr(str(_marina_db))+"\\nDB_SHA="+'+repr(repr(db_sha))+'+"\\nWORK_PATH="+repr(str(WORK))+"\\nTEST_PATH="+repr(str(TEST))+"\\n"+'+repr(runner)+')\n'
code+='''subprocess.run([sys.executable,str(PROJECT/'isolated_catalog_runtime.py'),
    '--worker',str(PROJECT/'marina_runner.py'),'--pinned',str(PINNED),
    '--extra-packages-json','[]','--timeout-seconds','3600','--args-json','[]'],check=True,timeout=3660)
_marina_report=json.loads((WORK/'marina_application.json').read_text())
_actual_sources={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in PROJECT.glob('*.py')}
(WORK/'source_manifest.json').write_text(json.dumps(_actual_sources,indent=2))
_audit=json.loads((WORK/'submission_audit.json').read_text())
_audit['candidate']='MARINA-V39o-integrated'
_audit['marina_db_source']={
'''
code+="    'dataset':"+repr(dataset+'/1')+", 'doi':'10.5281/zenodo.23467495', 'license':'CC BY-NC 4.0',\n"
code+="    'database_sha256':"+repr(db_sha)+", 'adapter_sha256':"+repr(source_sha)+",\n"
code+="    'owner_authorized':True, 'synthetic':True, 'quality_tested':False,\n"
code+="    'replicator':'experiments/marina_apply_20261204/prepare_marina.ipynb',\n"
code+="    'upstream_model_training_lineage':'reported ICEBERG2.1; not independently checkpoint-verified'}\n"
code+="(WORK/'submission_audit.json').write_text(json.dumps(_audit,indent=2))\n"
code+='source_registry['+repr(dataset)+']='+repr(marina_entry)+'\n'
code+="(WORK/'source_registry.json').write_text(json.dumps(source_registry,indent=2))\n"
code+="_baseline_policy=json.loads((WORK/'source_policy_report.json').read_text())\n"
code+="(WORK/'marina_source_policy_report.json').write_text(json.dumps({'source_policy':'owner_authorized_MARINA_bytes_verified','baseline_policy':_baseline_policy,'marina_source':source_registry["+repr(dataset)+"],'scope':'Explicit MARINA authorization and byte checks; baseline lineage and full release review remain separate.'},indent=2))\n"
code+="print(json.dumps({'marina_db':_marina_report['counters'],'source':'10.5281/zenodo.23467495','license':'CC BY-NC 4.0'}))\n"
ast.parse(code)
notebook['cells'].append({'cell_type':'code','id':'marina_apply','metadata':{},'outputs':[],'execution_count':None,'source':code.splitlines(keepends=True)})
directory=base/'kaggle/casmi26-marina-v39o-integrated-20261204';directory.mkdir(parents=True,exist_ok=True)
metadata=json.loads((out/'base_source/kernel-metadata.json').read_text())
metadata.update(id='develuse/casmi26-marina-v39o-integrated-20261204',title='CASMI26 MARINA V39o integrated 20261204',
 code_file='notebook.ipynb',is_private=True,enable_gpu=True,enable_internet=False)
metadata['dataset_sources']=list(metadata.get('dataset_sources') or [])+[dataset]
(directory/'notebook.ipynb').write_text(json.dumps(notebook,indent=1)+'\n')
(directory/'kernel-metadata.json').write_text(json.dumps(metadata,indent=2)+'\n')
(directory/'marina_source_registry.json').write_text(json.dumps({dataset:marina_entry},indent=2)+'\n')
manifest={'candidate':'MARINA-V39o-integrated','base_kernel':'develuse/casmi26-v39o-v39n-pubchem-csi-logodds-k600/1',
 'base_source_cell_sha256':[hashlib.sha256(''.join(c['source']).encode()).hexdigest() for c in json.loads(base_source.read_text())['cells']],
 'notebook_sha256':hashlib.sha256((directory/'notebook.ipynb').read_bytes()).hexdigest(),
 'marina_adapter_sha256':source_sha,'marina_database_sha256':db_sha,'dataset':dataset+'/1',
 'gpu_run_started':False,'pushed':False,'quality_tested':False,'official_submission':False}
(directory/'build_manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
print(json.dumps(manifest,indent=2))
