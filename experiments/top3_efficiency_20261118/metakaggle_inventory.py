"""Stream official final top3 metadata and exact submitted notebook versions."""
from pathlib import Path
import argparse,datetime,gc,importlib.util,json,sys,time
assert importlib.util.find_spec('pandas') is None
import polars as pl


def scan(root,name):return pl.scan_csv(root/name,infer_schema=False,null_values=['','NA','NaN'])
def number(name):return pl.col(name).cast(pl.Float64,strict=False).cast(pl.Int64,strict=False)
def collect(frame):return frame.collect(engine='streaming')
def truth(name):return pl.col(name).str.to_lowercase().is_in(['true','1']).fill_null(False)

def dates(name):
    return pl.coalesce([pl.col(name).str.to_datetime(format=f,strict=False) for f in ['%m/%d/%Y %H:%M:%S','%Y-%m-%dT%H:%M:%S','%Y-%m-%d %H:%M:%S','%m/%d/%Y','%Y-%m-%d']])


def main():
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(exist_ok=True)
    started=time.monotonic();schemas={}
    files=['Competitions.csv','Teams.csv','TeamMemberships.csv','Kernels.csv','KernelVersions.csv','KernelVersionCompetitionSources.csv','Users.csv','ForumTopics.csv','Submissions.csv']
    for name in files:schemas[name]=scan(a.root,name).collect_schema().names()
    (a.out/'schemas.json').write_text(json.dumps(schemas,indent=2))
    def progress(stage,**values):print(json.dumps({'stage':stage,'seconds':time.monotonic()-started,**values}),flush=True)
    cols=['Id','Slug','Title','DeadlineDate','HostSegmentTitle','ForumId','FinalLeaderboardHasBeenVerified','OnlyAllowKernelSubmissions']
    comp_all=collect(scan(a.root,'Competitions.csv').select(cols).with_columns(number('Id').alias('CompetitionId'),dates('DeadlineDate').alias('deadline'),truth('FinalLeaderboardHasBeenVerified').alias('final_verified')))
    unparsed=int(comp_all['deadline'].null_count());total_competitions=len(comp_all)
    comp=comp_all.filter((pl.col('deadline')>=datetime.datetime(2023,11,18))&(pl.col('deadline')<datetime.datetime(2026,11,18)))
    assert len(comp);comp.write_csv(a.out/'completed_competitions_3years.csv');del comp_all;progress('competitions',rows=len(comp),unparsed_deadlines=unparsed)
    teamcols=['Id','CompetitionId','TeamName','PrivateLeaderboardRank','PrivateLeaderboardSubmissionId','WriteUpForumTopicId','IsBenchmark']
    teams_all=collect(scan(a.root,'Teams.csv').select(teamcols).filter(~truth('IsBenchmark')).with_columns(number('Id').alias('TeamId'),number('CompetitionId'),number('PrivateLeaderboardRank').alias('FinalRank'),number('PrivateLeaderboardSubmissionId').alias('SubmissionId'),number('WriteUpForumTopicId').alias('TopicId'))
        .filter(pl.col('FinalRank').is_between(1,3)).join(comp.select('CompetitionId','Slug','Title','deadline','HostSegmentTitle','ForumId','final_verified','OnlyAllowKernelSubmissions').lazy(),on='CompetitionId',how='inner'))
    teams_all.write_csv(a.out/'top3_teams_including_unverified.csv');teams=teams_all.filter(pl.col('final_verified'));assert len(teams),'No verified final top3 rows'
    teams.write_csv(a.out/'top3_teams.csv');progress('verified_top3',teams=len(teams),competitions=teams['CompetitionId'].n_unique())
    members=collect(scan(a.root,'TeamMemberships.csv').select('TeamId','UserId').with_columns(number('TeamId'),number('UserId')).join(teams.select('TeamId','CompetitionId','FinalRank').lazy(),on='TeamId',how='inner')).unique()
    # Exact winning submission -> kernel version, when the public schema records it.
    sub_schema=schemas['Submissions.csv'];version_col=next((c for c in ['SourceKernelVersionId','KernelVersionId','SubmittedKernelVersionId'] if c in sub_schema),None)
    exact=pl.DataFrame();versions=pl.DataFrame();final_kernel_ids=[]
    if version_col:
        subs=collect(scan(a.root,'Submissions.csv').select('Id',version_col).with_columns(number('Id').alias('SubmissionId'),number(version_col).alias('KernelVersionId'))
            .join(teams.select('SubmissionId').filter(pl.col('SubmissionId').is_not_null()).unique().lazy(),on='SubmissionId',how='semi')).select('SubmissionId','KernelVersionId')
        exact=teams.join(subs,on='SubmissionId',how='left')
        script_col=next(c for c in ['ScriptId','KernelId'] if c in schemas['KernelVersions.csv'])
        available=[c for c in ['Title','CreationDate','VersionNumber','RunningTimeInMilliseconds','AcceleratorTypeId'] if c in schemas['KernelVersions.csv']]
        versions=collect(scan(a.root,'KernelVersions.csv').select('Id',script_col,*available).with_columns(number('Id').alias('KernelVersionId'),number(script_col).alias('KernelId'))
            .join(subs.select('KernelVersionId').filter(pl.col('KernelVersionId').is_not_null()).unique().lazy(),on='KernelVersionId',how='semi'))
        if 'Title' in versions.columns:versions=versions.rename({'Title':'NotebookTitle'})
        exact=exact.join(versions.drop('Id',script_col),on='KernelVersionId',how='left');final_kernel_ids=versions['KernelId'].drop_nulls().unique().to_list()
    progress('exact_submission_versions',schema_version_column=version_col,public_version_rows=len(versions))
    kcols=['Id','AuthorUserId','CurrentKernelVersionId','CurrentUrlSlug','MadePublicDate','ForumTopicId']
    kernel_query=scan(a.root,'Kernels.csv').select(kcols).with_columns(number('Id').alias('KernelId'),number('AuthorUserId').alias('UserId'),number('CurrentKernelVersionId').alias('KernelVersionId'))
    kernels=collect(kernel_query.filter(pl.col('MadePublicDate').is_not_null()&(pl.col('UserId').is_in(members['UserId'].unique().to_list())|pl.col('KernelId').is_in(final_kernel_ids))))
    wanted=pl.concat([members.select('UserId'),kernels.select('UserId')]).unique()
    users=collect(scan(a.root,'Users.csv').select('Id','UserName').with_columns(number('Id').alias('UserId')).join(wanted.lazy(),on='UserId',how='semi')).select('UserId','UserName')
    members=members.join(users,on='UserId',how='left');members.write_csv(a.out/'top3_team_members.csv')
    kernels=kernels.join(users,on='UserId',how='left');progress('public_kernels_and_members',kernels=len(kernels),members=len(members))
    bridge=collect(scan(a.root,'KernelVersionCompetitionSources.csv').select('KernelVersionId','SourceCompetitionId').with_columns(number('KernelVersionId'),number('SourceCompetitionId').alias('CompetitionId'))
        .join(comp.select('CompetitionId').lazy(),on='CompetitionId',how='semi')).select('KernelVersionId','CompetitionId').unique()
    notebooks=kernels.join(bridge,on='KernelVersionId',how='inner').join(members.drop('UserName'),on=['CompetitionId','UserId'],how='inner').join(comp.select('CompetitionId','Slug','Title','deadline','HostSegmentTitle'),on='CompetitionId',how='left')
    notebooks=notebooks.with_columns(pl.concat_str([pl.lit('https://www.kaggle.com/code/'),pl.col('UserName'),pl.lit('/'),pl.col('CurrentUrlSlug')]).alias('notebook_url'),pl.lit('top3_author_candidate_not_necessarily_final_submission').alias('verification_status'))
    notebooks.write_csv(a.out/'top3_public_notebook_candidates.csv')
    if len(exact):
        exact=exact.join(kernels.select('KernelId','UserId','UserName','CurrentUrlSlug','MadePublicDate'),on='KernelId',how='left')
        exact=exact.with_columns(pl.when(pl.col('CurrentUrlSlug').is_not_null()).then(pl.concat_str([pl.lit('https://www.kaggle.com/code/'),pl.col('UserName'),pl.lit('/'),pl.col('CurrentUrlSlug'),pl.lit('?scriptVersionId='),pl.col('KernelVersionId').cast(pl.String)])).otherwise(None).alias('exact_submitted_notebook_url'),
            pl.when(pl.col('KernelVersionId').is_null()).then(pl.lit('no_notebook_version_recorded_for_final_submission')).when(pl.col('CurrentUrlSlug').is_null()).then(pl.lit('submitted_version_not_mapped_to_public_kernel_metadata')).otherwise(pl.lit('exact_final_submission_version_public_metadata_link')).alias('link_status'))
        exact.write_csv(a.out/'exact_top3_submitted_notebooks.csv')
    topicids=teams.select('TopicId').filter(pl.col('TopicId').is_not_null()).unique()
    topics=collect(scan(a.root,'ForumTopics.csv').select('Id','Title','ForumId').with_columns(number('Id').alias('TopicId')).join(topicids.lazy(),on='TopicId',how='semi')).rename({'Title':'WriteupTitle'})
    writeups=teams.filter(pl.col('TopicId').is_not_null()).join(topics,on='TopicId',how='left',suffix='_topic')
    writeups=writeups.with_columns(pl.concat_str([pl.lit('https://www.kaggle.com/competitions/'),pl.col('Slug'),pl.lit('/discussion/'),pl.col('TopicId').cast(pl.String)]).alias('source_url'),pl.lit('official_top3_team_WriteUpForumTopicId_link_content_review_pending').alias('verification_status'))
    writeups.write_csv(a.out/'top3_writeup_candidates.csv')
    # A bounded local-review file, with full inventory retained remotely.
    notebook_review=notebooks.with_columns(pl.col('Title').str.to_lowercase().str.contains('rna|molecul|chem|protein|spectr|bird|audio|sensor|lmsys|language|math').alias('priority'))
    notebook_review.sort(['priority','FinalRank'],descending=[True,False]).head(2000).write_csv(a.out/'notebook_review_queue.csv')
    report={'status':'passed_streaming_top3_metadata_inventory','window_start':'2023-11-18','window_end_exclusive':'2026-11-18',
        'total_competition_rows':total_competitions,'unparsed_deadline_rows':unparsed,'competitions_in_window':len(comp),'verified_competitions_in_window':int(comp['final_verified'].sum()),
        'competitions_with_verified_top3':teams['CompetitionId'].n_unique(),'top3_team_rows':len(teams),'unverified_top3_team_rows_excluded':len(teams_all)-len(teams),
        'winner_member_rows':len(members),'public_notebook_candidate_rows':len(notebooks),'exact_public_final_notebook_links':int(exact['exact_submitted_notebook_url'].is_not_null().sum()) if len(exact) else 0,
        'submission_version_column':version_col,'official_top3_writeup_rows':len(writeups),'official_top3_unique_writeup_topics':writeups['TopicId'].n_unique(),
        'all_solution_contents_reviewed':False,'candidate_notebook_is_not_final_solution_proof':True,'rank_basis':'Verified final leaderboard flag and private rank1..3 in official MetaKaggle; exact final submission notebook version when recorded',
        'coverage_limits':['Unpublished/private source cannot be inferred from metadata','Exact submitted notebook links are separate from current top3-author notebook candidates','Missing notebook-version or writeup fields are reported, not treated as proof no solution exists'],
        'source_files':[{'name':n,'bytes':(a.root/n).stat().st_size} for n in files],
        'host_segment_counts':teams.select('CompetitionId','HostSegmentTitle').unique().group_by('HostSegmentTitle').len().to_dicts(),
        'output_file_bytes':{p.name:p.stat().st_size for p in a.out.glob('*.csv')},'pandas_imported':'pandas' in sys.modules,'local_model_data_tests':False,'seconds':time.monotonic()-started}
    assert not report['pandas_imported'];(a.out/'inventory_report.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2),flush=True);gc.collect()


if __name__=='__main__':main()
