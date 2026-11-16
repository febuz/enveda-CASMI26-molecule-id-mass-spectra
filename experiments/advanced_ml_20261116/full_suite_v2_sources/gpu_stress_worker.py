"""Remote Polars/NumPy/Torch GPU tests. A separate process owns each CUDA context."""
from pathlib import Path
import argparse, gc, hashlib, json, os, re, sys, time, traceback
import numpy as np
import polars as pl
import torch
from dreams_adapter import DreamsEmbedding, eligible, normalize, preprocess, MODEL_SHA256, load_scripted_model

def sha(p):return hashlib.file_digest(Path(p).open('rb'),'sha256').hexdigest()
def save(p,r):Path(p).write_text(json.dumps(r,indent=2,allow_nan=False))
def clean_gpu():
    gc.collect()
    if torch.cuda.is_initialized():torch.cuda.synchronize();torch.cuda.empty_cache()

def public_massbank_rows(folder):
    """Stream public source metadata and retain only permitted measured spectra."""
    import ijson
    permitted={}
    with (folder/'MassBank_2026_11.json').open('rb') as stream:
        for obj in ijson.items(stream,'item'):
            if obj.get('@type')!='Dataset':continue
            license=str(obj.get('license',''))
            if re.search(r'creativecommons.org/(?:licenses/(?:by|by-sa)/|publicdomain/zero/)',license):
                permitted[obj.get('identifier')]={'license':license,'url':obj.get('url','')}
    selected=[];seen=set()
    def accept(meta,peaks):
        accession=meta.get('db');source=permitted.get(accession)
        if not source or meta.get('spectrumtype')!='MS2' or 'ESI' not in meta.get('instrumenttype',''):return
        if meta.get('precursortype')!='[M+H]+':return
        try:mass=float(meta['precursormz'])
        except (ValueError,KeyError):return
        key=meta.get('inchikey','')[:14]
        if not key or key in seen or not 0<mass<=1000 or len(peaks)<8:return
        values=np.asarray(peaks,float);ok=np.isfinite(values).all(axis=1)&(values[:,0]>0)&(values[:,1]>0)
        values=values[ok]
        if len(values)<8:return
        seen.add(key);selected.append({'molecule_id':f'massbank_gpu_{len(selected):03d}',
            'precursor_mz':mass,'adduct':'[M+H]+','ms2_mzs':values[:,0].tolist(),
            'ms2_normalized_intensities':(values[:,1]/values[:,1].max()).tolist(),
            'source_accession':accession,'source_url':str(source['url']),'source_license':source['license']})
    meta={};peaks=[];reading=False
    with (folder/'MassBank_2026_11.msp').open() as stream:
        for raw in stream:
            line=raw.strip()
            if not line:
                if meta:accept(meta,peaks)
                if len(selected)>=64:break
                meta={};peaks=[];reading=False;continue
            if reading:
                match=re.match(r'^([+\-\d.eE]+)\s+([+\-\d.eE]+)',line)
                if match:peaks.append((float(match[1]),float(match[2])))
            elif ':' in line:
                key,value=line.split(':',1);key=re.sub('[^a-z0-9]','',key.casefold());meta.setdefault(key,value.strip())
                if key=='numpeaks':reading=True
    assert len(selected)>=4,'Not enough licensed in-domain measured spectra'
    return pl.DataFrame(selected)

def prepare(queries,checkpoint,out,massbank_dir=None):
    started=time.monotonic()
    if queries:
        d=(pl.scan_parquet(queries).select('molecule_id','precursor_mz','adduct','ms2_mzs','ms2_normalized_intensities')
           .filter((pl.col('adduct')=='[M+H]+')&(pl.col('precursor_mz')>0)&(pl.col('precursor_mz')<=1000))
           .collect(engine='streaming').sort('molecule_id').unique('molecule_id',maintain_order=True).head(64))
    else:
        d=public_massbank_rows(massbank_dir)
        d.select('molecule_id','source_accession','source_url','source_license').write_csv(out/'source_attribution.csv')
    rows=list(d.iter_rows(named=True));del d;gc.collect();assert len(rows)>=4
    inputs=np.stack([preprocess(r) for r in rows]);encoder=DreamsEmbedding(checkpoint,device='cpu')
    device_manifest=encoder.device_manifest
    expected=normalize(encoder.encode(rows,batch_size=8));del encoder;gc.collect()
    rng=np.random.default_rng(20261116);checks=[]
    for r in rows[:8]:
        permutation=rng.permutation(len(r['ms2_mzs']))
        permuted={**r,'ms2_mzs':np.asarray(r['ms2_mzs'])[permutation],
                  'ms2_normalized_intensities':np.asarray(r['ms2_normalized_intensities'])[permutation]}
        padded={**r,'ms2_mzs':list(r['ms2_mzs'])+[0.,float('nan')],
                'ms2_normalized_intensities':list(r['ms2_normalized_intensities'])+[0.,0.]}
        checks.append({'peak_permutation_preprocessing_equal':bool(np.array_equal(preprocess(r),preprocess(permuted))),
                       'zero_nan_padding_preprocessing_equal':bool(np.array_equal(preprocess(r),preprocess(padded)))})
    invalid=[{**rows[0],'adduct':'[M-H]-'},{**rows[0],'precursor_mz':1100.}]
    assert all(not eligible(r) for r in invalid)
    assert all(all(c.values()) for c in checks),'Preprocessing metamorphic check failed'
    np.savez_compressed(out/'input_spectra.npz',spectra=inputs)
    np.save(out/'cpu_embeddings.npy',expected)
    report={'status':'passed','mode':'cpu_reference','unique_supported_molecules':len(rows),
            'queries_sha256':sha(queries) if queries else None,
            'reference_source':'anonymous frozen external measured panel' if queries else 'public MassBank 2026.11, measured MS2, per-record CC0/BY/BY-SA filtered',
            'scripted_device_attributes':device_manifest,
            'model_sha256':sha(checkpoint),'adapter_sha256':sha(Path(__file__).parent/'dreams_adapter.py'),
            'input_sha256':sha(out/'input_spectra.npz'),'embeddings_sha256':sha(out/'cpu_embeddings.npy'),
            'input_array_sha256':hashlib.sha256(inputs.tobytes()).hexdigest(),
            'torch':torch.__version__,'preprocessing_checks':checks,'invalid_adduct_and_mass_rejected':True,
            'pandas_imported':'pandas' in sys.modules,'gpu_used':False,'training_performed':False,
            'quality_metrics_measured':False,'seconds':time.monotonic()-started}
    assert report['model_sha256']==MODEL_SHA256
    save(out/'reference_report.json',report);print(json.dumps(report,indent=2),flush=True)

def profile(reference,checkpoint,out,batch,precision,repeats):
    started=time.monotonic();model=None
    report={'status':'running','batch_size':batch,'precision_requested':precision,'gpu_used':False,
            'training_performed':False,'identification_accuracy_measured':False}
    try:
        assert torch.cuda.is_available(),'No actual CUDA device assigned'
        torch.set_num_threads(2);torch.backends.cuda.matmul.allow_tf32=False;torch.backends.cudnn.allow_tf32=False
        torch.manual_seed(20261116)
        properties=torch.cuda.get_device_properties(0)
        report.update(gpu_used=True,gpu_name=properties.name,gpu_total_bytes=properties.total_memory,
                      torch=torch.__version__,cuda=torch.version.cuda)
        if precision=='bf16' and not torch.cuda.is_bf16_supported():
            report.update(status='skipped',reason='Assigned device does not support native BF16');return
        manifest=json.loads((reference/'reference_report.json').read_text())
        assert sha(checkpoint)==MODEL_SHA256==manifest['model_sha256']
        assert sha(reference/'input_spectra.npz')==manifest['input_sha256']
        assert sha(reference/'cpu_embeddings.npy')==manifest['embeddings_sha256']
        with np.load(reference/'input_spectra.npz',allow_pickle=False) as z:x=z['spectra']
        expected=np.load(reference/'cpu_embeddings.npy',allow_pickle=False)
        model,device_manifest=load_scripted_model(checkpoint,'cuda:0')
        report['scripted_device_attributes']=device_manifest
        dtype={'fp16':torch.float16,'bf16':torch.bfloat16}.get(precision)
        torch.cuda.reset_peak_memory_stats()
        output_dtypes=set()
        def encode(array):
            output=[];kernel_ms=0.
            for first in range(0,len(array),batch):
                tensor=torch.from_numpy(array[first:first+batch]).to('cuda')
                begin,end=torch.cuda.Event(enable_timing=True),torch.cuda.Event(enable_timing=True)
                with torch.inference_mode(),torch.autocast(device_type='cuda',dtype=dtype or torch.float16,enabled=dtype is not None):
                    begin.record();value=model(tensor);end.record()
                end.synchronize();kernel_ms+=begin.elapsed_time(end)
                output_dtypes.add(str(value.dtype));output.append(value.float().cpu().numpy())
                del tensor,value,begin,end
            return normalize(np.concatenate(output)),kernel_ms
        observed,_=encode(x);assert observed.shape==expected.shape and np.isfinite(observed).all()
        repeat,_=encode(x)
        stable=bool(np.allclose(observed,repeat,atol=2e-4,rtol=2e-4))
        perm=np.random.default_rng(20261116).permutation(len(x));permuted,_=encode(x[perm])
        inverse=np.argsort(perm);permutation_stable=bool(np.allclose(permuted[inverse],observed,atol=2e-4,rtol=2e-4))
        cos=np.sum(expected*observed,axis=1);max_abs=float(np.abs(expected-observed).max())
        cpu_similarity=expected@expected.T;gpu_similarity=observed@observed.T
        np.fill_diagonal(cpu_similarity,-np.inf);np.fill_diagonal(gpu_similarity,-np.inf)
        cpu_order=np.argsort(-cpu_similarity,axis=1,kind='stable');gpu_order=np.argsort(-gpu_similarity,axis=1,kind='stable')
        k=min(25,len(x)-1)
        overlaps=[len(set(a[:k])&set(b[:k]))/k for a,b in zip(cpu_order,gpu_order)]
        gap=np.sort(cpu_similarity,axis=1)[:,-1]-np.sort(cpu_similarity,axis=1)[:,-2]
        reliable=gap>1e-4
        agreement=cpu_order[:,0]==gpu_order[:,0]
        numeric_pass=(max_abs<(.002 if precision=='fp32' else .01) and float(cos.min())>(.99999 if precision=='fp32' else .999))
        benchmark=x[np.arange(256)%len(x)];times=[];kernels=[];memory=[]
        for _ in range(repeats):
            clean_gpu();torch.cuda.synchronize();t=time.monotonic();values,kernel=encode(benchmark);torch.cuda.synchronize()
            times.append(time.monotonic()-t);kernels.append(kernel);assert np.isfinite(values).all()
            del values;clean_gpu()
            memory.append({'allocated':int(torch.cuda.memory_allocated()),'reserved':int(torch.cuda.memory_reserved())})
        report.update(status='passed' if numeric_pass and stable and permutation_stable else 'failed_numeric_or_stability',
                      unique_reference_molecules=len(x),model_sha256=MODEL_SHA256,output_dtypes=sorted(output_dtypes),
                      max_abs_error=max_abs,min_cosine=float(cos.min()),numeric_parity_passed=bool(numeric_pass),
                      repeated_batch_stable=stable,batch_permutation_stable=permutation_stable,
                      nearest_neighbor_top1_agreement=float(agreement.mean()),
                      reliable_margin_rows=int(reliable.sum()),
                      reliable_margin_top1_agreement=float(agreement[reliable].mean()) if reliable.any() else None,
                      nearest_neighbor_top25_set_overlap=float(np.mean(overlaps)),
                      benchmark_repeated_spectra=256,repeated_trials=repeats,
                      e2e_seconds=times,kernel_milliseconds=kernels,
                      median_spectra_per_second=float(256/np.median(times)),
                      peak_allocated_bytes=int(torch.cuda.max_memory_allocated()),peak_reserved_bytes=int(torch.cuda.max_memory_reserved()),
                      resident_after_each_trial=memory,
                      retained_allocation_growth_bytes=max(m['allocated'] for m in memory)-min(m['allocated'] for m in memory))
        if report['peak_allocated_bytes']>.7*properties.total_memory:report['status']='memory_budget_exceeded'
    except torch.cuda.OutOfMemoryError as error:
        report.update(status='oom',error=str(error)[:1000]);error.__traceback__=None
    except Exception as error:
        report.update(status='error',error_type=type(error).__name__,error=str(error)[:1500],traceback=traceback.format_exc()[-4000:])
    finally:
        del model;clean_gpu()
        report['allocated_after_model_release']=int(torch.cuda.memory_allocated()) if torch.cuda.is_initialized() else None
        report['reserved_after_model_release']=int(torch.cuda.memory_reserved()) if torch.cuda.is_initialized() else None
        report['pandas_imported']='pandas' in sys.modules
        if report['pandas_imported']:report['status']='failed_dataframe_policy'
        report.update(seconds=time.monotonic()-started,
                      cleanup='Model and temporary tensors released. Process exits after receipt; OS then releases this entire CUDA context.')
        save(out/'gpu_profile.json',report);print(json.dumps(report,indent=2),flush=True)

def main():
    p=argparse.ArgumentParser();p.add_argument('--mode',choices=['prepare','profile'],required=True)
    for name in ['queries','massbank-dir','reference','checkpoint','out']:p.add_argument('--'+name,type=Path,required=name in ['checkpoint','out'])
    p.add_argument('--batch',type=int,default=16);p.add_argument('--precision',choices=['fp32','fp16','bf16'],default='fp32')
    p.add_argument('--repeats',type=int,default=5);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    assert Path('/kaggle/working').exists() or Path('/content').exists() or os.environ.get('DEEPNOTE_PROJECT_ID'),'Remote notebook runtime only'
    if a.mode=='prepare':prepare(a.queries,a.checkpoint,a.out,a.massbank_dir)
    else:profile(a.reference,a.checkpoint,a.out,a.batch,a.precision,a.repeats)

if __name__=='__main__':main()
