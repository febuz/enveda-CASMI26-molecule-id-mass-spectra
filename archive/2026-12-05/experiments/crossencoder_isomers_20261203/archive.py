"""Remote private artifact publication with exact version1 SHA-256 readback."""
import argparse
import hashlib
import json
from pathlib import Path
import time
import requests
from kaggle.api.kaggle_api_extended import KaggleApi

parser=argparse.ArgumentParser(); parser.add_argument('--mode',choices=['prepared','models'],required=True)
args=parser.parse_args()
directory=Path('/content/xce/prepared' if args.mode=='prepared' else '/content/xce/out')
slug='casmi26-crossencoder-'+('inputs' if args.mode=='prepared' else 'models')+'-20261203'
dataset='develuse/'+slug
files=[p for p in directory.iterdir() if p.is_file() and p.name not in ('dataset-metadata.json','artifact_manifest.json','archive_receipt.json')]
assert files
hashes={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
(directory/'artifact_manifest.json').write_text(json.dumps(hashes,indent=2))
(directory/'dataset-metadata.json').write_text(json.dumps({'id':dataset,'title':slug.replace('-',' '),
    'licenses':[{'name':'other'}],'description':'Private restricted CASMI research under issue47. Original source terms apply; no redistribution permission is granted. No official submission or fresh confirmation.'},indent=2))
api=KaggleApi(); api.authenticate()
try:
    existing=api.dataset_status(dataset)
except requests.HTTPError as error:
    if error.response.status_code not in (403,404): raise
    existing=None
if existing is None:
    result=api.dataset_create_new(str(directory),public=False,quiet=True,convert_to_csv=False)
    assert json.loads(str(result)).get('error') is None
    print(json.dumps({'created':str(result),'dataset':dataset}),flush=True)
for attempt in range(30):
    try:
        if api.dataset_status(dataset)=='ready': break
    except requests.HTTPError as error:
        if error.response.status_code not in (403,404,429,500,502,503): raise
        print(json.dumps({'stage':'awaiting_private_asset','attempt':attempt+1,
                          'http_status':error.response.status_code}),flush=True)
    time.sleep(10)
else: raise RuntimeError('Private dataset processing did not become ready')
metadata=api.dataset_list(mine=True,search=slug.replace('-',' '))
matching=[r for r in metadata if r.ref==dataset]
assert len(matching)==1 and matching[0].is_private and matching[0].current_version_number==1
verify=Path('/content/xce/readback_'+args.mode); verify.mkdir(exist_ok=True)
for name,sha in hashes.items():
    for attempt in range(4):
        try:
            api.dataset_download_file(dataset+'/1',name,path=str(verify),quiet=True)
            break
        except Exception:
            if attempt==3: raise
            time.sleep(10)
    assert hashlib.sha256((verify/name).read_bytes()).hexdigest()==sha,name
receipt={'dataset':dataset,'version':1,'is_private':True,'files_sha256_verified':hashes,
         'metadata':json.loads(str(matching[0])),'official_submission':False}
(directory/'archive_receipt.json').write_text(json.dumps(receipt,indent=2))
print(json.dumps({'status':'archive_verified','dataset':dataset,'files':len(hashes)}),flush=True)
