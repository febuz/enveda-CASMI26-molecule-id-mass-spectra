"""Remote metric identity and scaffold manifest. No spectra, predictions or scores.

Existing FPNet is potentially exposed; this manifest is for retrained models.
COCONUT raw overlap screens NP candidates conservatively, not exhaustive recall.
"""
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import hashlib,json,time
import polars as pl
import rdkit
from rdkit import Chem,RDLogger
from rdkit.Chem.Scaffolds import MurckoScaffold
from rdkit.Chem.MolStandardize import rdMolStandardize
assert rdkit.__version__=='2026.03.3'
RDLogger.DisableLog('rdApp.*')

def normalize(s):
    try:
        mol=Chem.MolFromSmiles(s)
        if mol is None:return s,None,None
        Chem.RemoveStereochemistry(mol)
        mol=rdMolStandardize.TautomerEnumerator().Canonicalize(mol)
        key=Chem.MolToInchiKey(mol)[:14]
        core=MurckoScaffold.GetScaffoldForMol(mol)
        if core.GetNumAtoms(): group='ring:'+Chem.MolToSmiles(core,isomericSmiles=False)
        else: group='acyclic:'+Chem.MolToSmiles(MurckoScaffold.MakeScaffoldGeneric(mol),isomericSmiles=False)
        return s,key,group
    except (ValueError,RuntimeError,TypeError):return s,None,None

def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def main():
    start=time.monotonic();inp=Path('/kaggle/input');out=Path('/kaggle/working')
    train=next(inp.rglob('train.parquet'));cat=next(inp.rglob('coconut_catalog.parquet'))
    excluded=next(inp.rglob('fpnet_excluded_identities.json'))
    meta=pl.scan_parquet(train).select('normalized_smiles','inchikey14','ingest_lib').unique().collect()
    strings=meta['normalized_smiles'].drop_nulls().unique().sort().to_list()
    chunks=out/'identity_chunks';chunks.mkdir(exist_ok=True);buffer=[];done=0
    with ProcessPoolExecutor(max_workers=4) as pool:
        for value in pool.map(normalize,strings,chunksize=32):
            buffer.append(value);done+=1
            if len(buffer)>=5000 or done==len(strings):
                pl.DataFrame(buffer,schema=['normalized_smiles','metric_key','scaffold'],orient='row',schema_overrides={'normalized_smiles':pl.String,'metric_key':pl.String,'scaffold':pl.String}).write_parquet(chunks/f'part_{done:07d}.parquet')
                buffer=[];print(json.dumps({'normalized':done,'total':len(strings),'seconds':round(time.monotonic()-start)}),flush=True)
    mapping=pl.scan_parquet(str(chunks/'*.parquet')).collect()
    coco=pl.scan_parquet(cat).select('raw_key').unique().collect()['raw_key'].to_list()
    old=json.loads(excluded.read_text())
    joined=meta.join(mapping,on='normalized_smiles',how='left').with_columns(
        pl.col('inchikey14').is_in(old).alias('previously_consumed'),
        (pl.col('inchikey14').is_in(coco)&pl.col('ingest_lib').str.to_lowercase().str.contains('riken|gnps|massbank|mona')).alias('np_screen'))
    valid=joined.filter(pl.col('metric_key').is_not_null())
    ids=valid.group_by('metric_key').agg(pl.col('scaffold').n_unique().alias('scaffold_count'),pl.col('scaffold').first(),pl.col('previously_consumed').any(),pl.col('np_screen').any(),pl.col('ingest_lib').unique())
    # Conflicting representations are quarantined; do not choose their scaffold arbitrarily.
    rows=[]
    for r in ids.iter_rows(named=True):
        if r['scaffold_count']!=1: split='QUARANTINE'
        elif r['previously_consumed']: split='CONSUMED'
        else:
            bucket=int(hashlib.sha256(('np-v1-20261121|'+r['scaffold']).encode()).hexdigest()[:16],16)%100
            split='CONFIRM_RESERVED' if bucket<20 else 'DEV_RESERVED' if bucket<40 else 'TRAIN'
        rows.append({**r,'split':split})
    manifest=pl.DataFrame(rows);manifest.write_parquet(out/'metric_identity_manifest.parquet')
    reserved=manifest.filter(pl.col('split').is_in(['CONFIRM_RESERVED','DEV_RESERVED']))['metric_key']
    raw_exclude=valid.filter(pl.col('metric_key').is_in(reserved.to_list()))['inchikey14'].unique().sort().to_list()
    (out/'retraining_excluded_raw_keys.json').write_text(json.dumps(raw_exclude))
    report={'status':'manifest_only_not_accuracy_validation','rdkit':rdkit.__version__,
      'seconds':time.monotonic()-start,'unique_smiles':len(strings),'invalid_smiles':mapping.filter(pl.col('metric_key').is_null()).height,
      'counts':manifest.group_by(['split','np_screen']).len().sort(['split','np_screen']).to_dicts(),
      'largest_scaffolds':manifest.group_by('scaffold').len().sort('len',descending=True).head(10)['len'].to_list(),
      'manifest_sha256':digest(out/'metric_identity_manifest.parquet'),'exclusion_input_sha256':digest(excluded),
      'training_input_sha256':digest(train),'catalogue_sha256':digest(cat),
      'existing_fpnet_eligible_for_confirmation':False,
      'limitations':['All held-out metric aliases must be excluded from new neural training and evaluation retrieval.','Prior exposure ledger is incomplete beyond the attached FPNet exclusions: reservations are provisional until all prior experiment identities are reconciled.','COCONUT raw NP screen is incomplete; catalogue-missing evaluation remains required.','Consumed molecules can share a scaffold with reserved ones; strict scaffold-transfer training must additionally exclude all reserved scaffolds, including consumed rows.']}
    (out/'identity_manifest_report.json').write_text(json.dumps(report,indent=2));print(json.dumps(report))
if __name__=='__main__':main()
