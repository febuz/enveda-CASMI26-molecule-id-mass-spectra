"""New identity confirmation and fixed stress panel; no model/fusion selection."""
from pathlib import Path
import argparse
import hashlib
import importlib.util
import json
import sys
import time

assert importlib.util.find_spec('pandas') is None
import numpy as np
import polars as pl
import pyarrow.parquet as pq
from polars_catalogue_inference import FrozenEngine, identity_chunk, build_expanded_cache, official_key, query_groups, digest
from ranking_quality_runner import evaluate
from numeric_contract import KNOWN_IDENTITIES


def sample_inputs(train, prior, engine, out):
    reserved = set(pl.read_parquet(prior, columns=['truth_key'])['truth_key'])
    columns = ['source_row','ingest_lib','normalized_smiles','inchikey14','adduct','ionization_mode','precursor_mz']
    allmeta = pl.scan_parquet(train).with_row_index('source_row').select(columns)
    earlier = (allmeta.filter((pl.col('adduct')=='[M+H]+')&(pl.col('precursor_mz')<=1000)&(pl.col('precursor_mz')>0))
        .unique('inchikey14',keep='first').with_columns(pl.col('inchikey14').hash(seed=20261116).alias('selection_hash'))
        .sort('selection_hash').head(14000).collect(engine='streaming'))
    strings = earlier['normalized_smiles'].to_list()
    unknown = [s for s in strings if s not in KNOWN_IDENTITIES]
    chunks = [unknown[i:i+128] for i in range(0,len(unknown),128)]
    for chunk, values in zip(chunks,engine.pool.map(identity_chunk,chunks)):
        KNOWN_IDENTITIES.update({s:v for s,v in zip(chunk,values) if v})
    reserved.update(KNOWN_IDENTITIES[s][0] for s in strings if s in KNOWN_IDENTITIES)
    extra = set(json.loads((Path(__file__).parent/'reserved_public_identity_hashes.json').read_text()))
    meta = (allmeta.filter(pl.col('adduct').is_in(['[M+H]+','[M-H]-','[M+Na]+','[M+NH4]+','[M+K]+','[M+CH2O2-H]-','[M+Cl]-']))
            .sort('source_row').unique('inchikey14',keep='first',maintain_order=True)
            .with_columns(pl.col('inchikey14').hash(seed=202611171).alias('selection_hash'))
            .sort('selection_hash').collect(engine='streaming'))
    selected = [];used = set(reserved)
    for natural_source, limit in [(True,64),(False,128)]:
        pool = meta.filter(pl.col('ingest_lib')=='enveda-np-examples') if natural_source else meta.filter(pl.col('ingest_lib')!='enveda-np-examples')
        for row in pool.iter_rows(named=True):
            key = official_key(row['normalized_smiles'])
            if not key or key in used or hashlib.sha256(key.encode()).hexdigest() in extra:
                continue
            used.add(key);selected.append({**row,'truth_key':key,'molecule_id':f'fresh_{len(selected):06d}'})
            if len(selected)>=limit:break
    assert len(selected)==128
    labels=pl.DataFrame([{'molecule_id':r['molecule_id'],'truth_key':r['truth_key'],'smiles':r['normalized_smiles'],
                          'ingest_source':r['ingest_lib']} for r in selected])
    labels.write_parquet(out/'sealed_fresh_labels.parquet')
    ids=np.array(sorted(r['source_row'] for r in selected),dtype=np.int64);lookup={r['source_row']:r for r in selected}
    rows=[];offset=0
    for batch in pq.ParquetFile(train).iter_batches(batch_size=4096,columns=['ms2_mzs','ms2_normalized_intensities']):
        lo,hi=np.searchsorted(ids,[offset,offset+len(batch)])
        if hi>lo:
            values=pl.from_arrow(batch.take(ids[lo:hi]-offset)).to_dicts()
            for source_row,peaks in zip(ids[lo:hi],values):
                r=lookup[int(source_row)];rows.append({k:r[k] for k in ['molecule_id','adduct','ionization_mode','precursor_mz']}|peaks)
        offset+=len(batch)
    queries=pl.DataFrame(rows).sort('molecule_id');assert queries.height==128
    queries.write_parquet(out/'fresh_queries.parquet')
    (out/'fresh_split_manifest.json').write_text(json.dumps({'seed':202611171,'identities':128,
        'reserved_prior_metric_identities':len(reserved),'earlier_identity_overlap':len(set(labels['truth_key'])&reserved),
        'earlier_neural_raw_preselection_excluded':14000,'queries_sha256':digest(out/'fresh_queries.parquet'),
        'labels_sha256':digest(out/'sealed_fresh_labels.parquet'),
        'scope':'Fresh own-evaluation IDs; targets already in catalogue. Foundation pretraining exposure not established.'},indent=2))
    return queries,labels


def add_protected(predictions):
    base={r['molecule_id']:r['smiles'].split(';') for r in predictions['baseline']};result=[]
    for row in predictions['expanded']:
        sequence=base[row['molecule_id']][:1]+row['smiles'].split(';')+base[row['molecule_id']][1:]
        chosen=[];seen=set()
        for s in sequence:
            key=official_key(s)
            if key in seen:continue
            chosen.append(s);seen.add(key)
            if len(chosen)==25:break
        result.append({'molecule_id':row['molecule_id'],'smiles':';'.join(chosen)})
    predictions['protected1']=result
    return predictions


def main():
    p=argparse.ArgumentParser()
    for name in ['assets','model','out','catalog','train','prior']:p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--mode');p.add_argument('--benchmark');a=p.parse_args();a.out.mkdir(exist_ok=True);started=time.monotonic()
    (a.out/'frozen_confirmation_plan.json').write_text(json.dumps({'identities':128,'seed':202611171,
        'primary':'expanded vs baseline, fixed model and30ppm', 'secondary':'protect baseline top1; no post-confirmation selection',
        'stress':['mz_5ppm','intensity_sigma02','weak_peak_drop25'],'stress_identities':32,
        'model_fit':False,'no_hidden_test':True,'catalogue_targets_preexist':True},indent=2))
    engine=FrozenEngine(a.assets,a.model)
    try:
        queries,labels=sample_inputs(a.train,a.prior,engine,a.out)
        (a.out/'reference_exclusion.json').write_text(json.dumps(engine.exclude_validation(labels),indent=2))
        expanded=build_expanded_cache(a.catalog,query_groups(queries),a.out/'expanded_cache')
        predictions=add_protected(engine.infer(queries,a.out/'clean',expanded))
        stress_ids=sorted(queries['molecule_id'].to_list(),key=lambda s:hashlib.sha256(s.encode()).hexdigest())[:32]
        stress_predictions={}
        for kind in ['mz_5ppm','intensity_sigma02','weak_peak_drop25']:
            rng=np.random.default_rng(202611171);rows=[]
            for row in queries.filter(pl.col('molecule_id').is_in(stress_ids)).to_dicts():
                mz=np.array(row['ms2_mzs'],float);v=np.array(row['ms2_normalized_intensities'],float)
                if kind=='mz_5ppm':mz*=1+rng.normal(0,5e-6,len(mz))
                elif kind=='intensity_sigma02':v*=np.exp(rng.normal(0,.2,len(v)))
                else:
                    keep=np.ones(len(v),bool);keep[np.argsort(v,kind='stable')[:len(v)//4]]=False;mz=mz[keep];v=v[keep]
                rows.append({**row,'ms2_mzs':mz.tolist(),'ms2_normalized_intensities':v.tolist()})
            stress_predictions[kind]=add_protected(engine.infer(pl.DataFrame(rows),a.out/kind,expanded))
        # No labels are passed to inference; only now compute ranking metrics.
        metrics={};per={}
        for name,pred in predictions.items():metrics[name],per[name]=evaluate(pred,labels)
        base=np.array([r['rr'] for r in per['baseline']]);rng=np.random.default_rng(202611171);index=rng.integers(0,len(base),size=(4000,len(base)))
        comparisons={}
        for name in ['expanded','protected1']:
            delta=np.array([r['rr'] for r in per[name]])-base
            comparisons[name]={'mrr_delta':float(delta.mean()),'paired_delta_ci95':np.quantile(delta[index].mean(1),[.025,.975]).tolist()}
        stress={}
        for kind,models in stress_predictions.items():
            stress[kind]={name:evaluate(pred,labels)[0] for name,pred in models.items()}
        clean32={name:evaluate([r for r in pred if r['molecule_id'] in stress_ids],labels)[0] for name,pred in predictions.items()}
        report={'status':'completed_fresh_confirmation','metrics':metrics,'paired_comparisons':comparisons,
            'clean_stress_subset':clean32,'stress':stress,'seconds':time.monotonic()-started,
            'pandas_imported':'pandas' in sys.modules,'production_promoted':False,'model_selection_on_confirmation':False}
        assert not report['pandas_imported'];(a.out/'fresh_confirmation_report.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2),flush=True)
    finally:engine.close()


if __name__=='__main__':main()
