"""T4 functional/parity validation and small training-only predicted library."""
from pathlib import Path
import argparse,csv,gc,hashlib,importlib.util,json,sys,time
assert importlib.util.find_spec('pandas') is None
import numpy as np
import polars as pl
import torch
from fiora_native import NativeFiora,cosine,read_mgf

def main():
    p=argparse.ArgumentParser()
    for name in ['source','artifacts','training','out']:p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args();a.out.mkdir(exist_ok=True);start=time.monotonic()
    assert torch.cuda.is_available() and 'T4' in torch.cuda.get_device_name(0)
    torch.set_num_threads(2);torch.backends.cuda.matmul.allow_tf32=False
    engine=NativeFiora(a.source,a.artifacts);expected=read_mgf(a.source/'examples/expected_output.mgf')
    examples=list(csv.DictReader((a.source/'examples/example_input.csv').open()));checks=[]
    for row in examples:
        mol=engine.molecule(row['SMILES'],row['Name']);mz,v=engine.predict(mol,row['Name'],row['Precursor_type'],float(row['CE']),centroid=False)
        assert row['Name'] in expected,{'expected_titles':list(expected),'title':row['Name']}
        reference=expected[row['Name']][1];score=cosine(mz,v,reference[:,0],reference[:,1]);checks.append({'name':row['Name'],'sqrt_cosine_to_publisher':score,'predicted_peaks':len(mz)})
        del mol;gc.collect()
    passed=all(r['sqrt_cosine_to_publisher']>.99 for r in checks)
    report={'status':'passed_native_forward_parity' if passed else 'failed_publisher_output_parity','checks':checks,'gpu':torch.cuda.get_device_name(0),
        'strict_state_loading':True,'training_library':'MSnLib v7','source_revision':'e19ef82c9a6cb9dbac92bce23e914008f1aeb44e','decoder_source_sha256':engine.decoder_source_sha256,
        'publisher_parity_representation':'Raw fragment-level entries including repeated masses; training library separately sums duplicate masses into centroids.',
        'pandas_imported':'pandas' in sys.modules,'identification_accuracy_measured':False,'new_locked_labels_read':False,
        'energy_unit':'Publisher-native HCD CE values; no asserted conversion to eV or NCE','production_promoted':False,'colab_tested':False}
    rows=[]
    if passed:
        training=pl.read_parquet(a.training).filter(pl.col('augmentation')=='real')
        training=training.with_columns(pl.col('metric_key').hash(seed=20261118).alias('order')).sort('order').head(24)
        for row in training.iter_rows(named=True):
            mol=engine.molecule(row['normalized_smiles'],row['metric_key'])
            for energy in [10,20,40]:
                mz,v=engine.predict(mol,row['metric_key'],row['adduct'],energy)
                rows.append({'metric_key':row['metric_key'],'smiles':row['normalized_smiles'],'adduct':row['adduct'],'native_HCD_CE':energy,
                    'ms2_mzs':mz.tolist(),'ms2_normalized_intensities':v.tolist(),'spectrum_kind':'FIORA_prediction_not_measurement','source':'FIORA MSnLib v7 v1.0.0'})
            del mol;gc.collect()
        pl.DataFrame(rows).write_parquet(a.out/'training_only_forward_spectra.parquet',compression='zstd')
    report.update(predicted_training_identities=24 if rows else 0,predicted_training_spectra=len(rows),seconds=time.monotonic()-start,
        peak_gpu_allocated_bytes=torch.cuda.max_memory_allocated())
    assert not report['pandas_imported'];(a.out/'fiora_functional_report.json').write_text(json.dumps(report,indent=2,allow_nan=False));print(json.dumps(report,indent=2),flush=True)
    del engine;gc.collect();torch.cuda.empty_cache()

if __name__=='__main__':main()
