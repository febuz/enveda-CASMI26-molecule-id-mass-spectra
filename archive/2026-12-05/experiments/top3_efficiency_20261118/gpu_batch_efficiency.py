"""Pinned pretrained MIST, actual label-free development inputs, T4 only."""
from pathlib import Path
import argparse,contextlib,gc,hashlib,importlib.util,json,sys,time
assert importlib.util.find_spec('pandas') is None
import numpy as np
import polars as pl
import torch
from mist.models.scaled_mist import ScaledMIST


def main():
    parser=argparse.ArgumentParser()
    for name in ['development','checkpoint','out']:parser.add_argument('--'+name,type=Path,required=True)
    a=parser.parse_args();a.out.mkdir(exist_ok=True);started=time.monotonic()
    assert torch.cuda.is_available() and 'T4' in torch.cuda.get_device_name(0)
    torch.set_num_threads(2);torch.backends.cuda.matmul.allow_tf32=False;torch.backends.cudnn.allow_tf32=False
    featurefile=a.development/'features.npz';arrays=np.load(featurefile,allow_pickle=False)
    meta=pl.read_csv(a.development/'feature_rows.csv')
    mids=sorted(meta['molecule_id'].unique().to_list(),key=lambda x:hashlib.sha256(('20261118-efficiency'+x).encode()).hexdigest())[:32]
    picked=meta.filter(pl.col('molecule_id').is_in(mids));indices=np.sort(picked['feature_row'].to_numpy())
    # Bound the runtime while keeping all formula hypotheses for each selected identity.
    assert 0<len(indices)<=2048
    original=indices.copy();bucketed=indices[np.argsort(arrays['num_peaks'][indices],kind='stable')]
    checkpoint=torch.load(a.checkpoint,weights_only=False,map_location='cpu')
    model=ScaledMIST(**checkpoint['config']['model']);model.load_state_dict(checkpoint['ema_model'],strict=True);model.eval().cuda()
    def infer(order,batch,precision):
        predictions=np.empty((len(order),4096),np.float32)
        for first in range(0,len(order),batch):
            ids=order[first:first+batch]
            values={k:torch.from_numpy(arrays[k][ids]).to('cuda:0',dtype=torch.float32 if k in ('form_vec','intens') else torch.long) for k in arrays.files}
            amp=torch.autocast('cuda',dtype=torch.float16) if precision=='fp16' else contextlib.nullcontext()
            with torch.inference_mode(),amp:prob,aux=model(values)
            predictions[first:first+len(ids)]=prob.float().cpu().numpy();del values,prob,aux
        return predictions[np.argsort(order,kind='stable')]
    reference=infer(original,32,'fp32');assert np.isfinite(reference).all()
    position={int(row):i for i,row in enumerate(original)}
    def rankings(predictions):
        outputs={}
        for mid in mids:
            panel=np.load(a.development/'panels'/(mid+'.npz'),allow_pickle=False)
            n=len(panel['keys']);scores=np.full(n,-np.inf,np.float32)
            group=picked.filter(pl.col('molecule_id')==mid)
            for slot in group['formula_slot'].unique().to_list():
                rows=group.filter(pl.col('formula_slot')==slot)['feature_row'].to_list()
                mean=predictions[[position[int(x)] for x in rows]].mean(0,dtype=np.float32)
                cand=np.flatnonzero(panel['formula_slots']==slot)
                for first in range(0,len(cand),512):
                    ids=cand[first:first+512];bits=np.unpackbits(panel['packed_fingerprints'][ids],axis=1,bitorder='little').astype(np.float32)
                    intersection=bits@mean;union=bits.sum(1)+mean.sum()-intersection
                    scores[ids]=intersection/np.maximum(union,1e-9)
            order=np.lexsort((panel['keys'], -scores))[:25]
            outputs[mid]=panel['keys'][order].tolist()
        return outputs
    ref_ranks=rankings(reference);variants=[]
    for precision in ['fp32','fp16']:
        for ordername,order in [('original',original),('bucketed_peaks',bucketed)]:
            for batch in [8,16,32,64]:
                torch.cuda.reset_peak_memory_stats();timings=[];error=None
                try:
                    for repeat in range(4):
                        torch.cuda.synchronize();t=time.monotonic();prediction=infer(order,batch,precision);torch.cuda.synchronize()
                        if repeat:timings.append(time.monotonic()-t)
                    ranks=rankings(prediction);finite=bool(np.isfinite(prediction).all())
                    record={'status':'passed_numerical' if finite else 'failed_nonfinite','precision':precision,'ordering':ordername,'batch':batch,
                        'median_seconds':float(np.median(timings)),'repetitions':3,'max_probability_error':float(np.max(np.abs(prediction-reference))),
                        'mean_probability_error':float(np.mean(np.abs(prediction-reference))),
                        'top1_same':sum(ranks[m][0]==ref_ranks[m][0] for m in mids),
                        'top25_order_same':sum(ranks[m]==ref_ranks[m] for m in mids),
                        'query_count':len(mids),'peak_gpu_allocated_bytes':torch.cuda.max_memory_allocated()}
                    del prediction,ranks
                except (RuntimeError,TypeError) as e:
                    record={'status':'failed_variant','precision':precision,'ordering':ordername,'batch':batch,'error_type':type(e).__name__,'error':str(e)[:300]}
                variants.append(record);print(json.dumps(record),flush=True);gc.collect();torch.cuda.empty_cache()
    report={'status':'completed_t4_deployment_variants','variants':variants,'configuration_count':len(variants),
        'gpu':torch.cuda.get_device_name(0),'feature_rows':len(indices),'development_identities':len(mids),
        'input_features_sha256':hashlib.file_digest(featurefile.open('rb'),'sha256').hexdigest(),
        'checkpoint_sha256':hashlib.file_digest(a.checkpoint.open('rb'),'sha256').hexdigest(),
        'pandas_imported':'pandas' in sys.modules,'labels_read':False,'fresh_confirmation_inputs_attached':False,'fitting':False,
        'mrr_or_accuracy_measured':False,'ranking_scope':'MIST-only candidate ranks for32 reused development identities; not full ensemble or official accuracy',
        'timing_scope':'Warm neural encode including host-device transfer; panel ranking is a separate diagnostic, not included in neural timing',
        'seconds':time.monotonic()-started,'colab_tested':False,'production_promoted':False}
    del model,checkpoint,reference,arrays;gc.collect();torch.cuda.empty_cache();report['gpu_allocated_after_cleanup']=torch.cuda.memory_allocated()
    (a.out/'gpu_efficiency_report.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2),flush=True)


if __name__=='__main__':main()
