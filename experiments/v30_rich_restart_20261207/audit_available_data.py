"""Data-host readiness export only. No training, evaluation score or closed cohort read."""
import argparse
import json
from pathlib import Path
import polars as pl
from query_context import write_query_context
from retention import digest,write_sidecar


def main():
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,default=Path('/mnt/pmem1/casmi26'));p.add_argument('--out',type=Path,required=True);p.add_argument('--queries',type=int,default=12);args=p.parse_args()
    args.out.mkdir(parents=True,exist_ok=True)
    root=args.root
    manifest=pl.read_parquet(root/'runs/r3/r3_manifest.parquet')
    allowed=set(manifest.filter(pl.col('cohort')=='R3TRAIN')['key'])
    group_file=sorted((root/'runs/r3/panels').glob('p*/groups_train*.parquet'))[0]
    groups={row['mid']:row['rows'] for row in pl.read_parquet(group_file).filter(pl.col('key').is_in(sorted(allowed))).head(args.queries).iter_rows(named=True)}
    panel_dir=group_file.parent/'panels'
    frames=[];sources=[]
    for path in sorted(panel_dir.glob('*.parquet')):
        schema=pl.scan_parquet(path).collect_schema()
        if 'mid' not in schema:continue
        selected=pl.scan_parquet(path).filter(pl.col('mid').is_in(list(groups)) & (pl.col('cond')=='clean')).collect()
        if not selected.is_empty():
            frames.append(selected);sources.append({'source_path':str(path),'sha256':digest(path)})
    if not frames:raise ValueError('No matching TRAIN candidate rows')
    candidates=pl.concat(frames,how='vertical_relaxed').with_columns(pl.col('mid').alias('gid'))
    candidate_report=write_sidecar(candidates,args.out/'candidates.parquet',sources)
    train=Path('/home/knight2/casmi26/data/train.parquet')
    query_report=write_query_context(train,groups,args.out/'queries.parquet',digest(train))
    report={'status':'TRAIN_data_readiness_export_only','holdout_opened':False,'model_trained':False,'quality_measured':False,
            'candidate_retention':candidate_report,'query_context':query_report,'frozen_groups_sha256':digest(group_file)}
    (args.out/'readiness_report.json').write_text(json.dumps(report,indent=2)+'\n')
    (args.out/'dataset-metadata.json').write_text(json.dumps({'id':'develuse/casmi26-v30-rich-readiness','title':'CASMI26 V30 Rich Readiness TRAIN','licenses':[{'name':'other'}]}))
    print(json.dumps({key:value for key,value in report.items() if key not in ('candidate_retention','query_context')}),flush=True)
    print(json.dumps({'candidate_rows':candidate_report['rows_retained'],'candidate_stereo_token_rows':candidate_report['stereo_token_rows'],'query_spectra':query_report['unique_spectra'],'acquisition_columns':query_report['acquisition_columns']}),flush=True)


if __name__=='__main__':main()
