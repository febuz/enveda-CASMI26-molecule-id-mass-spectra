"""Remote meaningful contracts, real pinned-query application and private archive."""
from datetime import datetime,timezone
import importlib.util,json,math,re,shutil,time,os,zipfile
from pathlib import Path
import requests
from kaggle.api.kaggle_api_extended import KaggleApi
from prepare_asset import marina_digest
from marina_score import marina_cosine,marina_identity,marina_order,marina_apply

ROOT=Path('/content/marina'); OUT=ROOT/'asset'; SRC=ROOT/'src'; WORK=ROOT/'applied'
assert importlib.util.find_spec('pandas') is None
assert os.getenv('COLAB_GPU','0') in ('','0'),'CPU preparation must not allocate a GPU'
api=KaggleApi();api.authenticate(); WORK.mkdir(exist_ok=True)
checks={}
peaks=[[10.,1.],[20.,4.],[100.,100.]]
assert abs(marina_cosine(peaks,peaks,100.)-1)<1e-12
checks['identical_after_precursor_removal']=True
assert marina_cosine([],peaks,100.) is None
assert marina_cosine([[None,3.],[10.,None]],peaks,100.) is None
assert abs(marina_cosine(list(reversed(peaks)),peaks,100.)-1)<1e-12
checks['empty_and_permutation']=True
assert marina_identity('C[C@H](O)C(=O)O')==marina_identity('C[C@@H](O)C(=O)O')
assert marina_identity('CC(=O)C')==marina_identity('C=C(O)C')
checks['metric_stereo_tautomer']=True
sample=['CCCO','CC(C)O','CCOC']
scores={marina_identity(s):float(i) for i,s in enumerate(sample)}
assert marina_order(sample,scores,locked=True)==sample
assert marina_order(sample,{})==sample
assert sorted(marina_order(sample,scores))==sorted(sample)
checks['lock_missing_and_candidate_preservation']=True
(OUT/'contracts.json').write_text(json.dumps({'status':'PASS','checks':checks,'gpu_used':False},indent=2)+'\n')

base='develuse/casmi26-v39o-v39n-pubchem-csi-logodds-k600/1'
for name in ('submission.csv','molecule_detail.jsonl','submission_audit.json'):
    api.kernels_output(base,str(WORK),file_pattern='(^|/)'+re.escape(name)+'$',force=True,quiet=True,page_size=100)
    paths=list(WORK.rglob(name));assert len(paths)==1,(name,paths)
    if paths[0]!=WORK/name: shutil.copyfile(paths[0],WORK/name)
api.competition_download_file('enveda-CASMI26-molecule-id-mass-spectra','test.parquet',path=str(ROOT),quiet=True)
test=ROOT/'test.parquet'
if not test.exists():
    for archive in ROOT.glob('test.parquet*.zip'):
        with zipfile.ZipFile(archive) as z:
            matches=[n for n in z.namelist() if Path(n).name=='test.parquet'];assert len(matches)==1
            with z.open(matches[0]) as source, test.open('wb') as target: shutil.copyfileobj(source,target)
assert marina_digest(test)=='2fa29c4aa06e93b48e0cd6619fd2de3f4e956f0019d242141678b7287f2b43e0','Pinned visible execution input mismatch'
report=marina_apply(WORK,test,OUT/'marina_spectra.sqlite')
assert report['counters']['scored_candidates']>0,'Required MARINA source did not score any candidate'
report.update(base_kernel=base,test_sha256=marina_digest(test),execution_scope='visible example application only; no quality metric')
(WORK/'marina_application.json').write_text(json.dumps(report,indent=2)+'\n')
shutil.copyfile(WORK/'marina_application.json',OUT/'marina_application.json')
for name in ('prepare_asset.py','marina_score.py','pipeline.py','apply_and_archive.py','PROTOCOL.rst'):
    shutil.copyfile(SRC/name,OUT/name)
(OUT/'LICENSE_SOURCE.txt').write_text('MARINA data: Tong et al., Zenodo23467495, DOI10.5281/zenodo.23467495.\nCC BY-NC4.0: https://creativecommons.org/licenses/by-nc/4.0/\nDerived mass index and candidate scores; spectra remain synthetic ICEBERG2.1 predictions. Original source terms apply.\n')
files={p.name:marina_digest(p) for p in OUT.iterdir() if p.is_file()}
(OUT/'asset_manifest.json').write_text(json.dumps({'files_sha256':files,'source_record':23467495,'synthetic':True},indent=2)+'\n')
slug='casmi26-marina-ms-index-20261204'; dataset='develuse/'+slug
(OUT/'dataset-metadata.json').write_text(json.dumps({'id':dataset,'title':'CASMI26 MARINA MS index 20261204',
 'licenses':[{'name':'other'}],'description':'Private derived MARINA-DB MS/MS index. Tong et al., Zenodo23467495, DOI10.5281/zenodo.23467495, CC BY-NC4.0 applies, including attribution and non-commercial limitation. Source download/checksum/adapter code included. Not measured spectra. No broader redistribution permission.'},indent=2))
response=json.loads(str(api.dataset_create_new(str(OUT),public=False,quiet=True,convert_to_csv=False)))
assert response.get('error') is None,response
for attempt in range(45):
    try:
        if api.dataset_status(dataset)=='ready':break
    except requests.HTTPError as error:
        if error.response.status_code not in (403,404,429,500,502,503):raise
    time.sleep(10)
else:raise TimeoutError('Private MARINA dataset not ready')
matches=[]
for attempt in range(18):
    matches=[r for r in api.dataset_list(mine=True,search='CASMI26 MARINA MS index') if r.ref==dataset]
    if matches:break
    time.sleep(10)
assert len(matches)==1 and matches[0].is_private and matches[0].current_version_number==1
verify=ROOT/'readback';verify.mkdir(exist_ok=True)
for name,sha in files.items():
    api.dataset_download_file(dataset+'/1',name,path=str(verify),quiet=True)
    assert marina_digest(verify/name)==sha,name
receipt={'status':'ARCHIVE_VERIFIED','dataset':dataset,'version':1,'is_private':True,
         'files_sha256_verified':files,'gpu_used':False,'official_submission':False,
         'verified_utc':datetime.now(timezone.utc).isoformat()}
(ROOT/'archive_receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
print(json.dumps({'archive':receipt,'application':report['counters']}),flush=True)
