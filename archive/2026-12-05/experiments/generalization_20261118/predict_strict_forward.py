"""Frozen primary forward-mixture inference; no access to target labels."""
from pathlib import Path
import argparse,gc,hashlib,importlib.util,json,sys,time
assert importlib.util.find_spec('pandas') is None
import numpy as np
import polars as pl
import torch
from fiora_native import NativeFiora
from replay_forward_gates import clean,cosine_count,ranked,gate_weight

def digest(p):return hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
def main():
    p=argparse.ArgumentParser()
    for n in ['source','artifacts','split','baseline','cache','selection','out']:p.add_argument('--'+n,type=Path,required=True)
    a=p.parse_args();a.out.mkdir(exist_ok=True);start=time.monotonic();cfg=json.loads(a.selection.read_text());assert cfg['primary_method']=='FIORA_quality40'
    assert torch.cuda.is_available() and 'T4' in torch.cuda.get_device_name(0)
    torch.set_num_threads(2);engine=NativeFiora(a.source,a.artifacts)
    queries=pl.read_parquet(a.split/'strict_queries.parquet');baseline=dict(pl.read_csv(a.baseline/'baseline_submission.csv').select('molecule_id','smiles').iter_rows())
    cache={};hits=misses=0
    for r in pl.read_parquet(a.cache/'structure_only_forward_cache.parquet').iter_rows(named=True):cache[(r['smiles'],r['adduct'],r['native_HCD_CE'])]=(np.array(r['ms2_mzs']),np.array(r['ms2_normalized_intensities']))
    predictions=[];details=[];failures=[];supported=high=0
    for group in sorted(queries.partition_by('molecule_id',maintain_order=True),key=lambda g:g['molecule_id'][0]):
        mid=group['molecule_id'][0];strings=baseline[mid].split(';');scores=np.full(len(strings),np.nan);counts=np.zeros(len(strings));weight=0.
        if all(v in ['[M+H]+','[M-H]-'] for v in group['adduct']):
            supported+=1;spectra=group.to_dicts()
            for i,s in enumerate(strings[:cfg['candidate_cap']]):
                mol=None
                try:
                    mol=engine.molecule(s,str(i));values=[];matches=[]
                    for row in spectra:
                        qm,qv=clean(row)
                        if not len(qm):continue
                        local=[]
                        for energy in cfg['native_CE']:
                            ck=(s,row['adduct'],energy)
                            if ck not in cache:cache[ck]=engine.predict(mol,str(i),row['adduct'],energy);misses+=1
                            else:hits+=1
                            pm,pv=cache[ck];keep=(abs(pm-row['precursor_mz'])>1)&(pm<row['precursor_mz']+1)
                            local.append(cosine_count(qm,qv,pm[keep],pv[keep]) if keep.any() else (0.,0))
                        best=max(range(len(local)),key=lambda j:local[j][0]);values.append(local[best][0]);matches.append(local[best][1])
                    if values:scores[i]=np.mean(values);counts[i]=min(matches)
                except (ValueError,KeyError,AssertionError,RuntimeError) as e:
                    failures.append({'molecule_id':mid,'candidate_rank':i+1,'error_type':type(e).__name__,'error':str(e)[:180]})
                finally:del mol
            weight=gate_weight(scores,counts,cfg['gate']);high+=int(weight==cfg['high_weight'])
            chosen=ranked(strings,scores,weight,cfg['protect_prefix'])
        else:chosen=strings
        assert len(chosen)==len(strings) and set(chosen)==set(strings)
        predictions.append({'molecule_id':mid,'smiles':';'.join(chosen)});details.append({'molecule_id':mid,'weight':weight,'available_candidates':int(np.isfinite(scores).sum())})
        if len(predictions)%16==0:print(json.dumps({'molecules':len(predictions),'new_simulations':misses,'seconds':time.monotonic()-start}),flush=True)
        gc.collect()
    assert len(predictions)==256 and len({r['molecule_id'] for r in predictions})==256
    pl.DataFrame(predictions).sort('molecule_id').write_csv(a.out/'selected_submission.csv')
    (a.out/'frozen_forward_selection.json').write_text(a.selection.read_text())
    report={'status':'completed_blind_strict_forward','molecules':len(predictions),'supported_queries':supported,'high_weight_queries':high,
        'candidate_failures':failures,'details':details,'cache_hits':hits,'new_simulations':misses,'labels_opened':False,
        'selection_sha256':digest(a.selection),'baseline_sha256':digest(a.baseline/'baseline_submission.csv'),'queries_sha256':digest(a.split/'strict_queries.parquet'),
        'prediction_sha256':digest(a.out/'selected_submission.csv'),'pandas_imported':'pandas' in sys.modules,
        'gpu':torch.cuda.get_device_name(0),'seconds':time.monotonic()-start,'peak_gpu_allocated_bytes':torch.cuda.max_memory_allocated(),
        'unsupported_adduct_policy':'Unchanged baseline; defined model routing, not a fabricated neural prediction','production_promoted':False,'colab_tested':False}
    assert not report['pandas_imported'];(a.out/'strict_forward_report.json').write_text(json.dumps(report,indent=2,allow_nan=False));print(json.dumps({k:v for k,v in report.items() if k not in ['details','candidate_failures']},indent=2),flush=True)
    del engine;gc.collect();torch.cuda.empty_cache()
if __name__=='__main__':main()
