"""Publications for CASMI26 leaderboard participants by name match in OpenAlex (zcode, 12-12).

Deliverable for the owner, private only. Every match is a NAME-match inference on public
leaderboard display names; it is never evidence that the account is that person. Group-level
results go to the chapter-85 supplement; this CSV is the per-name part.
"""
import json, re, time, unicodedata, datetime, sys
from pathlib import Path
import urllib.request, urllib.parse

OUT = Path('/Users/develuse/outputs/CASMI26/spelers_6000_20261212')
LB = json.loads((OUT / 'leaderboard_20261212.json').read_text())['rows']
LOG = OUT / 'openalex_log.jsonl'
MATCH = OUT / 'spelers6000_publicaties.csv'
MAILTO = 'field-study@example.org'
STOP = {'and', '&', 'the', 'team', 'duo', 'solo', 'ai', 'ml', 'cv', 'lb', 'dl', 'kaggle', 'nvidia',
        'spectrum', 'spectra', 'mass', 'ms2', 'chem', 'molecule', 'molecules', 'mrr', 'rmsd', 'smiles',
        'tandem', 'nl', 'en', 'van', 'de', 'der', 'den', 'pro', 'experiment', 'baseline', 'overfit',
        'luck', 'need', 'trust', 'submission', 'top', 'best', 'final', 'solos', 'et', 'al', 'probe',
        'test', 'v1', 'v2'}


def norm(name):
    s = unicodedata.normalize('NFKD', name)
    s = ''.join(c for c in s if not unicodedata.combining(c))
    return ' '.join(re.findall(r"[^\W\d_]+", s.lower(), re.UNICODE))


def plausible(name):
    toks = re.findall(r"[^\W\d_]+(?:['-][^\W\d_]+)*", name.strip(), re.UNICODE)
    if not 2 <= len(toks) <= 4 or any(t.lower() in STOP for t in toks):
        return False
    return all(t[0].isupper() and 2 <= len(t) <= 18 for t in toks)


def get(url, tries=4):
    for a in range(tries):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': f'casmi26-field-study ({MAILTO})'})
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.loads(r.read())
        except Exception as e:
            wait = 3 * (a + 1)
            print('retry', type(e).__name__, str(e)[:120], 'sleep', wait, flush=True)
            time.sleep(wait)
    return None


rows = []
for i, r in enumerate(LB, 1):
    rows.append({'rank': i, 'team': r['team'], 'score': float(r['score']), 'submitted': r['submitted'][:10],
                 'plausible': plausible(r['team'])})
names_seen = {}
for r in rows:
    if r['plausible']:
        names_seen.setdefault(norm(r['team']), []).append(r['rank'])
print('teams', len(rows), '| plausible', sum(r['plausible'] for r in rows), '| unique names', len(names_seen), flush=True)

done = {}
if LOG.exists():
    for line in LOG.read_text().splitlines():
        try:
            e = json.loads(line)
            done[e['key']] = e
        except json.JSONDecodeError:
            pass
print('al bestaand:', len(done), flush=True)

out_f = LOG.open('a', encoding='utf-8')
for k, (name, ranks) in enumerate(sorted(names_seen.items()), 1):
    if k % 200 == 0:
        print(f'{k}/{len(names_seen)}', flush=True)
    if k in done:
        continue
    q = urllib.parse.quote(name)
    d = get(f'https://api.openalex.org/authors?filter=display_name.search:{q}&per_page=5&mailto={MAILTO}')
    if d is None:   # after all retries still failing: do NOT record, resume on the next run
        print('API blijft weigeren bij', name, '— stop; hervat later', flush=True)
        break
    rec = {'key': name, 'utc': datetime.datetime.now(datetime.timezone.utc).isoformat(), 'n_results': 0, 'match': None}
    if d and d.get('results'):
        rec['n_results'] = len(d['results'])
        for cand in d['results']:
            if norm(cand.get('display_name', '')) == name:
                rec['match'] = {'openalex_id': cand['id'], 'name': cand['display_name'],
                                'works_count': cand.get('works_count'), 'cited_by_count': cand.get('cited_by_count'),
                                'h_index': (cand.get('summary_stats') or {}).get('h_index'),
                                'affiliations': [((a.get('institution') or {}).get('display_name') or
                                                  (a.get('affiliation') or {}).get('display_name'))
                                                 for a in (cand.get('affiliations') or [])[:2]],
                                'topics': [t['display_name'] for t in (cand.get('topics') or [])[:2]]}
                break
    out_f.write(json.dumps(rec) + '\n')
    out_f.flush()
    time.sleep(0.5)   # ~2 rps: the anonymous OpenAlex pool 429s faster than this
out_f.close()

matches = {}
for line in LOG.read_text().splitlines():
    e = json.loads(line)
    if e.get('match'):
        matches[e['key']] = e['match']

works = {}
for k, (name, m) in enumerate(sorted(matches.items()), 1):
    aid = m['openalex_id'].rsplit('/', 1)[-1]
    d = get(f'https://api.openalex.org/works?filter=author.id:{aid},primary_location.source.type:journal'
            f'&sort=publication_date:desc&per_page=3&select=display_name,publication_year,doi&mailto={MAILTO}')
    works[name] = [{'title': w.get('display_name'), 'year': w.get('publication_year'), 'doi': w.get('doi')}
                   for w in (d.get('results') or [])] if d else []
    time.sleep(0.5)

with MATCH.open('w', encoding='utf-8') as f:
    f.write('rank,team_name_on_leaderboard,score,matched_name,openalex_id,works_count,cited_by_count,h_index,'
            'affiliation,topics,three_recent_works\n')
    n = 0
    for r in rows:
        m = matches.get(norm(r['team']))
        if not m:
            continue
        n += 1
        w = works.get(norm(r['team'])) or []
        f.write('|'.join(['%d' % r['rank'], r['team'], '%.3f' % r['score'], m['name'], m['openalex_id'],
                          str(m['works_count']), str(m['cited_by_count']), str(m['h_index']),
                          '; '.join(m['affiliations']), '; '.join(m['topics']),
                          ' || '.join(f"{x['year']} {x['title']}" for x in w)]) + '\n')
print('koppelingen geschreven:', n, 'van', len(rows), 'teams')
