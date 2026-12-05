"""T4 MIST fingerprint inference and candidate scoring; no query labels opened."""
from pathlib import Path
import argparse
import gc
import importlib.util
import json
import sys
import time

assert importlib.util.find_spec('pandas') is None
import numpy as np
import polars as pl
import torch
from mist.models.scaled_mist import ScaledMIST


def features_batch(arrays,first,last,device):
    return {key:torch.from_numpy(arrays[key][first:last]).to(device=device,
            dtype=torch.float32 if key in ('form_vec','intens') else torch.long) for key in arrays.files}


def score_role(role,input_root,model,out,device='cuda:0'):
    out.mkdir(exist_ok=True);arrays=np.load(input_root/'features.npz',allow_pickle=False)
    n=len(arrays['form_vec']);assert n>0
    probabilities=np.lib.format.open_memmap(out/'fingerprint_probabilities.npy',mode='w+',dtype=np.float32,shape=(n,4096))
    with torch.inference_mode():
        for first in range(0,n,32):
            batch=features_batch(arrays,first,min(n,first+32),device)
            value,aux=model(batch);p=value.float().cpu().numpy()
            assert np.isfinite(p).all() and p.min()>=0 and p.max()<=1
            probabilities[first:first+len(p)]=p
            del value,aux,batch,p
    probabilities.flush()
    metadata=pl.read_csv(input_root/'feature_rows.csv')
    grouped={}
    for frame in metadata.partition_by(['molecule_id','formula_slot'],maintain_order=True):
        mid=frame['molecule_id'][0];slot=int(frame['formula_slot'][0]);indices=frame['feature_row'].to_numpy()
        grouped.setdefault(mid,{})[slot]=(np.mean(probabilities[indices],axis=0,dtype=np.float32),
            float(frame['assigned_intensity_fraction'].mean()),float(frame['assigned_fragments'].mean()),
            float(frame['parent_mass_error_da'].mean()))
    (out/'candidate_scores').mkdir(exist_ok=True)
    files=[];rows=0
    for number,path in enumerate(sorted((input_root/'panels').glob('*.npz')),1):
        mid=path.stem;panel=np.load(path,allow_pickle=False);keys=panel['keys'];slots=panel['formula_slots'];n_cand=len(keys)
        soft=np.full(n_cand,np.nan,np.float32);loglik=soft.copy();coverage=np.zeros(n_cand,np.float32)
        fragments=coverage.copy();error=coverage.copy();available=np.zeros(n_cand,np.uint8)
        for slot,(mean,quality,count,mass_error) in grouped.get(mid,{}).items():
            indices=np.flatnonzero(slots==slot)
            p=torch.from_numpy(mean).to(device).clamp(1e-6,1-1e-6)
            logits=torch.log(p)-torch.log1p(-p);constant=torch.log1p(-p).sum();p_sum=p.sum()
            for first in range(0,len(indices),512):
                ids=indices[first:first+512]
                bits=np.unpackbits(panel['packed_fingerprints'][ids],axis=1,bitorder='little')
                x=torch.from_numpy(bits).to(device=device,dtype=torch.float32)
                intersection=x@p
                similarities=intersection/(x.sum(1)+p_sum-intersection).clamp_min(1e-9)
                likelihood=(x@logits+constant)/4096
                soft[ids]=similarities.cpu().numpy();loglik[ids]=likelihood.cpu().numpy()
                available[ids]=1;coverage[ids]=quality;fragments[ids]=count;error[ids]=mass_error
                del x,bits,intersection,similarities,likelihood
            del p,logits,constant,p_sum
        frame=pl.DataFrame({'molecule_id':[mid]*n_cand,'candidate_key':keys,
            'raw_smiles':panel['smiles'],'frozen_fusion_score':panel['base_score'],
            'mist_soft_tanimoto':soft,'mist_loglik_mean':loglik,'mist_available':available,
            'formula_intensity_fraction':coverage,'formula_assigned_fragments':fragments,'formula_mass_error_da':error})
        destination=out/'candidate_scores'/(mid+'.parquet');frame.write_parquet(destination)
        files.append(destination.name);rows+=n_cand
        del frame,panel;gc.collect()
        if number%32==0:print(json.dumps({'role':role,'scored_molecules':number}),flush=True)
    del probabilities,arrays,metadata,grouped;gc.collect()
    if device.startswith('cuda'):torch.cuda.empty_cache()
    return {'molecules':len(files),'candidate_rows':rows,'feature_rows':n,'labels_opened':False}


def main():
    p=argparse.ArgumentParser()
    for name in ['development','confirmation','checkpoint','out']:p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--stress',type=Path)
    a=p.parse_args();a.out.mkdir(exist_ok=True);start=time.monotonic()
    assert torch.cuda.is_available() and 'T4' in torch.cuda.get_device_name(0)
    torch.set_num_threads(2);torch.backends.cuda.matmul.allow_tf32=False;torch.backends.cudnn.allow_tf32=False
    checkpoint=torch.load(a.checkpoint,weights_only=False,map_location='cpu')
    model=ScaledMIST(**checkpoint['config']['model']);model.load_state_dict(checkpoint['ema_model'],strict=True);model.eval()
    fixture=np.load(a.development/'features.npz',allow_pickle=False)
    with torch.inference_mode():cpu,aux=model(features_batch(fixture,0,min(8,len(fixture['form_vec'])),'cpu'))
    model=model.cuda()
    with torch.inference_mode():gpu,aux=model(features_batch(fixture,0,len(cpu),'cuda:0'))
    difference=float(torch.max(torch.abs(cpu-gpu.cpu())))
    assert difference<1e-4
    del cpu,gpu,aux,fixture;torch.cuda.reset_peak_memory_stats()
    roles={}
    roles['development']=score_role('development',a.development,model,a.out/'development')
    roles['confirmation']=score_role('confirmation',a.confirmation,model,a.out/'confirmation')
    if a.stress:
        for kind in ['mz_5ppm','intensity_sigma02','weak_peak_drop25']:
            role='confirmation_'+kind
            roles[role]=score_role(role,a.stress/role,model,a.out/role)
    report={'status':'passed_label_blind_mist_candidate_scoring','roles':roles,
        'gpu':torch.cuda.get_device_name(0),'seconds':time.monotonic()-start,
        'max_cpu_gpu_probability_error':difference,'torch_peak_allocated_bytes':torch.cuda.max_memory_allocated(),
        'pandas_imported':'pandas' in sys.modules,'query_labels_opened':False,'fresh_accuracy_viewed':False,
        'note':'Candidate fingerprints are generated from candidate structures, not loaded query target fingerprints.'}
    del model,checkpoint;gc.collect();torch.cuda.empty_cache();report['allocated_after_cleanup']=torch.cuda.memory_allocated()
    assert not report['pandas_imported'];(a.out/'mist_candidate_scoring_report.json').write_text(json.dumps(report,indent=2));print(json.dumps(report),flush=True)


if __name__=='__main__':main()
