"""Bulk competitor profiles from the public Meta Kaggle dataset (owner 22-11: next 1000 profiles + inferred methods).
Runs on Kaggle (meta-kaggle attached; streaming scans, no per-user API calls). Input: members.json (TeamId, rank, score, subs,
usernames). Output: profiles.json per TeamId with tier/medals/domain history/CASMI artifacts and an inferred method with confidence.
Public, professional platform data only.
"""
from pathlib import Path
import argparse, json, re, sys, time
import polars as pl

CASMI = 143318
DOMAIN = re.compile(r'molecul|polymer|chem|protein|cafa|rna|ribonanza|bms-|champs|belka|leash|moa|novozymes|enzyme|drug|tox|spectr|nmr|metabol|single-cell|genom|biohub|birdclef|g2net|hms-|cell', re.I)
METHOD_KW = {'APRIOR/UNIQ': r'aprior|uniq', 'stack/blend': r'stack|blend|ensemble|fusion|rrf', 'PubChem': r'pubchem', 'priors (doc/NP)': r'prior|popularity|np[-_]?prior',
             'forward models (ICEBERG/GLACIER/FIORA/CFM)': r'iceberg|glacier|fiora|cfm|forward', 'DreaMS': r'dreams', 'MIST': r'\bmist\b|mist-',
             'fingerprint net / FPNet': r'fpnet|fingerprint|\bfp\b', 'ranker (LGBM/LambdaRank)': r'lgbm|lightgbm|lambda|ranker|rerank',
             'cosine/library baseline': r'cosine|library|baseline|spectral', 'de novo / generative': r'denovo|de-novo|generat|c3gen|expansion|brics',
             'network/analog propagation': r'network|analog|neighbo', 'Peaks to Structures lineage': r'peaks[-_]?to[-_]?structures', 'EDA': r'\beda\b|explor'}
LINEAGE = [(0.465, 'Gluzdov v4g assets (0,465)'), (0.479, 'Variant M consensus (0,477–0,479)'), (0.484, 'Peaks to Structures + ext-lib overlay (0,484)'),
           (0.487, 'guhongbin-variant (0,487)'), (0.495, 'buurnetwerk + FR + P5 (0,495)'), (0.498, 'APRIOR + UNIQ (0,498)'), (0.500, 'APRIOR-stack herordening (0,500)')]


def scan(base, name, cols):
    f = next(base.rglob(name)); return pl.scan_csv(f, infer_schema_length=0, ignore_errors=True).select(cols)


def infer_method(score, tags, lineage_owner, n_casmi_kernels, n_casmi_datasets):
    if n_casmi_datasets and any(t in tags for t in ('DreaMS', 'MIST', 'de novo / generative', 'forward models (ICEBERG/GLACIER/FIORA/CFM)')):
        return f"eigen componenten ({', '.join(t for t in tags if t in ('DreaMS','MIST','de novo / generative','forward models (ICEBERG/GLACIER/FIORA/CFM)'))}) bovenop de publieke lijn", 'middel'
    step = min(LINEAGE, key=lambda x: abs(x[0]-score))
    if score >= 0.515:
        return 'privé-methode boven de publieke lijn (onbekend; waarschijnlijk rangschikker + ensemble/meerdere kNN-kanalen, zie top-12-synthese)', 'laag'
    if score >= 0.492:
        return f"publieke forklijn tot {step[1]}, plus afstemming{' (eigen tags: '+', '.join(tags)+')' if tags else ''}", ('middel' if tags or lineage_owner else 'laag')
    return f"oudere publieke variant rond {step[1]}" if score >= 0.46 else 'baseline of eenvoudige eigen pijplijn (onder de publieke lijn)', 'laag'


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--meta', type=Path, required=True); ap.add_argument('--members', type=Path, required=True)
    ap.add_argument('--out', type=Path, required=True); a = ap.parse_args(); a.out.mkdir(parents=True, exist_ok=True); t0 = time.monotonic()
    log = lambda **k: print(json.dumps({'t': round(time.monotonic()-t0), **k}), flush=True)
    teams = json.loads(a.members.read_text()); unames = sorted({u.lower() for t in teams for u in t['users']})
    users = scan(a.meta, 'Users.csv', ['Id', 'UserName', 'DisplayName', 'RegisterDate', 'PerformanceTier']).with_columns(pl.col('UserName').str.to_lowercase().alias('un')) \
        .filter(pl.col('un').is_in(unames)).collect(engine='streaming')
    uid = dict(zip(users['un'].to_list(), users['Id'].to_list())); ids = list(uid.values()); log(stage='users', found=len(uid), of=len(unames))
    ach = scan(a.meta, 'UserAchievements.csv', ['UserId', 'AchievementType', 'Tier', 'Points', 'CurrentRanking', 'HighestRanking', 'TotalGold', 'TotalSilver', 'TotalBronze']) \
        .filter(pl.col('UserId').is_in(ids) & (pl.col('AchievementType') == 'Competitions')).collect(engine='streaming'); log(stage='achievements', rows=ach.height)
    tm = scan(a.meta, 'TeamMemberships.csv', ['TeamId', 'UserId']).filter(pl.col('UserId').is_in(ids)).collect(engine='streaming')
    tms = scan(a.meta, 'Teams.csv', ['Id', 'CompetitionId', 'Medal', 'PrivateLeaderboardRank']).filter(pl.col('Id').is_in(tm['TeamId'].unique().to_list())).collect(engine='streaming')
    comps = scan(a.meta, 'Competitions.csv', ['Id', 'Slug', 'TotalTeams']).collect(engine='streaming')
    hist = tm.join(tms, left_on='TeamId', right_on='Id').join(comps, left_on='CompetitionId', right_on='Id', how='left'); log(stage='history', rows=hist.height)
    orgs = scan(a.meta, 'UserOrganizations.csv', ['UserId', 'OrganizationId']).filter(pl.col('UserId').is_in(ids)).collect(engine='streaming') \
        .join(scan(a.meta, 'Organizations.csv', ['Id', 'Name']).collect(engine='streaming'), left_on='OrganizationId', right_on='Id', how='left')
    # CASMI artifacts: kernels with CASMI as competition source; datasets whose slug/title mentions casmi/enveda
    kvc = scan(a.meta, 'KernelVersionCompetitionSources.csv', ['KernelVersionId', 'SourceCompetitionId']).filter(pl.col('SourceCompetitionId') == str(CASMI)).collect(engine='streaming')
    kv = scan(a.meta, 'KernelVersions.csv', ['Id', 'ScriptId', 'AuthorUserId', 'Title']).filter(pl.col('Id').is_in(kvc['KernelVersionId'].to_list()) & pl.col('AuthorUserId').is_in(ids)).collect(engine='streaming')
    kk = scan(a.meta, 'Kernels.csv', ['Id', 'CurrentUrlSlug', 'TotalVotes', 'AuthorUserId']).filter(pl.col('Id').is_in(kv['ScriptId'].unique().to_list())).collect(engine='streaming')
    kds = scan(a.meta, 'KernelVersionDatasetSources.csv', ['KernelVersionId', 'SourceDatasetVersionId']).filter(pl.col('KernelVersionId').is_in(kv['Id'].to_list())).collect(engine='streaming')
    dsv = scan(a.meta, 'DatasetVersions.csv', ['Id', 'DatasetId', 'Slug', 'Title', 'CreatorUserId']).collect(engine='streaming')
    src_owner = kds.join(dsv, left_on='SourceDatasetVersionId', right_on='Id', how='left')
    own_ds = dsv.filter(pl.col('CreatorUserId').is_in(ids) & (pl.col('Slug').str.contains('(?i)casmi|enveda') | pl.col('Title').str.contains('(?i)casmi|enveda'))).unique(['DatasetId'])
    log(stage='casmi_artifacts', kernel_versions=kv.height, kernels=kk.height, own_datasets=own_ds.height)
    name_of = dict(zip(users['Id'].to_list(), users['UserName'].to_list()))
    out = {}
    for t in teams:
        mem = []; tags = set(); lineage_owner = None; nk = nd = 0; dom = []
        for u in t['users']:
            i = uid.get(u.lower())
            if i is None:
                mem.append({'user': u, 'found': False}); continue
            a_ = ach.filter(pl.col('UserId') == i); h = hist.filter(pl.col('UserId') == i)
            medals = {k: int(a_[c][0] or 0) if a_.height else 0 for k, c in (('goud', 'TotalGold'), ('zilver', 'TotalSilver'), ('brons', 'TotalBronze'))}
            d = h.filter(pl.col('Slug').fill_null('').str.contains(DOMAIN.pattern)) if h.height else h
            dom += [f"{r['Slug']} ({r['PrivateLeaderboardRank'] or '?'}/{r['TotalTeams'] or '?'}{', medaille '+str(r['Medal']) if r['Medal'] else ''})" for r in d.head(6).iter_rows(named=True)]
            org = orgs.filter(pl.col('UserId') == i)['Name'].to_list()
            urow = users.filter(pl.col('Id') == i).row(0, named=True)
            kslugs = kk.filter(pl.col('AuthorUserId') == i)['CurrentUrlSlug'].to_list(); nk += len(kslugs)
            dsl = own_ds.filter(pl.col('CreatorUserId') == i)['Slug'].to_list(); nd += len(dsl)
            for s in kslugs + dsl:
                tags |= {k for k, rx in METHOD_KW.items() if re.search(rx, s or '', re.I)}
            vids = kv.filter(pl.col('AuthorUserId') == i)['Id'].to_list()
            owners = src_owner.filter(pl.col('KernelVersionId').is_in(vids))['CreatorUserId'].drop_nulls().to_list()
            if owners:
                top = max(set(owners), key=owners.count); lineage_owner = name_of.get(top, f'id{top}')
            mem.append({'user': u, 'found': True, 'tier': urow['PerformanceTier'], 'registered': (urow['RegisterDate'] or '')[:10],
                        'comps': int(h['CompetitionId'].n_unique()) if h.height else 0, 'medals': medals, 'orgs': org, 'casmi_kernels': kslugs[:5], 'casmi_datasets': dsl[:5]})
        meth, conf = infer_method(t['score'], sorted(tags), lineage_owner, nk, nd)
        out[t['team_id']] = {'members': mem, 'domain_history': dom[:8], 'casmi_tags': sorted(tags), 'dataset_lineage_owner': lineage_owner,
                             'inferred_method': meth, 'method_confidence': conf}
    (a.out/'profiles.json').write_text(json.dumps(out, ensure_ascii=False)); log(stage='done', teams=len(out))


if __name__ == '__main__':
    sys.exit(main())
