"""Version deltas of public CASMI26 notebooks (owner 28-11: learn from the changes players make, with the leaderboard points
each change gained). Runs on Kaggle with meta-kaggle (titles of every version, up to its refresh) and meta-kaggle-code (code of
every version, up to its refresh) attached. Public data only; no per-notebook API calls; nothing is executed from the notebooks.

Per public notebook that used the CASMI26 competition data, every version is listed with its title, date and the LB claim parsed
from the title ("LB 0.511", "0.49+", ...). Two kinds of delta records:
  * within a notebook: consecutive versions whose claims differ (and the first->last claimed pair);
  * across a fork: a child's first claimed version against the parent version it was forked from.
Each record carries a compact unified diff of the code text (outputs stripped), capped per record.
A title claim is not evidence: claims can be LB-fitted or wrong. The diff shows what changed; the claim is only a pointer.
Output: versions.jsonl, deltas.jsonl, diffs/<record>.diff. Attribution: Claude (Opus 5.5), 28-11. No pandas.
"""
from __future__ import annotations
import argparse, difflib, json, re, sys, time
from pathlib import Path
import polars as pl

CASMI = '143318'
CLAIM = re.compile(r'(?:lb|LB|Lb|score|public|PB)?\s*[:=@]?\s*\[?\s*(0\.[2-6]\d{1,3})')
MAX_DIFF_LINES = 600


def scan(base, name, cols):
    return pl.scan_csv(next(base.rglob(name)), infer_schema_length=0, ignore_errors=True).select(cols)


def code_text(code_root: Path, vid: int):
    d = code_root/f'{vid//1000000:04d}'/f'{(vid//1000) % 1000:03d}'
    for ext in ('.ipynb', '.py'):
        p = d/f'{vid}{ext}'
        if p.exists():
            if ext == '.py':
                return p.read_text(errors='ignore')
            try:
                nb = json.loads(p.read_text(errors='ignore'))
            except Exception:
                return p.read_text(errors='ignore')
            out = []
            for c in nb.get('cells', []):
                src = ''.join(c.get('source', [])) if isinstance(c.get('source'), list) else str(c.get('source', ''))
                out.append(('# [markdown]\n' + src) if c.get('cell_type') == 'markdown' else src)
            return '\n# ----- cell -----\n'.join(out)
    return None


def claim(title):
    m = CLAIM.findall(title or '')
    return float(m[0]) if m else None


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--meta', type=Path, required=True); ap.add_argument('--code', type=Path, required=True)
    ap.add_argument('--out', type=Path, required=True); a = ap.parse_args(); (a.out/'diffs').mkdir(parents=True, exist_ok=True); t0 = time.monotonic()
    log = lambda **k: print(json.dumps({'t': round(time.monotonic()-t0), **k}), flush=True)
    kvc = scan(a.meta, 'KernelVersionCompetitionSources.csv', ['KernelVersionId', 'SourceCompetitionId']).filter(pl.col('SourceCompetitionId') == CASMI).collect(engine='streaming')
    vids = set(kvc['KernelVersionId'].to_list())
    kv = scan(a.meta, 'KernelVersions.csv', ['Id', 'ScriptId', 'VersionNumber', 'Title', 'CreationDate', 'AuthorUserId']).filter(pl.col('Id').is_in(list(vids))).collect(engine='streaming')
    kk = scan(a.meta, 'Kernels.csv', ['Id', 'AuthorUserId', 'ForkParentKernelVersionId', 'CurrentUrlSlug', 'TotalVotes', 'MadePublicDate']) \
        .filter(pl.col('Id').is_in(kv['ScriptId'].unique().to_list())).collect(engine='streaming')
    kk = kk.filter(pl.col('MadePublicDate').is_not_null() & (pl.col('MadePublicDate') != ''))
    pub = {r['Id']: r for r in kk.iter_rows(named=True)}
    # all versions of the public CASMI kernels (a version may lack the competition-source row; take every version of the script)
    allv = scan(a.meta, 'KernelVersions.csv', ['Id', 'ScriptId', 'VersionNumber', 'Title', 'CreationDate']).filter(pl.col('ScriptId').is_in(list(pub))).collect(engine='streaming')
    users = scan(a.meta, 'Users.csv', ['Id', 'UserName']).filter(pl.col('Id').is_in(kk['AuthorUserId'].unique().to_list())).collect(engine='streaming')
    uname = dict(zip(users['Id'].to_list(), users['UserName'].to_list()))
    parents = [p for p in kk['ForkParentKernelVersionId'].drop_nulls().unique().to_list() if p]
    pv = scan(a.meta, 'KernelVersions.csv', ['Id', 'ScriptId', 'VersionNumber', 'Title']).filter(pl.col('Id').is_in(parents)).collect(engine='streaming')
    pvm = {r['Id']: r for r in pv.iter_rows(named=True)}
    log(stage='meta', public_kernels=len(pub), versions=allv.height, fork_parent_versions=pv.height)

    by = {}
    for r in allv.iter_rows(named=True):
        try:
            r['vn'] = int(r['VersionNumber'] or 0)
        except ValueError:
            r['vn'] = 0
        r['claim'] = claim(r['Title']); by.setdefault(r['ScriptId'], []).append(r)
    nrec = ncode = 0
    with (a.out/'versions.jsonl').open('w') as fv, (a.out/'deltas.jsonl').open('w') as fd:
        def emit(kind, sid, va, vb, ca, cb):
            nonlocal nrec, ncode
            ta, tb = code_text(a.code, int(va['Id'])), code_text(a.code, int(vb['Id']))
            rid = f"{sid}_{va['Id']}_{vb['Id']}"; nd = None
            if ta is not None and tb is not None:
                diff = list(difflib.unified_diff(ta.splitlines(), tb.splitlines(), f"v{va.get('vn', '?')}", f"v{vb.get('vn', '?')}", n=1, lineterm=''))
                nd = len(diff); (a.out/'diffs'/f'{rid}.diff').write_text('\n'.join(diff[:MAX_DIFF_LINES]), encoding='utf-8'); ncode += 1
            k = pub.get(sid, {})
            fd.write(json.dumps({'id': rid, 'kind': kind, 'author': uname.get(k.get('AuthorUserId'), k.get('AuthorUserId')), 'slug': k.get('CurrentUrlSlug'),
                                 'votes': int(k.get('TotalVotes') or 0), 'from': {'version_id': va['Id'], 'vn': va.get('vn'), 'title': va.get('Title'), 'date': va.get('CreationDate'), 'claim': ca},
                                 'to': {'version_id': vb['Id'], 'vn': vb.get('vn'), 'title': vb.get('Title'), 'date': vb.get('CreationDate'), 'claim': cb},
                                 'delta': None if ca is None or cb is None else round(cb - ca, 4), 'diff_lines': nd}, ensure_ascii=False) + '\n'); nrec += 1
        for sid, vs in by.items():
            vs.sort(key=lambda r: r['vn']); k = pub[sid]
            for r in vs:
                fv.write(json.dumps({'script': sid, 'author': uname.get(k['AuthorUserId'], k['AuthorUserId']), 'slug': k['CurrentUrlSlug'], 'vn': r['vn'],
                                     'version_id': r['Id'], 'title': r['Title'], 'date': r['CreationDate'], 'claim': r['claim']}, ensure_ascii=False) + '\n')
            cl = [r for r in vs if r['claim'] is not None]
            for x, y in zip(cl, cl[1:]):
                if x['claim'] != y['claim']:
                    emit('within', sid, x, y, x['claim'], y['claim'])
            if len(cl) >= 2 and (cl[0], cl[-1]) != (cl[-2], cl[-1]):
                emit('first_last', sid, cl[0], cl[-1], cl[0]['claim'], cl[-1]['claim'])
            par = k.get('ForkParentKernelVersionId')
            if par and par in pvm and cl:
                p = dict(pvm[par]); p['vn'] = p.get('VersionNumber'); pc = claim(p.get('Title'))
                emit('fork', sid, p, cl[0], pc, cl[0]['claim'])
    log(stage='done', delta_records=nrec, with_code_diff=ncode)


if __name__ == '__main__':
    sys.exit(main())
