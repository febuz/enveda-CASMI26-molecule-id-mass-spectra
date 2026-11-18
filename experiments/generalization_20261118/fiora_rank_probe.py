"""Frozen forward-spectrum reranking on two consumed development cohorts."""
from pathlib import Path
import argparse,collections,gc,hashlib,importlib.util,json,sys,time
assert importlib.util.find_spec('pandas') is None
import numpy as np
import polars as pl
import torch
from rdkit import Chem
from rdkit.Chem.MolStandardize import rdMolStandardize
from functools import lru_cache
from fiora_native import NativeFiora,cosine

TAUT=rdMolStandardize.TautomerEnumerator()
@lru_cache(maxsize=3000)
def key(s):
    mol=Chem.MolFromSmiles(s);assert mol is not None;Chem.RemoveStereochemistry(mol);return Chem.MolToInchiKey(TAUT.Canonicalize(mol))[:14]
def rr(order,target):return 1/(order.index(target)+1) if target in order[:25] else 0.
def stats(v):
    v=np.array(v);return {'mrr25':float(v.mean()),'top1':float((v==1).mean()),'molecules':len(v)}
def clean(row):
    mz=np.array(row['ms2_mzs'],float);v=np.array(row['ms2_normalized_intensities'],float)
    ok=np.isfinite(mz)&np.isfinite(v)&(mz>0)&(v>0)&(abs(mz-row['precursor_mz'])>1)&(mz<row['precursor_mz']+1)
    mz=mz[ok];v=v[ok];order=np.argsort(-v,kind='stable')[:128];return mz[order],v[order]
def ranked(base,scores,w,k):
    ids=np.flatnonzero(np.isfinite(scores));ranks=np.zeros(len(base));order=ids[np.argsort(-scores[ids],kind='stable')];ranks[order]=1/(10+np.arange(1,len(order)+1))
    fusion=(1-w)/(10+np.arange(1,len(base)+1))+w*ranks
    output=base[:k]+[base[i] for i in np.argsort(-fusion,kind='stable') if base[i] not in base[:k]]
    return output[:25]

def main():
    parser=argparse.ArgumentParser()
    for n in ['source','artifacts','external','expanded','consumed','out']:parser.add_argument('--'+n,type=Path,required=True)
    a=parser.parse_args();a.out.mkdir(exist_ok=True);start=time.monotonic();torch.set_num_threads(2)
    assert torch.cuda.is_available() and 'T4' in torch.cuda.get_device_name(0)
    engine=NativeFiora(a.source,a.artifacts);cache={};cache_rows=[];failures=[];records=[];selected=[];coverage=[]
    settings=[(k,w) for k in [0,1,3] for w in [.1,.25,.5]]
    cohort_inputs=[('external332',a.external/'external_measured_queries.parquet',a.expanded/'baseline_submission.csv',a.external/'external_labels.parquet'),
                   ('consumed128',a.consumed/'fresh_queries.parquet',a.consumed/'clean/baseline_submission.csv',a.consumed/'sealed_fresh_labels.parquet')]
    for cohort,queries,baseline,labels in cohort_inputs:
        q=pl.read_parquet(queries);base=dict(pl.read_csv(baseline).select('molecule_id','smiles').iter_rows())
        groups=q.partition_by('molecule_id',maintain_order=True)
        groups=[g for g in groups if all(r in ['[M+H]+','[M-H]-'] for r in g['adduct'])]
        groups=sorted(groups,key=lambda g:hashlib.sha256(('fiora20261118'+g['molecule_id'][0]).encode()).digest())[:24]
        assert len(groups)==24
        for g in groups:
            mid=g['molecule_id'][0];smiles=base[mid].split(';');keys=[key(s) for s in smiles];assert len(keys)==len(set(keys))
            spectra=g.to_dicts();scores=np.full(len(keys),np.nan)
            for index,s in enumerate(smiles[:20]):
                mol=None;similarities=[]
                try:
                    mol=engine.molecule(s,keys[index])
                    for row in spectra:
                        qm,qv=clean(row)
                        if not len(qm):continue
                        values=[]
                        for energy in [10,20,40]:
                            ck=(s,row['adduct'],energy)
                            if ck not in cache:
                                pm,pv=engine.predict(mol,keys[index],row['adduct'],energy);cache[ck]=(pm,pv)
                                cache_rows.append({'smiles':s,'adduct':row['adduct'],'native_HCD_CE':energy,'ms2_mzs':pm.tolist(),'ms2_normalized_intensities':pv.tolist()})
                            pm,pv=cache[ck];keep=(abs(pm-row['precursor_mz'])>1)&(pm<row['precursor_mz']+1)
                            values.append(cosine(qm,qv,pm[keep],pv[keep]) if keep.any() else 0.)
                        similarities.append(max(values))
                    if similarities:scores[index]=np.mean(similarities)
                except (ValueError,KeyError,AssertionError,RuntimeError) as e:
                    failures.append({'cohort':cohort,'molecule_id':mid,'candidate_rank':index+1,'error_type':type(e).__name__,'error':str(e)[:180]})
                finally:
                    del mol
            rng=np.random.default_rng(int(hashlib.sha256(mid.encode()).hexdigest()[:8],16));placebo=scores.copy();valid=np.flatnonzero(np.isfinite(scores));placebo[valid]=scores[rng.permutation(valid)]
            predictions={'baseline':keys}
            for k,w in settings:
                name=f'protect{k}_w{w}';predictions[name]=ranked(keys,scores,w,k);predictions[name+'_placebo']=ranked(keys,placebo,w,k)
            selected.append({'cohort':cohort,'molecule_id':mid,'predictions':predictions,'labels':str(labels)})
            coverage.append({'cohort':cohort,'molecule_id':mid,'available_candidates':int(np.isfinite(scores).sum())})
            if len(selected)%8==0:print(json.dumps({'processed_queries':len(selected),'simulated_structure_conditions':len(cache),'seconds':time.monotonic()-start}),flush=True)
            gc.collect()
    # All predictions have been frozen before reading either already-consumed label table.
    for cohort in ['external332','consumed128']:
        items=[r for r in selected if r['cohort']==cohort];labels=pl.read_parquet(items[0]['labels']);truth=dict(labels.select('molecule_id','truth_key').iter_rows())
        for row in items:
            record={'cohort':cohort,'molecule_id':row['molecule_id']}
            for name,pred in row['predictions'].items():record[name]=rr(pred,truth[row['molecule_id']])
            records.append(record)
    per=pl.DataFrame(records);per.write_csv(a.out/'forward_rerank_per_identity.csv');result={}
    for cohort in ['external332','consumed128']:
        f=per.filter(pl.col('cohort')==cohort);baseline=f['baseline'].to_numpy();result[cohort]={}
        for name in f.columns[2:]:
            v=f[name].to_numpy();delta=v-baseline;rng=np.random.default_rng(20261118);boot=delta[rng.integers(0,len(delta),(4000,len(delta)))].mean(1)
            result[cohort][name]={**stats(v),'delta_vs_baseline':float(delta.mean()),'exploratory_ci95':np.quantile(boot,[.025,.975]).tolist()}
    pl.DataFrame(cache_rows).write_parquet(a.out/'structure_only_forward_cache.parquet',compression='zstd')
    report={'status':'completed_development_forward_reranking','cohorts':result,'coverage':coverage,'failures':failures,
        'simulation_conditions':len(cache),'selection':'24 input-supported identities per consumed cohort, fixed SHA order;20 original top candidates;3 native CE values;9 fixed fusion variants and9 placebos',
        'new_locked_inputs_mounted':False,'fresh_generalization_claim':False,'fitting':False,'pandas_imported':'pandas' in sys.modules,
        'score_rule':'Mean over observed spectra of maximum precursor-removed square-root cosine across3 native CE values',
        'cache_scope':'Structure/adduct/native-CE -> simulated peaks only. Inference cache; must not be used as reverse-encoder training until all held-out identities/scaffolds are excluded.',
        'energy_units':'Model-native HCD CE, no arbitrary NCE/eV conversion','foundation_training_overlap':'Unknown beyond open MSnLib source provenance',
        'seconds':time.monotonic()-start,'production_promoted':False,'colab_tested':False}
    assert not report['pandas_imported'];(a.out/'fiora_rerank_report.json').write_text(json.dumps(report,indent=2,allow_nan=False));print(json.dumps({k:v for k,v in report.items() if k not in ['coverage','failures','cohorts']},indent=2),flush=True)
    del engine;gc.collect();torch.cuda.empty_cache()

if __name__=='__main__':main()
