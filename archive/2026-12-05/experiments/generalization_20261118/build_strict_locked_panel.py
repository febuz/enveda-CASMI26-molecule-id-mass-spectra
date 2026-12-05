"""Data-steward construction only: new outcomes never opened during selection."""
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import argparse,collections,gc,hashlib,importlib.util,json,multiprocessing,sys,time
assert importlib.util.find_spec('pandas') is None
import numpy as np
import polars as pl
import pyarrow.parquet as pq
from polars_catalogue_inference import identity_chunk,official_key,reference_exclusion_chunk,digest
from numeric_contract import KNOWN_IDENTITIES
from rdkit import Chem


def main():
    p=argparse.ArgumentParser()
    for name in ['train','assets','prior','consumed','out']:p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args();a.out.mkdir(exist_ok=True);start=time.monotonic()
    schema=pq.ParquetFile(a.train).schema_arrow.names
    fields=['source_row','ingest_lib','normalized_smiles','inchikey14','adduct','ionization_mode','precursor_mz']+[c for c in ['collision_energy_ev','instrument_type'] if c in schema]
    raw=pl.scan_parquet(a.train).with_row_index('source_row').select(fields)
    earlier=(raw.filter((pl.col('adduct')=='[M+H]+')&(pl.col('precursor_mz')>0)&(pl.col('precursor_mz')<=1000))
        .unique('inchikey14',keep='first').with_columns(pl.col('inchikey14').hash(seed=20261116).alias('h')).sort('h').head(14032).collect(engine='streaming'))
    # Regenerate a conservative superset of the augmentation preselection,
    # without opening its128 locked structures, spectra or labels.
    augmentation_pool=(raw.filter(pl.col('adduct').is_in(['[M+H]+','[M-H]-'])).unique('normalized_smiles',keep='first')
        .with_columns(pl.col('normalized_smiles').hash(seed=202611182).alias('h')).sort('h').head(8448).collect(engine='streaming'))
    forbidden_strings=sorted(set(earlier['normalized_smiles'])|set(augmentation_pool['normalized_smiles']))
    excluded=set(pl.read_parquet(a.prior/'external_labels.parquet',columns=['truth_key'])['truth_key'])
    excluded.update(pl.read_parquet(a.consumed/'sealed_fresh_labels.parquet',columns=['truth_key'])['truth_key'])
    public_hashes=set(json.loads((Path(__file__).parent/'reserved_public_identity_hashes.json').read_text()))
    with ProcessPoolExecutor(max_workers=3,mp_context=multiprocessing.get_context('spawn')) as pool:
        chunks=[forbidden_strings[i:i+128] for i in range(0,len(forbidden_strings),128)]
        for chunk,values in zip(chunks,pool.map(identity_chunk,chunks)):
            for s,value in zip(chunk,values):
                if value:KNOWN_IDENTITIES[s]=value;excluded.add(value[0])
        del earlier,augmentation_pool,forbidden_strings;gc.collect()
        meta=(raw.filter(pl.col('adduct').is_in(['[M+H]+','[M-H]-','[M+Na]+','[M+NH4]+','[M+K]+','[M+Cl]-']))
              .filter((pl.col('precursor_mz')>0)&(pl.col('precursor_mz')<=1200))
              .unique('inchikey14',keep='first').with_columns(pl.col('inchikey14').hash(seed=202611183).alias('h')).sort('h').collect(engine='streaming'))
        # Round-robin source/adduct buckets. No selection by model outcome.
        buckets=[f.to_dicts() for f in meta.partition_by(['ingest_lib','adduct'],maintain_order=True)]
        cursor=[0]*len(buckets);selected=[];used=set(excluded)
        while len(selected)<256:
            progress=False
            for i,bucket in enumerate(buckets):
                while cursor[i]<len(bucket):
                    row=bucket[cursor[i]];cursor[i]+=1;k=official_key(row['normalized_smiles'])
                    if not k or k in used or hashlib.sha256(k.encode()).hexdigest() in public_hashes:continue
                    used.add(k);selected.append({**row,'truth_key':k,'molecule_id':f'strict2_{len(selected):06d}'});progress=True;break
                if len(selected)==256:break
            if not progress:break
        assert len(selected)==256,len(selected)
        labels=pl.DataFrame([{'molecule_id':r['molecule_id'],'truth_key':r['truth_key'],'smiles':r['normalized_smiles'],'ingest_source':r['ingest_lib']} for r in selected])
        assert not(set(labels['truth_key'])&excluded)
        labels.write_parquet(a.out/'sealed_strict_labels.parquet',compression='zstd')
        # Give inference only the reference exclusion mask, never target keys.
        refs=pl.read_parquet(a.assets/'references.parquet',columns=['normalized_smiles']);strings=refs['normalized_smiles'].to_list()
        signatures={tuple(sorted(collections.Counter(atom.GetSymbol() for atom in Chem.MolFromSmiles(s).GetAtoms() if atom.GetAtomicNum()!=1).items())) for s in labels['smiles']}
        truthset=set(labels['truth_key']);parts=[(strings[i:i+512],signatures,truthset) for i in range(0,len(strings),512)]
        keep=np.concatenate(list(pool.map(reference_exclusion_chunk,parts)));np.save(a.out/'reference_keep_mask.npy',keep,allow_pickle=False)
    byrow={r['source_row']:r for r in selected};ids=np.array(sorted(byrow));rows=[];offset=0
    for batch in pq.ParquetFile(a.train).iter_batches(batch_size=2048,columns=['ms2_mzs','ms2_normalized_intensities']):
        lo,hi=np.searchsorted(ids,[offset,offset+len(batch)])
        if hi>lo:
            values=pl.from_arrow(batch.take(ids[lo:hi]-offset)).to_dicts()
            for idx,peaks in zip(ids[lo:hi],values):
                r=byrow[int(idx)];rows.append({k:r[k] for k in ['molecule_id','adduct','ionization_mode','precursor_mz']+ [c for c in ['collision_energy_ev','instrument_type'] if c in r]}|peaks)
        offset+=len(batch)
    query=pl.DataFrame(rows).sort('molecule_id');assert query.height==256
    query.write_parquet(a.out/'strict_queries.parquet',compression='zstd')
    report={'status':'prepared_strict_locked256','molecules':256,'source_adduct_round_robin':True,
        'excluded_prior_raw_pool_size':14032,'excluded_augmentation_raw_pool_superset':8448,'excluded_metric_identities':len(excluded),
        'prior_project_selection_identity_overlap':0,'augmentation_locked_file_opened':False,'model_or_accuracy_evaluation_performed':False,
        'new_label_values_printed':False,'reference_rows_excluded':int((~keep).sum()),'reference_mask_rows':len(keep),
        'files':{name:digest(a.out/name) for name in ['sealed_strict_labels.parquet','strict_queries.parquet','reference_keep_mask.npy']},
        'foundation_model_training_overlap':'Unknown for FIORA/MIST/DreaMS; not a universal pretraining-clean claim',
        'limitations':['Identity separation, not an MCES/scaffold-distance guarantee','Public spectral structures may have been seen by foundation models','No model decision may use this panel outcomes until all parameters are frozen'],
        'pandas_imported':'pandas' in sys.modules,'seconds':time.monotonic()-start}
    assert not report['pandas_imported'];(a.out/'strict_split_report.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2),flush=True)

if __name__=='__main__':main()
