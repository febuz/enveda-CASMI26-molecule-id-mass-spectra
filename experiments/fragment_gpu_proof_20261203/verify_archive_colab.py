"""Remote readback after asynchronous Kaggle asset processing becomes ready."""
import hashlib
import json
from pathlib import Path
import time
from kaggle.api.kaggle_api_extended import KaggleApi

dataset = 'develuse/casmi26-fragment-proof-colab-20261203'
api = KaggleApi(); api.authenticate()
assert api.dataset_status(dataset) == 'ready'
manifest = json.loads(Path('/content/fragment_private_asset/artifact_manifest.json').read_text())
verify = Path('/content/fragment_private_readback'); verify.mkdir(exist_ok=True)
for name, sha in manifest.items():
    for attempt in range(3):
        try:
            api.dataset_download_file(dataset+'/1',name,path=str(verify),quiet=True)
            break
        except Exception as error:
            if attempt == 2: raise
            print(json.dumps({'readback_retry':name,'attempt':attempt+1}),flush=True)
            time.sleep(10)
    assert hashlib.sha256((verify/name).read_bytes()).hexdigest() == sha, name
receipt = {'issue':45,'dataset':dataset,'dataset_version':1,
           'status':'ready','sha256_readback_verified':manifest,
           'official_submission':False}
Path('/content/fragment_proof_result/archive_receipt.json').write_text(json.dumps(receipt,indent=2))
print(json.dumps(receipt),flush=True)
