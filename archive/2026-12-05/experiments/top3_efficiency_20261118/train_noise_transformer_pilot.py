"""Fixed-budget paired transformer pilot: real vs real+noise, never open test."""
from pathlib import Path
import argparse,gc,hashlib,importlib.util,json,sys,time
assert importlib.util.find_spec('pandas') is None
import numpy as np
import polars as pl
import torch
from torch import nn
from rdkit import Chem,DataStructs
from rdkit.Chem import rdFingerprintGenerator


def main():
    p=argparse.ArgumentParser();p.add_argument('--data',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(exist_ok=True);started=time.monotonic()
    assert torch.cuda.is_available() and 'T4' in torch.cuda.get_device_name(0)
    torch.set_num_threads(2);torch.backends.cuda.matmul.allow_tf32=False
    train=pl.read_parquet(a.data/'train_spectra.parquet').sort(['parent_source_row','augmentation'])
    dev=pl.read_parquet(a.data/'development_spectra.parquet').sort('parent_source_row')
    assert set(train['metric_key']).isdisjoint(dev['metric_key'])
    gen=rdFingerprintGenerator.GetMorganGenerator(radius=2,fpSize=2048,includeChirality=False);targets={}
    def encode(frame):
        x=np.zeros((len(frame),60,13),np.float32);mask=np.ones((len(frame),60),bool);y=[]
        for rownum,row in enumerate(frame.iter_rows(named=True)):
            mz=np.asarray(row['ms2_mzs']);inten=np.asarray(row['ms2_normalized_intensities']);pick=np.argsort(-inten,kind='stable')[:60];mz=mz[pick];v=inten[pick];prec=float(row['precursor_mz']);polarity=1 if row['adduct'].endswith('+') else -1
            vals=[mz/2000,mz/prec,(prec-mz)/2000,np.sqrt(v),np.log1p(1000*v)/np.log(1001),np.full_like(mz,prec/2000),np.full_like(mz,polarity)]
            for scale in [1,10,100]:vals.extend([np.sin(mz/scale),np.cos(mz/scale)])
            x[rownum,:len(mz)]=np.stack(vals,axis=-1);mask[rownum,:len(mz)]=False
            key=row['metric_key']
            if key not in targets:
                mol=Chem.MolFromSmiles(row['normalized_smiles']);assert mol is not None
                bits=np.zeros(2048,np.uint8);DataStructs.ConvertToNumpyArray(gen.GetFingerprint(mol),bits);targets[key]=bits.astype(np.float32)
            y.append(targets[key])
        return torch.from_numpy(x).cuda(),torch.from_numpy(mask).cuda(),torch.from_numpy(np.stack(y)).cuda()
    tx,tm,ty=encode(train);vx,vm,vy=encode(dev);parents=[]
    for f in train.with_row_index('i').partition_by('parent_source_row',maintain_order=True):
        ids=f['i'].to_numpy();real=f.filter(pl.col('augmentation')=='real')['i'].item();parents.append((int(real),ids))
    unique_y=torch.stack([ty[r] for r,_ in parents]);freq=unique_y.mean(0).clamp(.001,.999);bias=torch.logit(freq)
    class Encoder(nn.Module):
        def __init__(self):
            super().__init__();self.embed=nn.Linear(13,96)
            layer=nn.TransformerEncoderLayer(d_model=96,nhead=4,dim_feedforward=192,dropout=.1,batch_first=True,norm_first=True)
            self.encoder=nn.TransformerEncoder(layer,2,enable_nested_tensor=False);self.head=nn.Linear(96,2048)
            with torch.no_grad():self.head.bias.copy_(bias.cpu())
        def forward(self,x,mask):
            h=self.encoder(self.embed(x),src_key_padding_mask=mask)
            keep=(~mask).unsqueeze(-1);pooled=(h*keep).sum(1)/keep.sum(1).clamp_min(1)
            return self.head(pooled)
    prior=freq[None,:].expand_as(vy);prior_rmse=torch.sqrt(((prior-vy)**2).mean(1)).cpu().numpy();outcomes={};records=[]
    for seed in [202611181,202611182,202611183]:
        for arm in ['real_only','real_plus_noise']:
            torch.manual_seed(seed);torch.cuda.manual_seed_all(seed);model=Encoder().cuda();optim=torch.optim.AdamW(model.parameters(),lr=3e-4,weight_decay=.01)
            choose=np.random.default_rng(seed);noise=np.random.default_rng(seed+100);torch.cuda.reset_peak_memory_stats();t=time.monotonic()
            model.train()
            for step in range(256):
                parent_ids=choose.integers(0,len(parents),32)
                rows=[parents[i][0] if arm=='real_only' else int(noise.choice(parents[i][1])) for i in parent_ids]
                optim.zero_grad(set_to_none=True);logits=model(tx[rows],tm[rows]);loss=nn.functional.binary_cross_entropy_with_logits(logits,ty[rows]);assert torch.isfinite(loss)
                loss.backward();nn.utils.clip_grad_norm_(model.parameters(),1.);optim.step()
            model.eval()
            with torch.inference_mode():prob=torch.sigmoid(model(vx,vm));assert torch.isfinite(prob).all();per_rmse=torch.sqrt(((prob-vy)**2).mean(1)).cpu().numpy();bce=nn.functional.binary_cross_entropy(prob,vy).item()
            outcomes[(arm,seed)]=per_rmse
            row={'arm':arm,'seed':seed,'steps':256,'batch':32,'sampled_examples':8192,'development_fingerprint_rmse':float(per_rmse.mean()),'development_fingerprint_bce':bce,
                 'seconds':time.monotonic()-t,'peak_gpu_allocated_bytes':torch.cuda.max_memory_allocated()}
            records.append(row);torch.save({'state_dict':model.state_dict(),'seed':seed,'arm':arm,'input_dim':13,'hidden':96,'layers':2,'fp_bits':2048},a.out/(arm+'_'+str(seed)+'.pt'))
            print(json.dumps(row),flush=True);del model,optim,prob,loss,logits;gc.collect();torch.cuda.empty_cache()
    baseline=np.mean([outcomes[('real_only',s)] for s in [202611181,202611182,202611183]],axis=0)
    augmented=np.mean([outcomes[('real_plus_noise',s)] for s in [202611181,202611182,202611183]],axis=0);delta=augmented-baseline
    rng=np.random.default_rng(20261118);bootstrap=np.mean(delta[rng.integers(0,len(delta),(4000,len(delta)))],axis=1)
    pl.DataFrame({'metric_key':dev['metric_key'],'real_only_seedmean_rmse':baseline,'augmented_seedmean_rmse':augmented,'class_prior_rmse':prior_rmse}).write_csv(a.out/'development_per_identity.csv')
    report={'status':'completed_paired_noise_transformer_pilot','gpu':torch.cuda.get_device_name(0),'trained_models':len(records),'training_identities':len(parents),'development_identities':len(dev),
        'records':records,'class_prior_rmse':float(prior_rmse.mean()),'real_only_mean_rmse':float(baseline.mean()),'real_plus_noise_mean_rmse':float(augmented.mean()),
        'rmse_delta_augmented_minus_real':float(delta.mean()),'rmse_delta_identity_bootstrap_ci95':np.quantile(bootstrap,[.025,.975]).tolist(),
        'equal_gradient_updates_and_parent_sampling':True,'locked_test_opened':False,'mrr_or_structure_identification_accuracy_measured':False,
        'metric_scope':'Auxiliary2048-bit fingerprint prediction on real measured development spectra; not CASMI MRR, not official RMSE.',
        'target_representation':'Morgan radius2/2048/no chirality of stored normalized training SMILES; not the metric tautomer identity itself',
        'foundation_models_used':False,'pandas_imported':'pandas' in sys.modules,'colab_tested':False,'production_promoted':False,'seconds':time.monotonic()-started}
    assert not report['pandas_imported'];(a.out/'noise_transformer_report.json').write_text(json.dumps(report,indent=2,allow_nan=False));print(json.dumps(report),flush=True)


if __name__=='__main__':main()
