"""Remote CPU: real SDK request labels, fake transport; no submission/network."""
import contextlib,hashlib,importlib.util,json
from pathlib import Path
from types import SimpleNamespace
from kaggle.api.kaggle_api_extended import KaggleApi
assert not str(Path.cwd()).startswith('/Users/')
spec=importlib.util.spec_from_file_location('checked_submit_fusion',Path(__file__).with_name('submit_fusion.py'))
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
requests=[]
class API:
    parse_kernel_string=KaggleApi.parse_kernel_string
    validate_kernel_string=KaggleApi.validate_kernel_string
    _kernel_version_label=staticmethod(KaggleApi._kernel_version_label)
    def build_kaggle_client(self):
        def output(request):
            requests.append((request.user_name,request.kernel_slug,request.version_label))
            label=request.version_label or 'LATEST'
            return SimpleNamespace(log=json.dumps([{'data':'LOG:'+label}]))
        return contextlib.nullcontext(SimpleNamespace(kernels=SimpleNamespace(kernels_api_client=SimpleNamespace(list_kernel_session_output=output))))
a=API();checks=[]
for slug,label in [('owner/kernel/1','v1'),('owner/kernel/2','v2'),('owner/kernel/v2','v2'),('owner/kernel',None)]:
    value=m.kernel_log(a,slug)
    assert value=='LOG:'+(label or 'LATEST') and requests[-1]==('owner','kernel',label or '')
    checks.append('exact_request_'+slug)
# Asking for v1 must never return the latest or v2 fixture; no fallback.
assert m.kernel_log(a,'owner/kernel/1')=='LOG:v1'
checks.append('older_version_not_silently_latest')
sha=lambda p:hashlib.file_digest(Path(p).open('rb'),'sha256').hexdigest()
report={'status':'PASS','checks':checks,'no_network':True,'gpu_used':False,'quality_measured':False,
        'source_sha256':{p:sha(p) for p in ['submit_fusion.py','contract.py']}}
Path('contract_report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))
