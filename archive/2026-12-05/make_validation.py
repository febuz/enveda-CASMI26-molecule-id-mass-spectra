"""Reproducible retrieval validation, including a candidate-absence audit."""
from pathlib import Path
import sys,json,hashlib,time
import numpy as np,pandas as pd,pyarrow.parquet as pq
ROOT=Path(__file__).parent;sys.path.insert(0,str(ROOT/'src'))
from pipeline import identity,heavy_formula,read_selected,predict,pair_features,FEATURES,query_frame

def main():
 start=time.monotonic();assets=ROOT/'assets';out=ROOT/'reports'
 train='/Users/develuse/Downloads/CASMI2026/train.parquet'
 cols=['ingest_lib','normalized_smiles','inchikey14','molecular_formula','ionization_mode','adduct','precursor_mz']
 meta=pq.read_table(train,columns=cols).to_pandas();meta['row_id']=np.arange(len(meta));rng=np.random.default_rng(20261114)
 npkeys=np.sort(meta.loc[meta.ingest_lib=='enveda-np-examples','inchikey14'].unique());npkeys=rng.choice(npkeys,min(80,len(npkeys)),replace=False)
 synkeys=np.setdiff1d(meta.loc[meta.ingest_lib=='enveda-180','inchikey14'].unique(),meta.loc[meta.ingest_lib=='enveda-np-examples','inchikey14'].unique());synkeys=rng.choice(np.sort(synkeys),80,replace=False)
 parts=[]
 for keys,lib,cohort in [(npkeys,'enveda-np-examples','np'),(synkeys,'enveda-180','synthetic')]:
  d=meta[(meta.ingest_lib==lib)&meta.inchikey14.isin(keys)].copy()
  d=d[d.adduct.isin(['[M+H]+','[M-H]-','[M+Na]+','[M+NH4]+','[M+K]+','[M+CH2O2-H]-','[M+Cl]-'])]
  d=d.groupby('inchikey14',sort=True,group_keys=False).head(3).copy();d['cohort']=cohort;d['molecule_id']='val_'+cohort+'_'+d.inchikey14;parts.append(d)
 val=pd.concat(parts,ignore_index=True);val['truth_key']=[identity(s)[0] for s in val.normalized_smiles]
 val['split']=val.truth_key.map(lambda k:'dev' if int(hashlib.sha256(k.encode()).hexdigest()[:8],16)%2==0 else 'holdout')
 ids=val[['molecule_id','truth_key']].drop_duplicates().drop_duplicates('truth_key').molecule_id;val=val[val.molecule_id.isin(ids)].copy()
 val.to_parquet(assets/'validation_manifest.parquet',index=False)
 peaks=read_selected(train,val.row_id);val=val.merge(peaks.drop(columns='precursor_mz'),on='row_id',validate='one_to_one')
 signatures=set(heavy_formula(f) for f in val.molecular_formula)
 predictions,records=predict(val,assets,exclude_keys=set(val.truth_key),exclude_heavy_formulas=signatures,collect_pair_features=True)
 q=query_frame(val);frames=[];audit=[]
 for mid,g in q.groupby('molecule_id',sort=True):
  rec=records[mid];X=pair_features(rec,float(g.query_mass.iloc[0]));truth=g.truth_key.iloc[0]
  f=pd.DataFrame(X,columns=FEATURES);f['molecule_id']=mid;f['key']=[r['key'] for r in rec];f['label']=f.key.eq(truth).astype(int)
  f['truth_key']=truth;f['split']=g.split.iloc[0];f['cohort']=g.cohort.iloc[0];frames.append(f)
  # Honest unseen-catalog audit: remove training-derived target candidate unless it
  # also occurs in the independently downloaded COCONUT source.
  has_external=any(r['key']==truth and r['coconut'] for r in rec)
  audit.append({'molecule_id':mid,'cohort':g.cohort.iloc[0],'split':g.split.iloc[0],
                'candidate_recall':bool(f.label.any()),'recall_when_target_removed_from_training_catalog':has_external})
 pd.concat(frames,ignore_index=True).to_parquet(assets/'candidate_pairs.parquet',index=False)
 pd.DataFrame(audit).to_csv(out/'candidate_coverage.csv',index=False)
 # Fixed fixture from this independently selected validation, not the example test.
 fixture=val.drop(columns=['truth_key','normalized_smiles','inchikey14','split','cohort','ingest_lib','molecular_formula']).groupby('molecule_id',sort=True).head(1).head(8).copy()
 fixture.to_parquet(assets/'parity_fixture.parquet',index=False)
 print(json.dumps({'validation_identities':val.molecule_id.nunique(),'seconds':time.monotonic()-start,'candidate_pairs':sum(len(f) for f in frames)}),flush=True)

if __name__=='__main__':main()
