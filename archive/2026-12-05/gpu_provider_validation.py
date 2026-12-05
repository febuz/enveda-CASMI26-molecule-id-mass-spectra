"""Same frozen DreaMS fixture test for external GPU and Kaggle CPU anchor.

This script never trains a model or emits competition predictions. Model and
fixture data remain on the remote provider. Credentials are never logged.
"""
from pathlib import Path
import argparse, datetime, hashlib, json, os, platform, time
import numpy as np
import polars as pl
import gc,sys
import torch
from dreams_adapter import DreamsEmbedding, eligible, normalize, MODEL_SHA256

def sha(p):
    return hashlib.file_digest(Path(p).open('rb'), 'sha256').hexdigest()

def main():
    ap=argparse.ArgumentParser()
    for name in ['fixture','checkpoint','out']:
        ap.add_argument('--'+name, required=True, type=Path)
    ap.add_argument('--device', choices=['cpu','cuda'], required=True)
    ap.add_argument('--reference', type=Path)
    a=ap.parse_args(); a.out.mkdir(parents=True,exist_ok=True); start=time.monotonic()
    provider=('kaggle' if Path('/kaggle/working').exists() else 'colab' if Path('/content').exists()
              else 'deepnote' if os.environ.get('DEEPNOTE_PROJECT_ID') else 'other_remote')
    assert provider!='other_remote' or os.environ.get('CASMI_ALLOW_REMOTE_RUNTIME')=='1', 'Run only in an explicitly selected remote notebook runtime.'
    if a.device=='cuda':
        assert torch.cuda.is_available(), 'No assigned GPU: select a GPU runtime, then rerun. No CPU fallback is reported as a GPU pass.'
        torch.backends.cuda.matmul.allow_tf32=False
        torch.backends.cudnn.allow_tf32=False
        torch.cuda.reset_peak_memory_stats()
    rows=[r for r in pl.read_parquet(a.fixture).iter_rows(named=True) if eligible(r)]
    assert len(rows)>=2, 'Need at least two supported positive [M+H]+ fixture spectra'
    cpu=DreamsEmbedding(a.checkpoint,device='cpu')
    expected=normalize(cpu.encode(rows,batch_size=2))
    del cpu;gc.collect()
    if a.reference:
        frozen=np.load(a.reference/'fixture_embeddings.npy')
        manifest=json.loads((a.reference/'gpu_provider_report.json').read_text())
        assert manifest['fixture_sha256']==sha(a.fixture) and manifest['model_sha256']==MODEL_SHA256
        assert frozen.shape==expected.shape and np.allclose(frozen,expected,rtol=2e-4,atol=2e-4), 'Cross-provider CPU fixture differs'
    device=DreamsEmbedding(a.checkpoint,device=a.device)
    observed=normalize(device.encode(rows,batch_size=2))
    repeated=normalize(device.encode(rows,batch_size=1))
    assert np.allclose(observed,repeated,rtol=2e-4,atol=2e-4), 'Batch-size dependent output'
    cos=np.sum(expected*observed,axis=1)
    error=float(np.max(np.abs(expected-observed)))
    assert error<.002 and float(cos.min())>.99999, 'CPU/GPU frozen embedding parity failed'
    # Repeated fixture spectra measure throughput only, not independent accuracy.
    benchmark=(rows*((128+len(rows)-1)//len(rows)))[:128]
    if a.device=='cuda': torch.cuda.synchronize()
    t=time.monotonic(); e=device.encode(benchmark,batch_size=16)
    if a.device=='cuda': torch.cuda.synchronize()
    seconds=time.monotonic()-t
    assert e.shape==(128,1024) and np.isfinite(e).all()
    np.save(a.out/'fixture_embeddings.npy',observed)
    report={'status':'passed','created_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
            'provider':provider,'device':a.device,'gpu_used':a.device=='cuda',
            'gpu_name':torch.cuda.get_device_name(0) if a.device=='cuda' else None,
            'gpu_peak_allocated_bytes':int(torch.cuda.max_memory_allocated()) if a.device=='cuda' else None,
            'torch':torch.__version__,'python':platform.python_version(),'cuda':torch.version.cuda,
            'fixture_spectra':len(rows),'fixture_sha256':sha(a.fixture),'model_sha256':MODEL_SHA256,
            'adapter_sha256':sha(Path(__file__).parent/'dreams_adapter.py'),
            'validation_script_sha256':sha(__file__),'fixture_embeddings_sha256':sha(a.out/'fixture_embeddings.npy'),
            'cross_provider_reference_verified':bool(a.reference),'cpu_gpu_max_abs_normalized_error':error,
            'cpu_gpu_min_normalized_cosine':float(cos.min()),'batch_size_parity':True,
            'throughput_repeated_fixture_spectra':128,'throughput_seconds':seconds,
            'spectra_per_second':128/max(seconds,1e-9),'seconds_total':time.monotonic()-start,
            'pandas_imported':'pandas' in sys.modules,'training_performed':False,'quality_improvement_measured':False,'competition_submission_made':False}
    (a.out/'gpu_provider_report.json').write_text(json.dumps(report,indent=2))
    print(json.dumps(report,indent=2),flush=True)

if __name__=='__main__': main()
