"""Remote-only pilot packaging and TRAIN acquisition join; no truth columns read."""
import argparse
import json
import shutil
from pathlib import Path
import polars as pl
from factory import factory_digest, factory_atomic_json, factory_match_queries, ADDUCTS

p=argparse.ArgumentParser();p.add_argument('--run',required=True);p.add_argument('--queries',required=True)
p.add_argument('--source-provenance',required=True);p.add_argument('--out',required=True);args=p.parse_args()
run=Path(args.run);out=Path(args.out)
if out.exists():raise FileExistsError('Use a new package directory')
selection=json.loads((run/'panel10000.manifest.json').read_text())
if factory_digest(run/'panel10000.parquet')!=selection['panel_sha256']:raise ValueError('Panel integrity mismatch')
worker=run/'structures_deferred/worker-00-of-01'
report=json.loads((worker/'report.json').read_text())
if report['rows']!=10000 or report['pandas_imported']:raise ValueError('Incomplete or unexpected pilot')
files=sorted(worker.glob('structures-*.parquet'));frames=[]
for path in files:
    receipt=json.loads(path.with_suffix('.receipt.json').read_text())
    if factory_digest(path)!=receipt['sha256']:raise ValueError('Shard hash mismatch')
    frame=pl.read_parquet(path)
    if frame['source_row_id'].to_list()!=receipt['input_row_ids']:raise ValueError('Source ordinal mismatch')
    frames.append(frame)
data=pl.concat(frames).sort('source_row_id');panel=pl.read_parquet(run/'panel10000.parquet').sort('source_row_id')
if data.height!=10000 or data['source_row_id'].n_unique()!=10000 or data['source_smiles'].to_list()!=panel['source_smiles'].to_list():
    raise ValueError('Pilot lost or changed source representations')
if data['metric_key'].null_count()!=data.height:raise ValueError('Unexpected eager metric output')
# Only these three acquisition fields are selected: no normalized SMILES, key or labels.
queries=pl.read_parquet(args.queries,columns=['spectrum_row_id','precursor_mz','adduct']).select(
    pl.concat_str([pl.lit('TRAIN_ROW_'),pl.col('spectrum_row_id').cast(pl.String)]).alias('query_id'),
    'precursor_mz','adduct')
supported=queries.filter(pl.col('adduct').is_in(list(ADDUCTS)))
unsupported=queries.filter(~pl.col('adduct').is_in(list(ADDUCTS)) | pl.col('adduct').is_null())
candidates=factory_match_queries(data,supported,ppm=10.)
out.mkdir(parents=True)
for path in files:shutil.copy2(path,out/path.name)
shutil.copy2(run/'panel10000.manifest.json',out/'selection_manifest.json')
shutil.copy2(worker/'binding.json',out/'worker_binding.json')
shutil.copy2(worker/'report.json',out/'worker_report.json')
shutil.copy2(args.source_provenance,out/'coconut_provenance.json')
supported.write_parquet(out/'query_hypotheses.parquet');candidates.write_parquet(out/'query_candidates.parquet')
factory_atomic_json(out/'unsupported_queries.json',unsupported.to_dicts())
valid=data.filter(pl.col('status')=='ok')
summary={'rows':data.height,'valid_rows':valid.height,'failed_rows':data.height-valid.height,
         'source_stereo_token_rows':data['has_stereo_token'].sum(),
         'assigned_atom_stereo_rows':valid.filter(pl.col('assigned_atom_centres')>0).height,
         'unknown_atom_stereo_rows':valid.filter(pl.col('unassigned_atom_centres')>0).height,
         'unique_full_representations':valid['representation_key'].n_unique(),
         'deferred_metric_rows':data['metric_key'].null_count(),
         'query_rows':queries.height,'supported_query_rows':supported.height,'unsupported_query_rows':unsupported.height,
         'candidate_rows':candidates.height,'queries_with_candidates':candidates['query_id'].n_unique(),
         'query_scope':'TRAIN acquisition rows only; no query keys, structures or labels read',
         'ranking_or_coverage_quality_measured':False,'forward_spectra_generated':0,'stability_measured':False,
         'source_sha256':selection['source_sha256'],'panel_sha256':selection['panel_sha256'],
         'worker_sha256':report['binding']['worker_sha256'],'descriptor_seconds':report['descriptor_seconds'],
         'invocation_seconds':report['invocation_seconds'],'payload_bytes':report['payload_bytes'],
         'source_row_id_scope':'source_sha256 + local catalogue ordinal; upstream record IDs unavailable'}
factory_atomic_json(out/'pilot_summary.json',summary)
files_manifest={path.name:{'sha256':factory_digest(path),'bytes':path.stat().st_size} for path in sorted(out.iterdir())}
factory_atomic_json(out/'files_manifest.json',files_manifest)
factory_atomic_json(out/'dataset-metadata.json',{
    'id':'develuse/casmi26-mass-factory-stereo-pilot','title':'CASMI26 Mass Factory Stereo Pilot',
    'licenses':[{'name':'CC0-1.0'}],
    'description':'Private 10k COCONUT structure/descriptor pilot. Preserves source isomeric structures, packed chiral fingerprints and label-free TRAIN mass/adduct candidate joins. No predicted spectra, stability certificate, trained ranker or leaderboard gain. Source provenance and SHA-256 manifest included.'})
print(json.dumps(summary,indent=2),flush=True)
