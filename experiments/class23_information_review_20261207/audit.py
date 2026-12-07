"""Read-only metadata audit: feature preservation and canonical exclusion; no model scores."""
import glob,hashlib,json,time,sys
from pathlib import Path
import polars as pl
from rdkit import Chem,RDLogger,rdBase
from rdkit.Chem.MolStandardize import rdMolStandardize
RDLogger.DisableLog('rdApp.*')
START=time.monotonic();TRAIN='/home/knight2/casmi26/data/train.parquet'
assert rdBase.rdkitVersion=='2026.03.3'
cols=['ingest_lib','normalized_smiles','inchikey14','ionization_mode','collision_energy_ev','adduct','adduct_orig','collision_energy_orig','collision_energy_orig_units','instrument_type']
meta=pl.read_parquet(TRAIN,columns=cols).with_row_index('row_id').with_columns(pl.col('row_id').cast(pl.Int64),pl.col('ionization_mode').cast(pl.String).str.to_lowercase())
if isinstance(meta.schema['collision_energy_ev'],(pl.List,pl.Array)):meta=meta.with_columns(pl.col('collision_energy_ev').list.mean())
pri=pl.when(pl.col('ingest_lib')=='enveda-np-examples').then(0).when(pl.col('ingest_lib')=='enveda-180').then(1).when(pl.col('ingest_lib')=='pluskal_ms2').then(2).otherwise(3)
dist=(pl.col('collision_energy_ev').cast(pl.Float64,strict=False).fill_null(30)-30).abs()
canon=rdMolStandardize.TautomerEnumerator()

def metric(smi):
    m=Chem.MolFromSmiles(smi)
    if m is None:raise ValueError('invalid query structure')
    Chem.RemoveStereochemistry(m);return Chem.MolToInchiKey(canon.Canonicalize(m))[:14]

fixtures={}
for name,forms in {'tetra':['F[C@H](Cl)Br','F[C@@H](Cl)Br'],'double':['C/C=C/C','C/C=C\\C'],'tautomer':['CC(=O)C','C=C(C)O']}.items():
    keys=[metric(x) for x in forms];assert keys[0]==keys[1]
    preserved=[Chem.MolToSmiles(Chem.MolFromSmiles(x),isomericSmiles=True) for x in forms]
    assert len(set(preserved))==2
    fixtures[name]={'metric_identity_equal':True,'rich_forms_remain_distinct':True,'source_forms':forms,'metric_key':keys[0]}
SETS={'r3':('/mnt/pmem1/casmi26/runs/r3/r3_manifest.parquet',None,'/mnt/pmem1/casmi26/runs/r3/panels/p*/groups_train*.parquet'),
 'FRESHDEV':('/mnt/pmem1/casmi26/submit_repo/reports/fresh_np_manifest/fresh_np_manifest.parquet','DEV','/mnt/pmem1/casmi26/runs/s1v7/panels/panels_FRESHDEV_p*/groups_eval*.parquet')}
result={'scope':'read-only repeated DEV metadata audit, exact-smiles lower bound only, no embeddings/quality or CONFIRM/HOLD evaluation','rdkit':rdBase.rdkitVersion,'fixtures':fixtures,'sets':{},'preserved_source_metadata':{c:{'nonnull_rows':int(meta[c].is_not_null().sum()),'distinct_values':meta[c].n_unique()} for c in ['adduct','adduct_orig','collision_energy_orig','collision_energy_orig_units','instrument_type']}}
for name,(manifest,cohort,gglob) in SETS.items():
    m=pl.read_parquet(manifest)
    if cohort:m=m.filter(pl.col('cohort')==cohort)
    allowed=m.filter(pl.col('cohort').is_in(['R3TRAIN','R3DEV'])) if name=='r3' else m
    groups=pl.concat([pl.read_parquet(f) for f in sorted(glob.glob(gglob))]).filter(pl.col('key').is_in(allowed['key'].implode()))
    ex=m.select(pl.col('key').alias('inchikey14'),pl.col('query_lib').alias('ingest_lib')).unique().with_columns(pl.lit(True).alias('_ex'))
    base=meta.join(ex,on=['inchikey14','ingest_lib'],how='left').filter(pl.col('_ex').is_null()).drop('_ex')
    lib=base.with_columns(pri.alias('priority'),dist.alias('distance')).sort(['priority','distance','row_id']).group_by(['inchikey14','ionization_mode'],maintain_order=True).head(3).sort('row_id')
    rs=groups.explode('rows').rename({'rows':'row_id'}).join(meta.select('row_id','normalized_smiles','inchikey14'),on='row_id',how='left')
    mapping={s:metric(s) for s in rs['normalized_smiles'].unique().to_list()}
    q=rs.with_columns(pl.col('normalized_smiles').replace_strict(mapping).alias('metric_key'))
    counts=[]
    for r in q.group_by(['mid','key'],maintain_order=True).agg(pl.col('metric_key').unique(),pl.col('normalized_smiles').unique(),pl.col('row_id')).to_dicts():
        if len(r['metric_key'])!=1:raise ValueError('query mixes canonical identities')
        lk=lib.filter(pl.col('normalized_smiles').is_in(r['normalized_smiles']))
        survivors=lk.filter(pl.col('inchikey14')!=r['key'])
        own=survivors.filter(pl.col('row_id').is_in(r['row_id']))
        counts.append({'mid':r['mid'],'group_key':r['key'],'metric_key':r['metric_key'][0],'group_key_matches_metric':r['key']==r['metric_key'][0],
                       'same_smiles_library_rows':lk.height,'same_smiles_survives_class23_hide_before_vector_mask':survivors.height,
                       'own_query_rows_surviving_before_vector_mask':own.height})
    result['sets'][name]={'queries':len(counts),'identities':len(set(x['group_key'] for x in counts)),'library_rows_before_vector_mask':lib.height,
      'group_key_differs_from_metric_queries':sum(not x['group_key_matches_metric'] for x in counts),
      'queries_with_proven_same_smiles_survivors_before_vector_mask':sum(x['same_smiles_survives_class23_hide_before_vector_mask']>0 for x in counts),
      'queries_with_own_rows_surviving_before_vector_mask':sum(x['own_query_rows_surviving_before_vector_mask']>0 for x in counts),
      'examples':[x for x in counts if x['same_smiles_survives_class23_hide_before_vector_mask'] or not x['group_key_matches_metric']][:12],
      'manifest_sha256':hashlib.sha256(Path(manifest).read_bytes()).hexdigest()}
result.update(seconds=time.monotonic()-START,source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),pandas_imported='pandas' in sys.modules,
 limitations=['OKS vector usability mask not applied; survivors before that mask are not proof of used leaked neighbors','Exact-smiles lower bound only; alternate tautomer strings can escape this audit','No ranking or score improvement measured','Raw source train has already-normalized structures; absent stereochemistry cannot be reconstructed'])
Path('report.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
