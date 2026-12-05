"""Prepare identity/scaffold-separated measured/noise pilot; no fitting or efficacy claim."""
from pathlib import Path
import argparse,collections,gc,hashlib,importlib.util,json,sys,time
assert importlib.util.find_spec('pandas') is None
import numpy as np
import polars as pl
import pyarrow as pa
import pyarrow.parquet as pq
from rdkit import Chem,RDLogger
from rdkit.Chem.MolStandardize import rdMolStandardize
from rdkit.Chem.Scaffolds import MurckoScaffold
import rdkit
assert rdkit.__version__=='2026.03.3'
RDLogger.DisableLog('rdApp.*');TAUT=rdMolStandardize.TautomerEnumerator()


def identity(smiles):
    mol=Chem.MolFromSmiles(smiles)
    if mol is None:return None
    Chem.RemoveStereochemistry(mol);canonical=TAUT.Canonicalize(mol)
    key=Chem.MolToInchiKey(canonical).split('-')[0]
    scaffold=MurckoScaffold.MurckoScaffoldSmiles(mol=canonical,includeChirality=False)
    # Keep the whole acyclic class in the training role; do not pretend this
    # is an MCES distance split or a structurally balanced scaffold benchmark.
    group=scaffold or 'ACYCLIC'
    return key,group


def augment(mz,intensity,kind,seed,precursor):
    rng=np.random.default_rng(seed);m=np.asarray(mz,np.float64).copy();v=np.asarray(intensity,np.float64).copy()
    if kind in ['mz2ppm','mz5ppm','mixed']:
        ppm=2 if kind=='mz2ppm' else 5;m*=1+rng.normal(0,ppm*1e-6,len(m))
    if kind in ['intensity01','intensity02','mixed']:
        v*=rng.lognormal(0,.1 if kind=='intensity01' else .2,len(v))
    if kind in ['weak_drop10','weak_drop25','mixed']:
        drop=int(len(v)*(.1 if kind=='weak_drop10' else .25));keep=np.argsort(-v,kind='stable')[:max(1,len(v)-drop)];m=m[keep];v=v[keep]
    valid=np.isfinite(m)&np.isfinite(v)&(m>0)&(m<=precursor+1)&(v>0);m=m[valid];v=v[valid]
    assert len(m)>0;order=np.argsort(m,kind='stable');m=m[order];v=v[order]/v.max()
    return m.tolist(),v.astype(np.float32).tolist()


def main():
    p=argparse.ArgumentParser()
    for name in ['train','prior','consumed','out']:p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args();a.out.mkdir(exist_ok=True);started=time.monotonic()
    excluded=set()
    for label in [a.prior/'external_labels.parquet',a.consumed/'sealed_fresh_labels.parquet']:
        excluded.update(pl.read_parquet(label,columns=['truth_key'])['truth_key'])
    columns=['normalized_smiles','inchikey14','adduct','ionization_mode','precursor_mz','collision_energy_ev','instrument_type','ingest_lib']
    available=pq.ParquetFile(a.train).schema_arrow.names;columns=[c for c in columns if c in available]
    # Metadata only; no large local data or pandas conversion.
    meta=(pl.scan_parquet(a.train).with_row_index('source_row').select('source_row',*columns)
          .filter(pl.col('adduct').is_in(['[M+H]+','[M-H]-']))
          .unique('normalized_smiles',keep='first').with_columns(pl.col('normalized_smiles').hash(seed=202611182).alias('pick_hash'))
          .sort('pick_hash').head(8192).collect(engine='streaming'))
    quotas={'train':512,'development':128,'locked_test':128};pools={k:[] for k in quotas};seen=set();group_roles={};invalid=0
    for row in meta.iter_rows(named=True):
        result=identity(row['normalized_smiles'])
        if not result:invalid+=1;continue
        key,group=result
        if key in seen or key in excluded:continue
        bucket=int(hashlib.sha256(('augmentation-20261118'+group).encode()).hexdigest()[:8],16)%100
        role='train' if group=='ACYCLIC' or bucket<70 else 'development' if bucket<85 else 'locked_test'
        if len(pools[role])>=quotas[role]:continue
        if group in group_roles:assert group_roles[group]==role
        group_roles[group]=role;seen.add(key);pools[role].append({**row,'metric_key':key,'split':role,'scaffold_group':group})
        if all(len(pools[k])==quotas[k] for k in quotas):break
    assert all(len(pools[k])==quotas[k] for k in quotas),{k:len(v) for k,v in pools.items()}
    chosen={r['source_row']:r for values in pools.values() for r in values};allrows={};offset=0
    peakcols=['ms2_mzs','ms2_normalized_intensities']
    for batch in pq.ParquetFile(a.train).iter_batches(batch_size=2048,columns=peakcols):
        ids=sorted(i for i in chosen if offset<=i<offset+len(batch))
        if ids:
            selected=batch.take(pa.array([i-offset for i in ids])).to_pylist()
            for id,peaks in zip(ids,selected):allrows[id]={**chosen[id],**peaks}
        offset+=len(batch)
    assert len(allrows)==sum(quotas.values());variants=['real','mz2ppm','mz5ppm','intensity01','intensity02','weak_drop10','weak_drop25','mixed']
    saved={};images=a.out/'images';images.mkdir(exist_ok=True)
    for role in quotas:
        rows=[]
        for parent in pools[role]:
            raw=allrows[parent['source_row']]
            for number,kind in enumerate(variants if role=='train' else ['real']):
                m,v=augment(raw['ms2_mzs'],raw['ms2_normalized_intensities'],kind,raw['source_row']*31+number,raw['precursor_mz'])
                rows.append({**parent,'spectrum_id':f"aug_{role}_{raw['source_row']}_{kind}",'parent_source_row':raw['source_row'],'spectrum_kind':'measured' if kind=='real' else 'measurement_noise_augmentation',
                    'augmentation':kind,'is_experimental_measurement':kind=='real','ms2_mzs':m,'ms2_normalized_intensities':v,
                    'energy_unit':'eV_when_observed','collision_energy_imputed':False,'provenance':'Competition train.parquet; synthetic noise is not a new observed fragmentation pattern'})
        frame=pl.DataFrame(rows);target=a.out/('sealed_locked_test.parquet' if role=='locked_test' else role+'_spectra.parquet');frame.write_parquet(target,compression='zstd')
        saved[role]={'identities':quotas[role],'spectra':len(frame),'file':target.name,'sha256':hashlib.file_digest(target.open('rb'),'sha256').hexdigest()}
        if role=='train':
            # Scientific stick plots generated from numerical arrays, not invented by an image model.
            for row in rows[:16]:
                m=np.asarray(row['ms2_mzs']);v=np.asarray(row['ms2_normalized_intensities']);x0=40;y0=230;w=700;h=190;maxm=max(row['precursor_mz']+1,float(m.max()))
                sticks=''.join(f'<line x1="{x0+w*x/maxm:.3f}" y1="{y0}" x2="{x0+w*x/maxm:.3f}" y2="{y0-h*y:.3f}" stroke="#155e75"/>' for x,y in zip(m,v))
                svg=f'<svg xmlns="http://www.w3.org/2000/svg" width="800" height="290"><rect width="800" height="290" fill="white"/><text x="40" y="25" font-size="14">{row["spectrum_id"]}: {row["spectrum_kind"]}</text><path d="M40 40V230H740" stroke="black" fill="none"/>{sticks}<text x="330" y="270">m/z (0 to {maxm:.4f})</text><text x="43" y="50">relative intensity</text></svg>'
                (images/(row['spectrum_id']+'.svg')).write_text(svg)
        del rows,frame;gc.collect()
    groups={k:{r['scaffold_group'] for r in v} for k,v in pools.items()};keys={k:{r['metric_key'] for r in v} for k,v in pools.items()}
    for x,y in [('train','development'),('train','locked_test'),('development','locked_test')]:assert not (groups[x]&groups[y] or keys[x]&keys[y])
    report={'status':'prepared_measured_noise_augmentation_pilot','roles':saved,'parent_identity_overlap':0,'scaffold_group_overlap':0,
        'prior_observed_evaluation_identities_excluded':len(excluded),'synthetic_kinds':variants[1:],'new_independent_molecules_created_by_noise':0,
        'generated_numeric_stick_plots':len(list(images.glob('*.svg'))),'plots_are_training_not_validation_examples':True,'invalid_structures':invalid,
        'no_false_ce_labels_created':True,'locked_test_labels_printed':False,'locked_test_to_be_used_once_after_freeze':True,
        'foundation_pretraining_overlap':'unknown; this split only controls training performed in this project',
        'split_limit':'Murcko scaffold groups, acyclic examples only in training; not an MCES>=10 guarantee or balanced-domain test.',
        'accuracy_gain_measured':False,'training_performed':False,'pandas_imported':'pandas' in sys.modules,'gpu_used':False,
        'forward_fragmentation_simulated':False,'seconds':time.monotonic()-started}
    assert not report['pandas_imported'];(a.out/'augmentation_pilot_report.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2),flush=True)


if __name__=='__main__':main()
