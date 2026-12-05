"""Remote-only staging. No fresh cohort labels or external model weights loaded."""
import hashlib
import json
from pathlib import Path
import time
import zipfile
import requests
from kaggle.api.kaggle_api_extended import KaggleApi, ApiListKernelSessionOutputRequest

root = Path('/content/xce/inputs'); root.mkdir(parents=True,exist_ok=True)
api = KaggleApi(); api.authenticate()
freeze = root/'freeze'; freeze.mkdir(exist_ok=True)
expected = {'allowed_training_rows.parquet':'51660eb9ee4118b8ad10508ed3e6eade8d323bc5ab3e7f204f9d569c1d825e3b',
            'allowed_structure_pretraining.parquet':'f7fc050f55a17abb9f91757befa6106d58499ac928d518790f59f5e15e4dd3d2'}
missing = {name for name in expected if not (freeze/name).exists()}
token = None; page = 0
while missing:
    request = ApiListKernelSessionOutputRequest()
    request.user_name='develuse'; request.kernel_slug='casmi26-phase3-black-metadata-freeze'
    request.version_label=api._kernel_version_label('2')
    api._set_paging(request,200,token)
    for attempt in range(5):
        try:
            with api.build_kaggle_client() as client:
                response=client.kernels.kernels_api_client.list_kernel_session_output(request)
            break
        except requests.HTTPError as error:
            if error.response.status_code != 429 or attempt==4: raise
            time.sleep(10*(attempt+1))
    page+=1
    for item in response.files or []:
        name=Path(item.file_name).name
        if name in missing:
            data=requests.get(item.url,timeout=180); data.raise_for_status()
            assert hashlib.sha256(data.content).hexdigest()==expected[name],name
            (freeze/name).write_bytes(data.content); missing.remove(name)
    print(json.dumps({'stage':'freeze_download','page':page,'missing':sorted(missing)}),flush=True)
    token=response.next_page_token
    assert token or not missing,'Freeze artifacts absent'
    time.sleep(1)
for name,sha in expected.items():
    assert hashlib.sha256((freeze/name).read_bytes()).hexdigest()==sha
for dataset,names in {'casmi26-v35-replay-review-20261201':['v35_base.parquet'],
                       'casmi26-v30-isomer-panels':['groups.json']}.items():
    dest=root/dataset; dest.mkdir(exist_ok=True)
    for name in names:
        if not (dest/name).exists(): api.dataset_download_file('develuse/'+dataset,name,path=str(dest),quiet=True)
train=root/'train'; train.mkdir(exist_ok=True)
if not (train/'train.parquet').exists():
    api.competition_download_file('enveda-CASMI26-molecule-id-mass-spectra','train.parquet',path=str(train),quiet=True)
    if not (train/'train.parquet').exists():
        with zipfile.ZipFile(train/'train.parquet.zip') as archive: archive.extractall(train)
hashes={}
for p in (freeze/'allowed_training_rows.parquet',freeze/'allowed_structure_pretraining.parquet',
          train/'train.parquet',root/'casmi26-v35-replay-review-20261201/v35_base.parquet',
          root/'casmi26-v30-isomer-panels/groups.json'):
    with p.open('rb') as f: hashes[p.name]=hashlib.file_digest(f,'sha256').hexdigest()
assert hashes['train.parquet']=='9423f90ec08b941a9646b535bf0606183e86ff0c5a297978f5a70693d41bcd98'
assert hashes['v35_base.parquet']=='fee11bf77d0d49057bf9df1f252faae8687884220c179061f052d131361e9fba'
assert hashes['groups.json']=='15048d8e262e1948ad553ac944fb175ac50bbb499912fe74d24e33ee34f762c2'
(root/'input_hashes.json').write_text(json.dumps(hashes,indent=2))
print(json.dumps({'stage':'inputs_ready','sha256':hashes}),flush=True)
