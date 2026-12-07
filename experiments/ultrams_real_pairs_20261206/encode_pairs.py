"""CPU-only, resumable UltraMS encoding. Reads no candidate labels or scores."""
import argparse,hashlib,importlib.metadata,json,os,time
from pathlib import Path
import numpy as np
import torch
from ultrams import UltraMS

CHECKPOINT='33fee6cde5e9847b011cb0ff1ca7c3c621db95990c0b2730597f6f434e795d36'


def sha(path):
    with Path(path).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()


def encode_real_pairs():
    p=argparse.ArgumentParser();p.add_argument('--prepared',type=Path,required=True);p.add_argument('--checkpoint',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--max-seconds',type=float,default=3600);a=p.parse_args()
    start=time.monotonic();assert os.environ.get('CUDA_VISIBLE_DEVICES')==''
    torch.set_num_threads(8);torch.set_num_interop_threads(2)
    prep=json.loads((a.prepared/'preparation.json').read_text());source=a.prepared/'spectra.jsonl'
    assert sha(source)==prep['spectra_sha256'] and sha(a.checkpoint)==CHECKPOINT
    rows=[json.loads(line) for line in source.read_text().splitlines() if line.strip()]
    assert len({r['id'] for r in rows})==len(rows)
    deps={n:importlib.metadata.version(n) for n in ('ultrams','torch','transformers','huggingface-hub','tokenizers','numpy')}
    fingerprint={'checkpoint':CHECKPOINT,'representation':'unsupervised_normalized_cls','deps':deps,'encoder_source':sha(__file__),
        'spectrum_input':sha(source),'provider_source':{p.name:sha(p) for p in Path(__import__('sys').modules['ultrams'].__file__).parent.glob('*.py')}}
    signature=hashlib.sha256(json.dumps(fingerprint,sort_keys=True).encode()).hexdigest()
    cache=a.out/'cache'/signature;cache.mkdir(parents=True,exist_ok=True)
    payload=torch.load(a.checkpoint,map_location='cpu',weights_only=True);assert isinstance(payload,dict);del payload
    model=UltraMS.from_checkpoint(a.checkpoint,device='cpu').eval();assert next(model.parameters()).device.type=='cpu'
    vectors=[];cached=0
    for offset in range(0,len(rows),8):
        if time.monotonic()-start>a.max_seconds:raise TimeoutError('Resumable encoder reached its time budget')
        batch=rows[offset:offset+8];ids=np.array([v['id'] for v in batch]);path=cache/f'batch_{offset:06}.npz'
        if path.exists():
            with np.load(path,allow_pickle=False) as d:
                assert np.array_equal(d['ids'],ids) and str(d['signature'])==signature;emb=d['embeddings'].copy()
            cached+=len(batch)
        else:
            emb=model.encode_batch(batch,batch_size=8).astype(np.float32)
            with path.with_suffix('.tmp').open('wb') as f:np.savez(f,ids=ids,embeddings=emb,signature=np.array(signature))
            path.with_suffix('.tmp').replace(path)
        assert emb.shape==(len(batch),1024) and np.isfinite(emb).all()
        assert np.allclose(np.linalg.norm(emb,axis=1),1.,atol=2e-5)
        vectors.append(emb)
        if offset%128==0:print(json.dumps({'stage':'encoded','done':offset+len(batch),'total':len(rows),'seconds':round(time.monotonic()-start,2)}),flush=True)
    a.out.mkdir(parents=True,exist_ok=True)
    with (a.out/'embeddings.npz').open('wb') as f:np.savez(f,ids=np.array([v['id'] for v in rows]),embeddings=np.concatenate(vectors) if vectors else np.empty((0,1024),np.float32))
    report={'status':'complete','spectra':len(rows),'cached':cached,'fingerprint':fingerprint,'signature':signature,
        'embeddings_sha256':sha(a.out/'embeddings.npz'),'seconds':time.monotonic()-start,'gpu_used':False,'labels_read':False,'pandas_imported':'pandas' in __import__('sys').modules}
    assert not report['pandas_imported'];(a.out/'encoding.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))


if __name__=='__main__':encode_real_pairs()
