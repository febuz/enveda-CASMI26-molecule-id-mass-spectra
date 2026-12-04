"""Bounded private Kaggle CPU status/source/receipt readback; no spectra download."""
import ast
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import time
from kaggle.api.kaggle_api_extended import KaggleApi

base=Path(__file__).resolve().parent; root=base.parents[1]
out=root/'reports/atlas_retrieval_20261204'
push=json.loads((out/'push.json').read_text()); kernel=push['kernel']+'/'+str(push['push']['versionNumber'])
api=KaggleApi(); api.authenticate()
source_out=out/'source_readback'; source_out.mkdir(exist_ok=True)
api.kernels_pull(kernel,str(source_out),metadata=True,quiet=True)
notebook=json.loads(next(source_out.glob('*.ipynb')).read_text())
embedded=[]
for cell in notebook['cells']:
    if cell['cell_type']!='code': continue
    code=cell['source']; code=''.join(code) if isinstance(code,list) else code
    for node in ast.walk(ast.parse(code)):
        if (isinstance(node,ast.Call) and isinstance(node.func,ast.Attribute)
            and node.func.attr=='write_text' and node.args
            and isinstance(node.args[0],ast.Constant) and isinstance(node.args[0].value,str)):
            embedded.append(node.args[0].value)
assert embedded==[(base/'retrieve.py').read_text(),(base/'config.json').read_text()]
metadata=json.loads((source_out/'kernel-metadata.json').read_text())
assert metadata['is_private'] and not metadata['enable_gpu']
deadline=time.monotonic()+15*60
while time.monotonic()<deadline:
    status=json.loads(str(api.kernels_status(kernel)))
    (out/'status.json').write_text(json.dumps({'kernel':kernel,'status':status,
        'checked_utc':datetime.now(timezone.utc).isoformat()},indent=2)+'\n')
    print(json.dumps(status),flush=True)
    if status['status'] in ('COMPLETE','ERROR','CANCELED','CANCELLED'): break
    time.sleep(20)
else: raise TimeoutError('No completed retrieval within bounded monitor')
api.kernels_output(kernel,str(out/'remote'),file_pattern='retrieval_receipt.json',force=True,quiet=True,page_size=100)
files=list((out/'remote').rglob('retrieval_receipt.json')); assert len(files)==1
report=json.loads(files[0].read_text())
assert report['source_sha256']==push['source_sha256']
assert report['config_sha256']==push['config_sha256']
assert not report['official_submission'] and not report['fresh_labels_opened']
assert report['pandas_imported'] is False
if report['status']=='PASS':
    config=json.loads((base/'config.json').read_text())
    assert [r['formula'] for r in report['files']]==config['formulas']
    assert all(r['spectra']>0 and r['peaks']>0 and len(r['sha256'])==64 for r in report['files'])
    assert status['status']=='COMPLETE'
validation={'kernel':kernel,'status':report['status'],'source_exactly_verified':True,
            'private_cpu_notebook_verified':True,'raw_spectra_downloaded_locally':False,
            'receipt_sha256':hashlib.sha256(files[0].read_bytes()).hexdigest(),
            'quality_tested':False,'official_submission':False}
(out/'validation.json').write_text(json.dumps(validation,indent=2)+'\n')
row=json.loads((out/'version_record.json').read_text())
row.update(status='retrieval_contract_'+report['status'].lower(),kaggle_tested=report['status']=='PASS',
           kernel_version=kernel,git_commit=push['git_commit'],
           notes='Exact source and private CPU notebook verified. Raw MGF remains remote. Retrieval only, no quality result or Colab model test. '+report.get('error',''))
(out/'version_record.json').write_text(json.dumps(row,indent=2)+'\n')
print(json.dumps(validation),flush=True)
