"""Remote read-only R3DEV error-budget diagnostic. No training, ranking change or holdout."""
import argparse,hashlib,json,time
from pathlib import Path
import polars as pl


def summarize_loss(frame):
    n=frame.height
    if not n:return {'queries':0}
    recall=float(frame['truth_in_pool'].mean());mrr=float(frame['rr25'].mean())
    return {'queries':n,'identities':frame['key'].n_unique(),'selected_pool_recall':recall,'mrr25':mrr,
        'conditional_mrr25':mrr/recall if recall else None,
        'recall60':float(frame['rank'].is_between(1,60).fill_null(False).mean()),
        'recall25':float(frame['rank'].is_between(1,25).fill_null(False).mean()),
        'correct_top1':int((frame['rank']==1).fill_null(False).sum()),
        'missing_selected_pool':int((~frame['truth_in_pool']).sum()),
        'present_below25':int((frame['truth_in_pool'] & ((pl.Series(frame['rank']).fill_null(10**9))>25)).sum()),
        'locked_winners':int(frame['library_locked'].sum()),
        'incorrect_locked_winners':int((frame['library_locked'] & (frame['rank']!=1).fill_null(True)).sum()),
        'selected_pool_oracle_mrr':recall,
        'top1_frozen_oracle_mrr':float(frame['oracle_top1_fixed'].mean()),
        'library_top1_frozen_oracle_mrr':float(frame['oracle_library_fixed'].mean()),
        'oracle_delta_any_ranking':recall-mrr,
        'oracle_delta_top1_fixed':float(frame['oracle_top1_fixed'].mean())-mrr,
        'oracle_delta_library_fixed':float(frame['oracle_library_fixed'].mean())-mrr,
        'retrieval_loss':1-recall,'ranking_loss':recall-mrr,'raw_generator_union_recall':None}


def loss_budget_main():
    ap=argparse.ArgumentParser();ap.add_argument('--prepared',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);args=ap.parse_args()
    assert str(args.prepared).startswith('/mnt/'),'Remote analysis only'
    start=time.monotonic();files=sorted(args.prepared.glob('p[0-9][0-9].parquet'));assert files
    digest=lambda p:hashlib.file_digest(Path(p).open('rb'),'sha256').hexdigest()
    prep=json.loads((args.prepared/'preparation.json').read_text());assert prep['holdout_opened'] is False
    data=pl.scan_parquet(files).filter(pl.col('cohort')=='R3DEV').select('_group','key','cls','cand_key','label','baseline','dmax').collect()
    universe=pl.scan_parquet(sorted(args.prepared.glob('*_universe.parquet'))).filter(pl.col('cohort')=='R3DEV').select(pl.col('gid').alias('_group'),'key','cls').unique().collect()
    assert universe['_group'].n_unique()==universe.height
    assert data.select('_group','cand_key').unique().height==data.height
    assert not data['baseline'].is_null().any() and data['baseline'].is_finite().all()
    ranked=data.sort(['_group','baseline','cand_key'],descending=[False,True,False]).with_columns(pl.int_range(1,pl.len()+1).over('_group').alias('_rank'))
    grouped=ranked.group_by('_group',maintain_order=True).agg(pl.col('label').any().alias('truth_in_pool'),
        pl.when(pl.col('label')).then(pl.col('_rank')).otherwise(None).min().alias('rank'),
        pl.col('dmax').first().fill_null(0.).alias('winner_dmax'),pl.col('baseline').first().alias('winner_score'))
    table=universe.join(grouped,on='_group',how='left',validate='1:1').with_columns(pl.col('truth_in_pool').fill_null(False),pl.col('winner_dmax').fill_null(0.))
    table=table.with_columns((pl.col('winner_dmax')>=.7).alias('library_locked'),
        pl.when(pl.col('rank').is_between(1,25)).then(1/pl.col('rank')).otherwise(0.).alias('rr25'))
    table=table.with_columns(
        pl.when(pl.col('rank')==1).then(1.).when(pl.col('truth_in_pool')).then(.5).otherwise(0.).alias('oracle_top1_fixed'),
        pl.when(pl.col('rank')==1).then(1.).when(pl.col('truth_in_pool') & pl.col('library_locked')).then(.5)
          .when(pl.col('truth_in_pool')).then(1.).otherwise(0.).alias('oracle_library_fixed'))
    args.out.mkdir(parents=True,exist_ok=True);table.write_parquet(args.out/'loss_budget_queries.parquet')
    report={'scope':'reused C1 reconstructed E5 R3DEV, not production V39s or official score; descriptive oracle, not achieved predictions',
        'requested_official_baseline':.385,'requested_official_target':.485,'requested_absolute_delta':.100,'official_gain_measured':False,
        'source_preparation_sha256':digest(args.prepared/'preparation.json'),'source_files':{p.name:digest(p)for p in files},
        'source_code_sha256':digest(__file__),'cohort':'R3DEV','rows':data.height,'queries_without_candidates':universe.height-grouped.height,
        'overall':summarize_loss(table),'classes':{c:summarize_loss(table.filter(pl.col('cls')==c))for c in sorted(set(table['cls']))},
        'holdout_opened':False,'model_fit':False,'candidate_changes':False,'library_lock_threshold':.7,
        'pandas_imported':'pandas' in __import__('sys').modules,'seconds':time.monotonic()-start,
        'limits':['No production parity established','Raw generator recall is unmeasured','Canonical upstream exposure limits inherited from original C1 preparation','No class-mixture or public/private leaderboard inference']}
    (args.out/'loss_budget_report.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n');print(json.dumps(report,indent=2,allow_nan=False))


if __name__=='__main__':loss_budget_main()
