"""Post-mortem on the TWO CONSUMED panels. New128 holdout is not an input."""
from pathlib import Path
import argparse,gc,hashlib,importlib.util,json,sys,time
assert importlib.util.find_spec('pandas') is None
import numpy as np
import polars as pl
import lightgbm as lgb
from rdkit import Chem
from rdkit.Chem.MolStandardize import rdMolStandardize
from functools import lru_cache

TAUT=rdMolStandardize.TautomerEnumerator()
@lru_cache(maxsize=30000)
def key(s):
    mol=Chem.MolFromSmiles(s);assert mol is not None;Chem.RemoveStereochemistry(mol)
    return Chem.MolToInchiKey(TAUT.Canonicalize(mol))[:14]

def rr(order,target):return 1/(order.index(target)+1) if target in order[:25] else 0.
def rrf(v):
    result=np.zeros(len(v));order=np.argsort(-np.asarray(v),kind='stable');result[order]=1/(10+np.arange(1,len(order)+1));return result
def metric(v):
    x=np.array(v);return {'mrr25':float(x.mean()),'top1':float((x==1).mean()),'top25':float((x>0).mean()),'molecules':len(x)}
def merge(base,extra,k):
    seen=set();out=[]
    for value in base[:k]+extra+base[k:]:
        if value not in seen:seen.add(value);out.append(value)
        if len(out)==25:break
    return out

def main():
    p=argparse.ArgumentParser()
    for name in ['selection','expanded','benchmark','consumed','scores','out']:p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args();a.out.mkdir(exist_ok=True);started=time.monotonic()
    selection=json.loads((a.selection/'frozen_selection.json').read_text());features=selection['features']
    full=lgb.Booster(model_file=str(a.selection/'neural_ranker.txt'))
    folds=[lgb.Booster(model_file=str(next((a.selection/('fold_'+str(i))).glob('part-*')))) for i in range(3)]
    saved_oof=pl.read_parquet(a.selection/'development_oof.parquet');oof_lookup={(m,k):float(v) for m,k,v in saved_oof.select('molecule_id','candidate_key','meta_oof_score').iter_rows()}
    spectral=[c for c in features if c in ['analog','library','frozen_fusion_score'] or c.startswith(('cut_','loss_','mist_','formula_'))]
    diagnostics={};per_identity=[];parity=0.
    cohorts=[('external332',a.expanded/'candidate_panels',a.benchmark/'external_labels.parquet',a.expanded/'baseline_submission.csv','development'),
             ('consumed128',a.consumed/'clean/candidate_panels',a.consumed/'sealed_fresh_labels.parquet',a.consumed/'clean/baseline_submission.csv','confirmation')]
    for cohort,panels,labelfile,basefile,role in cohorts:
        truth=dict(pl.read_parquet(labelfile).select('molecule_id','truth_key').iter_rows())
        base={m:[key(s) for s in v.split(';')] for m,v in pl.read_csv(basefile).select('molecule_id','smiles').iter_rows()}
        outcomes={name:[] for name in ['baseline','meta','spectral_shuffle','spectral_zero']};outcomes.update({f'protect{k}_w{w}':[] for k in [1,3,5] for w in [.1,.25]})
        pos={c:[] for c in features};top={c:[] for c in features};counts=[];missing=0;recall=0;availability=[]
        for path in sorted(panels.glob('*.parquet')):
            g=pl.read_parquet(path);mid=path.stem;s=pl.read_parquet(a.scores/role/'candidate_scores'/path.name)
            assert g['candidate_key'].equals(s['candidate_key']);new=[c for c in s.columns if c not in g.columns]
            g=g.join(s.select('candidate_key',*new),on='candidate_key',how='left',maintain_order='left')
            missing+=sum(c not in g.columns for c in features);assert not any(c not in g.columns for c in features)
            g=g.with_columns(*[pl.col(c).cast(pl.Float32).fill_nan(0).fill_null(0).cast(pl.Float64) for c in features])
            x=g.select(features).to_numpy();keys=g['candidate_key'].to_list();target=truth[mid]
            model=folds[int(hashlib.sha256(target.encode()).hexdigest()[:8],16)%3] if cohort=='external332' else full
            pred=model.predict(x,num_threads=2)
            if cohort=='external332':
                expected=np.array([oof_lookup[(mid,k)] for k in keys]);parity=max(parity,float(np.max(abs(pred-expected))))
            scores={'meta':pred};rng=np.random.default_rng(int(hashlib.sha256(mid.encode()).hexdigest()[:8],16));shuffled=x.copy();zero=x.copy();perm=rng.permutation(len(x))
            for c in spectral:
                i=features.index(c);shuffled[:,i]=x[perm,i];zero[:,i]=0
            scores['spectral_shuffle']=model.predict(shuffled,num_threads=2);scores['spectral_zero']=model.predict(zero,num_threads=2)
            base_rr=rr(base[mid],target);outcomes['baseline'].append(base_rr)
            item={'cohort':cohort,'molecule_id':mid,'baseline_rr':base_rr}
            for name,value in scores.items():
                order=np.argsort(-value,kind='stable');guesses=[keys[i] for i in order[:25]];value_rr=rr(guesses,target);outcomes[name].append(value_rr);item[name+'_rr']=value_rr
            base_scores=np.zeros(len(keys));lookup={k:i for i,k in enumerate(keys)}
            for rank,k in enumerate(base[mid],1):
                if k in lookup:base_scores[lookup[k]]=1/(10+rank)
            for k in [1,3,5]:
                for w in [.1,.25]:
                    fused=(1-w)*base_scores+w*rrf(pred);order=np.argsort(-fused,kind='stable');guesses=merge(base[mid],[keys[i] for i in order],k)
                    value_rr=rr(guesses,target)
                    if target in base[mid][:k]:assert value_rr==base_rr
                    name=f'protect{k}_w{w}';outcomes[name].append(value_rr);item[name+'_rr']=value_rr
            per_identity.append(item);counts.append(len(keys));topidx=lookup.get(base[mid][0])
            if topidx is not None:
                for i,c in enumerate(features):top[c].append(float(x[topidx,i]))
            if target in lookup:
                recall+=1;idx=lookup[target];availability.append(float(g['mist_available'][idx]))
                for i,c in enumerate(features):pos[c].append(float(x[idx,i]))
            del g,s,x,shuffled,zero;gc.collect()
        b=np.array(outcomes['baseline']);summary={}
        for name,v in outcomes.items():
            v=np.array(v);delta=v-b;rng=np.random.default_rng(20261118);samples=delta[rng.integers(0,len(v),(4000,len(v)))].mean(1)
            summary[name]={**metric(v),'delta_vs_baseline':float(delta.mean()),'diagnostic_ci95':np.quantile(samples,[.025,.975]).tolist()}
        def stats(values):return {c:{'mean':float(np.mean(v)),'q10_q50_q90':np.quantile(v,[.1,.5,.9]).tolist()} for c,v in values.items() if v}
        diagnostics[cohort]={'metrics':summary,'candidate_recall':recall/len(truth),'candidates_q10_q50_q90':np.quantile(counts,[.1,.5,.9]).tolist(),
            'truth_mist_available_fraction':float(np.mean(availability)),'positive_feature_stats':stats(pos),'baseline_top1_feature_stats':stats(top),'missing_feature_columns':missing}
    assert parity<1e-7
    pl.DataFrame(per_identity).write_csv(a.out/'consumed_diagnostic_per_identity.csv')
    importance=full.feature_importance(importance_type='gain');importance=importance/max(importance.sum(),1e-12)
    report={'status':'completed_two_consumed_cohort_audit','cohorts':diagnostics,'oof_prediction_parity_max_error':parity,
        'gain_importance':dict(sorted(zip(features,importance.tolist()),key=lambda p:-p[1])),
        'controls':'Shuffle all spectrum-dependent features together within each candidate query; keep chemical descriptors fixed. Zero control separately.',
        'scope':'Post-mortem/exploratory development ONLY. Both332 and prior128 have been observed. No new confirmation or promotion.',
        'new_locked128_mounted':False,'fitting':False,'pandas_imported':'pandas' in sys.modules,'seconds':time.monotonic()-started}
    (a.out/'generalization_audit_report.json').write_text(json.dumps(report,indent=2,allow_nan=False));print(json.dumps({k:v for k,v in report.items() if k!='cohorts'},indent=2),flush=True)

if __name__=='__main__':main()
