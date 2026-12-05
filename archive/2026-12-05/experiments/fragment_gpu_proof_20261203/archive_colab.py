"""Run remotely after success: preserve private Colab artifacts, verify readback."""
import hashlib
import json
from pathlib import Path
import shutil
import time

from kaggle.api.kaggle_api_extended import KaggleApi

out = Path('/content/fragment_proof_result')
receipt = json.loads(Path('/content/fragment_exit.json').read_text())
assert receipt['exit_code'] == 0
result = json.loads((out/'result.json').read_text())
assert result['source_sha256'] == '9d77888c50f48dac0e9f8dc34cf7150d006355c122a24bbae4621f0bdab525ff'
assert result['fresh_confirmation_opened'] is False
files = sorted(p for p in out.iterdir() if p.suffix in ('.json','.pt','.parquet'))
assert len(files) == 12
manifest = {p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
asset = Path('/content/fragment_private_asset')
asset.mkdir(exist_ok=True)
for p in files:
    shutil.copy2(p,asset/p.name)
(asset/'artifact_manifest.json').write_text(json.dumps(manifest,indent=2))
(asset/'dataset-metadata.json').write_text(json.dumps({
    'id':'develuse/casmi26-fragment-proof-colab-20261203',
    'title':'CASMI26 fragment proof Colab 20261203',
    'licenses':[{'name':'other'}],
    'description':'Private research artifacts for issue45. Reused DEV OOF only; no official submission or fresh confirmation.'
},indent=2))
api = KaggleApi(); api.authenticate()
created = None
for attempt in range(3):
    try:
        created = api.dataset_create_new(str(asset),public=False,quiet=True,convert_to_csv=False)
        break
    except Exception as error:
        if '429' not in str(error) or attempt==2:
            raise
        time.sleep(20 * (attempt+1))
assert created is not None
verify = Path('/content/fragment_private_readback')
verify.mkdir(exist_ok=True)
for name in manifest:
    api.dataset_download_file('develuse/casmi26-fragment-proof-colab-20261203',name,path=str(verify),quiet=True)
    assert hashlib.sha256((verify/name).read_bytes()).hexdigest() == manifest[name], name
final = {'issue':45,'dataset':'develuse/casmi26-fragment-proof-colab-20261203',
         'created':str(created),'private_requested':True,'sha256_readback_verified':manifest,
         'official_submission':False}
(out/'archive_receipt.json').write_text(json.dumps(final,indent=2))
print(json.dumps(final),flush=True)
