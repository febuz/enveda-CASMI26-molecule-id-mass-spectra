"""Frozen DreaMS embeddings, measured training additions and label-free routes."""
from pathlib import Path
import argparse,gc,hashlib,importlib.util,json,sys,time
assert importlib.util.find_spec('pandas') is None
import numpy as np
import polars as pl
import torch
from dreams_adapter import DreamsEmbedding,eligible
from prepare_ring_router import features,FEATURES

def noisy(row):
    r=dict(row);m=np.array(r['ms2_mzs'],float);v=np.array(r['ms2_normalized_intensities'],float)
    rng=np.random.default_rng(int(hashlib.sha256(r['metric_key'].encode()).hexdigest()[:8],16));keep=rng.random(len(m))>=.1;m,v=m[keep],v[keep]
    m*=1+rng.normal(0,2e-6,len(m));v*=rng.lognormal(0,.15,len(v));r['ms2_mzs']=m.tolist();r['ms2_normalized_intensities']=v.tolist();return r

def main():
    p=argparse.ArgumentParser()
    for n in ['parents','extra','external','consumed','checkpoint','out']:p.add_argument('--'+n,type=Path,required=True)
    a=p.parse_args();a.out.mkdir(exist_ok=True);start=time.monotonic();assert torch.cuda.is_available() and 'T4' in torch.cuda.get_device_name(0)
    torch.set_num_threads(2);torch.backends.cuda.matmul.allow_tf32=False;parents=pl.read_parquet(a.parents);entries=[];skipped=[]
    for r in parents.iter_rows(named=True):
        if not eligible(r):continue
        entries.append((r,{'metric_key':r['metric_key'],'role':r['role'],'variant':'real','label':r['class_id'],'scaffold_group':r['scaffold_group']}))
        if r['role']=='train':entries.append((noisy(r),{'metric_key':r['metric_key'],'role':r['role'],'variant':'noise','label':r['class_id'],'scaffold_group':r['scaffold_group']}))
    rolemap={r['metric_key']:r for r in parents.to_dicts()}
    extra=pl.read_parquet(a.extra);extra_count=0
    for r in extra.iter_rows(named=True):
        parent=rolemap[r['metric_key']];assert parent['role']=='train'
        if not eligible(r):continue
        entries.append((r,{'metric_key':r['metric_key'],'role':'train','variant':'extra_measured','label':parent['class_id'],'scaffold_group':parent['scaffold_group']}));extra_count+=1
    query_entries=[]
    for cohort,path in [('external332',a.external),('consumed128',a.consumed)]:
        for number,r in enumerate(pl.read_parquet(path).iter_rows(named=True)):
            if eligible(r):query_entries.append((r,{'molecule_id':r['molecule_id'],'cohort':cohort,'acquisition':number}))
    # CPU/CUDA fixture before generating all representations.
    fixture=[v[0] for v in entries[:2]];cpu=DreamsEmbedding(a.checkpoint,'cpu');reference=cpu.encode(fixture,batch_size=2);del cpu;gc.collect()
    gpu=DreamsEmbedding(a.checkpoint,'cuda:0');observed=gpu.encode(fixture,batch_size=2)
    error=float(abs(reference-observed).max());cos=(reference*observed).sum(1)/np.maximum(np.linalg.norm(reference,axis=1)*np.linalg.norm(observed,axis=1),1e-20)
    assert error<5e-4 and cos.min()>.99999,{'error':error,'cosine':cos.tolist()}
    def encode(items,target,query=False):
        frames=[]
        for first in range(0,len(items),128):
            block=items[first:first+128];valid=[]
            for r,meta in block:
                m=np.asarray(r['ms2_mzs']);v=np.asarray(r['ms2_normalized_intensities']);ok=np.isfinite(m)&np.isfinite(v)&(m>0)&(v>0)&(m<=1000)
                if not ok.any():skipped.append({**meta,'reason':'no valid DreaMS peaks'});continue
                valid.append((r,meta))
            if not valid:continue
            x=gpu.encode([r for r,_ in valid],batch_size=16);hist=np.stack([features(r) for r,_ in valid])
            frame=pl.DataFrame([meta for _,meta in valid]).hstack(pl.DataFrame({f'd_{i}':x[:,i] for i in range(x.shape[1])})).hstack(pl.DataFrame({f'h_{n}':hist[:,i] for i,n in enumerate(FEATURES)}))
            frames.append(frame)
            if first%512==0:print(json.dumps({'query':query,'processed':min(first+128,len(items)),'seconds':time.monotonic()-start}),flush=True)
        result=pl.concat(frames).with_row_index('row_id')
        if not query:
            counts=result.group_by('metric_key').len().rename({'len':'parent_count'});result=result.join(counts,on='metric_key',how='left',maintain_order='left').with_columns((1./pl.col('parent_count')).alias('weight')).drop('parent_count')
        result.write_parquet(target,compression='zstd');return result.height
    n=encode(entries,a.out/'physics_training_embeddings.parquet');q=encode(query_entries,a.out/'development_query_embeddings.parquet',True)
    report={'status':'passed_frozen_dreams_physics_embeddings','training_rows':n,'development_acquisition_rows':q,'measured_extra_rows_selected':extra_count,
        'feature_sets':{'histogram':['h_'+n for n in FEATURES],'dreams':[f'd_{i}' for i in range(1024)],'hybrid':[f'd_{i}' for i in range(1024)]+['h_'+n for n in FEATURES]},
        'cpu_cuda_max_abs_error':error,'cpu_cuda_min_cosine':float(cos.min()),'checkpoint_sha256':hashlib.file_digest(a.checkpoint.open('rb'),'sha256').hexdigest(),
        'training_weights':'Each parent total weight1 across measured/noisy/eligible extra acquisitions','query_labels_or_query_structure_read':False,
        'new_confirmation_inputs_mounted':False,'skipped':skipped,'pandas_imported':'pandas' in sys.modules,'gpu':torch.cuda.get_device_name(0),
        'peak_gpu_allocated_bytes':torch.cuda.max_memory_allocated(),'seconds':time.monotonic()-start,'foundation_overlap':'Unknown, reused scaffold validation is development; no new-data identification gain implied'}
    (a.out/'physics_embeddings_report.json').write_text(json.dumps(report,indent=2,allow_nan=False));print(json.dumps({k:v for k,v in report.items() if k not in ['feature_sets','skipped']},indent=2),flush=True)
    del gpu;gc.collect();torch.cuda.empty_cache()
if __name__=='__main__':main()
