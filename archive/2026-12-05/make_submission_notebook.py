"""Polished offline notebook; CPU EDA and model each run in isolated workers."""
from pathlib import Path
import hashlib,json,os
ROOT=Path(__file__).parent
REPO=ROOT if (ROOT/'src/pipeline.py').exists() else Path(os.environ.get('CASMI_BASE_REPO','/Users/develuse/Kaggle/CASMI/CASMI2026'))
def md(s):return {'cell_type':'markdown','metadata':{},'source':s.splitlines(True)}
def code(s):return {'cell_type':'code','metadata':{},'execution_count':None,'outputs':[],'source':s.splitlines(True)}
def main():
    worker=ROOT/'eda_metadata.py'
    if not worker.exists():worker=REPO/'eda_metadata.py'
    source="from pathlib import Path\nimport os,sys,json,subprocess,importlib.metadata,gc,csv,hashlib\nWORK=Path('/kaggle/working');PROJECT=WORK/'project';PROJECT.mkdir(exist_ok=True)\n"
    for name,p in [('pipeline.py',REPO/'src/pipeline.py'),('fragment_features.py',REPO/'src/fragment_features.py'),('fragment_inference.py',REPO/'src/fragment_inference.py'),('eda_metadata.py',worker)]:
        source+=f"(PROJECT/{name!r}).write_text({p.read_text()!r})\n"
    source+='''tests=list(Path('/kaggle/input').rglob('test.parquet'))
assert len(tests)==1,'Ambiguous competition test path'
TEST=tests[0]
trains=list(Path('/kaggle/input').rglob('train.parquet'))
TRAIN=trains[0] if len(trains)==1 else None
'''
    eda='''from IPython.display import display,HTML,Image
def show_metadata_eda():
    env={**os.environ,'CUDA_VISIBLE_DEVICES':'','MPLBACKEND':'Agg','OPENBLAS_NUM_THREADS':'1','OMP_NUM_THREADS':'1'}
    args=[sys.executable,str(PROJECT/'eda_metadata.py'),'--test',str(TEST),'--out',str(WORK/'eda')]
    if TRAIN is not None:args+=['--train',str(TRAIN)]
    try:
        subprocess.run(args,env=env,check=True,capture_output=True,text=True,timeout=300)
        report=json.loads((WORK/'eda/eda_report.json').read_text())
        cards=''.join(f'<div style="flex:1;background:#f0f6f7;border-radius:12px;padding:18px"><span style="font-size:12px;color:#637b8a">{name.upper()} SPECTRA</span><br><b style="font-size:28px;color:#173248">{count:,}</b></div>' for name,count in report['rows'].items())
        display(HTML('<div style="display:flex;gap:12px;font-family:Arial,sans-serif;margin:12px 0">'+cards+'</div>'))
        for filename in ['01_precursor_distribution.png','02_ionisation_and_adducts.png']:
            picture=Image(filename=str(WORK/'eda'/filename));display(picture);del picture
        display(HTML(f'<div style="padding:12px 16px;border-left:3px solid #1d7885;color:#637b8a;font-family:Arial,sans-serif">CPU metadata scan: {report["seconds"]:.1f}s · batch: {report["batch_size"]:,} rows · temporary worker peak: {report["peak_worker_rss_bytes"]/2**20:.1f} MiB · Arrow live after cleanup: {report["arrow_live_bytes_after_cleanup"]:,} bytes · GPU use: none. The worker has exited; its memory is released before inference.</div>'))
        del report,cards
    except subprocess.CalledProcessError as error:
        # EDA is optional to prediction; a plotting failure is visible, not hidden.
        print('EDA worker failed:',error.stderr[-1500:])
        raise
    finally:
        gc.collect()
show_metadata_eda()
del show_metadata_eda
gc.collect()
'''
    bootstrap='''try:version=importlib.metadata.version('rdkit')
except importlib.metadata.PackageNotFoundError:version='0'
if tuple(map(int,version.split('.')))!=(2026,3,3):
    dirs=sorted({str(p.parent) for p in Path('/kaggle/input').rglob('rdkit-2026.3.3-*.whl')})
    if not dirs:raise RuntimeError('Attach pinned offline RDKit wheels')
    subprocess.run([sys.executable,'-m','pip','install','--no-index',*[a for d in dirs for a in ['--find-links',d]],'rdkit==2026.3.3','--no-deps','--target',str(WORK/'pinned')],check=True)
os.environ['PYTHONPATH']=str(WORK/'pinned')+os.pathsep+str(PROJECT)
os.environ['OMP_NUM_THREADS']='2'
gc.collect()
'''
    inference='''def frozen_inference():
    assets=next(Path('/kaggle/input').rglob('training_candidate_catalog.parquet')).parent
    model=next(p.parent for p in Path('/kaggle/input').rglob('frozen_selection.json') if (p.parent/'experimental_ranker.txt').exists())
    try:
        subprocess.run([sys.executable,str(PROJECT/'fragment_inference.py'),'--test',str(TEST),'--assets',str(assets),'--model-dir',str(model),'--out',str(WORK)],check=True)
    finally:
        # Dataframes, candidates, LRU caches and any device context belong to the
        # exited inference child, not to this notebook's long-lived kernel.
        gc.collect()
frozen_inference()
del frozen_inference
gc.collect()
'''
    validation='''def show_validation_receipt():
    audit=json.loads((WORK/'submission_audit.json').read_text())
    assert audit['status']=='passed' and (WORK/'submission.csv').is_file()
    counts={};rows=0
    with (WORK/'submission.csv').open() as stream:
        reader=csv.DictReader(stream)
        assert reader.fieldnames==['molecule_id','smiles']
        for row in reader:
            count=len(row['smiles'].split(';'));assert 1<=count<=25
            counts[count]=counts.get(count,0)+1;rows+=1
    assert rows==audit['molecules']
    checksum=hashlib.file_digest((WORK/'submission.csv').open('rb'),'sha256').hexdigest()
    assert checksum==audit['submission_sha256']
    display(HTML(f'<div style="font-family:Arial,sans-serif;background:#edf7f3;border-radius:14px;padding:22px;border:1px solid #cce6db"><span style="color:#217a58;font-weight:bold">VALIDATED OUTPUT</span><h3 style="color:#173248;margin:8px 0">{rows:,} molecules · up to 25 unique candidates</h3><p style="color:#4b6879">Frozen inference completed in {audit["seconds"]:.1f}s. Every candidate passed independent metric normalisation; all molecule IDs appear exactly once.</p><code>submission.csv</code><br><small style="color:#637b8a">SHA-256: {checksum}</small></div>'))
    print({'all_ids_once':audit['all_ids_once'],'all_smiles_valid':audit['all_smiles_valid'],'metric_unique_candidates':audit['metric_unique_candidates'],'training_performed':False,'gpu_used':False})
    del audit,counts,checksum
show_validation_receipt()
del show_validation_receipt
gc.collect()
'''
    cells=[md('''<div style="background:linear-gradient(115deg,#173248,#1d7885);color:white;padding:34px;border-radius:18px;font-family:Arial,sans-serif"><div style="letter-spacing:3px;font-size:12px;opacity:.8">CASMI 2026 · MOLECULE IDENTIFICATION</div><h1 style="color:white;margin:12px 0;font-size:35px">From spectra to structures</h1><p style="margin:0;max-width:720px;line-height:1.7">A frozen ensemble of spectral analogues and fragment-aware ranking, with lightweight exploratory analysis and reproducible validation.</p><div style="margin-top:20px;font-size:12px;opacity:.9">OFFLINE INFERENCE &nbsp; / &nbsp; CPU ONLY &nbsp; / &nbsp; MRR@25 &nbsp; / &nbsp; RDKit 2026.03.3</div></div>

This notebook uses **25% analogue retrieval + 75% fragment LambdaRank**. Weights were selected on grouped development OOF. The original source SMILES are preserved for metric evaluation; every output candidate is independently checked. No training or tuning happens here.

**Read the evidence in context.** The earlier 120-identity ranking audit scored 0.609316 with targets retained in the candidate catalogue. The independent 332-identity MassBank evaluation scored 0.283401 with candidate recall 0.406627. Neither is a competition leaderboard score. The experimental category router is evaluated separately and is not silently substituted here.
'''),md('## 01 · Prepare the offline workspace\n\nCode and paths only. Model weights and data are loaded by short-lived workers rather than retained in the notebook kernel.'),code(source),md('''## 02 · Explore the spectra, then release the memory

Compare precursor mass, ionisation modes and adducts using **metadata only**, streamed in batches of 4,096 rows. Labels, structures and full peak arrays are not loaded for EDA. A dedicated CPU process creates the figures, closes them, releases Arrow buffers and exits before inference. Small plot files and aggregate statistics remain for reproducibility.

EDA necessarily uses temporary RAM; it creates no GPU context and leaves no EDA dataframe or plotting cache in the inference process. All spectra outside the 0–2,000 m/z chart range are counted in the JSON report.
'''),code(eda),md('## 03 · Load the pinned chemistry runtime\n\nThe official metric uses RDKit 2026.03.3. Dependencies come from attached offline assets.'),code(bootstrap),md('''## 04 · Run the frozen ensemble

Candidate generation → spectral analogue scoring → fragment features → reciprocal-rank fusion → metric-safe SMILES. Test identifiers are read dynamically. The entire inference process exits afterward, returning its memory to the operating system.
'''),code(inference),md('## 05 · Validate and save\n\nStream the CSV for a final format check. Keep the inference receipt and file hash alongside the submission; no dataframe is needed for this summary.'),code(validation),md('''### Reproducibility notes

* Primary metric: MRR@25; stereochemistry is ignored under the official tautomer-canonical identity algorithm.
* `eda/eda_report.json` records scan scope, timing, worker peak RSS, Arrow cleanup and GPU isolation.
* `submission_audit.json` records model hashes, runtime, ID coverage and candidate validity.
* `submission.csv` is the competition output. This notebook does not automatically submit it.
* GPU development belongs in the separate Colab/Deepnote notebook; external GPU parity remains pending until an actual execution receipt exists.
''')]
    for c in cells:c['id']=hashlib.sha256(''.join(c['source']).encode()).hexdigest()[:12]
    folder=ROOT/'kaggle/casmi26-fragment-ensemble-submission';folder.mkdir(parents=True,exist_ok=True)
    notebook={'nbformat':4,'nbformat_minor':5,'metadata':{'kernelspec':{'display_name':'Python 3','language':'python','name':'python3'}},'cells':cells}
    (folder/'notebook.ipynb').write_text(json.dumps(notebook,indent=1))
    metadata={'id':'develuse/casmi26-fragment-ensemble-submission','title':'CASMI26 fragment ensemble submission',
              'code_file':'notebook.ipynb','language':'python','kernel_type':'notebook','is_private':True,
              'enable_gpu':False,'enable_tpu':False,'enable_internet':False,
              'dataset_sources':['develuse/casmi26-ensemble-assets'],
              'kernel_sources':['develuse/casmi26-fragment-ablation-and-audit'],
              'competition_sources':['enveda-CASMI26-molecule-id-mass-spectra']}
    (folder/'kernel-metadata.json').write_text(json.dumps(metadata,indent=2))
    # Preview executes the exact EDA cells only; no model run or GPU quota.
    preview=ROOT/'kaggle/casmi26-memory-bounded-eda';preview.mkdir(parents=True,exist_ok=True)
    short={**notebook,'cells':cells[:5]}
    (preview/'notebook.ipynb').write_text(json.dumps(short,indent=1))
    preview_meta={**metadata,'id':'develuse/casmi26-memory-bounded-eda','title':'CASMI26 memory bounded EDA','dataset_sources':[], 'kernel_sources':[]}
    (preview/'kernel-metadata.json').write_text(json.dumps(preview_meta,indent=2))
    print('Polished notebook and isolated EDA preview generated; no local data or model execution.')

if __name__=='__main__':main()
