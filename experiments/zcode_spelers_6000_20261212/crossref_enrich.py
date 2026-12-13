"""Crossref fallback for the participant-publication link (zcode, 12-12).

OpenAlex's anonymous daily budget for this IP was exhausted (429, shared free pool), so the
author-profile route (works_count, h-index) stopped at 57 names. Crossref has no author
profiles; per plausible team name it gives matched works (author-token match on the work's
author list), a rough total, and three recent matched works. Weaker evidence, flagged as such.
"""
import json, re, time, unicodedata, datetime
from pathlib import Path
import urllib.request, urllib.parse

OUT = Path('/Users/develuse/outputs/CASMI26/spelers_6000_20261212')
LB = json.loads((OUT / 'leaderboard_20261212.json').read_text())['rows']
LOG = OUT / 'crossref_log.jsonl'
MATCH = OUT / 'spelers6000_publicaties.csv'
OA_LOG = OUT / 'openalex_log.jsonl'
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


def get(url, tries=3):
    for a in range(tries):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': f'casmi26-field-study/1.0 (mailto:{MAILTO})'})
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.loads(r.read())
        except urllib.error.HTTPError as e:
            if e.code == 429 or e.code >= 500:
                time.sleep(int(e.headers.get('Retry-After') or 5 * (a + 1)))
                continue
            return None
        except Exception:
            time.sleep(3 * (a + 1))
    return None


def name_tokens(name):
    return set(norm(name).split())


rows = []
for i, r in enumerate(LB, 1):
    rows.append({'rank': i, 'team': r['team'], 'score': float(r['score']), 'submitted': r['submitted'][:10],
                 'plausible': plausible(r['team'])})
names = {}
for r in rows:
    if r['plausible']:
        names.setdefault(norm(r['team']), []).append(r['rank'])

oa = {}
if OA_LOG.exists():
    for line in OA_LOG.read_text().splitlines():
        try:
            e = json.loads(line)
            if e.get('match'):
                oa[e['key']] = e['match']
        except json.JSONDecodeError:
            pass

done = {}
if LOG.exists():
    for line in LOG.read_text().splitlines():
        try:
            e = json.loads(line)
            done[e['key']] = e
        except json.JSONDecodeError:
            pass
print('names', len(names), '| crossref al klaar:', len(done), '| openalex-profielen:', len(oa), flush=True)

f = LOG.open('a', encoding='utf-8')
import threading
from concurrent.futures import ThreadPoolExecutor
_lock = threading.Lock()
_todo = [(name, ranks) for name, ranks in sorted(names.items()) if name not in done]
print('te doen:', len(_todo), flush=True)


def work(pair):
    idx, (name, ranks) = pair
    q = urllib.parse.quote(name)
    d = get(f'https://api.crossref.org/works?query.author={q}&rows=20&mailto={MAILTO}'
            f'&select=title,author,published,container-title,DOI,is-referenced-by-count')
    if d is None:
        with _lock:
            print('Crossref blijft weigeren bij', name, '— overgeslagen (hervatbaar)', flush=True)
        return False
    items = (d.get('message') or {}).get('items') or []
    total = (d.get('message') or {}).get('total-results') or 0
    want = name_tokens(name)
    want_last = norm(name).split()[-1]
    want_first = norm(name).split()[0]
    matched = []
    for it in items:
        for a in it.get('author', []):
            fam = (a.get('family') or '').lower()
            giv = (a.get('given') or '').lower()
            gt = set(norm(fam + ' ' + giv).split())
            if gt == want or (fam == want_last and giv.replace('.', '') and
                              all(c == want_first[i] for i, c in enumerate(giv.replace('.', '').replace(' ', '')[:2]) if i < len(want_first))):
                matched.append(it)
                break
    rec = {'key': name, 'utc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
           'total_results': total, 'n_scanned': len(items), 'n_matched': len(matched),
           'works': [{'title': (m.get('title') or [''])[0][:160],
                      'year': ((m.get('published') or {}).get('date-parts') or [[None]])[0][0],
                      'venue': (m.get('container-title') or [''])[0][:80],
                      'citations': m.get('is-referenced-by-count')} for m in matched[:3]]}
    with _lock:
        f.write(json.dumps(rec) + '\n')
        f.flush()
    if idx % 250 == 0:
        with _lock:
            print(f'{idx}/{len(_todo)}', flush=True)
    time.sleep(0.3)
    return True


with ThreadPoolExecutor(max_workers=6) as ex2:
    ok = list(ex2.map(work, enumerate(_todo, 1)))
f.close()
if not all(ok):
    print('NIET alle namen verwerkt; hervat het script om de rest te halen', flush=True)

with MATCH.open('w', encoding='utf-8') as out:
    out.write('rang,teamnaam_op_klassement,score,naam_heeft_publicaties,aantal_werken_bij_naam_match,'
              'drie_recente_matched_publicaties,openalex_profiel_indien_beschikbaar\n')
    n = 0
    for r in rows:
        e = done.get(norm(r['team']))
        if not e or not e.get('n_matched'):
            continue
        n += 1
        oa_m = oa.get(norm(r['team']))
        oa_s = f"{oa_m['name']} | works {oa_m['works_count']} | h-index {oa_m['h_index']} | {'; '.join(oa_m['affiliations'])}" if oa_m else ''
        out.write('|'.join(['%d' % r['rank'], r['team'], '%.3f' % r['score'], 'ja',
                            '%d' % e['n_matched'],
                            ' || '.join(f"{w['year']} {w['title']} ({w['venue']}, {w['citations']}x)" for w in e['works']),
                            oa_s]) + '\n')
print('koppelingen geschreven:', n, 'van', len(rows), 'teams')
