"""One frozen external evaluation, using anonymous queries and separate labels."""
from pathlib import Path
import argparse,json,hashlib,time
import numpy as np,pandas as pd
from fragment_inference import run
from pipeline import identity

def metric_rows(predictions,labels):
 guesses=predictions.set_index('molecule_id').smiles
 rows=[]
 for r in labels.itertuples():
  keys=[identity(s)[0] for s in guesses[r.molecule_id].split(';')]
  rank=keys.index(r.truth_key)+1 if r.truth_key in keys else None
  rows.append({'molecule_id':r.molecule_id,'rr':1/rank if rank else 0.,'rank':rank})
 return pd.DataFrame(rows)

def summarize(values):
 v=np.asarray(values);return {'mrr25':float(v.mean()),'top1':float((v==1).mean()),
  **{f'top{k}':float((v>=1/k).mean()) for k in [5,10,25]},'molecules':len(v)}

def main():
 p=argparse.ArgumentParser();p.add_argument('--benchmark',type=Path,required=True);p.add_argument('--assets',type=Path,required=True)
 p.add_argument('--model',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 start=time.monotonic();source=json.loads((a.benchmark/'benchmark_report.json').read_text())
 assert source['canonical_training_overlap']==0 and source['input_ids_anonymized'] and source['answer_metadata_removed_from_inputs']
 queries=pd.read_parquet(a.benchmark/'external_measured_queries.parquet')
 # Adapt semantically identical polarity names to the source library's spelling.
 ref_modes=pd.read_parquet(a.assets/'references.parquet',columns=['ionization_mode']).ionization_mode.unique()
 modes={str(x).casefold():x for x in ref_modes};assert {'positive','negative'}<=set(modes)
 queries['ionization_mode']=queries.ionization_mode.str.casefold().map(modes)
 assert not queries.ionization_mode.isna().any()
 source_hash=hashlib.file_digest((a.benchmark/'external_measured_queries.parquet').open('rb'),'sha256').hexdigest()
 assert source_hash==source['queries_sha256']
 predictions,audit=run(queries,a.assets,a.model,a.out/'inference')
 # Ground truth is opened only after inference has completed with the frozen model.
 labels=pd.read_parquet(a.benchmark/'external_labels.parquet')
 assert set(labels.molecule_id)==set(predictions.molecule_id)
 baseline=pd.read_csv(a.out/'inference/analogue_diagnostics/submission.csv')
 selected=metric_rows(predictions,labels);base=metric_rows(baseline,labels)
 table=selected.rename(columns={'rr':'selected_rr','rank':'selected_rank'}).merge(base.rename(columns={'rr':'baseline_rr','rank':'baseline_rank'}),on='molecule_id',validate='one_to_one')
 features=pd.read_parquet(a.out/'inference/inference_features.parquet',columns=['molecule_id','candidate_key'])
 truth=dict(zip(labels.molecule_id,labels.truth_key));coverage=features.groupby('molecule_id').candidate_key.apply(lambda s:truth[s.name] in set(s))
 table['candidate_recall']=table.molecule_id.map(coverage);table.to_csv(a.out/'per_molecule.csv',index=False)
 rng=np.random.default_rng(20261115);delta=(table.selected_rr-table.baseline_rr).to_numpy()
 boot=delta[rng.integers(0,len(delta),size=(4000,len(delta)))].mean(1)
 report={'status':'passed','protocol':'frozen_external_massbank_v2','source_queries_sha256':source_hash,
  'metrics':{'baseline':summarize(table.baseline_rr),'selected':summarize(table.selected_rr)},
  'candidate_recall':float(table.candidate_recall.mean()),'mrr_absolute_delta':float(delta.mean()),
  'paired_identity_bootstrap_delta95':np.quantile(boot,[.025,.975]).tolist(),
  'training_identity_overlap':0,'test_labels_used_in_inference':False,'model_tuned_on_external_data':False,
  'scope':'Measured MS/MS only; no simulated MS1 is scored as MS/MS. Closed existing candidate catalog, no injected correct targets.',
  'platform':'kaggle_cpu','seconds':time.monotonic()-start,'official_lb_score':None,'gold_probability':None}
 (a.out/'external_evaluation.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2),flush=True)

if __name__=='__main__':main()
