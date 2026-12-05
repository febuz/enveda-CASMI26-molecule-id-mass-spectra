"""Independent NumPy/CUDA audit of four frozen fusion families. No fitting."""
from pathlib import Path
import hashlib,json,sys,time
import numpy as np
import torch
import nested_screen as screen
def np_transform(x,family,shape):
    n=x.shape[-1]
    if family in ['rrf','rank_power']:
        order=np.argsort(-x,axis=-1,kind='stable')
        rank=np.argsort(order,axis=-1,kind='stable')+1
        return 1/(shape+rank) if family=='rrf' else ((n+1-rank)/n)**shape
    centered=x-x[...,:1]
    z=(centered-centered.mean(-1,keepdims=True))/np.maximum(centered.std(-1,keepdims=True),1e-12)
    if family=='clipped_z':return np.clip(z,-shape,shape)/shape
    z=z/shape;ex=np.exp(z-z.max(-1,keepdims=True));return ex/ex.sum(-1,keepdims=True)
def th_transform(x,family,shape):
    n=x.shape[-1]
    if family in ['rrf','rank_power']:
        order=torch.argsort(x,dim=-1,descending=True,stable=True)
        rank=torch.argsort(order,dim=-1,stable=True).to(torch.float64)+1
        return 1/(shape+rank) if family=='rrf' else ((n+1-rank)/n)**shape
    centered=x-x[...,:1]
    z=(centered-centered.mean(-1,keepdim=True))/centered.std(-1,keepdim=True,correction=0).clamp_min(1e-12)
    return z.clamp(-shape,shape)/shape if family=='clipped_z' else torch.softmax(z/shape,dim=-1)
def main():
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--cache',type=Path,required=True);p.add_argument('--out',type=Path,required=True);args=p.parse_args();args.out.mkdir(exist_ok=True)
    assert torch.cuda.is_available() and 'T4' in torch.cuda.get_device_name(0)
    started=time.monotonic();torch.set_num_threads(2)
    contexts=json.loads((args.cache/'contexts.json').read_text())
    frozen=json.loads((args.cache/'frozen_plan.json').read_text())
    rows={family:{'max_abs_score_error':0.,'mixtures_checked':0,'same_top1':0,'same_top25_set':0,'same_true_reciprocal_rank':0} for family in screen.SHAPES}
    alpha=np.asarray(screen.ALPHAS)[:,None];gpu_alpha=torch.from_numpy(alpha).cuda()
    identities=set()
    for ctx in contexts:
        with np.load(args.cache/(ctx['name']+'.npz'),allow_pickle=False) as data:
            for j,entry in enumerate(ctx['validation'][:2]):
                identities.add(entry['id']);a=data[f'a{j}'];pred=data[f'p{j}'];gate=data[f'g{j}'];target=np.flatnonzero(data[f'y{j}'])
                for variant in range(6):
                    x=np.concatenate([a[None,:],pred[variant]],axis=0);gx=torch.from_numpy(x).cuda();gg=torch.from_numpy(gate).cuda()
                    for family in screen.SHAPES:
                        row=rows[family]
                        for shape in screen.SHAPES[family]:
                            n=np_transform(x,family,shape);t=th_transform(gx,family,shape)
                            expected=.25*n[0]+(.75-alpha)*n[1]+alpha*(gate[:,None]*n[2:]).sum(0)
                            actual=(.25*t[0][None,:]+(.75-gpu_alpha)*t[1][None,:]+gpu_alpha*(gg[:,None]*t[2:]).sum(0)[None,:]).cpu().numpy()
                            row['max_abs_score_error']=max(row['max_abs_score_error'],float(np.abs(expected-actual).max()))
                            no=np.argsort(-np.round(expected,12),axis=-1,kind='stable');go=np.argsort(-np.round(actual,12),axis=-1,kind='stable')
                            row['mixtures_checked']+=8;row['same_top1']+=int((no[:,0]==go[:,0]).sum())
                            row['same_top25_set']+=sum(set(nr[:25])==set(gr[:25]) for nr,gr in zip(no,go))
                            def rr(order):
                                if not len(target):return 0.
                                position=int(np.flatnonzero(order==target[0])[0]);return 1/(position+1) if position<25 else 0.
                            row['same_true_reciprocal_rank']+=sum(rr(nr)==rr(gr) for nr,gr in zip(no,go))
                    del gx,gg,t
    max_error=max(r['max_abs_score_error'] for r in rows.values())
    numeric_pass=max_error<1e-10
    ranks_pass=all(r['same_top1']==r['same_top25_set']==r['same_true_reciprocal_rank']==r['mixtures_checked'] for r in rows.values())
    report={'status':'passed_numeric_audit' if numeric_pass and ranks_pass else 'failed_numeric_audit','source_kernel':'develuse/casmi26-1536-nested-gpu-configurations/1','source_worker_sha256':frozen['source_sha256'],
        'gpu_name':torch.cuda.get_device_name(0),'actual_cuda':True,'fitting_performed':False,'new_model_selection':False,
        'cases':24,'unique_identities':len(identities),'configurations_per_case':1536,'family_results':rows,
        'maximum_score_error':max_error,'fixed_tie_quantization_decimals':12,'stable_centered_standardization':True,
        'scope':'Independent float64 NumPy/CUDA formula and rank checks on frozen measured-query candidate features. Not spectral-stress robustness or independent accuracy.',
        'pandas_imported':'pandas' in sys.modules,'seconds':time.monotonic()-started,'peak_cuda_allocated_bytes':int(torch.cuda.max_memory_allocated())}
    assert not report['pandas_imported']
    (args.out/'numeric_audit_report.json').write_text(json.dumps(report,indent=2))
    assert numeric_pass and ranks_pass,report
    del gpu_alpha;torch.cuda.empty_cache();print(json.dumps(report,indent=2))
if __name__=='__main__':main()

