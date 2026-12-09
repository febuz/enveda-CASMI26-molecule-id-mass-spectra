"""Streaming Polars inference with metric-safe output on arbitrary input IDs.

Frozen original model/weights. This repairs execution risks, not model quality.
No FIORA or relative-ranker promotion is made through this compatibility branch.
"""
from pathlib import Path
from functools import lru_cache
import argparse,csv,gc,hashlib,importlib.util,json,sys,time
assert importlib.util.find_spec('pandas') is None
import numpy as np
import polars as pl
from rdkit import Chem
from rdkit.Chem import rdMolDescriptors
from numeric_contract import neutral_mass,adduct,identity
from polars_catalogue_inference import FrozenEngine,official_key,load_structure_cache,digest

class SafeEngine(FrozenEngine):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs);self.repairs=[]

    def candidates(self,catalogue,mass,ppm=30):
        if not np.isfinite(mass) or mass<=0:raise ValueError('No defensible neutral mass for candidate search')
        records=super().candidates(catalogue,mass,ppm);valid=[];seen=set()
        for r in records:
            raw=r['output_smiles'];actual=official_key(raw)
            if actual is None:
                self.repairs.append({'kind':'invalid_raw_structure_discarded'});continue
            if actual in seen:
                self.repairs.append({'kind':'duplicate_recomputed_key_discarded'});continue
            if actual!=r['key']:
                self.repairs.append({'kind':'source_key_recomputed','previous_key':r['key'],'actual_key':actual});r['key']=actual
            # A non-isomeric tautomer serialization can be unparsable although
            # the original source molecule is valid. Features then use the raw
            # representative; output always uses that original representative.
            if Chem.MolFromSmiles(r['smiles']) is None:
                r['smiles']=raw;self.repairs.append({'kind':'invalid_feature_serialization_replaced_with_valid_raw'})
            valid.append(r);seen.add(actual)
        if not valid:raise ValueError('No valid metric-unique mass-window candidates')
        return valid

def prepare_queries(path):
    q=pl.read_parquet(path);required=['molecule_id','adduct','ionization_mode','precursor_mz','ms2_mzs','ms2_normalized_intensities']
    missing=set(required)-set(q.columns)
    if missing:raise ValueError('Missing competition input fields: '+','.join(sorted(missing)))
    q=q.select(required)
    if not q.height or q['molecule_id'].null_count():raise ValueError('Empty input or null molecule ID')
    q=q.with_columns(pl.col('molecule_id').cast(pl.String),pl.col('adduct').cast(pl.String).str.strip_chars(),
        pl.col('ionization_mode').cast(pl.String).str.to_lowercase().str.strip_chars())
    rows=[];repairs=[]
    for r in q.iter_rows(named=True):
        m=np.asarray(r['ms2_mzs'] if r['ms2_mzs'] is not None else [],float)
        v=np.asarray(r['ms2_normalized_intensities'] if r['ms2_normalized_intensities'] is not None else [],float)
        if len(m)!=len(v):raise ValueError('Peak/intensity arrays have different lengths for '+r['molecule_id'])
        ok=np.isfinite(m)&np.isfinite(v)&(m>0)&(v>0)
        if not ok.all():repairs.append({'molecule_id':r['molecule_id'],'kind':'nonpositive_or_nonfinite_peaks_removed','removed':int((~ok).sum())})
        r['ms2_mzs']=m[ok].tolist();r['ms2_normalized_intensities']=v[ok].tolist()
        r['precursor_mz']=float(r['precursor_mz'])
        if not np.isfinite(r['precursor_mz']) or r['precursor_mz']<=0:raise ValueError('Invalid precursor for '+r['molecule_id'])
        parsed=adduct(r['adduct'])
        if r['ionization_mode'] not in ['positive','negative']:
            if parsed is None:raise ValueError('Unknown polarity and adduct for '+r['molecule_id'])
            r['ionization_mode']='positive' if parsed[2]>0 else 'negative';repairs.append({'molecule_id':r['molecule_id'],'kind':'polarity_from_adduct'})
        rows.append(r)
    return pl.DataFrame(rows),repairs

def attach_instrument_metadata(path,q):
    """Preserve optional instrument labels without changing the frozen query parser."""
    if 'instrument_type' not in pl.read_parquet_schema(path):
        return q.with_columns(pl.lit(None,dtype=pl.String).alias('instrument_type'))
    meta=pl.read_parquet(path,columns=['molecule_id','instrument_type']).with_columns(
        pl.col('molecule_id').cast(pl.String))
    if meta.height!=q.height or meta['molecule_id'].to_list()!=q['molecule_id'].to_list():
        raise ValueError('Instrument metadata no longer aligns row-for-row with prepared spectra')
    return q.with_columns(meta['instrument_type'].cast(pl.String).alias('instrument_type'))

def instrument_mass_family(instrument):
    text=str(instrument or '').casefold().replace('−','-')
    if 'tims' in text:return 'tims',5.
    if 'qtof' in text or 'q-tof' in text:return 'qtof',6.
    if 'qft' in text or 'orbitrap' in text or 'ft-icr' in text:return 'ft',1.5
    if 'qq' in text or 'triple quad' in text or 'triple-quadrupole' in text:return 'qq',250.
    if 'iontrap' in text or 'ion trap' in text or 'linear ion trap' in text or 'lit' in text:return 'iontrap',250.
    return 'unknown',10.

def estimate_neutral_mass(rows,outlier_ppm=50.):
    """Estimate neutral mass while treating nominal QQ scans as low precision.

    Instrument precision weights precursor observations only. Every MS/MS row
    remains available to downstream spectral scoring.
    """
    observations=[]
    for index,row in enumerate(rows):
        try:
            mz=float(row['precursor_mz']);parsed=adduct(row['adduct'])
            if not np.isfinite(mz) or mz<=0 or parsed is None:continue
            n,delta,z=parsed;mass=float(neutral_mass(mz,row['adduct']))
            if not np.isfinite(mass) or mass<=0:continue
            family,sigma=instrument_mass_family(row.get('instrument_type'))
            nominal_unknown=(family=='unknown' and abs(mz-round(mz))<=1e-6)
            if nominal_unknown:family,sigma='unknown_coarse',250.
            variance=(mz*abs(z)/n*sigma*1e-6)**2
            observations.append({'row_index':index,'mass':mass,'family':family,'sigma_ppm':sigma,
                'weight':1./max(variance,1e-30),
                'coarse_integer':family in ('qq','iontrap','unknown_coarse') and abs(mz-round(mz))<=1e-6})
        except (KeyError,TypeError,ValueError,OverflowError):
            continue
    if not observations:raise ValueError('No valid precursor/adduct pair for neutral-mass estimate')
    low={'qq','iontrap','unknown_coarse'};precise=[x for x in observations if x['family'] not in low]
    anchor_rows=precise or observations;ordered=sorted(anchor_rows,key=lambda x:x['mass'])
    half=sum(x['weight'] for x in ordered)/2.;cumulative=0.;anchor=ordered[-1]['mass']
    for item in ordered:
        cumulative+=item['weight']
        if cumulative>=half:anchor=item['mass'];break
    kept=[x for x in observations if abs(x['mass']/anchor-1)*1e6<=outlier_ppm]
    if not kept:kept=anchor_rows
    mass=sum(x['mass']*x['weight'] for x in kept)/sum(x['weight'] for x in kept)
    low_resolution_only=not precise
    search_ppm=max(30.,.5/mass*1e6) if low_resolution_only else 30.
    return {'neutral_mass':float(mass),'anchor_mass':float(anchor),'search_ppm':float(search_ppm),
        'search_halfwidth_da':float(max(.003,mass*search_ppm*1e-6)),
        'low_resolution_only':low_resolution_only,'observations':observations,
        'kept_row_indices':[x['row_index'] for x in kept],
        'rejected_row_indices':[x['row_index'] for x in observations if x not in kept],
        'coarse_integer_row_indices':[x['row_index'] for x in observations if x['coarse_integer']]}

def run(test,assets,model,cache,out,budget_seconds=28800):
    start=time.monotonic();out=Path(out);out.mkdir(parents=True,exist_ok=True)
    q,input_repairs=prepare_queries(test);expected=set(q['molecule_id']);cache_receipt=load_structure_cache(cache) if cache else None
    engine=SafeEngine(assets,model);predictions=[];query_reports=[]
    tmp=out/'submission.pending.csv'
    try:
        with tmp.open('w',newline='') as stream:
            writer=csv.DictWriter(stream,fieldnames=['molecule_id','smiles']);writer.writeheader()
            for group in sorted(q.partition_by('molecule_id',maintain_order=True),key=lambda g:g['molecule_id'][0]):
                mid=group['molecule_id'][0];spectra=group.to_dicts();t=time.monotonic()
                masses=[neutral_mass(r['precursor_mz'],r['adduct']) for r in spectra];valid=[v for v in masses if np.isfinite(v) and v>0]
                if not valid:raise ValueError('All adducts unparseable for '+mid)
                mass=float(np.median(valid));records=engine.candidates(engine.catalogue,mass);summaries=engine.neighbours(spectra)
                # Preserve a cheap, scientifically related completion path if
                # an unseen input is much larger than the public execution.
                degraded=time.monotonic()-start>budget_seconds
                if degraded:
                    score=np.zeros(len(records))
                    for neighbours,direct in summaries:score+=[direct.get(r['key'],0.) for r in records]
                    order=sorted(range(len(records)),key=lambda i:(-score[i],abs(float(rdMolDescriptors.CalcExactMolWt(Chem.MolFromSmiles(records[i]['output_smiles'])))-mass),i))
                    guesses=[records[i]['output_smiles'] for i in order[:25]]
                else:guesses,features,fusion=engine.rank(records,mass,spectra,summaries)
                keys=[official_key(s) for s in guesses]
                assert None not in keys and len(keys)==len(set(keys)) and 1<=len(keys)<=25
                row={'molecule_id':mid,'smiles':';'.join(guesses)};writer.writerow(row);stream.flush();predictions.append(row)
                query_reports.append({'molecule_id':mid,'candidates':len(records),'spectra':len(spectra),'degraded':degraded,'seconds':time.monotonic()-t})
                if len(predictions)%8==0:print(json.dumps({'molecules':len(predictions),'seconds':time.monotonic()-start}),flush=True)
                del records,summaries,guesses,keys
                if not degraded:del features,fusion
                gc.collect()
        reread=pl.read_csv(tmp,schema_overrides={'molecule_id':pl.String,'smiles':pl.String})
        assert len(predictions)==len(expected) and set(reread['molecule_id'])==expected and reread['molecule_id'].n_unique()==len(expected)
        assert not any(reread[c].null_count() for c in reread.columns)
        tmp.replace(out/'submission.csv')
        report={'status':'passed','version':'2026-11-18.frozen_fragment.execution_repair.v3','molecules':len(expected),'spectra':q.height,
            'all_ids_once':True,'all_smiles_valid':True,'metric_unique_candidates':True,'fit_calls':0,'query_labels_read':False,
            'fixed_query_count_assumption':False,'predictions_embedded':False,'candidate_matrices_retained_between_queries':False,
            'input_repairs':input_repairs,'chemistry_repairs':engine.repairs,'fallback_molecules':sum(r['degraded'] for r in query_reports),
            'degraded':any(r['degraded'] for r in query_reports),'frozen_model_sha256':digest(model),'weights':{'analogue':.25,'fragment_ranker':.75},
            'structure_cache':cache_receipt,'input_sha256':digest(test),'submission_sha256':digest(out/'submission.csv'),
            'internet_required':False,'gpu_used':False,'pandas_imported':'pandas' in sys.modules,'seconds':time.monotonic()-start,
            'new_model_quality_claim':False,'hidden_rerun_passed':False,'queries':query_reports}
        (out/'submission_audit.json').write_text(json.dumps(report,indent=2));print(json.dumps({k:v for k,v in report.items() if k!='queries'},indent=2),flush=True)
        return report
    finally:engine.close()

def main():
    p=argparse.ArgumentParser()
    for n in ['test','assets','model','cache','out']:p.add_argument('--'+n,type=Path,required=True)
    a=p.parse_args();run(a.test,a.assets,a.model,a.cache,a.out)
if __name__=='__main__':main()
