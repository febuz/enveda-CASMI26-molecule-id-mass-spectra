"""Curate pinned measured MSnLib acquisitions; new identities are not auto-trained."""
from pathlib import Path
import argparse,collections,gc,hashlib,importlib.util,json,re,sys,time
assert importlib.util.find_spec('pandas') is None
import numpy as np
import polars as pl
from ring_ontology import describe

def normalize(record):return {re.sub('[^a-z0-9]','',str(k).lower()):v for k,v in record.items()}
def first(r,*names):
    for n in names:
        if n in r and r[n] is not None:return r[n]
    return None
def records(obj):
    if isinstance(obj,list):return obj
    if isinstance(obj,dict):
        for k in ['spectra','data','records','library']:
            if isinstance(obj.get(k),list):return obj[k]
    return []
def peaks(r):
    value=first(r,'peaks','peaksjson','spectrum')
    if isinstance(value,str):value=json.loads(value)
    if isinstance(value,list) and value:
        if isinstance(value[0],list):return np.asarray(value,float)[:,:2].T
        if isinstance(value[0],dict):return np.array([[first(normalize(x),'mz','mass'),first(normalize(x),'intensity','relativeintensity')] for x in value],float).T
    m=first(r,'mzs','mz','masscharge');v=first(r,'intensities','intensity')
    if isinstance(m,list) and isinstance(v,list):return np.array(m,float),np.array(v,float)
    raise ValueError('Numeric peak fields not recognized')

def main():
    p=argparse.ArgumentParser()
    for n in ['downloads','source','pilot','out']:p.add_argument('--'+n,type=Path,required=True)
    a=p.parse_args();a.out.mkdir(exist_ok=True);start=time.monotonic();source=json.loads(a.source.read_text());assert source['license']['id']=='cc-by-4.0'
    parent=pl.read_parquet(a.pilot/'ring_router_measured_parents.parquet',columns=['metric_key','role','scaffold_group'])
    rolemap=dict(parent.select('metric_key','role').iter_rows());scaffold_roles={}
    for role in ['development','validation']:scaffold_roles[role]=set(parent.filter(pl.col('role')==role)['scaffold_group'])
    items=[];files=[];skipped=collections.Counter();cache={};schema=[]
    for entry in source['files']:
        path=a.downloads/entry['key'];assert path.stat().st_size==entry['size']
        md5=hashlib.file_digest(path.open('rb'),'md5').hexdigest();assert entry['checksum']=='md5:'+md5
        text=path.read_text()
        try:raw=json.loads(text);entries=records(raw);storage_format='json'
        except json.JSONDecodeError as e:
            if e.msg!='Extra data':raise
            entries=[json.loads(line) for line in text.splitlines() if line.strip()];raw=None;storage_format='jsonl_in_json_extension'
        del text
        schema.append({'file':entry['key'],'storage_format':storage_format,'root_type':type(raw).__name__,'root_keys':list(raw)[:20] if isinstance(raw,dict) else [],
            'first_record_field_types':{k:type(v).__name__ for k,v in entries[0].items()} if entries and isinstance(entries[0],dict) else {},'source_records':len(entries)})
        for number,item in enumerate(entries):
            if not isinstance(item,dict):skipped['non_object_record']+=1;continue
            r=normalize(item);smiles=first(r,'smiles','canonicalsmiles','isosmiles','isomericsmiles')
            if not isinstance(smiles,str) or not smiles.strip():skipped['missing_structure']+=1;continue
            if smiles not in cache:cache[smiles]=describe(smiles)
            d=cache[smiles]
            if d is None:skipped['unsupported_structure']+=1;continue
            try:
                m,v=peaks(r);precursor=float(first(r,'precursormz','parentmass','precursormass','pepmass'))
                if not np.isfinite(precursor) or precursor<=0:raise ValueError('Invalid precursor')
                ok=np.isfinite(m)&np.isfinite(v)&(m>0)&(v>0);m,v=m[ok],v[ok]
                if not len(m):raise ValueError('Empty measured peaks')
            except (ValueError,TypeError,IndexError,json.JSONDecodeError):skipped['unrecognized_or_invalid_spectrum']+=1;continue
            role=rolemap.get(d['metric_key']);category='extra_acquisition_training_identity' if role=='train' else 'held_out_pilot_identity' if role else 'outside_pilot_requires_split_review'
            if d['scaffold_group'] in scaffold_roles['development']|scaffold_roles['validation']:category='held_out_pilot_scaffold'
            mode='negative' if '_neg_' in entry['key'] else 'positive';adduct=first(r,'adduct','precursortype','iontype')
            uid=first(r,'usi','spectrumid','spectrumidentifier','id') or f"msnlib21105617:{entry['key']}:{number}"
            items.append({'source_record_id':str(uid),'source_file':entry['key'],'source_row':number,'source_doi':'10.5281/zenodo.21105617','license':'CC BY4.0',
                'normalized_smiles':smiles,'metric_key':d['metric_key'],'scaffold_group':d['scaffold_group'],'ring_family':d['ring_family'],'role':category,
                'precursor_mz':precursor,'adduct':str(adduct) if adduct is not None else None,'ionization_mode':mode,
                'collision_energy_as_supplied':json.dumps(first(r,'collisionenergy','collisionenergyev','ce')),'instrument_as_supplied':json.dumps(first(r,'instrument','instrumenttype')),
                'ms2_mzs':m.tolist(),'ms2_normalized_intensities':(v/v.max()).tolist(),'spectrum_kind':'public_library_measured_MS2','annotation_is_inhouse_confirmed':False})
        files.append({'file':entry['key'],'bytes':path.stat().st_size,'md5':md5,'sha256':hashlib.file_digest(path.open('rb'),'sha256').hexdigest()});del raw,entries;gc.collect()
    families={};roles={}
    if items:
        frame=pl.DataFrame(items);frame.write_parquet(a.out/'msnlib_ring_index.parquet',compression='zstd')
        eligible=frame.filter(pl.col('role')=='extra_acquisition_training_identity');eligible.write_parquet(a.out/'eligible_existing_training_acquisitions.parquet',compression='zstd')
        families={r['ring_family']:{'spectra':r['spectra'],'identities':r['identities']} for r in frame.group_by('ring_family').agg(pl.len().alias('spectra'),pl.col('metric_key').n_unique().alias('identities')).to_dicts()}
        roles={r['role']:{'spectra':r['spectra'],'identities':r['identities']} for r in frame.group_by('role').agg(pl.len().alias('spectra'),pl.col('metric_key').n_unique().alias('identities')).to_dicts()}
    report={'status':'curated_measured_ring_index' if items else 'source_downloaded_schema_requires_review','source':source['metadata_url'],'license':'CC BY4.0',
        'files':files,'schema':schema,'accepted_spectra':len(items),'accepted_metric_identities':len({r['metric_key'] for r in items}),'skipped':dict(skipped),
        'families':families,'roles':roles,'new_identity_training_allowed':False,'models_fitted':False,'classification_or_identification_gain_measured':False,
        'heldout_acquisitions_excluded_from_eligible_training_file':True,'source_structures_are_labels_for_training_or_curation_only':True,
        'foundation_pretraining_overlap':'Unresolved; FIORA uses MSnLib, so this source is not treated as independent validation',
        'pandas_imported':'pandas' in sys.modules,'seconds':time.monotonic()-start}
    (a.out/'ring_external_report.json').write_text(json.dumps(report,indent=2,allow_nan=False));print(json.dumps(report,indent=2),flush=True)
if __name__=='__main__':main()
