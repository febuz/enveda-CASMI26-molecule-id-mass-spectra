"""Remote real-structure storage/numerical benchmark; no accuracy/ML training claim."""
from pathlib import Path
import argparse,gc,hashlib,importlib.util,json,resource,sys,time
assert importlib.util.find_spec('pandas') is None
import numpy as np
import polars as pl
import pyarrow as pa
import rdkit
from rdkit import Chem,DataStructs,RDLogger
from rdkit.Chem import rdFingerprintGenerator
assert rdkit.__version__=='2026.03.3';RDLogger.DisableLog('rdApp.*')


def main():
    parser=argparse.ArgumentParser()
    for name in ['assets','benchmark','out']:parser.add_argument('--'+name,type=Path,required=True)
    a=parser.parse_args();a.out.mkdir(exist_ok=True);started=time.monotonic();temporary=a.out/'temporary';temporary.mkdir(exist_ok=True)
    frame=pl.read_parquet(a.assets/'training_candidate_catalog.parquet',columns=['smiles']).head(8192)
    gen=rdFingerprintGenerator.GetMorganGenerator(radius=2,fpSize=4096,includeChirality=False);packed=[];raw=[];fallbacks=0
    t=time.monotonic()
    for (original,) in frame.iter_rows():
        mol=Chem.MolFromSmiles(original)
        assert mol is not None
        fp=gen.GetFingerprint(mol);bits=np.zeros(4096,dtype=np.uint8);DataStructs.ConvertToNumpyArray(fp,bits)
        packed.append(np.packbits(bits,bitorder='little'));raw.append(original)
    packed=np.stack(packed);preparation_seconds=time.monotonic()-t
    dense=np.unpackbits(packed,axis=1,bitorder='little').astype(np.float32);assert dense.shape==(len(packed),4096)
    assert np.array_equal(np.packbits(dense.astype(np.uint8),axis=1,bitorder='little'),packed)
    trials=[]
    for codec in ['uncompressed','snappy','lz4','zstd']:
        table=pl.DataFrame({'smiles':raw,'packed_fp':list(map(bytes,packed))});path=temporary/(codec+'.parquet')
        t=time.monotonic();table.write_parquet(path,compression=codec);write_seconds=time.monotonic()-t
        timings=[]
        for repeat in range(3):
            t=time.monotonic();reloaded=pl.read_parquet(path);repacked=np.frombuffer(b''.join(reloaded['packed_fp'].to_list()),dtype=np.uint8).reshape(packed.shape)
            assert np.array_equal(repacked,packed);assert reloaded['smiles'].to_list()==raw
            timings.append(time.monotonic()-t);del reloaded,repacked;gc.collect()
        trials.append({'format':'packed_parquet_'+codec,'bytes':path.stat().st_size,'write_seconds':write_seconds,'read_median_seconds':float(np.median(timings)),'all_bits_and_structure_order_exact':True,'warm_cache_read_repetitions':3})
        if codec=='zstd':
            import shutil
            shutil.copyfile(path,a.out/'structure_fingerprints_packed.parquet')
        del table;path.unlink()
    for name,array,compress in [('packed_npy',packed,False),('packed_npz',packed,True),('dense_float32_npy',dense,False)]:
        path=temporary/(name+('.npz' if compress else '.npy'));t=time.monotonic()
        if compress:np.savez_compressed(path,fp=array)
        else:np.save(path,array,allow_pickle=False)
        write_seconds=time.monotonic()-t;timings=[]
        for _ in range(3):
            t=time.monotonic()
            if compress:
                with np.load(path,allow_pickle=False) as archive:reloaded=archive['fp'];assert np.array_equal(reloaded,array)
            else:
                reloaded=np.load(path,allow_pickle=False,mmap_mode='r');assert np.array_equal(reloaded,array)
            timings.append(time.monotonic()-t);del reloaded;gc.collect()
        trials.append({'format':name,'bytes':path.stat().st_size,'write_seconds':write_seconds,'read_median_seconds':float(np.median(timings)),'all_values_exact':True,'warm_cache_read_repetitions':3});path.unlink()
    ids=np.random.default_rng(20261118).choice(len(packed),size=min(32,len(packed)),replace=False);query=dense[ids];query_packed=packed[ids]
    t=time.monotonic();intersection=dense@query.T;denominator=dense.sum(1)[:,None]+query.sum(1)[None,:]-intersection
    expected=np.divide(intersection,denominator,out=np.zeros_like(intersection),where=denominator>0);dense_seconds=time.monotonic()-t
    lookup=np.array([i.bit_count() for i in range(256)],np.uint8);counts=lookup[packed].sum(1);packed_scores=[];t=time.monotonic()
    for q in query_packed:
        inter=lookup[np.bitwise_and(packed,q)].sum(1).astype(np.float32);union=(counts+lookup[q].sum()).astype(np.float32)-inter
        packed_scores.append(np.divide(inter,union,out=np.zeros_like(inter),where=union>0))
    observed=np.stack(packed_scores,axis=1);packed_seconds=time.monotonic()-t
    assert np.array_equal(observed,expected)
    assert np.array_equal(np.argsort(-expected,axis=0,kind='stable')[:25],np.argsort(-observed,axis=0,kind='stable')[:25])
    spectra=pl.read_parquet(a.benchmark/'external_measured_queries.parquet',columns=['ms2_mzs'])
    mz=np.concatenate([np.asarray(v,float) for v in spectra['ms2_mzs'].to_list()]);mz=mz[np.isfinite(mz)&(mz>0)];fidelity={}
    for name,v in [('float32',mz.astype(np.float32).astype(np.float64)),('float16',mz.astype(np.float16).astype(np.float64))]:
        err=abs(v-mz);fidelity[name]={'max_absolute_da_error':float(err.max()),'max_ppm_error':float((err/mz*1e6).max()),'fraction_exceeding_fragment_tolerance':float((err>np.maximum(.003,20e-6*mz)).mean())}
    if mz.max()*1e6<np.iinfo(np.uint32).max:
        scaled=np.rint(mz*1e6).astype(np.uint32);error=abs(scaled.astype(np.float64)/1e6-mz);assert error.max()<=.500001e-6
        fidelity['scaled_uint32_microda']={'max_absolute_da_error':float(error.max()),'max_ppm_error':float((error/mz*1e6).max()),'range_validated':True,'lossless':False,'prediction_parity_tested':False}
    report={'status':'passed_storage_and_numerical_parity','molecules':len(packed),'fingerprint_bits':4096,'packed_memory_bytes':packed.nbytes,'dense_float32_memory_bytes':dense.nbytes,
        'ram_reduction_factor':dense.nbytes/packed.nbytes,'bit_roundtrip_exact':True,'candidate_tanimoto_scores_exact':True,'all32_top25_orders_identical':True,
        'dense_tanimoto_seconds':dense_seconds,'packed_tanimoto_seconds':packed_seconds,'fingerprint_preparation_seconds':preparation_seconds,'codec_trials':trials,
        'peak_mass_numeric_fidelity':fidelity,'peak_mass_values':len(mz),'raw_smiles_fallbacks':fallbacks,'pandas_imported':'pandas' in sys.modules,
        'gpu_used':False,'model_or_ranking_accuracy_measured':False,'production_promoted':False,'runtime_scope':'Warm-cache storage and exact fingerprint scoring on real candidate structures; not full CASMI inference, not cold cloud I/O.',
        'input_structure_source':'Existing training_candidate_catalog raw SMILES; no query IDs or predictions in new fingerprint sidefile',
        'fingerprint_representation':'Exactly the stored raw SMILES, radius2,4096 bits, no chirality; no implicit tautomer canonicalization',
        'seconds':time.monotonic()-started,'peak_rss_mib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024}
    (a.out/'sidefile_manifest.json').write_text(json.dumps({'file':'structure_fingerprints_packed.parquet','sha256':hashlib.file_digest((a.out/'structure_fingerprints_packed.parquet').open('rb'),'sha256').hexdigest(),
        'rows':len(packed),'bitorder':'little','fp_bits':4096,'radius':2,'includeChirality':False,'columns':['smiles','packed_fp'],'labels':False,'predictions':False},indent=2))
    assert not report['pandas_imported'];(a.out/'compression_report.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2),flush=True)
    temporary.rmdir();del dense,packed,query,query_packed,frame,spectra;gc.collect();pa.default_memory_pool().release_unused()


if __name__=='__main__':main()
