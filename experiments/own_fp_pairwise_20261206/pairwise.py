"""Own-data mass-hard-negative fine-tuning; reserved roles never train."""
import argparse, hashlib, importlib.util, json, os, random, time
from pathlib import Path
import numpy as np
import torch
import torch.nn.functional as F
from runtime_contract import engine2_load_prepared, engine2_row_batch, engine2_sample_rows, engine2_fp_rows
from vendor.fpmodel import FPNet
from recovered_prepare.common import own_sha

PARENTS={'single':'b584d4a55de58b33b0a24335b0d57ad1a2bdd15204a0844cf1fae68f7a64b266',
         'merged':'3861cc0c8a9f01bc44b950bef787b3d37e569bb11262213293fadacd21471ffc'}
POPCOUNT=np.array([i.bit_count() for i in range(256)],dtype=np.uint8)

def mass_bank(data, role):
    ids=data['iid_index'][0]
    ids=ids[data['structure_roles'][ids]==role]
    masses=np.asarray(data['masses']); ids=ids[np.lexsort((ids,masses[ids]))]
    ordered=masses[ids]; bank={}
    for pos,iid in enumerate(ids):
        tol=max(float(ordered[pos])*1e-5,.003)
        candidates=ids[np.searchsorted(ordered,ordered[pos]-tol):np.searchsorted(ordered,ordered[pos]+tol,side='right')]
        candidates=candidates[candidates!=iid]
        if not len(candidates):continue
        candidates=candidates[np.lexsort((candidates,np.abs(masses[candidates]-masses[iid])))][:16]
        a=np.asarray(data['fingerprints'][iid]); b=np.asarray(data['fingerprints'][candidates])
        similarity=POPCOUNT[np.bitwise_and(a,b)].sum(1)/np.maximum(1,POPCOUNT[np.bitwise_or(a,b)].sum(1))
        bank[int(iid)]=candidates[np.lexsort((candidates,-similarity))][:8]
    return bank

def candidate_bits(data, rows, bank):
    ids=data['meta']['iid'][rows]; candidates=np.repeat(ids[:,None],9,axis=1)
    valid=np.zeros(candidates.shape,dtype=bool);valid[:,0]=True
    for j,iid in enumerate(ids):
        neg=bank.get(int(iid),[]);candidates[j,1:1+len(neg)]=neg;valid[j,1:1+len(neg)]=True
    bits=engine2_fp_rows(data,candidates.ravel()).reshape(len(rows),9,data['n_bits'])
    return bits,valid

def pair_objective(logits, bits, valid):
    if bits.ndim!=3 or bits.shape[0]!=len(logits) or bits.shape[2]!=logits.shape[1] or valid.shape!=bits.shape[:2]:
        raise ValueError('pair schema')
    if not valid[:,0].all():raise ValueError('positive missing')
    p=logits.float().sigmoid();inter=(p[:,None,:]*bits).sum(-1)
    score=inter/(p.sum(-1)[:,None]+bits.sum(-1)-inter+1e-6)
    informative=valid.sum(1)>1
    ce=F.cross_entropy((score[informative]/.10).masked_fill(~valid[informative],-1e4),
                       torch.zeros(int(informative.sum()),dtype=torch.long,device=logits.device)) if informative.any() else logits.sum()*0
    bce=F.binary_cross_entropy_with_logits(logits.float(),bits[:,0,:])
    return bce+.25*ce,bce,score

def row_for_ids(data, ids, rng):
    known,starts,order=data['iid_index'];positions=np.searchsorted(known,ids)
    if not np.array_equal(known[positions],ids):raise ValueError('identity missing spectra')
    return order[starts[positions]+rng.integers(0,starts[positions+1]-starts[positions])]

def evaluate(model,data,rows,bank,merge,device):
    model.eval();rng=np.random.default_rng(61207);total=bce=rr=0.;n=informative=0
    with torch.inference_mode():
        for start in range(0,len(rows),64):
            batch=rows[start:start+64];bits,valid=candidate_bits(data,batch,bank)
            bits=torch.as_tensor(bits,device=device);valid=torch.as_tensor(valid,device=device)
            logits=model(*engine2_row_batch(data,batch,device,merge,rng))
            loss,bit_loss,score=pair_objective(logits,bits,valid)
            good=valid.sum(1)>1;ranks=((score>=score[:,0,None])&valid).sum(1)
            total+=float(loss)*len(batch);bce+=float(bit_loss)*len(batch);n+=len(batch)
            rr+=float((1/ranks[good].float()).sum());informative+=int(good.sum())
    return {'loss':total/n,'bce':bce/n,'informative_rr':rr/informative if informative else None,
            'queries':n,'informative_queries':informative}

def atomic_save(path,obj):
    tmp=path.with_suffix('.partial');torch.save(obj,tmp);os.replace(tmp,path)

def train_phase(phase,data,models,out,train_bank,dev_bank,deadline):
    start=time.monotonic();device='cuda';seed=61206+(phase=='merged');random.seed(seed);np.random.seed(seed);torch.manual_seed(seed);torch.cuda.manual_seed_all(seed)
    rng=np.random.default_rng(seed);parent=models/(phase+'.pt')
    if own_sha(parent)!=PARENTS[phase]:raise ValueError('parent mismatch')
    ckpt=torch.load(parent,map_location='cpu',weights_only=True)
    if ckpt['fp_bits_sha256']!=own_sha(data['root']/'fp_bits.npy') or ckpt['canonical_split_salt']!=data['receipt']['split_salt']:
        raise ValueError('parent preparation mismatch')
    arch=ckpt['architecture'];model=FPNet(arch['nbits'],d=arch['d'],layers=arch['layers'],heads=arch['heads']).to(device)
    model.load_state_dict(ckpt['state_dict']);merge=0.6 if phase=='merged' else 0.
    dev=engine2_sample_rows(data,'dev',512,np.random.default_rng(61207))
    if not np.all(data['structure_roles'][data['meta']['iid'][dev]]==2):raise ValueError('dev role mismatch')
    baseline=evaluate(model,data,dev,dev_bank,merge,device);best=baseline['loss'];curve=[]
    path=out/(phase+'.pt');state=out/(phase+'_resume.pt');selected=0
    def snapshot(step,metrics):
        payload={**ckpt,'state_dict':{k:v.detach().cpu() for k,v in model.state_dict().items()},
                 'source':'own TRAIN-role pairwise finetune; own BCE parent','parent_sha256':PARENTS[phase],
                 'optimizer_step':step,'dev_bce':metrics['bce'],'pairwise_step':step,'pairwise_dev':metrics,
                 'pairwise_source_sha256':own_sha(Path(__file__))}
        atomic_save(path,payload)
    snapshot(0,baseline)
    optimizer=torch.optim.AdamW(model.parameters(),lr=1e-5,weight_decay=.01)
    eligible=np.array(sorted(train_bank),dtype=np.int64)
    if not len(eligible):raise ValueError('no hard negatives')
    stopped='step_limit';steps=0
    while steps<12000:
        if time.monotonic()>min(deadline,start+2700)-45:stopped='time_budget';break
        rows=engine2_sample_rows(data,'train',64,rng)
        rows[:32]=row_for_ids(data,rng.choice(eligible,32,replace=True),rng)
        if not np.all(data['structure_roles'][data['meta']['iid'][rows]]==0):raise ValueError('reserved training identity')
        bits,valid=candidate_bits(data,rows,train_bank);bits=torch.as_tensor(bits,device=device);valid=torch.as_tensor(valid,device=device)
        model.train();optimizer.zero_grad(set_to_none=True)
        loss,_,_=pair_objective(model(*engine2_row_batch(data,rows,device,merge,rng)),bits,valid)
        if not torch.isfinite(loss):raise FloatingPointError('nonfinite loss')
        loss.backward();norm=torch.nn.utils.clip_grad_norm_(model.parameters(),1.)
        if not torch.isfinite(norm):raise FloatingPointError('nonfinite gradient')
        optimizer.step();steps+=1
        if steps%100==0:print(json.dumps({'phase':phase,'step':steps,'loss':float(loss),'seconds':time.monotonic()-start}),flush=True)
        if steps%500==0:
            metrics=evaluate(model,data,dev,dev_bank,merge,device);curve.append({'step':steps,**metrics})
            if metrics['loss']<best:best=metrics['loss'];selected=steps;snapshot(steps,metrics)
            atomic_save(state,{'model':model.state_dict(),'optimizer':optimizer.state_dict(),'step':steps,'phase':phase,
                              'rng':rng.bit_generator.state,'torch_rng':torch.get_rng_state(),'cuda_rng':torch.cuda.get_rng_state()})
    final=evaluate(model,data,dev,dev_bank,merge,device)
    if final['loss']<best:best=final['loss'];selected=steps;snapshot(steps,final)
    atomic_save(state,{'model':model.state_dict(),'optimizer':optimizer.state_dict(),'step':steps,'phase':phase,
                      'rng':rng.bit_generator.state,'torch_rng':torch.get_rng_state(),'cuda_rng':torch.cuda.get_rng_state()})
    result={'phase':phase,'steps':steps,'selected_step':selected,'stop':stopped,'baseline':baseline,'final':final,'curve':curve,
            'best_dev_loss':best,'checkpoint_sha256':own_sha(path),'parent_sha256':PARENTS[phase],'seconds':time.monotonic()-start,
            'dev_rows_sha256':hashlib.sha256(dev.tobytes()).hexdigest(),'holdout_evaluated':False,'auto_promoted':False}
    (out/(phase+'_report.json')).write_text(json.dumps(result,indent=2)+'\n')
    del model,optimizer;torch.cuda.empty_cache();return result

def main():
    import subprocess,sys
    ap=argparse.ArgumentParser();ap.add_argument('--prepared',type=Path,required=True);ap.add_argument('--models',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);ap.add_argument('--phase',choices=['single','merged']);args=ap.parse_args()
    if importlib.util.find_spec('pandas') is not None or not torch.cuda.is_available():raise RuntimeError('requires isolated GPU interpreter without pandas')
    started=time.monotonic();args.out.mkdir(parents=True,exist_ok=True)
    if args.phase is None:
        if torch.cuda.device_count()!=2:raise RuntimeError('this frozen campaign requires the two-GPU T4 allocation')
        children={};logs=[];failures=[]
        try:
            for index,phase in enumerate(('single','merged')):
                log=(args.out/(phase+'.log')).open('w');logs.append(log)
                env={**os.environ,'CUDA_VISIBLE_DEVICES':str(index),'OMP_NUM_THREADS':'2','MKL_NUM_THREADS':'2','OPENBLAS_NUM_THREADS':'2'}
                cmd=[sys.executable,str(Path(__file__)), '--prepared',str(args.prepared),'--models',str(args.models),'--out',str(args.out),'--phase',phase]
                children[phase]=subprocess.Popen(cmd,env=env,stdout=log,stderr=subprocess.STDOUT)
            for phase,child in children.items():
                try:code=child.wait(timeout=max(1,3300-(time.monotonic()-started)))
                except subprocess.TimeoutExpired:child.terminate();code=child.wait(timeout=15)
                if code:failures.append({'phase':phase,'exit_code':code})
        finally:
            for child in children.values():
                if child.poll() is None:child.terminate();child.wait(timeout=15)
            for log in logs:log.close()
            phases=[json.loads((args.out/(name+'_report.json')).read_text()) for name in ('single','merged') if (args.out/(name+'_report.json')).is_file()]
            report={'status':'TRAINED_UNPROMOTED' if len(phases)==2 and not failures else 'INCOMPLETE','phases':phases,'failures':failures,
                    'seconds':time.monotonic()-started,'gpu_count':torch.cuda.device_count(),'device':torch.cuda.get_device_name(),
                    'source_sha256':own_sha(Path(__file__)),'parallel_phases':True,'holdout_evaluated':False,'ranker_evaluated':False,
                    'official_submission':False,'pandas_imported':'pandas' in sys.modules}
            (args.out/'pairwise_training_report.json').write_text(json.dumps(report,indent=2)+'\n')
        print(json.dumps(report),flush=True)
        if failures or len(phases)!=2:raise RuntimeError('incomplete phase; no automatic replay')
        return
    torch.set_num_threads(2);torch.backends.cuda.matmul.allow_tf32=False
    data=engine2_load_prepared(args.prepared,verify=True)
    if own_sha(args.prepared/'preparation_receipt.json')!='e9238d5b78b4b64ebc6db9fdb3dda63e28363512887612634b3daf770b72702c':raise ValueError('receipt mismatch')
    train_bank=mass_bank(data,0);dev_bank=mass_bank(data,2)
    print(json.dumps({'stage':'banks','train_ids':len(train_bank),'dev_ids':len(dev_bank)}),flush=True)
    if not train_bank or not dev_bank:raise RuntimeError('uninformative pools')
    result=train_phase(args.phase,data,args.models,args.out,train_bank,dev_bank,started+3000)
    print(json.dumps(result),flush=True)

if __name__=='__main__':main()
