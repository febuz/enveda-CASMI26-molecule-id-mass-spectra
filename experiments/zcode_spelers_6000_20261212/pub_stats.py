"""Compute the chapter-85b publication statistics from the enrichment logs (zcode, 12-12)."""
import json, statistics, collections
from pathlib import Path

OUT = Path('/Users/develuse/outputs/CASMI26/spelers_6000_20261212')
lb = json.loads((OUT / 'leaderboard_20261212.json').read_text())['rows']
log = [json.loads(l) for l in (OUT / 'crossref_log.jsonl').read_text().splitlines() if l.strip()]
oa = {}
for l in (OUT / 'openalex_log.jsonl').read_text().splitlines():
    e = json.loads(l)
    if e.get('match'):
        oa[e['key']] = e['match']

import re, unicodedata
def norm(name):
    s = unicodedata.normalize('NFKD', name)
    s = ''.join(c for c in s if not unicodedata.combining(c))
    return ' '.join(re.findall(r'[^\W\d_]+', s.lower(), re.UNICODE))

matched_keys = {e['key'] for e in log if e.get('n_matched', 0) > 0}
works_of = {e['key']: e['n_matched'] for e in log}
bands = [('G1 top10', 0, 10), ('G2 11-100', 10, 100), ('G3 101-500', 100, 500),
         ('G4 501-1437', 500, 1437), ('G5 1438-2000', 1437, 2000), ('G6 2001+', 2000, len(lb))]
print('n teams %d | n plausible %d | n names queried %d | names with >=1 matched work %d' % (
    len(lb), sum(1 for r in lb if norm(r['team']).count(' ') >= 1), len(log), len(matched_keys)))
print()
for g, a, b in bands:
    n = 0; tot = 0; hits = []
    for i, r in enumerate(lb[a:b], a + 1):
        k = norm(r['team'])
        if k in works_of:
            n += 1
            if k in matched_keys:
                tot += 1
                hits.append(i)
    pct = f'{100*tot/n:.1f}%' if n else '-'
    ranks = f'(rangen {min(hits)}-{max(hits)})' if hits else ''
    print(f'{g:14s} plausible {n:4d} | met publicaties {tot:4d} ({pct}) {ranks}')
mw = [works_of[k] for k in matched_keys]
oa_w = [m['works_count'] for m in oa.values()]
oa_h = [m['h_index'] for m in oa.values() if m.get('h_index') is not None]
print()
print('Crossref matched werken per naam: mediaan %.0f, p90 %.0f, max %d' % (
    statistics.median(mw), sorted(mw)[int(0.9*len(mw))], max(mw)))
if oa_w:
    print('OpenAlex-profielen (n=%d): werktelling mediaan %.0f | h-index mediaan %.0f | max h %d' % (
        len(oa), statistics.median(oa_w), statistics.median(oa_h), max(oa_h)))
# voorbeelden: hoogste-rang teams met publicaties
ex = []
for i, r in enumerate(lb, 1):
    k = norm(r['team'])
    if k in matched_keys and k in oa:
        ex.append((i, r['team'], float(r['score']), oa[k]['works_count'], oa[k]['h_index'], oa[k]['affiliations']))
print()
print('voorbeelden bovenin het veld (met OpenAlex-profiel):')
for e in ex[:12]:
    print('  rang %d %s %.3f | works %s h %s | %s' % (e[0], e[1][:30], e[2], e[3], e[4], '; '.join(e[5])[:50]))
