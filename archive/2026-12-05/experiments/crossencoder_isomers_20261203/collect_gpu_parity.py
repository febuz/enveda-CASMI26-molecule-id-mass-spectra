"""Bounded exact-version Kaggle status and small-report readback; no submission."""
import ast
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path
import time
import requests
from kaggle.api.kaggle_api_extended import KaggleApi

base=Path(__file__).resolve().parent; root=base.parents[1]
out=root/'reports/crossencoder_isomers_20261203'; deadline=time.monotonic()+90*60
receipt_path=out/'gpu_parity_push.json'
while time.monotonic()<deadline and not receipt_path.exists():
    if (out/'campaign_failure.json').exists(): raise RuntimeError('Colab campaign failed; no GPU result expected')
    time.sleep(20)
assert receipt_path.exists(),'No Kaggle GPU replay queued before monitor limit'
receipt=json.loads(receipt_path.read_text())
version=receipt['push']['versionNumber']; assert version is not None
kernel=receipt['kernel']+'/'+str(version)
api=KaggleApi(); api.authenticate()
source_out=out/'kaggle_gpu_source'; source_out.mkdir(exist_ok=True)
api.kernels_pull(kernel,str(source_out),metadata=True,quiet=True)
notebook=json.loads(next(source_out.glob('*.ipynb')).read_text()); embedded=[]
for cell in notebook['cells']:
    if cell['cell_type']!='code': continue
    code=cell['source']; code=''.join(code) if isinstance(code,list) else code
    for node in ast.walk(ast.parse(code)):
        if (isinstance(node,ast.Call) and isinstance(node.func,ast.Attribute)
            and node.func.attr=='write_text' and node.args and isinstance(node.args[0],ast.Constant)
            and isinstance(node.args[0].value,str)): embedded.append(node.args[0].value)
assert embedded==[(base/'parity.py').read_text()]
while time.monotonic()<deadline:
    try: status=json.loads(str(api.kernels_status(kernel)))
    except requests.HTTPError as error:
        if error.response.status_code not in (429,500,502,503): raise
        time.sleep(30); continue
    current={'kernel':kernel,'checked_utc':datetime.now(timezone.utc).isoformat(),'status':status}
    (out/'gpu_parity_status.json').write_text(json.dumps(current,indent=2)); print(json.dumps(current),flush=True)
    if status['status']=='COMPLETE':
        api.kernels_output(kernel,str(out/'kaggle_gpu'),file_pattern='gpu_parity.json',force=True,quiet=True,page_size=100)
        files=list((out/'kaggle_gpu').rglob('gpu_parity.json')); assert len(files)==1
        report=json.loads(files[0].read_text()); assert report['status'] in ('PASS','FAIL')
        assert report['exact_checkpoint_and_input_hashes'] and len(report['models'])==6
        assert report['official_submission'] is False
        validation={'kernel':kernel,'status':report['status'],'source_exactly_verified':True,
                    'report_sha256':hashlib.sha256(files[0].read_bytes()).hexdigest(),
                    'all_ranked_lists_equal':report['all_ranked_lists_equal'],
                    'max_metric_difference':report['max_metric_difference'],
                    'colab_quality_decision':report['colab_quality_decision'],
                    'independent_quality_confirmation':False,'official_submission':False}
        (out/'gpu_parity_validation.json').write_text(json.dumps(validation,indent=2)); print(json.dumps(validation),flush=True)
        break
    if status['status'] in ('ERROR','CANCELED','CANCELLED','CANCEL_ACKNOWLEDGED'):
        (out/'gpu_parity_validation.json').write_text(json.dumps({'kernel':kernel,'status':'REMOTE_FAILED_NO_PARITY_PROVEN','remote':status,'official_submission':False},indent=2)); break
    time.sleep(30)
else:
    (out/'gpu_parity_validation.json').write_text(json.dumps({'kernel':kernel,'status':'MONITOR_LIMIT_PARITY_UNVERIFIED','official_submission':False},indent=2))
