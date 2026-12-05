"""Freeze new audit identities, then build label-independent candidate features.

Run from this repository; CLI paths make it portable to Colab/Kaggle/Linux.
No weights are fitted here and no audit ranking metric is inspected here.
"""
from pathlib import Path
import argparse,sys,json,time,hashlib,gc
import numpy as np,pandas as pd,pyarrow.parquet as pq
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from pipeline import identity,heavy_formula,read_selected,predict,pair_features,FEATURES,query_frame
from fragment_features import NAMES,score,sample_checks

def main():
 p=argparse.ArgumentParser();p.add_argument('--train',required=True,type=Path);p.add_argument('--assets',required=True,type=Path)
 p.add_argument('--out',required=True,type=Path);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 start=time.monotonic();old=pd.read_parquet(a.assets/'validation_manifest.parquet');old['split']='dev'
 old_keys=set(old.truth_key);cols=['ingest_lib','normalized_smiles','inchikey14','molecular_formula','ionization_mode','adduct','precursor_mz']
 meta=pq.read_table(a.train,columns=cols).to_pandas();meta['row_id']=np.arange(len(meta));rng=np.random.default_rng(20261115)
 allowed=['[M+H]+','[M-H]-','[M+Na]+','[M+NH4]+','[M+K]+','[M+CH2O2-H]-','[M+Cl]-']
 npraw=set(meta.loc[meta.ingest_lib=='enveda-np-examples','inchikey14']);parts=[];used=set(old_keys)
 for lib,cohort in [('enveda-np-examples','np'),('enveda-180','synthetic')]:
  pool=meta[(meta.ingest_lib==lib)&meta.adduct.isin(allowed)]
  if cohort=='synthetic':pool=pool[~pool.inchikey14.isin(npraw)]
  first=pool.drop_duplicates('inchikey14').sort_values('inchikey14');order=rng.permutation(len(first));chosen=[]
  for i in order:
   row=first.iloc[i];ident=identity(row.normalized_smiles)
   if not ident or ident[0] in used:continue
   used.add(ident[0]);chosen.append((row.inchikey14,ident[0]))
   if len(chosen)==60:break
  if len(chosen)!=60:raise RuntimeError('Insufficient unique audit identities')
  truth=dict(chosen);part=pool[pool.inchikey14.isin(truth)].groupby('inchikey14',sort=True).head(3).copy()
  part['truth_key']=part.inchikey14.map(truth);part['cohort']=cohort;part['split']='audit'
  part['molecule_id']='audit_'+cohort+'_'+part.inchikey14;parts.append(part)
 val=pd.concat([old,*parts],ignore_index=True);val.to_parquet(a.out/'manifest.parquet',index=False)
 plan={'seed':20261115,'created_utc':pd.Timestamp.now(tz='UTC').isoformat(),'development_identities':int(old.truth_key.nunique()),
       'fresh_audit_identities':120,'audit_used_for_selection':False,'reference_exclusions':'All dev and audit metric identities, on both partitions',
       'features_base':FEATURES,'features_additional':NAMES,'candidate_catalog':'Targets retained; retrieval quality, not de novo identification',
       'selection':'3 identity-grouped OOF folds on development only; fixed LightGBM; RRF weights .0,.25,.5,.75,1',
       'primary_metric':'MRR@25','secondary_metrics':['top1','top5','top10','top25','candidate_recall'],
       'manifest_sha256':hashlib.sha256((a.out/'manifest.parquet').read_bytes()).hexdigest(),
       'code_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
       'sample_checks':sample_checks()}
 (a.out/'frozen_plan.json').write_text(json.dumps(plan,indent=2));print(json.dumps(plan),flush=True)
 del meta,pool,first,parts,old
 gc.collect()
 peaks=read_selected(a.train,val.row_id);val=val.merge(peaks.drop(columns='precursor_mz'),on='row_id',validate='one_to_one')
 predictions,records=predict(val,a.assets,exclude_keys=set(val.truth_key),exclude_heavy_formulas={heavy_formula(f) for f in val.molecular_formula},collect_pair_features=True)
 q=query_frame(val);frames=[];timings=[]
 for n,(mid,g) in enumerate(q.groupby('molecule_id',sort=True),1):
  rec=records[mid];t=time.monotonic();spectra=g.to_dict('records')
  ext=np.vstack([score(r['smiles'],spectra) for r in rec]);timings.append(time.monotonic()-t)
  f=pd.DataFrame(np.c_[pair_features(rec,float(g.query_mass.iloc[0])),ext],columns=FEATURES+NAMES)
  f['molecule_id']=mid;f['key']=[r['key'] for r in rec];f['label']=f.key.eq(g.truth_key.iloc[0]).astype(int)
  f['truth_key']=g.truth_key.iloc[0];f['split']=g.split.iloc[0];f['cohort']=g.cohort.iloc[0];frames.append(f)
  if n%50==0:print(json.dumps({'fragment_queries':n,'seconds':time.monotonic()-start}),flush=True)
 pd.concat(frames,ignore_index=True).to_parquet(a.out/'pairs.parquet',index=False)
 (a.out/'preparation.json').write_text(json.dumps({'seconds':time.monotonic()-start,'candidate_pairs':sum(map(len,frames)),
        'fragment_seconds':sum(timings),'all_validation_identities':len(used),
        'status':'features prepared, audit scores not inspected'},indent=2))
 print((a.out/'preparation.json').read_text(),flush=True)

if __name__=='__main__':main()
