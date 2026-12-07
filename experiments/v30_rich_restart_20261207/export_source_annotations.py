"""Bounded source-annotation candidates, selected from TRAIN pool keys without truth lookup."""
import argparse
import json
from pathlib import Path
import polars as pl
from retention import digest


def main():
    p=argparse.ArgumentParser();p.add_argument('--data',type=Path,required=True);p.add_argument('--limit',type=int,default=64);args=p.parse_args()
    root=Path('/mnt/pmem1/casmi26/data/ensemble_assets')
    catalogue=root/'coconut_catalog.parquet'
    provenance=json.loads((root/'coconut_provenance.json').read_text())
    if provenance.get('license')!='CC0-1.0':raise ValueError('Unreviewed source license')
    candidates=pl.scan_parquet(args.data/'candidates.parquet').select('cand_key','cand_smiles').unique()
    source=pl.scan_parquet(catalogue).with_row_index('catalogue_row_index')
    joined=source.join(candidates,left_on='raw_key',right_on='cand_key',how='inner')
    counts=joined.select(pl.len().alias('matched_rows'),pl.col('smiles').str.contains(r'[@/\\]').sum().alias('annotated_source_rows')).collect().row(0,named=True)
    selected=(joined.sort(['raw_key','smiles','cand_smiles']).head(args.limit)
              .select(pl.col('smiles').alias('source_smiles'),'cand_smiles','raw_key','catalogue_row_index','mass','formula').collect())
    path=args.data/'source_annotation_candidates.parquet'
    selected.write_parquet(path)
    report={'source':'COCONUT','source_version':provenance['version'],'license':provenance['license'],
            'primary_url':provenance['url'],'primary_archive_sha256':provenance['sha256'],
            'catalogue_sha256':digest(catalogue),'catalogue_path':str(catalogue),
            'sample_sha256':digest(path),'counts_before_limit':counts,'selected_rows':selected.height,
            'limit':args.limit,'selection':'sorted raw key and source/panel SMILES, TRAIN candidate lookup, no truth labels',
            'upstream_record_id_available':False,'catalogue_row_id_available':True,
            'official_metric_binding_verified':False,'annotation_is_query_ground_truth':False,
            'status':'source_annotation_readiness_only_not_model_evidence',
            'limitation':'Existing catalogue can already contain only one representative per raw key. This is not a complete stereoisomer inventory. Missing upstream record IDs remain missing.'}
    (args.data/'source_annotation_manifest.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report),flush=True)


if __name__=='__main__':main()
