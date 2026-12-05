"""Narrated Colab GPU + Polars/Spark notebook. Code generation only."""
from pathlib import Path
import hashlib,json
ROOT=Path(__file__).parent
def md(s):return {'cell_type':'markdown','metadata':{},'source':s.splitlines(True)}
def code(s):return {'cell_type':'code','metadata':{},'execution_count':None,'outputs':[],'source':s.splitlines(True)}
setup="from pathlib import Path\nimport os,sys,subprocess,json,hashlib,importlib.util,gc,html\nWORK=Path('/content/casmi26_advanced') if Path('/content').exists() else Path.cwd()/'casmi26_advanced'\nWORK.mkdir(exist_ok=True)\nPROJECT=WORK/'project';PROJECT.mkdir(exist_ok=True)\n"
for name in ['dreams_adapter.py','gpu_stress_worker.py','gpu_stress_controller.py','public_gpu_fixture.py','spark_candidate_test.py','spark_runtime.py']:
    setup+=f"(PROJECT/{name!r}).write_text({(ROOT/name).read_text()!r})\n"
setup+='''assert Path('/content').exists() or os.environ.get('DEEPNOTE_PROJECT_ID'),'Use a remote Colab/Deepnote runtime.'
missing=[p for p in ['polars','pyarrow','ijson','requests'] if importlib.util.find_spec(p) is None]
if missing:subprocess.run([sys.executable,'-m','pip','install','--quiet',*missing],check=True)
from IPython.display import display,HTML
def show_report(path):
    if not path.exists():print('Not completed yet:',path.name);return
    r=json.loads(path.read_text())
    if 'profiles' in r:
        columns=['precision_requested','batch_size','status','median_spectra_per_second','peak_allocated_bytes','min_cosine']
        header=''.join('<th style="padding:8px">'+html.escape(c)+'</th>' for c in columns)
        rows=''.join('<tr>'+''.join('<td style="padding:8px">'+html.escape(str(p.get(c,'')))+'</td>' for c in columns)+'</tr>' for p in r['profiles'])
        display(HTML('<table style="font:13px Arial;border-collapse:collapse"><tr style="background:#173248;color:white">'+header+'</tr>'+rows+'</table>'))
        r={k:v for k,v in r.items() if k!='profiles'}
    if 'metrics' in r:
        body=''
        for name,values in r['metrics'].items():
            body+='<tr><td style="padding:8px">'+html.escape(name)+'</td>'+''.join('<td style="padding:8px">'+str(round(values.get(k,0),5))+'</td>' for k in ['mrr25','top1','top25','molecules'])+'</tr>'
        display(HTML('<table style="font:14px Arial"><tr><th>Model</th><th>MRR@25</th><th>Top1</th><th>Top25</th><th>Molecules</th></tr>'+body+'</table>'))
    highlights={k:r[k] for k in ['status','seconds','pandas_imported','arrow_bytes_at_exit','selected_weight','absolute_mrr_delta','paired_bootstrap_delta95'] if k in r}
    display(HTML('<pre style="white-space:pre-wrap;background:#f0f6f7;color:#173248;padding:16px;border-radius:12px">'+html.escape(json.dumps(highlights or r,indent=2,default=str))+'</pre><details><summary>Full evidence receipt</summary><pre style="white-space:pre-wrap">'+html.escape(json.dumps(r,indent=2,default=str))+'</pre></details>'))
    del r;gc.collect()
def run_worker(args,label):
    logs=WORK/'worker_logs';logs.mkdir(exist_ok=True);path=logs/(label+'.log')
    print('Starting',label,'; verbose output stays in',path)
    with path.open('w') as output:
        result=subprocess.run(args,stdout=output,stderr=subprocess.STDOUT)
    print(label,'completed' if result.returncode==0 else 'FAILED, exit '+str(result.returncode))
    if result.returncode:
        with path.open('rb') as source:
            source.seek(max(0,path.stat().st_size-4000));print(source.read().decode(errors='replace'))
    return result.returncode
probe=subprocess.run(['nvidia-smi','--query-gpu=name,memory.total,driver_version','--format=csv,noheader'],capture_output=True,text=True)
assert probe.returncode==0 and probe.stdout.strip(),'Select a free GPU runtime first.'
print('Assigned NVIDIA hardware:',probe.stdout.strip())
print('Notebook kernel creates no Torch/CUDA context; GPU tests run in isolated child processes.')
'''
download='''import requests
DATA=WORK/'public_inputs';DATA.mkdir(exist_ok=True)
downloads=[
 ('DreaMS.pt','https://huggingface.co/roman-bushuiev/DreaMS/resolve/c81a62766b10dd1d39fcda3edec5ef88623e5f6b/DreaMS_embedding_model_torchscript.pt','df69866990b194b27d5497e440f87f6ceca568ee512e7c22cb1f278721376f0c'),
 ('MassBank_2026_11.json','https://github.com/MassBank/MassBank-data/releases/download/2026.11/MassBank.json','293e4738173558c3c344b7eb9ecb05187ada8e99922c65d216060f7b981e472d'),
 ('MassBank_2026_11.msp','https://github.com/MassBank/MassBank-data/releases/download/2026.11/MassBank_NISTformat.msp','436efa9197ba7e255f6da0822fe2172f47422c3529d63df5afc607cdb012d236')]
for name,url,expected in downloads:
    target=DATA/name
    if not target.exists() or hashlib.file_digest(target.open('rb'),'sha256').hexdigest()!=expected:
        with requests.get(url,stream=True,timeout=120) as response:
            response.raise_for_status()
            with target.open('wb') as output:
                for block in response.iter_content(8*1024*1024):
                    if block:output.write(block)
    assert hashlib.file_digest(target.open('rb'),'sha256').hexdigest()==expected
    print(name,'verified:',target.stat().st_size,'remote bytes')
CHECKPOINT=DATA/'DreaMS.pt';FIXTURE=WORK/'public_fixture';REFERENCE=WORK/'real_spectrum_reference'
subprocess.run([sys.executable,str(PROJECT/'public_gpu_fixture.py'),'--source',str(DATA),'--out',str(FIXTURE)],check=True)
subprocess.run([sys.executable,str(PROJECT/'gpu_stress_worker.py'),'--mode','prepare','--queries',str(FIXTURE/'public_gpu_fixture.parquet'),'--checkpoint',str(CHECKPOINT),'--out',str(REFERENCE)],check=True)
'''
gpu="GPU_OUT=WORK/'gpu_tests'\nsubprocess.run([sys.executable,str(PROJECT/'gpu_stress_controller.py'),'--reference',str(REFERENCE),'--checkpoint',str(CHECKPOINT),'--out',str(GPU_OUT),'--budget-seconds','1200'],check=True)\n"
inputs='''# Only the Spark model tests below need the private Kaggle feature table.
if importlib.util.find_spec('kaggle') is None:subprocess.run([sys.executable,'-m','pip','install','--quiet','kaggle','six'],check=True)
if not os.environ.get('KAGGLE_API_TOKEN'):
    try:
        from google.colab import userdata
        os.environ['KAGGLE_API_TOKEN']=userdata.get('KAGGLE_API_TOKEN')
    except Exception:raise RuntimeError('Supply KAGGLE_API_TOKEN through provider Secrets for the private feature table; public GPU tests above need no secret.') from None
from kaggle.api.kaggle_api_extended import KaggleApi
api=KaggleApi();api.authenticate();PRIVATE=WORK/'private_inputs';PRIVATE.mkdir(exist_ok=True)
api.kernels_output('develuse/casmi26-fragment-ablation-and-audit',path=str(PRIVATE),file_pattern=r'(^|/)(pairs.parquet|experimental_ranker.txt|frozen_selection.json)$',quiet=True)
ABLATION=next(PRIVATE.rglob('pairs.parquet')).parent
print('Private feature table located; no secret value is printed.')
'''
export='''import zipfile
bundle=WORK/'CASMI26_test_receipts.zip'
with zipfile.ZipFile(bundle,'w',compression=zipfile.ZIP_DEFLATED) as archive:
    for folder in [FIXTURE,REFERENCE,GPU_OUT,WORK/'synapse',WORK/'sparkling']:
        if folder.exists():
            for path in folder.rglob('*'):
                if path.is_file() and path.suffix in {'.json','.csv'}:archive.write(path,path.relative_to(WORK))
try:
    from google.colab import files
    files.download(str(bundle))
except ImportError:print('Small evidence:',bundle)
print('Models/data stay on the provider. No competition submission was made.')
'''
cells=[md('''<div style="background:linear-gradient(110deg,#173248,#1d7885);color:white;padding:32px;border-radius:18px;font-family:Arial,sans-serif"><small>CASMI 2026 · REPRODUCIBLE TESTS</small><h1 style="color:white">GPU, Polars and Spark</h1><p>Measured spectra · numeric parity · memory · throughput · SynapseML · Sparkling Water</p></div>

Select a free Colab GPU and run the cells in order. The GPU tests use publicly licensed MassBank data and a pinned DreaMS checkpoint and require **no Kaggle secret**. The later Spark tests use our private feature table and require the existing Kaggle token in provider Secrets. Credentials never belong in notebook code.
'''),md('''## 1 · Check hardware and prepare isolated workers

Every GPU profile owns its CUDA context in a separate child process. Spark/H2O run in a pinned Python 3.11/Java environment without pandas. The notebook kernel handles only code, paths and small receipts; no data/model tests run on the laptop.
'''),code(setup),md('''## 2 · Prepare measured-spectrum CPU reference cases

Stream MassBank 2026.11 and retain CC0/CC-BY/CC-BY-SA records only. Polars selects up to 64 supported positive-ion groups; NumPy packs the inputs. CPU embeddings form the reference. Peak permutation, zero padding and invalid-domain checks run before GPU profiling. Structures are not passed to the model. These fixtures test computation and numerical behaviour, not identification accuracy.
'''),code(download),md('### Intermediate result · licences, preprocessing and CPU reference'),code("show_report(FIXTURE/'source_report.json')\nshow_report(REFERENCE/'reference_report.json')\n"),md('''## 3 · Run the GPU matrix

Batches: 1, 2, 4, 8, 16, 32, 64, 128. Precision: FP32, FP16 autocast and BF16 if supported. Each profile measures CPU/GPU agreement, repeatability, batch permutation, neighbour-rank consistency, five timed trials and allocated/reserved VRAM. The sweep is capped at 20 minutes. OOM and memory-budget failures stop larger batches for that precision; unsupported precision is explicitly skipped.

The fastest passing FP32 profile is a functional configuration, not evidence of new MRR or a medal. Every profile exits before the next one starts, freeing its CUDA context.
'''),code(gpu),md('### Intermediate result · GPU speed, stability and memory'),code("show_report(GPU_OUT/'gpu_stress_report.json')\ntry:\n    from google.colab import files\n    files.download(str(GPU_OUT/'gpu_stress_report.json'))\nexcept ImportError:pass\n"),md('''## 4 · Locate the private CASMI feature table

The following model tests use Polars → Arrow → native Parquet → Spark, without pandas conversions. Molecular identities remain in the same CV fold. Development data select the blend; the reused audit never selects it. Candidate-pair AUC is a separate outcome from molecule MRR or top1 correctness probability.
'''),code(inputs),md('''## 5 · Test SynapseML LightGBM

Use matched Python/Scala/Spark/JVM versions. Fit grouped rankers, select the fusion on development OOF and export the native model. This tests the open SynapseML library inside the notebook, without provisioning Azure. This branch is a CPU compatibility/quality test; the published native library is not called GPU-accelerated without a separate successful backend test.
'''),code("SYNAPSE=WORK/'synapse'\nrun_worker([sys.executable,str(PROJECT/'spark_runtime.py'),'--backend','synapse','--ablation',str(ABLATION),'--out',str(SYNAPSE)],'synapse')\n"),md('### Intermediate result · SynapseML selection, scores and cleanup'),code("show_report(SYNAPSE/'frozen_selection.json')\nshow_report(SYNAPSE/'backend_report.json')\nshow_report(SYNAPSE/'process_cleanup.json')\n"),md('''## 6 · Test H2O Sparkling Water AutoML

Start H2O inside Spark and use H2OContext's native dataframe bridge. Identity-fold CV and native CSV/Parquet exports avoid pandas. Report MRR@25, top-k, candidate-pair AUC/AP, runtime and a paired bootstrap interval. The CPU AutoML test is distinct from the GPU model tests; XGBoost GPU support needs its own measured backend check.
'''),code("SPARKLING=WORK/'sparkling'\nrun_worker([sys.executable,str(PROJECT/'spark_runtime.py'),'--backend','sparkling','--ablation',str(ABLATION),'--out',str(SPARKLING)],'sparkling')\n"),md('### Intermediate result · Sparkling Water selection, scores and cleanup'),code("show_report(SPARKLING/'frozen_selection.json')\nshow_report(SPARKLING/'backend_report.json')\nshow_report(SPARKLING/'process_cleanup.json')\n"),md('''## 7 · Save evidence and release the runtime

Export JSON/CSV receipts only. Models, raw sources and packed spectra stay on the provider. Failures and skipped tests remain visible. No model is promoted and no official submission is made here.
'''),code(export)]
for c in cells:c['id']=hashlib.sha256(''.join(c['source']).encode()).hexdigest()[:12]
nb={'nbformat':4,'nbformat_minor':5,'metadata':{'kernelspec':{'display_name':'Python 3','language':'python','name':'python3'},'accelerator':'GPU','colab':{'provenance':[]}},'cells':cells}
dest=ROOT.parents[1]/'notebooks/casmi26_advanced_ml_gpu_pyspark_polars.ipynb';dest.write_text(json.dumps(nb,indent=1))
print(dest)
