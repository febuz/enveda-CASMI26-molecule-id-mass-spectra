"""Curate measured MS/MS plus separately labelled theoretical MS1 on Kaggle.

No model is fitted or scored. Selection uses source quality and identity overlap,
never the submitted model's errors. Spectrum pictures are scientific plots.
"""
from pathlib import Path
import argparse,collections,concurrent.futures,gc,hashlib,html,json,multiprocessing,re,sys,time,zipfile
import numpy as np,pandas as pd
from rdkit import Chem
from rdkit.Chem import rdMolDescriptors,Descriptors,Draw
from pipeline import identity,heavy_formula,neutral_mass
from isotope_simulation import envelope,sample_checks

def sha(path):return hashlib.file_digest(Path(path).open('rb'),'sha256').hexdigest()
def norm(s):return re.sub('[^a-z0-9]','',s.casefold())
def parse_msp(path):
 meta={};peaks=[];reading=False
 with Path(path).open() as stream:
  for raw in stream:
   line=raw.strip()
   if not line:
    if meta:yield meta,peaks
    meta={};peaks=[];reading=False;continue
   if reading:
    m=re.match(r'^([+\-\d.eE]+)\s+([+\-\d.eE]+)',line)
    if m:peaks.append((float(m[1]),float(m[2])))
   elif ':' in line:
    key,value=line.split(':',1);key=norm(key);meta.setdefault(key,value.strip())
    if key=='numpeaks':reading=True
  if meta:yield meta,peaks

def canonicalize_many(smiles):
 values=list(dict.fromkeys(smiles));result={}
 with concurrent.futures.ProcessPoolExecutor(max_workers=4,mp_context=multiprocessing.get_context('spawn')) as pool:
  for first in range(0,len(values),2048):
   chunk=values[first:first+2048]
   for s,value in zip(chunk,pool.map(identity,chunk,chunksize=16)):result[s]=value
   print(json.dumps({'canonicalized':min(first+2048,len(values)),'total':len(values)}),flush=True)
 return result

def smiles_heavy_signature(smiles):
 mol=Chem.MolFromSmiles(smiles)
 if mol is None:return ''
 counts=collections.Counter(a.GetSymbol() for a in mol.GetAtoms() if a.GetAtomicNum()!=1)
 return tuple(sorted(counts.items()))

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--source',type=Path,required=True);ap.add_argument('--train',type=Path,required=True)
 ap.add_argument('--out',type=Path,required=True);ap.add_argument('--target',type=int,default=1000)
 ap.add_argument('--max-spectra-per-compound',type=int,default=3);a=ap.parse_args()
 t=time.monotonic();a.out.mkdir(parents=True,exist_ok=True);figdir=a.out/'images';figdir.mkdir(exist_ok=True)
 jsonpath=a.source/'MassBank_2026_11.json';msppath=a.source/'MassBank_2026_11.msp'
 assert sha(jsonpath)=='293e4738173558c3c344b7eb9ecb05187ada8e99922c65d216060f7b981e472d'
 assert sha(msppath)=='436efa9197ba7e255f6da0822fe2172f47422c3529d63df5afc607cdb012d236'
 objects=json.loads(jsonpath.read_bytes());datasets={}
 for obj in objects:
  if obj.get('@type')=='Dataset':
   datasets[obj.get('identifier')]={k:obj.get(k,'') for k in ['identifier','license','url','citation','datePublished','name']}
 del objects;gc.collect()
 training=pd.read_parquet(a.train,columns=['normalized_smiles','inchikey14','molecular_formula']).drop_duplicates('normalized_smiles')
 raw_train=set(training.inchikey14);counters=collections.Counter();pool=[];compound_cache={}
 allowed={'[M+H]+','[M-H]-','[M+Na]+','[M+NH4]+','[M+K]+','[M+CH2O2-H]-','[M+Cl]-'}
 for meta,peaks in parse_msp(msppath):
  counters['records_scanned']+=1;accession=meta.get('db','');source=datasets.get(accession)
  if not source:counters['missing_source_license']+=1;continue
  license=source['license']
  if not isinstance(license,str) or not re.search(r'creativecommons.org/(?:licenses/(?:by|by-sa)/|publicdomain/zero/)',license):
   counters['excluded_license']+=1;continue
  if meta.get('spectrumtype')!='MS2' or 'ESI' not in meta.get('instrumenttype',''):
   counters['excluded_acquisition']+=1;continue
  rawkey=meta.get('inchikey','')[:14]
  if rawkey in raw_train:counters['raw_training_identity_overlap']+=1;continue
  adduct=meta.get('precursortype','')
  if adduct not in allowed:counters['unsupported_adduct']+=1;continue
  try:precursor=float(meta['precursormz'])
  except (KeyError,ValueError):counters['missing_precursor']+=1;continue
  smiles=meta.get('smiles','');formula=meta.get('formula','')
  cache_key=(smiles,formula,rawkey)
  if cache_key not in compound_cache:
   mol=Chem.MolFromSmiles(smiles) if smiles else None
   if mol is None or not rawkey or len(Chem.GetMolFrags(mol))!=1:compound_cache[cache_key]=None
   elif rdMolDescriptors.CalcMolFormula(mol)!=formula or Chem.MolToInchiKey(mol)[:14]!=rawkey:
    compound_cache[cache_key]=None
   else:compound_cache[cache_key]=(float(Descriptors.ExactMolWt(mol)),heavy_formula(formula))
  properties=compound_cache[cache_key]
  if properties is None:counters['structure_formula_or_key_inconsistent']+=1;continue
  mass,signature=properties;observed=neutral_mass(precursor,adduct)
  if not np.isfinite(observed) or abs(observed-mass)>max(.003,mass*10e-6):
   counters['precursor_mass_inconsistent']+=1;continue
  arr=np.asarray(peaks,float)
  if arr.ndim!=2 or len(arr)<3:counters['too_few_peaks']+=1;continue
  arr=arr[np.isfinite(arr).all(axis=1)&(arr[:,0]>0)&(arr[:,1]>0)]
  if len(arr)<3:counters['too_few_valid_peaks']+=1;continue
  order=np.argsort(arr[:,0],kind='stable');arr=arr[order]
  ce=meta.get('collisionenergy','');ev=np.nan
  if re.fullmatch(r'\s*[\d.]+\s*eV\s*',ce,re.I):ev=float(re.search(r'[\d.]+',ce)[0])
  row={'accession':accession,'raw_key':rawkey,'raw_smiles':smiles,'molecular_formula':formula,
   'neutral_mass':mass,'mass_error_ppm':abs(observed-mass)/mass*1e6,
   'ionization_mode':'positive' if adduct.endswith('+') else 'negative','adduct':adduct,'precursor_mz':precursor,
   'ms2_mzs':arr[:,0],'ms2_normalized_intensities':arr[:,1]/arr[:,1].max(),
   'instrument_type':meta.get('instrumenttype',''),'collision_energy_ev':ev,
   'collision_energy_original':ce,'source_url':source['url'],'source_license':license,
   'literature_citation':source['citation'],'record_date':source['datePublished'],'name':meta.get('name','')}
  pool.append(row);counters['eligible_before_canonical_overlap']+=1
 print(json.dumps({'eligible_spectra':len(pool),'unique_raw_keys':len({r['raw_key'] for r in pool}),'counters':dict(counters)}),flush=True)
 if not pool:raise RuntimeError('No eligible measured spectra; inspect rejection counters')
 # Fix a generous candidate pool by source IDs, before inspecting any model.
 rawkeys=sorted({r['raw_key'] for r in pool},key=lambda s:hashlib.sha256(('20261115'+s).encode()).hexdigest())[:a.target*3]
 pool=[r for r in pool if r['raw_key'] in set(rawkeys)];canon=canonicalize_many([r['raw_smiles'] for r in pool])
 pool=[r for r in pool if canon.get(r['raw_smiles'])]
 signatures={heavy_formula(r['molecular_formula']) for r in pool}
 # Derive the exclusion prefilter from actual training structures, rather than
 # trusting a potentially inconsistent stored molecular-formula column.
 train_smiles=training.normalized_smiles.tolist();signatures_training=[]
 with concurrent.futures.ProcessPoolExecutor(max_workers=4,mp_context=multiprocessing.get_context('spawn')) as workers:
  for first in range(0,len(train_smiles),8192):
   signatures_training.extend(workers.map(smiles_heavy_signature,train_smiles[first:first+8192],chunksize=64))
 h=pd.Series(signatures_training,index=training.index)
 relevant=training.loc[h.map(lambda x:not x or x in signatures),'normalized_smiles'].tolist()
 known=canonicalize_many(relevant);known_keys={k[0] for k in known.values() if k};del training,known;gc.collect()
 remaining=[]
 for r in pool:
  key,smiles=canon[r['raw_smiles']]
  if key in known_keys:counters['canonical_training_identity_overlap']+=1;continue
  r.update(truth_key=key,smiles=smiles,molecule_id='external_'+key);remaining.append(r)
 keys=sorted({r['truth_key'] for r in remaining},key=lambda s:hashlib.sha256(('20261115'+s).encode()).hexdigest())[:a.target]
 anonymous_ids={key:f'external_{i:06d}' for i,key in enumerate(keys,1)}
 for r in remaining:
  if r['truth_key'] in anonymous_ids:r['molecule_id']=anonymous_ids[r['truth_key']]
 selected=pd.DataFrame([r for r in remaining if r['truth_key'] in set(keys)]).sort_values(['molecule_id','accession'])
 if a.max_spectra_per_compound>0:selected=selected.groupby('molecule_id',sort=True).head(a.max_spectra_per_compound)
 selected=selected.reset_index(drop=True)
 if selected.empty:raise RuntimeError('No independent identities remained after canonical overlap exclusion')
 assert not set(selected.truth_key)&known_keys
 labels=selected[['molecule_id','truth_key','smiles','molecular_formula','neutral_mass','name']].drop_duplicates('molecule_id')
 # Neither the ID nor any input feature reveals an answer key, accession,
 # source URL, chemical formula, or a mass error computed using the true label.
 input_columns=['molecule_id','ionization_mode','adduct','precursor_mz','ms2_mzs','ms2_normalized_intensities',
  'instrument_type','collision_energy_ev','collision_energy_original']
 queries=selected[input_columns].copy()
 queries.to_parquet(a.out/'external_measured_queries.parquet',index=False);labels.to_parquet(a.out/'external_labels.parquet',index=False)
 selected.drop(columns=['ms2_mzs','ms2_normalized_intensities']).to_csv(a.out/'source_and_composition_manifest.csv',index=False)
 selected[['accession','molecule_id','source_url','source_license','literature_citation']].to_csv(a.out/'ATTRIBUTION.csv',index=False)
 checks=sample_checks();simulation=[];gallery=[]
 import matplotlib
 matplotlib.use('Agg')
 import matplotlib.pyplot as plt
 for n,(mid,g) in enumerate(selected.groupby('molecule_id',sort=True),1):
  r=g.iloc[0];mol=Chem.MolFromSmiles(r.raw_smiles)
  try:
   sim=envelope(r.molecular_formula);simulation.append({'molecule_id':mid,'formula':r.molecular_formula,
    'ms_level':1,'origin':'simulated_physics','adduct':'[M+H]+','mzs':sim['mzs'],
    'relative_intensities':sim['relative_intensities'],'retained_probability':sim['retained_probability'],
    'resolution':sim['resolution']})
  except ValueError:sim=None
  fig,axes=plt.subplots(2,1,figsize=(10,6));axes[0].vlines(r.ms2_mzs,0,r.ms2_normalized_intensities,color='#1a5871',lw=1)
  axes[0].set_title('Measured MS/MS — '+r.accession+'  '+r.adduct,loc='left',fontsize=10)
  axes[0].set_ylabel('Relative intensity');axes[0].set_xlabel('m/z (Da / charge)')
  if sim:
   axes[1].vlines(sim['mzs'],0,sim['relative_intensities'],color='#ba5b20',lw=2)
   axes[1].set_xlim(float(sim['mzs'][0])-.5,float(sim['mzs'][min(6,len(sim['mzs'])-1)])+.5)
  axes[1].set_title('Theoretical MS1 isotope envelope — simulation, nominal centroids',loc='left',fontsize=10)
  axes[1].set_xlabel('m/z (Da / charge)');axes[1].set_ylabel('Relative intensity')
  fig.suptitle(str(r['name'])[:65]+' | '+r.molecular_formula+' | exact neutral mass '+f'{r.neutral_mass:.6f}',fontsize=11)
  fig.text(.01,.005,r.source_license+' | '+r.source_url,fontsize=6)
  fig.tight_layout(rect=(0,.025,1,.95));image=figdir/(mid+'.png');fig.savefig(image,dpi=110);plt.close(fig)
  Draw.MolToFile(mol,str(figdir/(mid+'_structure.svg')),size=(350,200))
  gallery.append('<article><h3>'+html.escape(mid+' '+str(r['name']))+'</h3><p>'+html.escape(r.molecular_formula)+'</p><img loading="lazy" width="900" src="images/'+mid+'.png"><img width="300" src="images/'+mid+'_structure.svg"><p><a href="'+html.escape(r.source_url,quote=True)+'">Original measurement</a> | '+html.escape(r.source_license)+'</p></article>')
  if n%100==0:print(json.dumps({'images':n,'seconds':time.monotonic()-t}),flush=True)
 if simulation:pd.DataFrame(simulation).to_parquet(a.out/'simulated_ms1_envelopes.parquet',index=False)
 (a.out/'gallery.html').write_text('<!doctype html><meta charset="utf-8"><title>Independent spectra gallery</title><h1>Measured MS/MS and separately simulated MS1</h1><p>Structure/formula checked; competition-training metric identities excluded. Simulated MS1 does not establish MS/MS identification accuracy.</p>'+''.join(gallery))
 plan={'seed':20261115,'target_compounds':a.target,'selected_before_model_evaluation':True,
  'max_spectra_per_compound':a.max_spectra_per_compound,
  'purpose':'Frozen external benchmark; never use as model training data or select weights on it',
  'independence':'Metric identity disjoint from competition training after heavy-formula-safe alias exclusion',
  'pretrained_model_exposure':'Not established for DreaMS/MIST/other models trained on external public libraries',
  'candidate_coverage':'Not guaranteed; measured separately before retrieval MRR interpretation'}
 (a.out/'frozen_benchmark_plan.json').write_text(json.dumps(plan,indent=2))
 report={'status':'passed','source_release':'MassBank 2026.11','source_paper':'https://doi.org/10.1093/nar/gkaf1193',
  'source_json_sha256':sha(jsonpath),'source_msp_sha256':sha(msppath),
  'measured_ms2_spectra':len(queries),'measured_compounds':len(labels),'simulated_ms1_compounds':len(simulation),
  'max_spectra_per_compound':a.max_spectra_per_compound,
  'spectrum_images':len(gallery),'structure_images':len(gallery),'queries_sha256':sha(a.out/'external_measured_queries.parquet'),
  'labels_sha256':sha(a.out/'external_labels.parquet'),'training_unique_smiles_considered_for_aliases':len(relevant),
  'canonical_training_overlap':0,'formula_consistency_checked':True,'raw_key_consistency_checked':True,
  'input_ids_anonymized':True,'answer_metadata_removed_from_inputs':True,
  'precursor_mass_consistency_checked':True,'max_observed_mass_error_ppm':float(selected.mass_error_ppm.max()),
  'mass_tolerance':'max(0.003 Da, 10 ppm); absolute floor can exceed 10 ppm for low mass',
  'per_record_licenses_retained':True,'model_quality_measured':False,'seconds':time.monotonic()-t,
  'rejection_counts':dict(counters),'simulation_checks':checks,'platform':'kaggle_cpu','local_data_tests':False,
  'simulation_limit':'MS1 nominal-isotope centroids only. Not AI-predicted or experimentally measured MS/MS.',
  'assignment_limit':'Labels are those reported in the published MassBank records, computationally cross-checked; no new laboratory remeasurement.'}
 (a.out/'benchmark_report.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2),flush=True)
 with zipfile.ZipFile(a.out/'benchmark_bundle.zip','w',compression=zipfile.ZIP_DEFLATED) as z:
  for p in sorted(a.out.rglob('*')):
   if p.is_file() and p.name!='benchmark_bundle.zip':z.write(p,str(p.relative_to(a.out)))

if __name__=='__main__':main()
