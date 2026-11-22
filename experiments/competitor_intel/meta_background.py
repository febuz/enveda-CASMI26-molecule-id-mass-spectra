"""Background signals for the top-2000 CASMI teams from the public Meta Kaggle dataset (owner 22-11: background, aliases,
scientist vs programmer/data scientist). Runs on Kaggle with meta-kaggle attached; streaming scans, no per-user API calls.
Per user: display/user name, account age, tiers and medals in all four Kaggle categories, public notebooks/datasets/forum
posts, competition history (domain vs other). Per team: CASMI submission timeline and identical-trajectory clusters
(shared code or multiple accounts possible; a neutral signal, not a judgement). Public platform data only.
Attribution: Claude (Opus 5.5), 22-11. No pandas.
"""
from pathlib import Path
import argparse, json, re, sys, time
from datetime import date
import polars as pl

CASMI = '143318'
DOMAIN = re.compile(r'molecul|polymer|chem|protein|cafa|rna|ribonanza|bms-|champs|belka|leash|moa|novozymes|enzyme|drug|tox|spectr|nmr|metabol|single-cell|genom|biohub|cell', re.I)


def scan(base, name, cols):
    f = next(base.rglob(name)); return pl.scan_csv(f, infer_schema_length=0, ignore_errors=True, low_memory=True).select(cols)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--meta', type=Path, required=True); ap.add_argument('--members', type=Path, required=True)
    ap.add_argument('--out', type=Path, required=True); a = ap.parse_args(); a.out.mkdir(parents=True, exist_ok=True); t0 = time.monotonic()
    log = lambda **k: print(json.dumps({'t': round(time.monotonic()-t0), **k}), flush=True)
    teams = json.loads(a.members.read_text()); unames = sorted({u.lower() for t in teams for u in t['users']}); tids = [str(t['team_id']) for t in teams]
    users = scan(a.meta, 'Users.csv', ['Id', 'UserName', 'DisplayName', 'RegisterDate', 'PerformanceTier']).with_columns(pl.col('UserName').str.to_lowercase().alias('un')) \
        .filter(pl.col('un').is_in(unames)).collect(engine='streaming')
    ids = users['Id'].to_list(); log(stage='users', found=users.height, of=len(unames))
    ach = scan(a.meta, 'UserAchievements.csv', ['UserId', 'AchievementType', 'Tier', 'HighestRanking', 'TotalGold', 'TotalSilver', 'TotalBronze']) \
        .filter(pl.col('UserId').is_in(ids)).collect(engine='streaming')
    cnt = lambda name, col: dict(scan(a.meta, name, [col]).filter(pl.col(col).is_in(ids)).group_by(col).len().collect(engine='streaming').iter_rows())
    nk = cnt('Kernels.csv', 'AuthorUserId'); log(stage='kernels'); nd = cnt('Datasets.csv', 'CreatorUserId'); log(stage='datasets')
    nf = cnt('ForumMessages.csv', 'PostUserId'); log(stage='forum')
    tm = scan(a.meta, 'TeamMemberships.csv', ['TeamId', 'UserId']).filter(pl.col('UserId').is_in(ids)).collect(engine='streaming')
    tms = scan(a.meta, 'Teams.csv', ['Id', 'CompetitionId', 'Medal']).filter(pl.col('Id').is_in(tm['TeamId'].unique().to_list())).collect(engine='streaming')
    comps = scan(a.meta, 'Competitions.csv', ['Id', 'Slug', 'EnabledDate', 'HostSegmentTitle']).collect(engine='streaming')
    casmi_start = (comps.filter(pl.col('Id') == CASMI)['EnabledDate'].to_list() or [''])[0]
    hist = tm.join(tms, left_on='TeamId', right_on='Id').join(comps, left_on='CompetitionId', right_on='Id', how='left').filter(pl.col('CompetitionId') != CASMI)
    sub = scan(a.meta, 'Submissions.csv', ['Id', 'TeamId', 'SubmittedUserId', 'SubmissionDate', 'PublicScoreFullPrecision', 'SourceKernelVersionId']) \
        .filter(pl.col('TeamId').is_in(tids)).collect(engine='streaming'); log(stage='submissions', rows=sub.height)
    kv = scan(a.meta, 'KernelVersions.csv', ['Id', 'ScriptId']).filter(pl.col('Id').is_in(sub['SourceKernelVersionId'].drop_nulls().unique().to_list())).collect(engine='streaming')
    kparent = scan(a.meta, 'Kernels.csv', ['Id', 'AuthorUserId', 'ForkParentKernelVersionId']).filter(pl.col('Id').is_in(kv['ScriptId'].unique().to_list())).collect(engine='streaming')
    fork_of = {r['Id']: r['ForkParentKernelVersionId'] for r in kparent.iter_rows(named=True)}; script_of = dict(kv.iter_rows())
    log(stage='kernel_lineage', submitted_versions_public=kv.height, forks=sum(1 for v in fork_of.values() if v))
    U = {r['Id']: r for r in users.iter_rows(named=True)}; by_un = {r['un']: r['Id'] for r in users.iter_rows(named=True)}
    out_users, out_teams = {}, {}
    for i, r in U.items():
        A = {x['AchievementType']: {'tier': x['Tier'], 'best_rank': x['HighestRanking'], 'medals': [int(x['TotalGold'] or 0), int(x['TotalSilver'] or 0), int(x['TotalBronze'] or 0)]}
             for x in ach.filter(pl.col('UserId') == i).iter_rows(named=True)}
        h = hist.filter(pl.col('UserId') == i); slugs = h['Slug'].fill_null('').to_list()
        years = sorted({m.group(1) for d in h['EnabledDate'].to_list() if d for m in [re.search(r'(\d{4})', d)] if m})
        out_users[r['UserName']] = {'display': r['DisplayName'], 'registered': (r['RegisterDate'] or '')[:10], 'performance_tier': r['PerformanceTier'], 'achievements': A,
                                    'kernels': int(nk.get(i, 0)), 'datasets': int(nd.get(i, 0)), 'forum_posts': int(nf.get(i, 0)),
                                    'comps_other': len(set(slugs)), 'comps_domain': sum(1 for s in set(slugs) if DOMAIN.search(s)),
                                    'comp_medals_other': int(h.filter(pl.col('Medal').is_in(['1', '2', '3'])).height), 'first_comp_year': years[0] if years else None,
                                    'research_comps': sum(1 for s in h['HostSegmentTitle'].fill_null('').to_list() if s.lower() == 'research')}
    for t in teams:
        s = sub.filter(pl.col('TeamId') == str(t['team_id'])).with_columns(pl.col('PublicScoreFullPrecision').cast(pl.Float64, strict=False).alias('ps'), pl.col('Id').cast(pl.Int64, strict=False).alias('oid'),
                                                                    pl.col('SubmissionDate').str.slice(0, 10).str.to_date('%m/%d/%Y', strict=False).alias('sd')).sort('oid')
        best, steps = -1., []
        for d, ps in zip(s['sd'].to_list(), s['ps'].to_list()):
            if ps is not None and ps > best + 1e-9:
                best = ps; steps.append((d.isoformat() if d else None, round(ps, 4)))
        vers = s['SourceKernelVersionId'].drop_nulls().unique().to_list()
        forked = sum(1 for v in vers if fork_of.get(script_of.get(v)))
        out_teams[str(t['team_id'])] = {'subs_meta': s.height, 'active_days': s['sd'].n_unique(), 'first_sub': s['sd'].min().isoformat() if s['sd'].min() else None,
                                        'steps': steps[-12:], 'n_steps': len(steps), 'submitting_users': s['SubmittedUserId'].n_unique(),
                                        'kernel_versions': len(vers), 'kernel_versions_public': sum(1 for v in vers if v in script_of), 'kernel_versions_forked': forked,
                                        'member_ids': [by_un.get(u.lower()) for u in t['users']]}
    # identical-trajectory clusters: same last 4 improvement scores (4 decimals) and each step within 2 days
    sig = {}
    for k, v in out_teams.items():
        if v['n_steps'] >= 4:
            sig.setdefault(tuple(sc for _, sc in v['steps'][-4:]), []).append(k)
    clusters = []
    for key, ks in sig.items():
        if len(ks) < 2:
            continue
        ref = out_teams[ks[0]]['steps'][-4:]
        day = lambda x: date.fromisoformat(x) if x else None
        close = [k for k in ks if all(day(a_[0]) and day(b_[0]) and abs((day(a_[0])-day(b_[0])).days) <= 2 for a_, b_ in zip(ref, out_teams[k]['steps'][-4:]))]
        if len(close) >= 2:
            clusters.append({'teams': close, 'scores': list(key)})
    log(stage='clusters', n=len(clusters), teams=sum(len(c['teams']) for c in clusters))
    (a.out/'background.json').write_text(json.dumps({'casmi_start': casmi_start, 'users': out_users, 'teams': out_teams, 'clusters': clusters}, ensure_ascii=False))
    log(stage='done', users=len(out_users), teams=len(out_teams))


if __name__ == '__main__':
    sys.exit(main())
