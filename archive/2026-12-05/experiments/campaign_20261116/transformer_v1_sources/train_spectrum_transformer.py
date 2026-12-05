"""Remote-only, bounded neural ablation with a sealed confirmation metric.

Train structures are separate from development and confirmation metric identities.
No hidden-test input is read. This is a catalogue-retrieval experiment, not de novo.
"""
from pathlib import Path
import argparse,gc,hashlib,json,os,sys,time
import numpy as np
import polars as pl
import pyarrow.parquet as pq
import torch
from rdkit import Chem,DataStructs,RDLogger
from rdkit.Chem import rdFingerprintGenerator
from rdkit.Chem.MolStandardize import rdMolStandardize
import rdkit
from dreams_adapter import DreamsEmbedding,preprocess,normalize
from spectrum_transformer import SpectrumFingerprintTransformer
assert rdkit.__version__=='2026.03.3'
RDLogger.DisableLog('rdApp.*');TAUT=rdMolStandardize.TautomerEnumerator()
FP=rdFingerprintGenerator.GetMorganGenerator(radius=2,fpSize=2048,includeChirality=False)
SEED=20261116
def write(p,x):Path(p).write_text(json.dumps(x,indent=2,allow_nan=False,default=str))
def digest(p):return hashlib.file_digest(Path(p).open('rb'),'sha256').hexdigest()
def identity(s):
    mol=Chem.MolFromSmiles(s)
    if mol is None:return None
    Chem.RemoveStereochemistry(mol);mol=TAUT.Canonicalize(mol)
    return Chem.MolToInchiKey(mol)[:14]
def fingerprint(s):
    mol=Chem.MolFromSmiles(s);Chem.RemoveStereochemistry(mol);mol=TAUT.Canonicalize(mol)
    out=np.zeros(2048,dtype=np.uint8);DataStructs.ConvertToNumpyArray(FP.GetFingerprint(mol),out);return out
def summarize(v):
    v=np.asarray(v);return {'mrr25':float(v.mean()),'top1':float((v==1).mean()),
        'top5':float((v>=.2).mean()),'top25':float((v>=.04).mean()),'molecules':len(v)}
def score(probabilities,panels,truth):
    values=[]
    for p,(keys,bits),key in zip(probabilities,panels,truth):
        if not len(keys):values.append(0.);continue
        intersection=bits@p;similarity=intersection/np.maximum(bits.sum(1)+p.sum()-intersection,1e-9)
        ranking=np.argsort(-similarity,kind='stable')[:25];hits=np.flatnonzero(np.asarray(keys)[ranking]==key)
        values.append(float(1/(hits[0]+1)) if len(hits) else 0.)
    return np.asarray(values)
def panels_for(catalog,rows):
    masses=catalog['mass'].to_numpy();panels=[];cache={}
    for row in rows:
        mass=float(row['precursor_mz'])-1.007276466621;tolerance=max(.003,30e-6*mass)
        lo=np.searchsorted(masses,mass-tolerance,side='left');hi=np.searchsorted(masses,mass+tolerance,side='right')
        bykey={}
        for smiles in catalog.slice(int(lo),int(hi-lo))['smiles']:
            if smiles not in cache:
                try:cache[smiles]=(identity(smiles),fingerprint(smiles))
                except Exception:cache[smiles]=(None,None)
            key,bits=cache[smiles]
            if key is not None:bykey.setdefault(key,bits)
        keys=sorted(bykey);bits=np.stack([bykey[k] for k in keys]).astype(np.float32) if keys else np.empty((0,2048),np.float32)
        panels.append((keys,bits))
    return panels
def encode_rows(encoder,rows):return normalize(encoder.encode(rows,batch_size=32))
def predict(model,x,embeddings,batch=128):
    result=[];model.eval()
    with torch.inference_mode():
        for first in range(0,len(x),batch):
            values=model(torch.from_numpy(x[first:first+batch]).cuda(),torch.from_numpy(embeddings[first:first+batch]).cuda())
            result.append(values.sigmoid().cpu().numpy());del values
    return np.concatenate(result)
def stress_rows(rows,kind):
    result=[];rng=np.random.default_rng(SEED)
    for row in rows:
        mz=np.array(row['ms2_mzs'],float);v=np.array(row['ms2_normalized_intensities'],float)
        if kind=='mz_5ppm':mz=mz*(1+rng.normal(0,5e-6,len(mz)))
        if kind=='intensity_sigma02':v=v*np.exp(rng.normal(0,.2,len(v)))
        if kind=='weak_peak_drop25':
            count=len(v)//4;keep=np.ones(len(v),bool);keep[np.argsort(v,kind='stable')[:count]]=False;mz=mz[keep];v=v[keep]
        result.append({**row,'ms2_mzs':mz.tolist(),'ms2_normalized_intensities':v.tolist()})
    return result
def main():
    parser=argparse.ArgumentParser()
    for name in ['train','assets','ablation','checkpoint','out']:parser.add_argument('--'+name,required=True,type=Path)
    a=parser.parse_args();a.out.mkdir(exist_ok=True);started=time.monotonic()
    assert Path('/kaggle/working').exists() or Path('/content').exists(),'Remote only'
    assert torch.cuda.is_available(),'No GPU; no CPU fallback is reported as GPU training'
    torch.set_num_threads(2);torch.manual_seed(SEED);np.random.seed(SEED)
    torch.backends.cuda.matmul.allow_tf32=False;torch.backends.cudnn.allow_tf32=False
    plan={'seed':SEED,'variants':['dreams','raw','hybrid'],'epochs':8,'patience':2,'max_training_identities':8192,
        'max_development_identities':128,'max_confirmation_identities':128,'max_seconds':1800,
        'split':'SHA256 metric identity modulo 20: 0 confirmation, 1 development, remainder training; exclude all earlier ranker dev/audit identities.',
        'selection':'Best epoch and then variant on development MRR@25 only. Confirmation scored once after variant selection.',
        'stress':['mz_5ppm','intensity_sigma02','weak_peak_drop25'],
        'candidate_rule':'Measured precursor mass only; existing catalogue window 30ppm or .003Da; no truth injection.',
        'metric':'Official tautomer/InChIKey14, RDKit2026.03.3; no stereochemical credit',
        'pretrained_exposure':'DreaMS pretraining may include public structures in our new groups; not established.',
        'no_pandas':True,'local_tests':False,'production_promotion':False,'official_submission':False}
    write(a.out/'preregistered_plan.json',plan)
    old=pl.read_parquet(a.ablation/'pairs.parquet',columns=['truth_key']);reserved=set(old['truth_key'].unique());del old
    meta=(pl.scan_parquet(a.train).with_row_index('source_row')
        .select('source_row','normalized_smiles','inchikey14','adduct','precursor_mz')
        .filter((pl.col('adduct')=='[M+H]+')&(pl.col('precursor_mz')<=1000)&(pl.col('precursor_mz')>0))
        .unique('inchikey14',keep='first').with_columns(pl.col('inchikey14').hash(seed=SEED).alias('selection_hash'))
        .sort('selection_hash').head(14000).collect(engine='streaming'))
    chosen={'train':[],'dev':[],'confirm':[]};seen=set()
    for row in meta.iter_rows(named=True):
        key=identity(row['normalized_smiles'])
        if key is None or key in reserved or key in seen:continue
        seen.add(key);h=int(hashlib.sha256(key.encode()).hexdigest()[:16],16);role='confirm' if h%20==0 else 'dev' if h%20==1 else 'train'
        limit=8192 if role=='train' else 128
        if len(chosen[role])<limit:chosen[role].append({**row,'metric_key':key,'role':role})
        if all(len(chosen[k])>=n for k,n in [('train',8192),('dev',128),('confirm',128)]):break
    del meta;gc.collect();assert all(len(chosen[k])>=64 for k in ['dev','confirm']) and len(chosen['train'])>=1024
    selected=chosen['train']+chosen['dev']+chosen['confirm'];lookup={int(r['source_row']):r for r in selected};ids=np.array(sorted(lookup))
    rows_by_id={};offset=0
    for batch in pq.ParquetFile(a.train).iter_batches(batch_size=4096,columns=['ms2_mzs','ms2_normalized_intensities']):
        lo,hi=np.searchsorted(ids,[offset,offset+len(batch)])
        if hi>lo:
            part=pl.from_arrow(batch.take(ids[lo:hi]-offset))
            for row_id,values in zip(ids[lo:hi],part.iter_rows(named=True)):
                r=lookup[int(row_id)];rows_by_id[int(row_id)]={**r,**values,'molecule_id':r['metric_key']}
            del part
        offset+=len(batch)
    rows=[rows_by_id[int(r['source_row'])] for r in selected];del rows_by_id;gc.collect()
    x=np.stack([preprocess(r) for r in rows]);target=np.stack([fingerprint(r['normalized_smiles']) for r in rows]).astype(np.float32)
    train_n=len(chosen['train']);dev_n=len(chosen['dev']);confirm_n=len(chosen['confirm'])
    ti=np.arange(train_n);di=np.arange(train_n,train_n+dev_n);ci=np.arange(train_n+dev_n,len(rows))
    role_keys={k:{r['metric_key'] for r in chosen[k]} for k in chosen}
    assert not(role_keys['train']&role_keys['dev'] or role_keys['train']&role_keys['confirm'] or role_keys['dev']&role_keys['confirm'])
    write(a.out/'split_manifest.json',{'counts':{k:len(v) for k,v in chosen.items()},
        'role_identity_sha256':{k:hashlib.sha256('\n'.join(sorted(v)).encode()).hexdigest() for k,v in role_keys.items()},
        'earlier_ranker_overlap':len(set.union(*role_keys.values())&reserved),'identity_sets_disjoint':True})
    catalog=pl.concat([pl.read_parquet(a.assets/'training_candidate_catalog.parquet').select('smiles','mass'),
        pl.read_parquet(a.assets/'coconut_catalog.parquet').select('smiles','mass')],how='vertical_relaxed').drop_nulls('mass').sort('mass')
    dev_panels=panels_for(catalog,[rows[i] for i in di]);confirm_panels=panels_for(catalog,[rows[i] for i in ci]);del catalog;gc.collect()
    encoder=DreamsEmbedding(a.checkpoint,'cuda:0');embeddings=encode_rows(encoder,rows);del encoder;gc.collect();torch.cuda.empty_cache()
    history=[];checkpoints={};dev_results={};rng=np.random.default_rng(SEED)
    positive=target[ti].sum(0);pos_weight=np.clip((len(ti)-positive)/np.maximum(positive,1),1,20).astype(np.float32)
    for variant in plan['variants']:
        torch.manual_seed(SEED);model=SpectrumFingerprintTransformer(variant).cuda();optimizer=torch.optim.AdamW(model.parameters(),lr=5e-4,weight_decay=.01)
        criterion=torch.nn.BCEWithLogitsLoss(pos_weight=torch.from_numpy(pos_weight).cuda());best=-1.;stale=0
        for epoch in range(plan['epochs']):
            if time.monotonic()-started>1500:break
            model.train();losses=[]
            for start in range(0,len(ti),128):
                if start==0:order=rng.permutation(ti)
                take=order[start:start+128];optimizer.zero_grad(set_to_none=True)
                logits=model(torch.from_numpy(x[take]).cuda(),torch.from_numpy(embeddings[take]).cuda())
                loss=criterion(logits,torch.from_numpy(target[take]).cuda());loss.backward()
                torch.nn.utils.clip_grad_norm_(model.parameters(),1.);optimizer.step();losses.append(float(loss.detach()));del logits,loss
            probabilities=predict(model,x[di],embeddings[di]);rr=score(probabilities,dev_panels,[rows[i]['metric_key'] for i in di]);m=summarize(rr)
            item={'variant':variant,'epoch':epoch,'training_loss':float(np.mean(losses)),**m};history.append(item)
            write(a.out/'training_history.json',history);print(json.dumps(item),flush=True)
            if m['mrr25']>best:
                best=m['mrr25'];stale=0;path=a.out/(variant+'.pt');torch.save({k:v.detach().cpu() for k,v in model.state_dict().items()},path)
                checkpoints[variant]=path;dev_results[variant]=m
            else:stale+=1
            if stale>=plan['patience']:break
        del model,optimizer,criterion;gc.collect();torch.cuda.empty_cache()
    assert set(checkpoints)==set(plan['variants']),'All preregistered ablations must finish at least one epoch'
    selected_variant=max(plan['variants'],key=lambda v:(dev_results[v]['mrr25'],-plan['variants'].index(v)))
    frozen={'selected_variant':selected_variant,'development_results':dev_results,
        'confirmation_metrics_computed':False,'checkpoints':{v:{'file':p.name,'sha256':digest(p)} for v,p in checkpoints.items()}}
    write(a.out/'frozen_selection.json',frozen)
    confirmed={};rr_values={};metamorphic={};stress={}
    for variant in plan['variants']:
        model=SpectrumFingerprintTransformer(variant).cuda();model.load_state_dict(torch.load(checkpoints[variant],weights_only=True,map_location='cuda'));model.eval()
        probabilities=predict(model,x[ci],embeddings[ci]);rr=score(probabilities,confirm_panels,[rows[i]['metric_key'] for i in ci]);rr_values[variant]=rr;confirmed[variant]=summarize(rr)
        order=np.r_[0,np.random.default_rng(SEED).permutation(np.arange(1,x.shape[1]))]
        permuted=predict(model,x[ci[:8]][:,order],embeddings[ci[:8]])
        error=float(np.abs(permuted-probabilities[:8]).max());assert error<2e-4,'Peak permutation changed prediction'
        padded=np.concatenate([x[ci[:8]],np.zeros((min(8,len(ci)),7,2),np.float32)],axis=1)
        pad_error=float(np.abs(predict(model,padded,embeddings[ci[:8]])-probabilities[:8]).max());assert pad_error<2e-4
        metamorphic[variant]={'fragment_permutation_max_abs':error,'padding_max_abs':pad_error}
        del model;gc.collect();torch.cuda.empty_cache()
    comparisons={};bootstrap=np.random.default_rng(SEED).integers(confirm_n,size=(4000,confirm_n))
    for variant in ['raw','hybrid']:
        delta=rr_values[variant]-rr_values['dreams'];comparisons[variant]={'absolute_mrr_delta':float(delta.mean()),
            'paired_identity_bootstrap_delta95':np.quantile(delta[bootstrap].mean(1),[.025,.975]).tolist()}
    encoder=DreamsEmbedding(a.checkpoint,'cuda:0')
    for kind in plan['stress']:
        changed=stress_rows([rows[i] for i in ci],kind);sx=np.stack([preprocess(r) for r in changed]);se=encode_rows(encoder,changed);stress[kind]={}
        for variant in dict.fromkeys(['dreams',selected_variant]):
            model=SpectrumFingerprintTransformer(variant).cuda();model.load_state_dict(torch.load(checkpoints[variant],weights_only=True,map_location='cuda'))
            rr=score(predict(model,sx,se),confirm_panels,[rows[i]['metric_key'] for i in ci])
            stress[kind][variant]={'metrics':summarize(rr),'mrr_degradation_from_clean':float((rr-rr_values[variant]).mean())}
            del model;gc.collect();torch.cuda.empty_cache()
    del encoder;gc.collect();torch.cuda.empty_cache()
    pl.DataFrame({'metric_key':[rows[i]['metric_key'] for i in ci],**{v+'_rr':r for v,r in rr_values.items()}}).write_csv(a.out/'confirmation_per_identity.csv')
    report={'status':'passed_experiment','gpu_name':torch.cuda.get_device_name(0),'variants':confirmed,
        'selected_only_on_development':selected_variant,'comparisons_to_frozen_dreams_head':comparisons,
        'metamorphic_checks':metamorphic,'robustness':stress,'candidate_recall':float(np.mean([rows[i]['metric_key'] in p[0] for i,p in zip(ci,confirm_panels)])),
        'scope':'New identity-disjoint conditional-catalogue retrieval set. Pretrained corpus exposure not established. Not a competition leaderboard result.',
        'confirmation_used_for_selection':False,'pandas_imported':'pandas' in sys.modules,
        'training_identities':train_n,'development_identities':dev_n,'confirmation_identities':confirm_n,
        'seconds':time.monotonic()-started,'peak_cuda_allocated_bytes':int(torch.cuda.max_memory_allocated()),
        'cuda_allocated_at_exit':int(torch.cuda.memory_allocated()),'production_promoted':False,'official_submission':False}
    assert not report['pandas_imported'];write(a.out/'transformer_report.json',report);print(json.dumps(report,indent=2),flush=True)
if __name__=='__main__':main()
