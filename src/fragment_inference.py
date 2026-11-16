"""Frozen fragment-ranker competition inference. No fitting or test-label use."""
from pathlib import Path
import argparse,hashlib,json,time,sys
import numpy as np,pandas as pd,lightgbm as lgb
from rdkit import Chem
from rdkit.Chem.MolStandardize import rdMolStandardize
from pipeline import predict,query_frame,pair_features,rrf,identity,FEATURES
from fragment_features import NAMES,score,sample_checks

MODEL_SHA='e82e37753b61d1fc5a9ac1da665a25eac44fb7a97449e93ec30d9f0659a3c5ff'
SELECTION_SHA='d1014a5465040bcc66b7d5a485599e9c5eee5032300446b68d06234213c48d9b'
OUTPUT_FORMAT_VERSION=2

def metric_key_uncached(smiles):
 """Official algorithm with an independent enumerator and no application cache."""
 mol=Chem.MolFromSmiles(smiles)
 if mol is None:return None
 Chem.RemoveStereochemistry(mol)
 mol=rdMolStandardize.TautomerEnumerator().Canonicalize(mol)
 return Chem.MolToInchiKey(mol)[:14]

def digest(path):return hashlib.file_digest(Path(path).open('rb'),'sha256').hexdigest()

def run(test,assets,model_dir,out,budget_seconds=28800):
 start=time.monotonic();assets=Path(assets);model_dir=Path(model_dir);out=Path(out);out.mkdir(parents=True,exist_ok=True)
 selection_path=model_dir/'frozen_selection.json';model_path=model_dir/'experimental_ranker.txt'
 assert digest(selection_path)==SELECTION_SHA,'Frozen selection changed'
 selection=json.loads(selection_path.read_text());assert digest(model_path)==MODEL_SHA==selection['model_sha256']
 assert selection['features']==FEATURES+NAMES and selection['chosen']['family']=='fragment_ranker'
 weight=float(selection['chosen']['ranker_weight']);assert weight==.75
 model=lgb.Booster(model_file=str(model_path));assert model.feature_name()==FEATURES+NAMES
 manifest=json.loads((assets/'manifest.json').read_text());assert manifest['version']==4
 for name in ['references.parquet','reference_spectra.npz','training_candidate_catalog.parquet','coconut_catalog.parquet']:
  assert digest(assets/name)==manifest['files'][name]['sha256'],'Asset changed: '+name
 checks=sample_checks()
 baseline,records=predict(test,assets,out/'analogue_diagnostics',collect_pair_features=True,budget_seconds=budget_seconds)
 q=query_frame(test);predictions=[];query_audit=[];frames=[];roundtrip_cases=[];fresh_checks=0
 for n,(mid,g) in enumerate(q.groupby('molecule_id',sort=True),1):
  if time.monotonic()-start>budget_seconds:raise TimeoutError('Fragment inference exceeded time budget')
  rec=records[mid];mass=float(g.query_mass.iloc[0]);spectra=g.to_dict('records')
  base=pair_features(rec,mass);extra=np.vstack([score(r['smiles'],spectra) for r in rec]);X=np.c_[base,extra].astype(np.float32)
  ranking=(1-weight)*rrf(base[:,0])+weight*rrf(model.predict(X,num_threads=2))
  order=np.argsort(-ranking,kind='stable')[:25];guesses=[rec[i].get('output_smiles',rec[i]['smiles']) for i in order]
  keys=[metric_key_uncached(s) for s in guesses];expected=[rec[i]['key'] for i in order]
  assert keys==expected and None not in keys and len(keys)==len(set(keys)) and 1<=len(keys)<=25
  fresh_checks+=len(keys)
  for i in order:
   feature_key=(identity(rec[i]['smiles']) or (None,None))[0]
   if feature_key!=rec[i]['key'] and len(roundtrip_cases)<20:
    roundtrip_cases.append({'molecule_id':mid,'source_smiles':rec[i].get('output_smiles'),
     'feature_smiles':rec[i]['smiles'],'intended_key':rec[i]['key'],'reserialized_key':feature_key})
  predictions.append({'molecule_id':mid,'smiles':';'.join(guesses)})
  query_audit.append({'molecule_id':mid,'candidates':len(rec),'spectra':len(g),'query_neutral_mass':mass})
  frame=pd.DataFrame(X,columns=FEATURES+NAMES);frame['molecule_id']=mid;frame['candidate_key']=[r['key'] for r in rec]
  frame['fusion_score']=ranking;frames.append(frame)
  if n%50==0:print(json.dumps({'fragment_molecules_done':n,'seconds':time.monotonic()-start}),flush=True)
 result=pd.DataFrame(predictions)
 assert list(result.columns)==['molecule_id','smiles'] and result.molecule_id.is_unique
 assert set(result.molecule_id)==set(test.molecule_id) and not result.isna().any().any()
 tmp=out/'submission.pending.csv';result.to_csv(tmp,index=False)
 reloaded=pd.read_csv(tmp);assert reloaded.equals(result);tmp.replace(out/'submission.csv')
 pd.concat(frames,ignore_index=True).to_parquet(out/'inference_features.parquet',index=False)
 report={'version':f'2026-11-15.fragment.submission.v{OUTPUT_FORMAT_VERSION}','status':'passed','platform':'kaggle_cpu',
  'molecules':len(result),'spectra':len(test),'seconds':time.monotonic()-start,
  'submission_sha256':digest(out/'submission.csv'),'ranker_sha256':MODEL_SHA,'selection_sha256':SELECTION_SHA,
  'feature_order':FEATURES+NAMES,'weights':{'analogue':1-weight,'fragment_ranker':weight},
  'sample_checks':checks,'all_ids_once':True,'all_smiles_valid':True,'metric_unique_candidates':True,
  'output_format_version':OUTPUT_FORMAT_VERSION,'uncached_official_metric_checks':fresh_checks,
  'serialization_roundtrip_cases':roundtrip_cases,'learned_weights_changed':False,
  'internet_required':False,'gpu_used':False,'training_performed':False,'colab_tested':False,
  'validation_evidence':'New 120-identity audit MRR@25 0.609316; targets retained in catalog. Not an official score.',
  'official_submission_score':None,'gold_probability':None,'queries':query_audit}
 (out/'submission_audit.json').write_text(json.dumps(report,indent=2));print(json.dumps({k:v for k,v in report.items() if k!='queries'},indent=2),flush=True)
 return result,report

def main():
 p=argparse.ArgumentParser();p.add_argument('--test',type=Path,required=True);p.add_argument('--assets',type=Path,required=True)
 p.add_argument('--model-dir',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
 run(pd.read_parquet(a.test),a.assets,a.model_dir,a.out)

if __name__=='__main__':main()
