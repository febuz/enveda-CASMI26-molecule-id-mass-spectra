"""Remote-only exact Tanimoto batching/storage/thread ablations on real structures."""
from pathlib import Path
import argparse,gc,hashlib,importlib.util,json,os,resource,subprocess,sys,time


def child(args):
    assert importlib.util.find_spec('pandas') is None
    import numpy as np
    import polars as pl
    source=pl.read_parquet(args.input)
    packed=np.frombuffer(b''.join(source['packed_fp'].to_list()),dtype=np.uint8).reshape(-1,512)
    ids=np.random.default_rng(20261118).choice(len(packed),32,replace=False)
    queries=np.unpackbits(packed[ids],axis=1,bitorder='little').astype(np.float32)
    qcount=queries.sum(1);dense=None;prepare=time.monotonic()
    if args.layout=='dense':dense=np.unpackbits(packed,axis=1,bitorder='little').astype(np.float32)
    prepare=time.monotonic()-prepare
    def compute():
        result=np.empty((len(packed),len(queries)),np.float32);largest=0
        for first in range(0,len(packed),args.batch):
            block=dense[first:first+args.batch] if dense is not None else np.unpackbits(packed[first:first+args.batch],axis=1,bitorder='little').astype(np.float32)
            largest=max(largest,block.nbytes)
            intersection=block@queries.T;union=block.sum(1)[:,None]+qcount[None,:]-intersection
            result[first:first+len(block)]=np.divide(intersection,union,out=np.zeros_like(intersection),where=union>0)
            del block,intersection,union
        return result,largest
    result,largest=compute();times=[]
    for _ in range(7):
        started=time.monotonic();result,largest=compute();times.append(time.monotonic()-started)
    order=np.argsort(-result,axis=0,kind='stable')[:25]
    report={'layout':args.layout,'batch':args.batch,'threads':int(os.environ['OPENBLAS_NUM_THREADS']),
        'molecules':len(packed),'queries':len(queries),'prepare_seconds':prepare,'median_seconds':float(np.median(times)),
        'min_seconds':min(times),'max_seconds':max(times),'repetitions':7,
        'score_sha256':hashlib.sha256(result.tobytes()).hexdigest(),'top25_sha256':hashlib.sha256(order.tobytes()).hexdigest(),
        'packed_fp_bytes':packed.nbytes,'persistent_dense_fp_bytes':0 if dense is None else dense.nbytes,
        'max_active_batch_fp_bytes':largest,'peak_rss_mib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,
        'pandas_imported':'pandas' in sys.modules}
    args.out.write_text(json.dumps(report,indent=2));del result,queries,source,packed,dense;gc.collect()


def main():
    p=argparse.ArgumentParser();p.add_argument('--input',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    p.add_argument('--layout',choices=['dense','packed_active']);p.add_argument('--batch',type=int);a=p.parse_args()
    assert Path('/kaggle/working').exists() or Path('/content').exists(),'Remote tests only'
    if a.layout:return child(a)
    a.out.mkdir(exist_ok=True);start=time.monotonic();results=[]
    variants=[(layout,threads,batch) for layout in ['dense','packed_active'] for threads in [1,2,4] for batch in [256,1024,4096,8192]]
    import random;random.Random(20261118).shuffle(variants)
    for layout,threads,batch in variants:
        target=a.out/f'{layout}_t{threads}_b{batch}.json'
        env={**os.environ,'OPENBLAS_NUM_THREADS':str(threads),'MKL_NUM_THREADS':str(threads),'OMP_NUM_THREADS':str(threads)}
        subprocess.run([sys.executable,'-S',__file__,'--input',str(a.input),'--out',str(target),'--layout',layout,'--batch',str(batch)],check=True,env=env,timeout=60)
        results.append(json.loads(target.read_text()))
    assert len({r['score_sha256'] for r in results})==len({r['top25_sha256'] for r in results})==1
    report={'status':'passed_exact_batch_and_thread_parity','variants':results,'configuration_count':len(results),
        'all_scores_exact':True,'all_top25_orders_exact':True,'labels_read':False,'fitting':False,'gpu_used':False,
        'actual_measured_accuracy':False,'scope':'8192 real stored candidate fingerprints,32 structure queries,7 warmed repeats. Not full CASMI inference.',
        'pandas_imported':False,'seconds':time.monotonic()-start,'production_promoted':False}
    (a.out/'cpu_efficiency_report.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2),flush=True)


if __name__=='__main__':main()
