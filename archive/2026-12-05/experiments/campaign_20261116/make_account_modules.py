"""Independent T4 notebooks per assigned account; no quota pooling or auto-login."""
from pathlib import Path
import ast,hashlib,json
ROOT=Path(__file__).parent;PROJECT=ROOT.parents[1];ADV=ROOT.parent/'advanced_ml_20261116'
ACCOUNTS=[
 ('01','ehhauwert@gmail.com','Runtime_GPU_en_account'),
 ('02','edwinhauwert@gmail.com','Chemische_metric_en_SMILES'),
 ('03','develusex@gmail.com','Polars_Arrow_Parquet'),
 ('04','develusey@gmail.com','Spectra_en_retrieval'),
 ('05','vandemoniahw@gmail.com','DreaMS_en_modelcontracten'),
 ('06','tradehdej@gmail.com','Eigen_transformer_GPU'),
 ('07','develuser@gmail.com','SynapseML_frame_en_model'),
 ('08','develusen@gmail.com','H2O_Sparkling_AutoML'),
 ('09','develusey@gmail.com','Quantumchemie_xTB'),
 ('10','develusey@gmail.com','Ensemble_metric_en_robuustheid')]
def cell(kind,s):
    c={'cell_type':kind,'metadata':{},'source':s.splitlines(True),'id':hashlib.sha256(s.encode()).hexdigest()[:12]}
    if kind=='code':c.update(execution_count=None,outputs=[])
    return c
def build(number,account,title):
    header=f'''<div style="background:#173248;color:white;padding:24px;border-radius:14px"><small>CASMI26 · MODULE {number}</small><h1>{title.replace('_',' ')}</h1><p>Toegewezen aan {account}</p></div>

Dit is een afzonderlijk bestand met een eigen resultaatbestand. Kies een **T4**-runtime.
De accountnaam is een toewijzing; zij meldt je niet automatisch aan en bewijst
geen beschikbare computequota. Gebruik alleen toegestane bestaande capaciteit.
Er is geen automatisch accountwisselen, quotafailover of pooling van gratisquota.

Deze module controleert elementaire contracten. Synthetische voorbeelden meten
geen chemische nauwkeurigheid of Kaggle-score. CPU-onderdelen binnen de T4-runtime
worden expliciet als CPU gerapporteerd. Geen pandas-dataframeconversies.
'''
    identity=f'''from pathlib import Path
import os,sys,subprocess,json,importlib.util,hashlib,gc
ASSIGNED_ACCOUNT={account!r}
MODULE={number!r}
VERIFY_GOOGLE_IDENTITY=True
IDENTITY={{'assigned_account':ASSIGNED_ACCOUNT,'authenticated_google_identity':None,'runtime_quota_owner_verified':False}}
if Path('/content').exists() and VERIFY_GOOGLE_IDENTITY:
    from google.colab import auth
    auth.authenticate_user()
    import google.auth
    from google.auth.transport.requests import AuthorizedSession
    credentials,_=google.auth.default()
    response=AuthorizedSession(credentials).get('https://www.googleapis.com/oauth2/v2/userinfo',timeout=30)
    response.raise_for_status()
    actual_email=response.json().get('email','')
    if actual_email.casefold()!=ASSIGNED_ACCOUNT.casefold():
        raise RuntimeError('Google OAuth returned '+actual_email+'; use the assigned account or verify a primary-address alias before running this module.')
    IDENTITY['authenticated_google_identity']=actual_email
    del credentials,response
print(IDENTITY)
hardware=subprocess.run(['nvidia-smi','--query-gpu=name,memory.total','--format=csv,noheader'],capture_output=True,text=True)
assert hardware.returncode==0,'Select a T4 runtime. No GPU test has run.'
print('Allocated hardware:',hardware.stdout.strip())
WORK=Path('/content')/('casmi26_module_'+MODULE) if Path('/content').exists() else Path('/kaggle/working')/('module_'+MODULE)
WORK.mkdir(parents=True,exist_ok=True)
PROJECT=WORK/'project';PROJECT.mkdir(exist_ok=True)
OUT=WORK/'results';OUT.mkdir(exist_ok=True)
'''
    sources={'modular_core_tests.py':ROOT/'modular_core_tests.py'}
    if number=='02':sources.update({'chemistry_contract_adapter.py':ROOT/'chemistry_contract_adapter.py'})
    if number=='04':sources.update({'public_library_probe.py':ROOT/'public_library_probe.py'})
    if number=='05':sources.update({'dreams_adapter.py':PROJECT/'src/dreams_adapter.py'})
    if number=='06':sources.update({'spectrum_transformer.py':ROOT/'spectrum_transformer.py','transformer_gpu_validation.py':ROOT/'transformer_gpu_validation.py'})
    if number in ['07','08']:sources.update({'spark_runtime.py':ADV/'spark_runtime.py','modular_spark_tests.py':ROOT/'modular_spark_tests.py'})
    if number=='09':sources.update({'quantum_probe.py':ADV/'quantum_probe.py'})
    setup=''
    for name,path in sources.items():setup+=f"(PROJECT/{name!r}).write_text({path.read_text()!r})\n"
    cpu=number in ['02','03','04','09']
    if cpu:
        packages=['numpy==1.26.4','polars==1.35.2','pyarrow==19.0.1','rdkit==2026.3.3','ijson==3.4.0']
        if number=='09':packages+=['xtb==22.1','typing_extensions==4.15.0']
        setup+=f'''subprocess.run([sys.executable,'-m','pip','install','--quiet','uv'],check=True)
import shutil
runtime=Path('/tmp')/('casmi_module_'+MODULE)
subprocess.run([shutil.which('uv'),'venv','--python','3.11',str(runtime)],check=True)
PYTHON=runtime/'bin/python'
subprocess.run([shutil.which('uv'),'pip','install','--python',str(PYTHON),*{packages!r}],check=True)
ENV={{**os.environ,'OMP_NUM_THREADS':'2','OPENBLAS_NUM_THREADS':'2','CUDA_VISIBLE_DEVICES':''}}
'''
    else:
        setup+="PYTHON=Path(sys.executable)\nENV={**os.environ,'OMP_NUM_THREADS':'2','OPENBLAS_NUM_THREADS':'2'}\n"
        if number=='05':setup+="missing=[p for p in ['numpy','requests'] if importlib.util.find_spec(p) is None]\nif missing:subprocess.run([str(PYTHON),'-m','pip','install','--quiet',*missing],check=True)\n"
    if number in ['07','08']:
        backend='synapse' if number=='07' else 'sparkling'
        run=f"arguments=[str(PYTHON),str(PROJECT/'spark_runtime.py'),'--backend',{backend!r},'--worker','modular_spark_tests.py','--ablation',str(WORK),'--out',str(OUT)]\n"
    elif number=='09':run="arguments=[str(PYTHON),str(PROJECT/'quantum_probe.py'),'--out',str(OUT)]\n"
    else:run="arguments=[str(PYTHON),str(PROJECT/'modular_core_tests.py'),'--module',MODULE,'--account',ASSIGNED_ACCOUNT,'--out',str(OUT)]\n"
    run+='''with (OUT/'worker.log').open('w') as log:
    completed=subprocess.run(arguments,env=ENV,stdout=log,stderr=subprocess.STDOUT,timeout=1800)
if completed.returncode:
    with (OUT/'worker.log').open('rb') as log:
        log.seek(max(0,(OUT/'worker.log').stat().st_size-5000));print(log.read().decode(errors='replace'))
assert completed.returncode==0,'This module failed. Preserve the log; do not mark it passed.'
'''
    show='''from IPython.display import display,HTML
import html
reports=list(OUT.glob('*report.json'))
assert reports,'No result receipt; do not infer success from the cell exit alone.'
for path in reports:
    report=json.loads(path.read_text());report['account_binding']=IDENTITY
    path.write_text(json.dumps(report,indent=2))
    display(HTML('<pre style="padding:18px;background:#eef6f7;border-radius:12px;white-space:pre-wrap">'+html.escape(json.dumps(report,indent=2))+'</pre>'))
    del report
gc.collect()
'''
    export='''import zipfile
archive=WORK/('CASMI26_module_'+MODULE+'_receipts.zip')
with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_DEFLATED) as bundle:
    for path in OUT.rglob('*'):
        if path.is_file() and path.suffix in {'.json','.csv','.log'}:bundle.write(path,path.relative_to(WORK))
if Path('/content').exists():
    from google.colab import files
    files.download(str(archive))
print('Receipts:',archive,'; no official submission or model promotion.')
'''
    cells=[cell('markdown',header),cell('markdown','## 1 · Account en hardware\n\nGoogle-toestemming is per account nodig. De OAuth-identiteit bewijst nog niet welke quota beschikbaar zijn.'),cell('code',identity),
        cell('markdown','## 2 · Afzonderlijke worker\n\nAlle gegevens blijven op de provider. CPU-frameworks gebruiken een runtime zonder pandas; GPU-werknemers rapporteren de werkelijke deviceberekeningen.'),cell('code',setup),
        cell('markdown','## 3 · Elementaire tests\n\nEen worker bezit zijn eigen RAM/CUDA-context. Fouten blijven fouten; ontbrekende integratietests worden niet als geslaagd geteld.'),cell('code',run),
        cell('markdown','## 4 · Meetbewijs\n\nLees hardware, testscope, fouten en eventuele SKIPPED-onderdelen. Een contracttest is geen hogere MRR of medaillebewijs.'),cell('code',show),
        cell('markdown','## 5 · Kleine resultaatbestanden\n\nBewaar alleen receipts. Modelgewichten en datasets blijven op de provider; na beëindiging van de worker wordt zijn context vrijgegeven.'),cell('code',export)]
    nb={'nbformat':4,'nbformat_minor':5,'metadata':{'kernelspec':{'display_name':'Python 3','language':'python','name':'python3'},'accelerator':'GPU',
        'colab':{'name':f'CASMI26_{number}_{title}.ipynb','gpuType':'T4','provenance':[]},'casmi':{'assigned_account':account,'module':number,'identity_is_assignment_not_login_proof':True}},'cells':cells}
    for c in cells:
        if c['cell_type']=='code':ast.parse(''.join(c['source']))
    return nb
def main():
    output=PROJECT/'notebooks/account_modules';output.mkdir(exist_ok=True);manifest=[]
    for number,account,title in ACCOUNTS:
        nb=build(number,account,title);name=f'CASMI26_{number}_{title}.ipynb';path=output/name;path.write_text(json.dumps(nb,indent=1))
        manifest.append({'module':number,'account':account,'title':title,'file_name':name,'path':str(path),
            'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'requested_hardware':'T4','executed':False})
    (ROOT/'account_module_manifest.json').write_text(json.dumps(manifest,indent=2))
    print('Ten independent T4 notebooks generated; no account login or compute run was claimed.')
if __name__=='__main__':main()
