"""Frozen CatNet GPU inference, identity-grouped threshold calibration and held-out diagnostic."""
import hashlib,json,sys,time
from pathlib import Path
import numpy as np
import torch
sys.path.insert(0,'/content')
from catnet_definition import CatNet
from decision_layer import fit_policy,decide,identity_partition


def catnet_decision_audit():
    start=time.monotonic();torch.set_num_threads(2);assert torch.cuda.is_available()
    modelpath=Path('/content/catnet_v1.pt');modelsha=hashlib.sha256(modelpath.read_bytes()).hexdigest()
    assert modelsha=='852ac60b2cd1bea7d53af34a18acfe41701f2b8175bc7924321073228ab14553'
    ck=torch.load(modelpath,map_location='cpu',weights_only=True);model=CatNet().cuda().eval();model.load_state_dict(ck['state_dict'])
    data=np.load('/content/catnet_input.npz',allow_pickle=False);logits=[]
    inference_start=time.monotonic()
    with torch.inference_mode():
        for i in range(0,len(data['X']),512):
            outputs,_=model(torch.as_tensor(data['X'][i:i+512],device='cuda',dtype=torch.float32));logits.append(outputs.cpu().numpy())
    inference_seconds=time.monotonic()-inference_start
    logits=np.concatenate(logits);cases=[];conflicts=0;names=['plant','fungi','bacteria','synthetic','other_np']
    for key in sorted(set(data['canonical_keys'])):
        ix=np.flatnonzero(data['canonical_keys']==key);labels=set(map(int,data['labels'][ix]))
        if len(labels)!=1:conflicts+=1;continue
        values=logits[ix].mean(0)/ck['temperature'];values-=values.max();p=np.exp(values);p/=p.sum()
        cases.append({'identity':str(key),'axis':'taxonomy','probabilities':dict(zip(names,map(float,p))),'labels':[names[labels.pop()]]})
    cal=[c for c in cases if identity_partition(c['identity'])=='calibration'];audit=[c for c in cases if identity_partition(c['identity'])=='audit']
    assert not {c['identity']for c in cal}&{c['identity']for c in audit}
    calibration_start=time.monotonic()
    policy=fit_policy(cal,{'taxonomy':modelsha},'reused_public_np_dev')
    calibration_seconds=time.monotonic()-calibration_start
    decisions=[];decision_latencies=[]
    for c in audit:
        before=time.monotonic();decisions.append(decide(policy,{'taxonomy':c['probabilities']},{'taxonomy':modelsha},'reused_public_np_dev'))
        decision_latencies.append(time.monotonic()-before)
    accepted=[(c,d) for c,d in zip(audit,decisions) if d.mode=='priority']
    errors=sum(d.selected_tags[0].split(':')[1] not in c['labels'] for c,d in accepted)
    Path('/content/decision_policy.json').write_text(json.dumps(policy,indent=2)+'\n')
    perlabel={}
    for label in names:
        pairs=[(c,d)for c,d in accepted if d.selected_tags[0]=='taxonomy:'+label]
        perlabel[label]={'accepted':len(pairs),'errors':sum(label not in c['labels']for c,d in pairs)}
    report={'scope':'reused DEV classification/dispatch diagnostic only; not full ranking or fresh confirmation',
        'gpu':torch.cuda.get_device_name(0),'torch':torch.__version__,'model_sha256':modelsha,
        'input_sha256':hashlib.sha256(Path('/content/catnet_input.npz').read_bytes()).hexdigest(),
        'source_sha256':{n:hashlib.sha256(Path('/content',n).read_bytes()).hexdigest()for n in ['decision_layer.py','colab_audit.py','catnet_definition.py']},
        'calibration_identities':len(cal),'audit_identities':len(audit),'conflicting_canonical_labels_skipped':conflicts,
        'classifier_top1_accuracy_current_labels':float(np.mean([max(c['probabilities'],key=c['probabilities'].get) in c['labels']for c in audit])),
        'rules':policy['rules'],'accepted_queries':len(accepted),'broad_fallback_queries':len(audit)-len(accepted),
        'dispatch_coverage':len(accepted)/len(audit),'accepted_errors':errors,'accepted_error_fraction':errors/len(accepted) if accepted else None,
        'per_label':perlabel,'chemistry_status':'unavailable, no trained chemical classifier claimed',
        'cpu_exit_status':'disabled: no independent cheap-molecule correctness/ranking certificate',
        'catnet_inference_seconds':inference_seconds,'calibration_seconds':calibration_seconds,
        'decision_median_ms':float(np.median(decision_latencies)*1000),'decision_p95_ms':float(np.quantile(decision_latencies,.95)*1000),
        'actual_gpu_saved_by_layer':False,'official_score':None,'production_ready':False,'holdout_opened':False,'seconds':time.monotonic()-start}
    Path('/content/decision_audit_report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2),flush=True)


if __name__=='__main__':catnet_decision_audit()
