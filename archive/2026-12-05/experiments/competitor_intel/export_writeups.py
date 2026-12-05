"""Export all public CASMI26 notebooks (text) + an index from Meta Kaggle and Meta Kaggle Code (owner 22-11: collect all writeup
data in one folder for a Knitweb knowledge graph / LightRAG). Runs on Kaggle; no per-notebook API calls.
Output: notebooks/<kernel_id>_<slug>.md (markdown + code, outputs stripped), index.jsonl (metadata), datasets.jsonl (descriptions of
the datasets those notebooks use). Public data only.
"""
from pathlib import Path
import argparse, json, re, sys, time
import polars as pl

CASMI = '143318'


def scan(base, name, cols):
    return pl.scan_csv(next(base.rglob(name)), infer_schema_length=0, ignore_errors=True).select(cols)


def nb_text(path):
    if path.suffix == '.ipynb':
        try:
            nb = json.loads(path.read_text(errors='ignore'))
        except Exception:
            return path.read_text(errors='ignore')[:200000]
        out = []
        for c in nb.get('cells', []):
            src = ''.join(c.get('source', [])) if isinstance(c.get('source'), list) else str(c.get('source', ''))
            out.append(src if c.get('cell_type') == 'markdown' else '```python\n' + src + '\n```')
        return '\n\n'.join(out)
    return path.read_text(errors='ignore')


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--meta', type=Path, required=True); ap.add_argument('--code', type=Path, required=True)
    ap.add_argument('--out', type=Path, required=True); a = ap.parse_args(); (a.out/'notebooks').mkdir(parents=True, exist_ok=True); t0 = time.monotonic()
    log = lambda **k: print(json.dumps({'t': round(time.monotonic()-t0), **k}), flush=True)
    kvc = scan(a.meta, 'KernelVersionCompetitionSources.csv', ['KernelVersionId', 'SourceCompetitionId']).filter(pl.col('SourceCompetitionId') == CASMI).collect(engine='streaming')
    kv = scan(a.meta, 'KernelVersions.csv', ['Id', 'ScriptId', 'AuthorUserId', 'Title', 'CreationDate']).filter(pl.col('Id').is_in(kvc['KernelVersionId'].to_list())).collect(engine='streaming')
    kk = scan(a.meta, 'Kernels.csv', ['Id', 'AuthorUserId', 'CurrentKernelVersionId', 'ForkParentKernelVersionId', 'CurrentUrlSlug', 'TotalVotes', 'MadePublicDate']) \
        .filter(pl.col('Id').is_in(kv['ScriptId'].unique().to_list())).collect(engine='streaming')
    kk = kk.filter(pl.col('MadePublicDate').is_not_null() & (pl.col('MadePublicDate') != ''))
    users = scan(a.meta, 'Users.csv', ['Id', 'UserName']).filter(pl.col('Id').is_in(kk['AuthorUserId'].unique().to_list())).collect(engine='streaming')
    uname = dict(zip(users['Id'].to_list(), users['UserName'].to_list()))
    cur = kk['CurrentKernelVersionId'].drop_nulls().to_list()
    titles = dict(zip(*scan(a.meta, 'KernelVersions.csv', ['Id', 'Title']).filter(pl.col('Id').is_in(cur)).collect(engine='streaming').to_dict(as_series=False).values()))
    parents = kk['ForkParentKernelVersionId'].drop_nulls().unique().to_list()
    pv = scan(a.meta, 'KernelVersions.csv', ['Id', 'ScriptId']).filter(pl.col('Id').is_in(parents)).collect(engine='streaming')
    pslug = dict(zip(pv['Id'].to_list(), [None]*pv.height))
    ps = scan(a.meta, 'Kernels.csv', ['Id', 'AuthorUserId', 'CurrentUrlSlug']).filter(pl.col('Id').is_in(pv['ScriptId'].unique().to_list())).collect(engine='streaming')
    ps_map = {r['Id']: (r['AuthorUserId'], r['CurrentUrlSlug']) for r in ps.iter_rows(named=True)}
    pslug = {r['Id']: ps_map.get(r['ScriptId']) for r in pv.iter_rows(named=True)}
    kds = scan(a.meta, 'KernelVersionDatasetSources.csv', ['KernelVersionId', 'SourceDatasetVersionId']).filter(pl.col('KernelVersionId').is_in(cur)).collect(engine='streaming')
    dsv = scan(a.meta, 'DatasetVersions.csv', ['Id', 'DatasetId', 'Slug', 'Title', 'CreatorUserId', 'Description']).filter(pl.col('Id').is_in(kds['SourceDatasetVersionId'].unique().to_list())).collect(engine='streaming')
    dmap = {r['Id']: r for r in dsv.iter_rows(named=True)}
    log(stage='meta', kernels=kk.height, current_versions=len(cur), dataset_versions=dsv.height)
    found = missing = 0
    with (a.out/'index.jsonl').open('w') as idx:
        for r in kk.iter_rows(named=True):
            vid = r['CurrentKernelVersionId']
            if not vid:
                continue
            v = int(vid); d = a.code/f'{v//1000000:04d}'/f'{(v//1000) % 1000:03d}'
            path = next((d/f'{v}{ext}' for ext in ('.ipynb', '.py', '.r', '.R', '.Rmd') if (d/f'{v}{ext}').exists()), None)
            title = titles.get(vid) or r['CurrentUrlSlug']
            score = re.findall(r'(?:lb|LB|score|public)?\s*[:=]?\s*(0\.[2-6]\d{1,3})', title or '')
            srcs = [f"{uname.get(dmap[s]['CreatorUserId'], dmap[s]['CreatorUserId'])}/{dmap[s]['Slug']}" for s in kds.filter(pl.col('KernelVersionId') == vid)['SourceDatasetVersionId'].to_list() if s in dmap]
            par = pslug.get(r['ForkParentKernelVersionId']) if r['ForkParentKernelVersionId'] else None
            rec = {'kernel_id': r['Id'], 'version_id': vid, 'author': uname.get(r['AuthorUserId'], r['AuthorUserId']), 'slug': r['CurrentUrlSlug'], 'title': title,
                   'votes': int(r['TotalVotes'] or 0), 'fork_parent': (f"{uname.get(par[0], par[0])}/{par[1]}" if par else None), 'datasets': srcs,
                   'score_claims': score[:3], 'has_code': path is not None}
            if path is not None:
                (a.out/'notebooks'/f"{r['Id']}_{(r['CurrentUrlSlug'] or 'nb')[:80]}.md").write_text(f"# {title}\n\n{nb_text(path)}", encoding='utf-8'); found += 1
            else:
                missing += 1
            idx.write(json.dumps(rec, ensure_ascii=False)+'\n')
    with (a.out/'datasets.jsonl').open('w') as f:
        for r in dsv.unique('DatasetId').iter_rows(named=True):
            f.write(json.dumps({'dataset': f"{uname.get(r['CreatorUserId'], r['CreatorUserId'])}/{r['Slug']}", 'title': r['Title'], 'description': (r['Description'] or '')[:20000]}, ensure_ascii=False)+'\n')
    log(stage='done', notebooks_with_code=found, without_code=missing)


if __name__ == '__main__':
    sys.exit(main())
