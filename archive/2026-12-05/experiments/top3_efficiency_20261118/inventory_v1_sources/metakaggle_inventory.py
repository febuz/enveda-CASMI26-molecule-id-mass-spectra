"""Remote streaming metadata inventory; top3 team authors are solution CANDIDATES."""
from pathlib import Path
import argparse,datetime,gc,importlib.util,json,sys,time
assert importlib.util.find_spec('pandas') is None
import polars as pl


def scan(root,name):return pl.scan_csv(root/name,infer_schema=False,null_values=['','NA','NaN'])
def number(name):return pl.col(name).cast(pl.Float64,strict=False).cast(pl.Int64,strict=False)
def collect(frame):return frame.collect(engine='streaming')

def dates(name):
    return pl.coalesce([pl.col(name).str.to_datetime(format=f,strict=False) for f in ['%m/%d/%Y %H:%M:%S','%Y-%m-%dT%H:%M:%S','%Y-%m-%d %H:%M:%S','%m/%d/%Y','%Y-%m-%d']])


def main():
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(exist_ok=True)
    started=time.monotonic();schemas={}
    files=['Competitions.csv','Teams.csv','TeamMemberships.csv','Kernels.csv','KernelVersionCompetitionSources.csv','Users.csv','ForumTopics.csv']
    for name in files:schemas[name]=scan(a.root,name).collect_schema().names()
    (a.out/'schemas.json').write_text(json.dumps(schemas,indent=2))
    comp=scan(a.root,'Competitions.csv');required=['Id','Slug','Title','DeadlineDate']
    assert set(required)<=set(schemas['Competitions.csv'])
    extra=[c for c in ['HostSegmentTitle','ForumId'] if c in schemas['Competitions.csv']]
    comp=collect(comp.select(required+extra).with_columns(number('Id').alias('CompetitionId'),dates('DeadlineDate').alias('deadline'))
        .filter((pl.col('deadline')>=datetime.datetime(2023,11,18))&(pl.col('deadline')<datetime.datetime(2026,11,18))))
    assert len(comp),'No parsed competition dates; inspect schema/date format before claiming coverage'
    comp.write_csv(a.out/'completed_competitions_3years.csv');print(json.dumps({'stage':'competitions','rows':len(comp),'seconds':time.monotonic()-started}),flush=True)
    teams=scan(a.root,'Teams.csv');cols=['Id','CompetitionId','TeamName','PrivateLeaderboardRank']
    assert set(cols)<=set(schemas['Teams.csv'])
    if 'IsBenchmark' in schemas['Teams.csv']:teams=teams.filter(~pl.col('IsBenchmark').str.to_lowercase().is_in(['true','1']))
    teams=collect(teams.select(cols).with_columns(number('Id').alias('TeamId'),number('CompetitionId'),number('PrivateLeaderboardRank').alias('FinalRank'))
        .filter(pl.col('FinalRank').is_between(1,3)).join(comp.select('CompetitionId','Slug','Title','deadline',*extra),on='CompetitionId',how='inner'))
    teams.write_csv(a.out/'top3_teams.csv');print(json.dumps({'stage':'teams','rows':len(teams),'competitions':teams['CompetitionId'].n_unique(),'seconds':time.monotonic()-started}),flush=True)
    members=collect(scan(a.root,'TeamMemberships.csv').select('TeamId','UserId').with_columns(number('TeamId'),number('UserId')).join(teams.select('TeamId','CompetitionId','FinalRank'),on='TeamId',how='inner'))
    users=collect(scan(a.root,'Users.csv').select('Id','UserName').with_columns(number('Id').alias('UserId')).join(members.select('UserId').unique(),on='UserId',how='semi')).select('UserId','UserName')
    members=members.join(users,on='UserId',how='left');members.write_csv(a.out/'top3_team_members.csv')
    print(json.dumps({'stage':'members','rows':len(members),'users':len(users),'seconds':time.monotonic()-started}),flush=True)
    columns=['Id','AuthorUserId','CurrentKernelVersionId','CurrentUrlSlug']
    optional=[c for c in ['LastRunTime','ForumTopicId','IsPrivate'] if c in schemas['Kernels.csv']]
    kernels=scan(a.root,'Kernels.csv').select(columns+optional).with_columns(number('Id').alias('KernelId'),number('AuthorUserId').alias('UserId'),number('CurrentKernelVersionId').alias('KernelVersionId'))
    if 'IsPrivate' in optional:kernels=kernels.filter(~pl.col('IsPrivate').str.to_lowercase().is_in(['true','1']))
    kernels=collect(kernels.join(members.select('UserId').unique(),on='UserId',how='semi'))
    bridge_schema=schemas['KernelVersionCompetitionSources.csv'];source_comp='SourceCompetitionId' if 'SourceCompetitionId' in bridge_schema else 'CompetitionId'
    bridge=collect(scan(a.root,'KernelVersionCompetitionSources.csv').select('KernelVersionId',source_comp).with_columns(number('KernelVersionId'),number(source_comp).alias('CompetitionId'))
        .join(comp.select('CompetitionId'),on='CompetitionId',how='semi').select('KernelVersionId','CompetitionId').unique())
    notebooks=kernels.join(bridge,on='KernelVersionId',how='inner').join(members,on=['CompetitionId','UserId'],how='inner').join(comp.select('CompetitionId','Slug','Title','deadline'),on='CompetitionId',how='left')
    notebooks=notebooks.with_columns(pl.concat_str([pl.lit('https://www.kaggle.com/code/'),pl.col('UserName'),pl.lit('/'),pl.col('CurrentUrlSlug')]).alias('notebook_url'),pl.lit('unverified_candidate_by_top3_team_member_not_necessarily_final_solution').alias('verification_status'))
    notebooks.write_csv(a.out/'top3_public_notebook_candidates.csv')
    print(json.dumps({'stage':'notebook_candidates','rows':len(notebooks),'seconds':time.monotonic()-started}),flush=True)
    topics=scan(a.root,'ForumTopics.csv');topic_cols=['Id','ForumId','Title'];has_author='AuthorUserId' in schemas['ForumTopics.csv']
    if has_author:topic_cols.append('AuthorUserId')
    if 'ForumId' in extra:
        cf=comp.select('CompetitionId',number('ForumId').alias('ForumId'),'Slug').filter(pl.col('ForumId').is_not_null())
        topics=topics.select(topic_cols).with_columns(number('Id').alias('TopicId'),number('ForumId'))
        topics=topics.filter(pl.col('Title').str.to_lowercase().str.contains(r'(1st|2nd|3rd|first|second|third|winning|winner|top.?3).*?(solution|place)|(solution).*?(1st|2nd|3rd|first|second|third|winning|winner|top.?3)'))
        found=collect(topics.join(cf,on='ForumId',how='inner'))
        if has_author:
            found=found.with_columns(number('AuthorUserId').alias('UserId')).join(members,on=['CompetitionId','UserId'],how='inner')
        found=found.with_columns(pl.concat_str([pl.lit('https://www.kaggle.com/competitions/'),pl.col('Slug'),pl.lit('/discussion/'),pl.col('TopicId').cast(pl.String)]).alias('source_url'),pl.lit('requires_content_and_final_rank_verification').alias('verification_status'))
        found.write_csv(a.out/'top3_writeup_candidates.csv')
    else:found=pl.DataFrame()
    report={'status':'passed_streaming_top3_metadata_inventory','window_start':'2023-11-18','window_end_exclusive':'2026-11-18',
        'competitions_in_window':len(comp),'competitions_with_top3':teams['CompetitionId'].n_unique(),'top3_team_rows':len(teams),'winner_member_rows':len(members),
        'public_notebook_candidate_rows':len(notebooks),'competitions_with_linked_current_notebooks':notebooks['CompetitionId'].n_unique(),'writeup_candidate_rows':len(found),
        'all_solution_contents_reviewed':False,'notebook_candidate_is_not_proof_of_winning_submission':True,'rank_basis':'MetaKaggle PrivateLeaderboardRank1..3; ties retained, benchmarks excluded where flagged; metadata snapshot, not per-source human validation',
        'coverage_limits':['Current kernel versions linked to competition; other versions/GitHub/private/unreleased notebooks may be missing','Top3 team author attribution does not prove a notebook is their final winning solution','Forum title matches require primary-source content/rank verification'],
        'source_files':[{'name':n,'bytes':(a.root/n).stat().st_size} for n in files],'host_segment_counts':comp.group_by('HostSegmentTitle').len().to_dicts() if 'HostSegmentTitle' in extra else None,
        'pandas_imported':'pandas' in sys.modules,'local_model_data_tests':False,'seconds':time.monotonic()-started}
    assert not report['pandas_imported'];(a.out/'inventory_report.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2),flush=True);gc.collect()


if __name__=='__main__':main()
