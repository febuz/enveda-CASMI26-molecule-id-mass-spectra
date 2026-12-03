"""Bounded from-scratch GPU comparison on reused fixed development panels."""
import argparse
from collections import defaultdict
from datetime import datetime,timezone
import hashlib
import json
import os
from pathlib import Path
import time

os.environ['CUBLAS_WORKSPACE_CONFIG']=':4096:8'
import numpy as np
import polars as pl
import torch
from torch.nn import functional as F
from model import CrossIsomerRanker


def xce_collate_queries(arrays, queries, candidates, device):
    k=max(map(len,candidates)); ids=np.zeros((len(queries),k),np.int64)
    mask=np.zeros((len(queries),k),bool)
    for i,values in enumerate(candidates): ids[i,:len(values)]=values; mask[i,:len(values)]=True
    atoms=arrays['atoms'][ids]; atom_mask=atoms[...,0]>0
    n=max(1,int(atom_mask.sum(-1).max()))
    peaks=arrays['peaks'][queries]; peak_mask=peaks[...,1]>0
    p=max(1,int(peak_mask.sum(-1).max()))
    tensor=lambda value,dtype:torch.as_tensor(value,dtype=dtype,device=device)
    inputs=(tensor(peaks[:,:p],torch.float64),tensor(peak_mask[:,:p],torch.bool),
            tensor(arrays['metadata'][queries],torch.float64),
            tensor(atoms[:,:,:n],torch.float32),tensor(atom_mask[:,:,:n],torch.bool),
            tensor(arrays['distance'][ids][:,:,:n,:n],torch.long),
            tensor(arrays['bonds'][ids][:,:,:n,:n],torch.long))
    return inputs,tensor(mask,torch.bool)


def xce_train_arm(arm, arrays, examples, config, out, device):
    torch.manual_seed(config['seed']); np.random.seed(config['seed'])
    model=CrossIsomerRanker('dual' if arm=='dual' else 'cross',config['width']).to(device)
    optimizer=torch.optim.AdamW(model.parameters(),lr=config['learning_rate'],weight_decay=config['weight_decay'])
    shared={k:v.detach().cpu().contiguous().numpy().tobytes() for k,v in model.state_dict().items()
            if k.startswith(('peak_embed','atom_number','atom_embed','meta_embed','instrument','adduct',
                             'graph_layers','spec_layers','distance_bias','bond_bias'))}
    common_sha=hashlib.sha256(b''.join(k.encode()+shared[k] for k in sorted(shared))).hexdigest()
    order=np.random.default_rng(config['seed']).permutation(len(examples))
    batch=config['batch_queries']; losses=[]; step=0; pairs=0; snapshots={}
    torch.cuda.synchronize(); start=time.monotonic(); last=start
    model.train()
    while time.monotonic()-start<config['seconds_per_arm']:
        indices=order[np.arange(step*batch,(step+1)*batch)%len(order)]
        epoch=step*batch//len(order)
        queries=[]; candidates=[]
        for i in indices:
            e=examples[int(i)]
            available=e['shuffled_spectra'] if arm=='cross_shuffled' else e['spectra']
            queries.append(available[epoch%len(available)])
            candidates.append([e['target'],*e['negatives']])
        inputs,valid=xce_collate_queries(arrays,queries,candidates,device)
        optimizer.zero_grad(set_to_none=True)
        logits=model(*inputs).masked_fill(~valid,-1e4)
        loss=F.cross_entropy(logits,torch.zeros(batch,dtype=torch.long,device=device))
        assert torch.isfinite(loss), 'nonfinite training loss'
        loss.backward()
        gradient=torch.nn.utils.clip_grad_norm_(model.parameters(),config['gradient_clip'])
        assert torch.isfinite(gradient),'nonfinite gradient'
        optimizer.step(); torch.cuda.synchronize()
        losses.append(float(loss.detach().cpu())); pairs+=int(valid.sum().cpu()); step+=1
        if step==config['fixed_updates']:
            p=out/f'{arm}_fixed_updates.pt'
            torch.save({k:v.detach().cpu() for k,v in model.state_dict().items()},p)
            snapshots['fixed_updates']={'checkpoint':p.name,'step':step,'elapsed_s':time.monotonic()-start}
        if time.monotonic()-last>20:
            print(json.dumps({'stage':'training','arm':arm,'step':step,'loss':losses[-1],
                              'elapsed_s':time.monotonic()-start}),flush=True); last=time.monotonic()
    elapsed=time.monotonic()-start
    p=out/f'{arm}_budget.pt'
    torch.save({k:v.detach().cpu() for k,v in model.state_dict().items()},p)
    snapshots['budget']={'checkpoint':p.name,'step':step,'elapsed_s':elapsed}
    for record in snapshots.values():
        record['sha256']=hashlib.sha256((out/record['checkpoint']).read_bytes()).hexdigest()
    assert 'fixed_updates' in snapshots,'Budget insufficient for preregistered update checkpoint'
    report={'arm':arm,'parameters':sum(p.numel() for p in model.parameters()),'initial_shared_sha256':common_sha,
            'steps':step,'queries':step*batch,'candidate_pairs':pairs,'training_seconds':elapsed,
            'first20_loss':float(np.mean(losses[:20])),'last20_loss':float(np.mean(losses[-20:])),
            'snapshots':snapshots,'quality_scores_seen_during_training':False}
    (out/f'{arm}_training.json').write_text(json.dumps(report,indent=2))
    del model,optimizer; torch.cuda.empty_cache()
    return report


def xce_evaluate_model(arm, checkpoint, arrays, groups, config, device):
    model=CrossIsomerRanker('dual' if arm=='dual' else 'cross',config['width']).to(device)
    model.load_state_dict(torch.load(checkpoint,map_location=device,weights_only=True)); model.eval()
    records=[]; complete_order=hashlib.sha256(); unsupported=0; started=time.monotonic()
    with torch.inference_mode():
        for number,g in enumerate(groups):
            rows=g['rows']; valid_queries=[i for i in g['spectra'] if arrays['supported'][i]]
            score=np.full(len(rows),np.nan); candidate_indices=[i for i,r in enumerate(rows) if r['graph']>=0]
            if valid_queries and candidate_indices:
                totals=np.zeros(len(candidate_indices))
                for query in valid_queries:
                    for offset in range(0,len(candidate_indices),16):
                        positions=candidate_indices[offset:offset+16]
                        inputs,_=xce_collate_queries(arrays,[query],[[rows[i]['graph'] for i in positions]],device)
                        values=model(*inputs).flatten().cpu().numpy()
                        totals[offset:offset+len(positions)]+=values
                score[candidate_indices]=totals/len(valid_queries)
            else: unsupported+=1
            formulas=defaultdict(list)
            for i,r in enumerate(rows):
                if r['formula']: formulas[r['formula']].append(i)
            order=list(range(len(rows)))
            for indices in formulas.values():
                if len(indices)>1 and np.isfinite(score[indices]).all():
                    moved=sorted(indices,key=lambda j:(-float(score[j]),j))
                    for slot,replacement in zip(indices,moved): order[slot]=replacement
            assert sorted(order)==list(range(len(rows)))
            assert all(rows[i]['formula']==rows[j]['formula'] for i,j in enumerate(order))
            original=next((i for i,r in enumerate(rows,1) if r['label']==1),0)
            rank=next((i for i,j in enumerate(order,1) if rows[j]['label']==1),0)
            keys=[rows[j]['cand_key'] for j in order]
            complete_order.update((g['gid']+'|'+'|'.join(keys)+'\n').encode())
            record={k:g[k] for k in ('gid','key','canonical','cls','truth_in_msg')}
            record.update(base=1/original if 0<original<=25 else 0.,
                          rr=1/rank if 0<rank<=25 else 0.,rank=rank,
                          ranked_keys_sha256=hashlib.sha256('|'.join(keys).encode()).hexdigest())
            records.append(record)
            if number%150==0: print(json.dumps({'stage':'evaluation','arm':arm,'groups':number}),flush=True)
    del model; torch.cuda.empty_cache()
    return records,{'full_ranked_lists_sha256':complete_order.hexdigest(),
                    'unsupported_query_groups':unsupported,'seconds':time.monotonic()-started}


def xce_paired_interval(records, comparator, cls, draws, seed):
    rows=[r for r in records if r['cls']==cls and not r['truth_in_msg']]
    by_id=defaultdict(list)
    for r in rows: by_id[r['canonical']].append((r['rr'],comparator[r['gid']]))
    differences=np.asarray([np.mean([a-b for a,b in values]) for _,values in sorted(by_id.items())])
    rng=np.random.default_rng(seed)
    boot=rng.choice(differences,(draws,len(differences)),replace=True).mean(1)
    return {'groups':len(rows),'canonical_identities':len(by_id),
            'mrr25':float(np.mean([r['rr'] for r in rows])),
            'delta':float(differences.mean()),'ci95':np.quantile(boot,[.025,.975]).tolist(),
            'wins':int((differences>1e-12).sum()),'losses':int((differences<-1e-12).sum())}


def xce_train_main():
    parser=argparse.ArgumentParser(); parser.add_argument('--data',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True); args=parser.parse_args()
    args.out.mkdir(parents=True,exist_ok=True)
    assert not (args.out/'result.json').exists(),'No silent rerun of an observed experiment'
    config=json.loads(Path(__file__).with_name('config.json').read_text())
    assert torch.cuda.is_available(),'GPU training must actually use CUDA'
    assert __import__('importlib.util').util.find_spec('pandas') is None
    torch.set_num_threads(2); torch.use_deterministic_algorithms(True)
    torch.backends.cuda.matmul.allow_tf32=False; torch.backends.cudnn.allow_tf32=False
    audit=json.loads((args.data/'preparation_audit.json').read_text())
    assert audit['status']=='development_training_exclusions_verified'
    for name,sha in audit['files_sha256'].items():
        assert hashlib.sha256((args.data/name).read_bytes()).hexdigest()==sha,name
    arrays=dict(np.load(args.data/'arrays.npz',allow_pickle=False))
    examples=json.loads((args.data/'training_examples.json').read_text())
    groups=json.loads((args.data/'eval_groups.json').read_text())
    assert len(examples)==config['training_identities'] and len(groups)==600
    started=time.monotonic(); training=[]; records={}; eval_reports={}
    for arm in config['arms']:
        training.append(xce_train_arm(arm,arrays,examples,config,args.out,'cuda'))
    assert len({r['initial_shared_sha256'] for r in training})==1
    seconds=[r['training_seconds'] for r in training]
    matched=max(seconds)/min(seconds)<=1.05
    for arm in config['arms']:
        for snapshot in ('fixed_updates','budget'):
            name=arm+'_'+snapshot
            rr,info=xce_evaluate_model(arm,args.out/(name+'.pt'),arrays,groups,config,'cuda')
            records[name]=rr; eval_reports[name]=info
            pl.DataFrame(rr).write_parquet(args.out/(name+'_predictions.parquet'))
    results={}
    for name,rr in records.items():
        snapshot=name.removeprefix('cross_shuffled_').removeprefix('cross_').removeprefix('dual_')
        comparators={'base':{r['gid']:r['base'] for r in rr},
                     'dual':{r['gid']:r['rr'] for r in records['dual_'+snapshot]},
                     'shuffled':{r['gid']:r['rr'] for r in records['cross_shuffled_'+snapshot]}}
        results[name]={c:{label:xce_paired_interval(rr,other,c,config['bootstrap_draws'],config['seed'])
                         for label,other in comparators.items()} for c in ('class2','class3')}
    primary=results['cross_budget']
    passed=(matched and primary['class3']['base']['delta']>=.01
            and all(primary['class3'][c]['ci95'][0]>0 for c in ('base','dual','shuffled'))
            and primary['class2']['base']['ci95'][0]>=-.005)
    source_files=('model.py','features.py','prepare.py','train.py','config.json')
    report={'experiment':config['experiment'],'issue':47,
            'status':'DEV_GATE_PASS_REQUIRES_NEW_CONFIRMATION' if passed else 'NO_GO_DEV',
            'gpu':torch.cuda.get_device_name(0),'torch_version':torch.__version__,
            'elapsed_seconds':time.monotonic()-started,'training':training,'matched_training_time':matched,
            'results':results,'evaluation':eval_reports,
            'source_sha256':{name:hashlib.sha256(Path(__file__).with_name(name).read_bytes()).hexdigest() for name in source_files},
            'prepared_manifest_sha256':hashlib.sha256((args.data/'preparation_audit.json').read_bytes()).hexdigest(),
            'evidence_scope':'new models trained with canonical exclusions; reused fixed DEV only',
            'fresh_confirmation_opened':False,'official_submission':False,
            'recorded_utc':datetime.now(timezone.utc).isoformat(),'pandas_imported':'pandas' in __import__('sys').modules}
    assert not report['pandas_imported']
    (args.out/'result.json').write_text(json.dumps(report,indent=2))
    print(json.dumps({'status':report['status'],'primary':primary,'matched_training_time':matched,
                      'elapsed_seconds':report['elapsed_seconds']}),flush=True)


if __name__=='__main__': xce_train_main()
