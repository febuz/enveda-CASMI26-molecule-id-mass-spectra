"""Training-pool-contained, scaffold-separated ring-family MS router pilot."""
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import argparse,collections,gc,hashlib,importlib.util,json,multiprocessing,sys,time
assert importlib.util.find_spec('pandas') is None
import numpy as np
import polars as pl
import pyarrow.parquet as pq
from polars_catalogue_inference import identity_chunk
from ring_ontology import describe,FAMILIES
from numeric_contract import adduct
META=['log_precursor','negative','protonated','deprotonated','metal_adduct','log_peaks','entropy','base_fraction','mean_relative_mass','relative_sd','low_fragment_fraction','high_fragment_fraction']
FEATURES=META+[f'rel_{i}' for i in range(128)]+[f'loss_{i}' for i in range(128)]+[f'abs_{i}' for i in range(128)]

def features(row,noisy=False,seed=0):
    m=np.asarray(row['ms2_mzs'],float);v=np.asarray(row['ms2_normalized_intensities'],float);p=float(row['precursor_mz'])
    ok=np.isfinite(m)&np.isfinite(v)&(m>0)&(v>0)&(m<p+1)&(abs(m-p)>1);m,v=m[ok],v[ok]
    if noisy and len(v):
        rng=np.random.default_rng(seed);keep=rng.random(len(v))>=.1;m,v=m[keep],v[keep];m*=1+rng.normal(0,2e-6,len(m));v*=rng.lognormal(0,.15,len(v))
    if len(v):
        keep=v>=.005*v.max();m,v=m[keep],v[keep];o=np.argsort(-v,kind='stable')[:128];m,v=m[o],v[o]
    v=v/max(v.sum(),1e-12);rel=m/max(p,1);mean=v@rel;mode=str(row['adduct']);neg=float(str(row['ionization_mode']).lower().startswith('neg'))
    x=[np.log1p(p),neg,float(mode=='[M+H]+'),float(mode=='[M-H]-'),float('Na' in mode or 'K]' in mode),np.log1p(len(v)),
       float(-(v*np.log(v.clip(1e-20))).sum()/max(np.log(max(len(v),1)),1)),float(v.max()) if len(v) else 0.,float(mean),float(np.sqrt(v@((rel-mean)**2))),float(v[rel<.25].sum()),float(v[rel>.75].sum())]
    for values,scale in [(rel,1.),(p-m,512.),(m,1024.)]:
        bins=np.floor(values/scale*128).astype(int);ok=(bins>=0)&(bins<128);h=np.bincount(bins[ok],weights=np.sqrt(v[ok]),minlength=128).astype(np.float64);h/=max(np.linalg.norm(h),1e-12);x.extend(h)
    out=np.array(x,np.float32);assert len(out)==len(FEATURES) and np.isfinite(out).all();return out

def main():
    p=argparse.ArgumentParser()
    for n in ['train','prior','consumed','out']:p.add_argument('--'+n,type=Path,required=True)
    a=p.parse_args();a.out.mkdir(exist_ok=True);start=time.monotonic()
    fixtures={'CCO':'acyclic','c1ccccc1':'single_aromatic_ring','C1CCCCC1':'single_nonaromatic_carbocycle','N1CCCCC1':'single_nonaromatic_heterocycle',
        'c1ccc2ccccc2c1':'fused_aromatic','C1CCCCCCCCCCC1':'macrocycle','c1ccccc1-c1ccccc1':'multiple_unfused_rings'}
    for s,family in fixtures.items():assert describe(s)['ring_family']==family,(s,family)
    empty=features({'ms2_mzs':[],'ms2_normalized_intensities':[],'precursor_mz':400.,'adduct':'[M+H]+','ionization_mode':'positive'})
    assert empty[5]==0 and np.all(empty[len(META):]==0),'Empty measurement must not create synthetic peaks'
    outside=features({'ms2_mzs':[100.],'ms2_normalized_intensities':[1.],'precursor_mz':900.,'adduct':'[M+H]+','ionization_mode':'positive'})
    assert np.all(outside[len(META)+128:len(META)+256]==0),'Out-of-window loss histogram must be valid floating zeros'
    raw=pl.scan_parquet(a.train).with_row_index('source_row').select('source_row','normalized_smiles','inchikey14','adduct','ionization_mode','precursor_mz','ingest_lib')
    original=(raw.filter((pl.col('adduct')=='[M+H]+')&(pl.col('precursor_mz')>0)&(pl.col('precursor_mz')<=1000)).unique('inchikey14',keep='first')
        .with_columns(pl.col('inchikey14').hash(seed=20261116).alias('h')).sort('h').head(14032).collect(engine='streaming'))
    augmentation=(raw.filter(pl.col('adduct').is_in(['[M+H]+','[M-H]-'])).unique('normalized_smiles',keep='first')
        .with_columns(pl.col('normalized_smiles').hash(seed=202611182).alias('h')).sort('h').head(8448).collect(engine='streaming'))
    blocked=set(pl.read_parquet(a.prior/'external_labels.parquet',columns=['truth_key'])['truth_key']);blocked.update(pl.read_parquet(a.consumed/'sealed_fresh_labels.parquet',columns=['truth_key'])['truth_key'])
    public_hashes=set(json.loads((Path(__file__).parent/'reserved_public_identity_hashes.json').read_text()))
    with ProcessPoolExecutor(max_workers=3,mp_context=multiprocessing.get_context('spawn')) as pool:
        strings=augmentation['normalized_smiles'].to_list();parts=[strings[i:i+128] for i in range(0,len(strings),128)]
        for values in pool.map(identity_chunk,parts):blocked.update(v[0] for v in values if v)
        descriptions=list(pool.map(describe,original['normalized_smiles'].to_list(),chunksize=32))
    seen=set();selected=[];counts=collections.Counter();quota={'train':384,'development':96,'validation':96}
    for row,d in zip(original.iter_rows(named=True),descriptions):
        if d is None or d['metric_key'] in seen or d['metric_key'] in blocked or hashlib.sha256(d['metric_key'].encode()).hexdigest() in public_hashes:continue
        bucket=int(hashlib.sha256(('ringrouter-v1'+d['scaffold_group']).encode()).hexdigest()[:8],16)%100
        role='train' if bucket<70 else 'development' if bucket<85 else 'validation'
        if counts[(role,d['ring_family'])]>=quota[role]:continue
        counts[(role,d['ring_family'])]+=1;seen.add(d['metric_key']);selected.append({**row,**d,'role':role})
    assert len(selected)>1000,len(selected);meta=pl.DataFrame(selected)
    roles={role:set(meta.filter(pl.col('role')==role)['scaffold_group']) for role in quota}
    for x,y in [('train','development'),('train','validation'),('development','validation')]:assert not roles[x]&roles[y]
    parents={r['source_row']:r for r in selected};wanted=np.array(sorted(parents));offset=0;rows=[];parent_rows=[]
    for batch in pq.ParquetFile(a.train).iter_batches(batch_size=2048,columns=['ms2_mzs','ms2_normalized_intensities']):
        lo,hi=np.searchsorted(wanted,[offset,offset+len(batch)])
        if hi>lo:
            peaks=pl.from_arrow(batch.take(wanted[lo:hi]-offset)).to_dicts()
            for idx,values in zip(wanted[lo:hi],peaks):
                parent=parents[int(idx)];r={**parent,**values};parent_rows.append(r)
                variants=['real','noise'] if parent['role']=='train' else ['real']
                if parent['role']=='validation':variants.append('noise_validation')
                for variant in variants:
                    x=features(r,noisy=variant!='real',seed=int(idx)+20261118)
                    rows.append({'metric_key':parent['metric_key'],'scaffold_group':parent['scaffold_group'],'role':parent['role'],'source':parent['ingest_lib'],
                        'ring_family':parent['ring_family'],'label':parent['class_id'],'variant':variant,'weight':.5 if parent['role']=='train' else 1.,**dict(zip(FEATURES,x.tolist()))})
        offset+=len(batch)
    frame=pl.DataFrame(rows).with_row_index('row_id');frame.write_parquet(a.out/'ring_router_features.parquet',compression='zstd')
    pl.DataFrame(parent_rows).write_parquet(a.out/'ring_router_measured_parents.parquet',compression='zstd')
    report={'status':'prepared_ring_family_router','families':FAMILIES,'features':FEATURES,'metadata_features':META,'role_family_counts':{role:{family:counts[(role,family)] for family in FAMILIES} for role in quota},
        'parents':len(selected),'spectra_feature_rows':frame.height,'identity_overlap':0,'scaffold_group_overlap':0,'all_training_parent_keys_inside_prior_excluded14032_pool':True,
        'chemical_ontology_fixtures_passed':len(fixtures),'invalid_or_unsupported_pool_structures':sum(d is None for d in descriptions),
        'empty_and_out_of_window_histogram_regressions_passed':True,'empty_spectra_imputed_with_fake_peaks':False,
        'entire_augmentation8448_superset_excluded':True,'old_augmentation_locked_file_opened':False,'new_strict256_inputs_mounted':False,'new_model_accuracy_measured':False,
        'positive_mode_pilot_only':True,'scaffold_rule':'Nonempty atom-specific Murcko; acyclic full generic graph topology; all acquisitions/noise grouped with parent.',
        'query_features_only':'Observed peaks, precursor, adduct/polarity; no query truth, scaffold label, source name or structure in model features',
        'source_file_sha256':hashlib.file_digest(a.train.open('rb'),'sha256').hexdigest(),'pandas_imported':'pandas' in sys.modules,'seconds':time.monotonic()-start}
    (a.out/'ring_data_report.json').write_text(json.dumps(report,indent=2));print(json.dumps({k:v for k,v in report.items() if k not in ['features']},indent=2),flush=True)
if __name__=='__main__':main()
