"""CASMI: sparse retrieval, analogue propagation, optional learned rerankers.

Shared by Colab training and offline Kaggle inference. No test IDs are hardcoded.
"""
from pathlib import Path
from functools import lru_cache
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
import os,sys,json,time,re,hashlib,platform,gc
import numpy as np,pandas as pd,pyarrow.parquet as pq
from scipy import sparse
import rdkit
from rdkit import Chem,DataStructs,RDLogger
from rdkit.Chem import rdFingerprintGenerator,Descriptors,rdMolDescriptors
from rdkit.Chem.MolStandardize import rdMolStandardize

RDLogger.DisableLog('rdApp.*')
if rdkit.__version__!='2026.03.3':raise RuntimeError('CASMI metric requires rdkit==2026.3.3')
TAUT=rdMolStandardize.TautomerEnumerator();GEN=rdFingerprintGenerator.GetMorganGenerator(radius=2,fpSize=2048,includeChirality=False)
PT=Chem.GetPeriodicTable();ELECTRON=.000548579909065
KNOWN_IDENTITIES={}
FEATURES=['analog','library','coconut','mass_error_ppm','log_candidate_count','mass','logp','tpsa','hbd','hba','rings','rotatable','sp3','heavy','fp_density']

@lru_cache(maxsize=100000)
def identity(s):
 if s in KNOWN_IDENTITIES:return KNOWN_IDENTITIES[s]
 try:
  m=Chem.MolFromSmiles(s)
  if m is None:return None
  Chem.RemoveStereochemistry(m);m=TAUT.Canonicalize(m)
  k=Chem.MolToInchiKey(m)
  return (k[:14],Chem.MolToSmiles(m,isomericSmiles=False)) if k else None
 except (RuntimeError,ValueError,TypeError):return None

@lru_cache(maxsize=100000)
def fp(s):
 return GEN.GetFingerprint(Chem.MolFromSmiles(s))

@lru_cache(maxsize=100000)
def formula_mass(f):
 if not isinstance(f,str):return np.nan
 parts=re.findall(r'([A-Z][a-z]?)(\d*)',f)
 if ''.join(e+n for e,n in parts)!=f:return np.nan
 try:return sum(PT.GetMostCommonIsotopeMass(e)*int(n or 1) for e,n in parts)
 except RuntimeError:return np.nan

@lru_cache(maxsize=100000)
def heavy_formula(f):
 """Safe validation prefilter: metric-equal identities have equal heavy atoms.

 Hydrogen/protonation and isotope information cannot be used to rule out aliases.
 Unknown formula syntax is handled by canonicalizing that reference too.
 """
 if not isinstance(f,str):return ''
 parts=re.findall(r'([A-Z][a-z]?)(\d*)',f)
 if ''.join(e+n for e,n in parts)!=f:return ''
 totals={}
 for e,n in parts:
  if e!='H':totals[e]=totals.get(e,0)+int(n or 1)
 return tuple(sorted(totals.items()))

@lru_cache(maxsize=1000)
def adduct(a):
 if not isinstance(a,str):return None
 p=re.fullmatch(r'\[(\d*)M([^\]]*)\](\d*)([+-])',a)
 if not p:return None
 parts=re.findall(r'([+-])(\d*)([A-Z][A-Za-z0-9]*)',p[2])
 if ''.join(s+n+f for s,n,f in parts)!=p[2]:return None
 delta=sum((1 if s=='+' else -1)*int(n or 1)*formula_mass(f) for s,n,f in parts)
 return int(p[1] or 1),delta,int(p[3] or 1)*(1 if p[4]=='+' else -1)

def neutral_mass(mz,a):
 v=adduct(a)
 if v is None:return np.nan
 n,delta,z=v;return (float(mz)*abs(z)-delta+z*ELECTRON)/n

def clean_peaks(m,v,precursor,n=128):
 m=np.asarray(m,float);v=np.asarray(v,float)
 ok=np.isfinite(m)&np.isfinite(v)&(m>0)&(v>0)&(abs(m-precursor)>1)
 m=m[ok];v=v[ok]
 if len(v):
  ok=v>=v.max()*.005;m=m[ok];v=v[ok]
 if len(v)>n:
  ix=np.argpartition(v,-n)[-n:];m=m[ix];v=v[ix]
 ix=np.argsort(m);return m[ix],np.sqrt(v[ix]/max(v.max(),1e-9)) if len(v) else v

def spectral_matrix(rows):
 ri=[];ci=[];vv=[];width=16002
 count=0
 for i,(m,v,p) in enumerate(rows):
  m,v=clean_peaks(m,v,p);count=i+1
  for ch,values,w in [(0,m,.7),(1,m+.05,.7),(2,p-m,.3)]:
   bins=np.floor(values/.1).astype(int);ok=(bins>=0)&(bins<width)
   ri.extend([i]*int(ok.sum()));ci.extend((bins[ok]+ch*width).tolist());vv.extend((v[ok]*np.sqrt(w)).tolist())
 mat=sparse.csr_matrix((np.asarray(vv,np.float32),(ri,ci)),shape=(count,width*3))
 norm=np.sqrt(mat.multiply(mat).sum(1)).A.ravel();mat=sparse.diags(1/np.maximum(norm,1e-12))@mat
 return mat.astype(np.float32).tocsr()

def read_selected(train,ids):
 ids=np.unique(np.asarray(ids,np.int64));blocks=[];offset=0
 for batch in pq.ParquetFile(train).iter_batches(batch_size=8192,columns=['ms2_mzs','ms2_normalized_intensities','precursor_mz']):
  lo=np.searchsorted(ids,offset);hi=np.searchsorted(ids,offset+len(batch))
  if hi>lo:
   part=batch.take(ids[lo:hi]-offset).to_pandas();part['row_id']=ids[lo:hi];blocks.append(part)
  offset+=len(batch)
 if not blocks:raise ValueError('No spectra requested')
 return pd.concat(blocks,ignore_index=True)

def build_assets(train,out,max_references=None):
 """No use of test inputs. Fixed source/energy representative per key and polarity."""
 out=Path(out);out.mkdir(parents=True,exist_ok=True);start=time.perf_counter()
 cols=['ingest_lib','normalized_smiles','inchikey14','molecular_formula','ionization_mode','adduct','precursor_mz','collision_energy_ev']
 meta=pq.read_table(train,columns=cols).to_pandas();meta['row_id']=np.arange(len(meta))
 cat=meta.drop_duplicates('inchikey14')[['normalized_smiles','inchikey14','molecular_formula']].copy()
 cat.columns=['smiles','raw_key','formula'];cat['mass']=cat.formula.map(formula_mass);cat['source']='competition_training'
 cat.to_parquet(out/'training_candidate_catalog.parquet',index=False)
 meta['priority']=meta.ingest_lib.map({'enveda-np-examples':0,'enveda-180':1,'pluskal_ms2':2}).fillna(3)
 meta['distance']=(pd.to_numeric(meta.collision_energy_ev,errors='coerce').fillna(30)-30).abs()
 refs=meta.sort_values(['priority','distance','row_id']).drop_duplicates(['inchikey14','ionization_mode'])
 if max_references and len(refs)>max_references:refs=refs.sample(max_references,random_state=20261114)
 refs=refs.sort_values('row_id').reset_index(drop=True)
 # Release the full metadata before reading any peak arrays. Stream selected peaks
 # directly into sparse chunks, rather than retaining every spectrum in pandas.
 ids=refs.row_id.to_numpy();del meta;gc.collect()
 import pyarrow as pa
 pa.default_memory_pool().release_unused()
 blocks=[];offset=0
 for batch in pq.ParquetFile(train).iter_batches(batch_size=4096,columns=['ms2_mzs','ms2_normalized_intensities','precursor_mz']):
  lo=np.searchsorted(ids,offset);hi=np.searchsorted(ids,offset+len(batch))
  if hi>lo:
   b=batch.take(ids[lo:hi]-offset).to_pandas();blocks.append(spectral_matrix(zip(b.ms2_mzs,b.ms2_normalized_intensities,b.precursor_mz)))
  offset+=len(batch)
 matrix=sparse.vstack(blocks,format='csr');del blocks;gc.collect()
 temporary=out/'reference_spectra.partial.npz';sparse.save_npz(temporary,matrix);temporary.replace(out/'reference_spectra.npz')
 refs.drop(columns=['priority','distance']).to_parquet(out/'references.parquet',index=False)
 result={'references':len(refs),'nnz':matrix.nnz,'candidate_raw_keys':len(cat),'seconds':time.perf_counter()-start,
         'independent_of_test':True,'max_references':max_references,'rdkit':rdkit.__version__}
 (out/'reference_manifest.json').write_text(json.dumps(result,indent=2));return result

def query_frame(test):
 d=test.copy();d['neutral_mass']=[neutral_mass(m,a) for m,a in zip(d.precursor_mz,d.adduct)]
 d['query_mass']=d.molecule_id.map(d.groupby('molecule_id').neutral_mass.median());return d

def load_catalog(assets):
 assets=Path(assets);parts=[pd.read_parquet(assets/'training_candidate_catalog.parquet')]
 if (assets/'coconut_catalog.parquet').exists():parts.append(pd.read_parquet(assets/'coconut_catalog.parquet'))
 d=pd.concat(parts,ignore_index=True)
 canonical=assets/'canonical_candidates.parquet'
 if canonical.exists():
  c=pd.read_parquet(canonical)
  KNOWN_IDENTITIES.update({s:(k,v) for s,k,v in zip(c.smiles,c.metric_key,c.canonical_smiles) if isinstance(k,str)})
  identity.cache_clear()
 if 'mass' not in d:d['mass']=d.formula.map(formula_mass)
 missing=d.mass.isna();d.loc[missing,'mass']=d.loc[missing,'formula'].map(formula_mass)
 return d.dropna(subset=['mass']).sort_values('mass').reset_index(drop=True)

def warm_candidate_identities(cat,query_masses,workers=4):
 """Use all four Kaggle CPUs for expensive exact chemistry; bounded futures.

 Actual hidden query masses choose the work at runtime. No target identities or
 validation labels are used, and every result is identical to serial identity().
 """
 start=time.monotonic();masses=cat.mass.to_numpy();indices=[]
 for mass in np.unique(np.asarray(query_masses,float)):
  tol=max(.003,abs(mass)*30e-6) if np.isfinite(mass) else 0
  if np.isfinite(mass):lo=np.searchsorted(masses,mass-tol);hi=np.searchsorted(masses,mass+tol,'right')
  else:lo=hi=0
  if hi>lo:indices.append(np.arange(lo,hi))
  else:
   p=int(np.searchsorted(masses,mass if np.isfinite(mass) else np.nanmedian(masses)))
   indices.append(np.arange(max(0,p-50),min(len(cat),p+50)))
 if not indices:return {'workers':0,'new_identities':0,'seconds':0}
 selected=cat.iloc[np.unique(np.concatenate(indices))].smiles.drop_duplicates()
 missing=[s for s in selected if s not in KNOWN_IDENTITIES]
 workers=min(workers,os.cpu_count() or 1)
 if workers>1 and len(missing)>256:
  with ProcessPoolExecutor(max_workers=workers,mp_context=get_context('spawn')) as pool:
   for first in range(0,len(missing),2048):
    chunk=missing[first:first+2048]
    for s,result in zip(chunk,pool.map(identity,chunk,chunksize=32)):
     KNOWN_IDENTITIES[s]=result
    if first%8192==0:print(json.dumps({'canonical_prepared':min(first+2048,len(missing)),'total':len(missing),'workers':workers}),flush=True)
 else:
  workers=1
  for s in missing:KNOWN_IDENTITIES[s]=identity(s)
 identity.cache_clear()
 return {'workers':workers,'new_identities':len(missing),'seconds':time.monotonic()-start}

def canonical_candidates(cat,mass,ppm=30):
 masses=cat.mass.to_numpy();tol=max(.003,abs(mass)*ppm*1e-6) if np.isfinite(mass) else 0
 if np.isfinite(mass):ix=np.arange(np.searchsorted(masses,mass-tol),np.searchsorted(masses,mass+tol,'right'))
 else:ix=np.empty(0,int)
 fallback=not len(ix)
 if fallback:
  center=mass if np.isfinite(mass) else float(np.nanmedian(masses));pos=int(np.searchsorted(masses,center));ix=np.arange(max(0,pos-50),min(len(cat),pos+50))
 bykey={}
 for row in cat.iloc[ix].itertuples():
  ident=identity(row.smiles)
  if ident is None:continue
  k,s=ident
  # Serialize the original representative for scoring. Canonical feature SMILES
  # can lose isotope/explicit-H information when isomericSmiles=False is used;
  # normalizing that serialized string again need not return the original key.
  # Keep the exact audited feature representation separate from output text.
  if k not in bykey:bykey[k]={'key':k,'smiles':s,'output_smiles':row.smiles,'coconut':False}
  bykey[k]['coconut']|=row.source=='coconut_cc0_2026_11'
 return sorted(bykey.values(),key=lambda x:x['key']),fallback

@lru_cache(maxsize=50000)
def descriptors(s):
 m=Chem.MolFromSmiles(s);bits=fp(s)
 return np.asarray([Descriptors.ExactMolWt(m),Descriptors.MolLogP(m),rdMolDescriptors.CalcTPSA(m),
    rdMolDescriptors.CalcNumHBD(m),rdMolDescriptors.CalcNumHBA(m),rdMolDescriptors.CalcNumRings(m),
    rdMolDescriptors.CalcNumRotatableBonds(m),rdMolDescriptors.CalcFractionCSP3(m),m.GetNumHeavyAtoms(),bits.GetNumOnBits()/2048],np.float32)

def pair_features(records,mass):
 rows=[]
 for r in records:
  d=descriptors(r['smiles']);err=abs(float(d[0])-mass)/max(abs(mass),1)*1e6 if np.isfinite(mass) else 0
  rows.append([r['analog'],r['library'],int(r['coconut']),err,np.log1p(len(records)),*d])
 return np.asarray(rows,np.float32)

def rrf(scores):
 order=np.argsort(-np.asarray(scores),kind='stable');ranks=np.empty(len(order));ranks[order]=np.arange(1,len(order)+1)
 return 1/(10+ranks)

def predict(test,assets,out=None,exclude_keys=None,ranker=None,weights=(1.,0.),budget_seconds=28800,exclude_heavy_formulas=None,collect_pair_features=False):
 """Streaming query search. No fitting, no tuning; IDs come solely from input."""
 start=time.monotonic();assets=Path(assets);q=query_frame(test).reset_index(drop=True)
 cat=load_catalog(assets);refs=pd.read_parquet(assets/'references.parquet');L=sparse.load_npz(assets/'reference_spectra.npz')
 preparation=warm_candidate_identities(cat,q.query_mass.unique(),workers=min(4,os.cpu_count() or 1))
 assert len(refs)==L.shape[0]
 excluded=set(exclude_keys or []);keep=np.ones(len(refs),bool)
 # Validation excludes canonical aliases, never merely the exact spectrum row.
 if excluded:
  signatures=set(exclude_heavy_formulas or [])
  for i,(s,f) in enumerate(zip(refs.normalized_smiles,refs.molecular_formula)):
   h=heavy_formula(f)
   if not signatures or not h or h in signatures:keep[i]=(identity(s) or (None,None))[0] not in excluded
 smiles=refs.normalized_smiles.to_numpy();polarity=refs.ionization_mode.to_numpy();records_by_id={};rows=[];audit=[]
 need_library=collect_pair_features or (ranker is not None and weights[1]>0)
 for molecule_number,(molid,g) in enumerate(q.groupby('molecule_id',sort=True),1):
  if time.monotonic()-start>budget_seconds:raise TimeoutError('Inference exceeded planned time budget')
  mass=float(g.query_mass.iloc[0]);records,fallback=canonical_candidates(cat,mass)
  if not records:raise ValueError('No valid candidates for '+molid)
  keypos={r['key']:i for i,r in enumerate(records)};cfp=[fp(r['smiles']) for r in records]
  analog=np.zeros(len(records));direct=np.zeros(len(records))
  Q=spectral_matrix(zip(g.ms2_mzs,g.ms2_normalized_intensities,g.precursor_mz))
  # One molecule at a time, and one spectrum at a time: no Q x library dense allocation.
  for i,qr in enumerate(g.itertuples()):
   scores=(Q[i]@L.T).toarray().ravel();scores[~(keep&(polarity==qr.ionization_mode))]=0
   k=min(256,len(scores));idx=np.argpartition(scores,-k)[-k:];idx=idx[np.argsort(-scores[idx],kind='stable')]
   neighbors=[];seen=set()
   for j in idx:
    if scores[j]<=0:break
    ident=identity(smiles[j])
    if ident is None:continue
    key,s=ident
    if key in seen:continue
    seen.add(key)
    if need_library and key in keypos:direct[keypos[key]]+=scores[j]
    if len(neighbors)<8:neighbors.append((s,float(scores[j])**3))
    if len(neighbors)==8 and not need_library:break
   total=sum(w for _,w in neighbors)
   if total>0:
    for s,w in neighbors:analog+=w/total*np.asarray(DataStructs.BulkTanimotoSimilarity(fp(s),cfp))
  for r,a,b in zip(records,analog/len(g),direct/len(g)):r.update(analog=float(a),library=float(b))
  # Preserve the original float32 feature precision, including deterministic ties.
  score=rrf((analog/len(g)).astype(np.float32))*weights[0]
  if ranker is not None and weights[1]:score+=rrf(ranker.predict(pair_features(records,mass),num_threads=1))*weights[1]
  order=np.argsort(-score,kind='stable')[:25];guesses=[records[i].get('output_smiles',records[i]['smiles']) for i in order]
  assert len({identity(s)[0] for s in guesses})==len(guesses)
  rows.append({'molecule_id':molid,'smiles':';'.join(guesses)})
  records_by_id[molid]=records;audit.append({'molecule_id':molid,'candidates':len(records),'mass_fallback':fallback})
  if molecule_number%50==0:print(json.dumps({'molecules_done':molecule_number,'seconds':time.monotonic()-start}),flush=True)
 result=pd.DataFrame(rows)
 assert result.molecule_id.is_unique and set(result.molecule_id)==set(test.molecule_id)
 if out:
  out=Path(out);out.mkdir(parents=True,exist_ok=True);result.to_csv(out/'submission.csv',index=False)
  (out/'inference_audit.json').write_text(json.dumps({'seconds':time.monotonic()-start,'molecules':audit,
             'references':len(refs),'catalog_raw_rows':len(cat),'weights':list(weights),'canonical_preparation':preparation},indent=2))
 return result,records_by_id

def sequence(m,v,p):
 m,v=clean_peaks(m,v,p);x=np.zeros((128,3),np.float32)
 x[:len(m)]=np.c_[m/1600,v,np.maximum(p-m,0)/1600];return x

def make_lstm():
 import torch
 class PeakBiLSTM(torch.nn.Module):
  def __init__(self):
   super().__init__();self.lstm=torch.nn.LSTM(3,64,num_layers=2,batch_first=True,bidirectional=True);self.head=torch.nn.Linear(128,2048)
  def forward(self,x):
   h,_=self.lstm(x);mask=(x.abs().sum(-1)>0).unsqueeze(-1)
   return self.head((h*mask).sum(1)/mask.sum(1).clamp(min=1))
 return PeakBiLSTM()

def environment_report(out):
 r={'platform':'kaggle' if Path('/kaggle').exists() else 'colab' if 'google.colab' in sys.modules or Path('/content').exists() else 'local',
    'python':sys.version,'rdkit':rdkit.__version__,'os':platform.platform(),'cpu_count':os.cpu_count(),'utc':pd.Timestamp.now(tz='UTC').isoformat()}
 try:
  import torch
  r.update(torch=torch.__version__,cuda=torch.cuda.is_available(),gpu=torch.cuda.get_device_name(0) if torch.cuda.is_available() else None)
 except ImportError:r['cuda']=False
 Path(out).write_text(json.dumps(r,indent=2));return r
