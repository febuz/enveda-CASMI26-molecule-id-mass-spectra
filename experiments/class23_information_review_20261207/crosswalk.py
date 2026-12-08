"""Canonical identity crosswalk review only; no model fit, no holdout evaluation."""
import glob,hashlib,json,time,sys
from pathlib import Path
import polars as pl
from rdkit import Chem,rdBase,RDLogger
from rdkit.Chem.MolStandardize import rdMolStandardize
RDLogger.DisableLog('rdApp.*');T=rdMolStandardize.TautomerEnumerator();start=time.monotonic()
assert rdBase.rdkitVersion=='2026.03.3'
meta=pl.read_parquet('/home/knight2/casmi26/data/train.parquet',columns=['normalized_smiles']).with_row_index('row_id').with_columns(pl.col('row_id').cast(pl.Int64))
sets=[('/mnt/pmem1/casmi26/runs/r3/r3_manifest.parquet',['R3TRAIN','R3DEV'],'/mnt/pmem1/casmi26/runs/r3/panels/p*/groups_train*.parquet'),
 ('/mnt/pmem1/casmi26/submit_repo/reports/fresh_np_manifest/fresh_np_manifest.parquet',['DEV'],'/mnt/pmem1/casmi26/runs/s1v7/panels/panels_FRESHDEV_p*/groups_eval*.parquet')]
frames=[]
for manifest,roles,pattern in sets:
    m=pl.read_parquet(manifest).filter(pl.col('cohort').is_in(roles))
    g=pl.concat([pl.read_parquet(f) for f in sorted(glob.glob(pattern))]).join(m.select('key','cohort'),on='key',how='inner')
    g=g.explode('rows').rename({'rows':'row_id'}).join(meta,on='row_id',how='left')
    if roles==['DEV']:g=g.with_columns(pl.lit('FRESHDEV').alias('cohort'))
    frames.append(g.select('mid','key','cohort','normalized_smiles').unique())
d=pl.concat(frames);mapping={}
for smi in d['normalized_smiles'].unique().to_list():
    mol=Chem.MolFromSmiles(smi)
    if mol is None:raise ValueError('invalid query')
    Chem.RemoveStereochemistry(mol);mapping[smi]=Chem.MolToInchiKey(T.Canonicalize(mol))[:14]
d=d.with_columns(pl.col('normalized_smiles').replace_strict(mapping).alias('metric_key')).select('mid','key','cohort','metric_key').unique()
d.write_parquet('identity_crosswalk.parquet')
a=d.group_by('metric_key').agg(pl.col('key').unique(),pl.col('cohort').unique(),pl.col('mid').unique())
report={'scope':'identity metadata only, existing R3TRAIN/R3DEV/FRESHDEV; no reserved HOLD or CONFIRM predictions','source_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
 'rows':d.height,'raw_keys':d['key'].n_unique(),'metric_keys':d['metric_key'].n_unique(),
 'canonical_identities_with_multiple_raw_keys':a.filter(pl.col('key').list.len()>1).height,
 'canonical_identities_in_multiple_cohorts':a.filter(pl.col('cohort').list.len()>1).height,
 'overlap_examples':a.filter(pl.col('cohort').list.len()>1).head(12).to_dicts(),'cohorts':d.group_by('cohort').agg(pl.col('key').n_unique().alias('raw_keys'),pl.col('metric_key').n_unique().alias('metric_keys')).to_dicts(),
 'seconds':time.monotonic()-start,'pandas_imported':'pandas' in sys.modules,'quality_measured':False}
Path('crosswalk_report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
