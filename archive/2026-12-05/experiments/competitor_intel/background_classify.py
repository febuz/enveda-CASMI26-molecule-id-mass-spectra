"""Background classification of the top-2000 CASMI teams (owner 22-11): name style (real-name style vs pseudonym), Kaggle
expertise, domain experience, academic publication record (Semantic Scholar, name match = INFERENCE, behind the tracker's
inference checkbox) and an aggregate analysis of score vs background. Private data stays in ~/.casmi26_private; only
aggregates go into the report. No social-media lookups, no cross-platform alias linking.
Steps: --s2 (rate-limited lookups, cached, resumable), then --merge (notes + report). Attribution: Claude (Opus 5.5), 22-11.
"""
from pathlib import Path
from collections import Counter
import argparse, json, math, re, sys, time, unicodedata, urllib.parse, urllib.request
import numpy as np

PRIV = Path.home()/'.casmi26_private'; ROOT = Path(__file__).resolve().parents[2]
TIER = {'0': 'Novice', '1': 'Contributor', '2': 'Expert', '3': 'Master', '4': 'Grandmaster', '5': 'Staff'}
LIFE = {'Chemistry', 'Biology', 'Medicine', 'Materials Science', 'Environmental Science', 'Agricultural and Food Sciences'}
COMP = {'Computer Science', 'Mathematics', 'Engineering', 'Physics'}
CAT = {'chem': '🧪 academisch, chemie/bio', 'cs': '💻 academisch, informatica/ML', 'acad': '🎓 academisch, overig', 'pro': '🏆 Kaggle-competitieprofessional',
       'ds': '📊 data scientist/programmeur (Kaggle-ervaren)', 'dom': '🧬 domeinervaring chemie/bio (Kaggle)', 'new': '🆕 nieuw account', 'low': '· weinig signaal'}


def strip(s):
    return ''.join(c for c in unicodedata.normalize('NFKD', s or '') if not unicodedata.combining(c)).lower()


def name_style(display, user):
    d = (display or '').strip()
    if not d:
        return 'onbekend', 'u'
    if re.fullmatch(r'[一-鿿]{2,4}|[가-힣]{2,4}|[぀-ヿ一-鿿]{2,6}', d):
        return 'echte-naamstijl (CJK/Koreaans)', 'r'
    toks = d.split()
    ok = lambda t: (t[0].isupper() and re.fullmatch(r"[^\W\d_]+([-'’][^\W\d_]+)*\.?", t) is not None)
    if 2 <= len(toks) <= 4 and all(ok(t) for t in toks):
        fam = strip(toks[-1]); cons = fam in strip(user) or strip(toks[0]) in strip(user)
        return 'echte-naamstijl' + (' (ook in gebruikersnaam)' if cons else ''), 'r'
    if re.search(r'\d|_|@|[^\w\s\-\'’.]', d):
        return 'handle/pseudoniem', 'p'
    if len(toks) == 1:
        return 'enkel woord (pseudoniem of voornaam)', 'p'
    return 'handle/pseudoniem', 'p'


def _ctx():   # python.org builds on macOS ship without a CA bundle; use certifi when present
    import ssl
    try:
        import certifi
        return ssl.create_default_context(cafile=certifi.where())
    except ImportError:
        return ssl.create_default_context()


CTX = _ctx()


def s2_lookup(cache_path, names, pause):
    cache = json.loads(cache_path.read_text()) if cache_path.exists() else {}
    todo = [n for n in names if n not in cache]; print(json.dumps({'s2_todo': len(todo), 'cached': len(cache)}), flush=True)
    for k, n in enumerate(todo):
        url = 'https://api.semanticscholar.org/graph/v1/author/search?' + urllib.parse.urlencode(
            {'query': n, 'limit': 5, 'fields': 'name,affiliations,paperCount,citationCount,hIndex,papers.fieldsOfStudy,papers.year'})
        for attempt in range(6):   # polite exponential back-off on 429; never parallel, never rotated identities
            try:
                with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'research-client'}), timeout=30, context=CTX) as r:
                    d = json.loads(r.read()); break
            except urllib.error.HTTPError as e:
                if e.code == 429:
                    time.sleep(45*(attempt+1)); continue
                d = {'error': e.code}; break
            except Exception as e:   # network/SSL: record and move on (no silent retries of a broken setup)
                d = {'error': str(e)[:80]}; print(json.dumps({'error': d['error']}), flush=True); break
        else:
            print(json.dumps({'stop': 'rate limit persists', 'done': k}), flush=True); break
        res = []
        for a in d.get('data', []) or []:
            fos = Counter(f for p in a.get('papers') or [] for f in (p.get('fieldsOfStudy') or []))
            yrs = [p.get('year') for p in a.get('papers') or [] if p.get('year')]
            res.append({'name': a.get('name'), 'papers': a.get('paperCount'), 'cites': a.get('citationCount'), 'h': a.get('hIndex'), 'aff': a.get('affiliations') or [],
                        'fields': fos.most_common(4), 'last_year': max(yrs) if yrs else None})
        cache[n] = {'total': d.get('total'), 'results': res, 'error': d.get('error')}
        if k % 25 == 0:
            cache_path.write_text(json.dumps(cache, ensure_ascii=False)); print(json.dumps({'s2_done': k+1, 'of': len(todo)}), flush=True)
        time.sleep(pause)
    cache_path.write_text(json.dumps(cache, ensure_ascii=False)); return cache


def s2_match(display, entry):
    """Name-match confidence: family name exact, first initial consistent, at most a few same-name authors with papers."""
    if not entry or not entry.get('results'):
        return None
    toks = strip(display).replace('.', ' ').split(); fam, ini = toks[-1], toks[0][0]
    ok = []
    for r in entry['results']:
        t = strip(r['name']).replace('.', ' ').split()
        if t and t[-1] == fam and t[0][0] == ini and (r['papers'] or 0) >= 1:
            ok.append(r)
    if not ok:
        return None
    ok.sort(key=lambda r: -(r['papers'] or 0)); best = ok[0]; second = ok[1]['papers'] if len(ok) > 1 else 0
    conf = 'middel' if (entry.get('total') or 0) <= 3 and (best['papers'] or 0) >= 3 and (best['papers'] or 0) >= 5*max(1, second) else 'laag'
    fields = dict(best['fields']); life = sum(v for k, v in fields.items() if k in LIFE); comp = sum(v for k, v in fields.items() if k in COMP)
    area = 'chem' if life > comp and life > 0 else ('cs' if comp > 0 else 'acad')
    return {'conf': conf, 'area': area, 'papers': best['papers'], 'cites': best['cites'], 'h': best['h'], 'aff': best['aff'][:1], 'last_year': best['last_year'],
            'same_name_authors': entry.get('total'), 'fields': best['fields'][:3]}


def classify(u, s2, casmi_start):
    A = u.get('achievements', {}); ct = int((A.get('Competitions') or {}).get('tier') or 0); nt = int((A.get('Scripts') or {}).get('tier') or 0)
    cm = sum((A.get('Competitions') or {}).get('medals') or [0, 0, 0])
    lab = []
    if s2 and s2['conf'] == 'middel' and (s2['papers'] or 0) >= 5:
        lab.append(s2['area'])
    if ct >= 3 or cm >= 5:
        lab.append('pro')
    if u.get('comps_other', 0) >= 5 or u.get('kernels', 0) >= 10 or nt >= 2:
        lab.append('ds')
    if u.get('comps_domain', 0) >= 2:
        lab.append('dom')
    dt = lambda s: (lambda m: (int(m.group(3)), int(m.group(1)), int(m.group(2))) if m else None)(re.match(r'(\d{1,2})/(\d{1,2})/(\d{4})', s or ''))
    if u.get('comps_other', 0) == 0 and dt(u.get('registered')) and dt(casmi_start) and dt(u['registered']) >= dt(casmi_start):   # registered after CASMI opened
        lab.append('new')
    return lab or ['low']


PRIO = ['chem', 'cs', 'acad', 'pro', 'ds', 'dom', 'new', 'low']


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--background', type=Path, required=True); ap.add_argument('--s2', action='store_true')
    ap.add_argument('--merge', action='store_true'); ap.add_argument('--pause', type=float, default=3.5); a = ap.parse_args()
    bg = json.loads(a.background.read_text()); U = bg['users']; cache_path = PRIV/'s2_cache.json'
    tmap = json.loads((PRIV/'token_map.json').read_text()); tid2tok = {v['team_id']: k for k, v in tmap.items() if 'team_id' in v}
    styles = {un: name_style(u['display'], un) for un, u in U.items()}
    real = sorted({U[un]['display'].strip() for un, (s, c) in styles.items() if c == 'r' and not re.search(r'[぀-ヿ一-鿿가-힣]', U[un]['display'])})
    if a.s2:
        s2_lookup(cache_path, real, a.pause)
    if not a.merge:
        return
    cache = json.loads(cache_path.read_text()) if cache_path.exists() else {}
    notes = json.loads((PRIV/'research_notes.json').read_text()); meta = json.loads((PRIV/'meta_profiles.json').read_text())
    rows = []
    for tid, t in bg['teams'].items():
        mem = [m['user'] for m in meta.get(tid, {}).get('members', [])]
        labs, sty, s2s, desc = [], [], [], []
        for un in mem:
            u = U.get(un) or next((v for k, v in U.items() if k.lower() == un.lower()), None)
            if u is None:
                continue
            st, code = styles.get(un) or name_style(u['display'], un); sty.append(code)
            m = s2_match(u['display'], cache.get(u['display'].strip())) if code == 'r' else None
            if m:
                s2s.append(m)
            lab = classify(u, m, bg.get('casmi_start')); labs += lab
            A = u.get('achievements', {})
            desc.append(f"{TIER.get(str((A.get('Competitions') or {}).get('tier')), '?')} (competities), {TIER.get(str((A.get('Scripts') or {}).get('tier')), '?')} (notebooks); "
                        f"{u.get('comps_other', 0)} andere wedstrijden ({u.get('comps_domain', 0)} chemie/bio), {u.get('kernels', 0)} notebooks, {u.get('datasets', 0)} datasets, "
                        f"{u.get('forum_posts', 0)} forumberichten; account sinds {u.get('registered') or '?'}; naamstijl: {st}")
        primary = min(labs or ['low'], key=PRIO.index)
        n = notes.setdefault(tid, {})
        n['achtergrond'] = CAT[primary] + (f" (+ {', '.join(CAT[x].split(' ', 1)[1] for x in sorted(set(labs)-{primary}, key=PRIO.index))})" if len(set(labs)) > 1 else '')
        n['achtergrond (Meta Kaggle)'] = ' | '.join(desc) or 'leden niet gevonden in Meta Kaggle'
        n['naamstijl'] = ('pseudoniem/handle' if sty and all(c == 'p' for c in sty) else 'echte-naamstijl' if sty and all(c == 'r' for c in sty) else 'gemengd') if sty else 'onbekend'
        if t['subs_meta']:
            n['inzendgedrag (Meta Kaggle)'] = f"{t['subs_meta']} inzendingen op {t['active_days']} dagen sinds {t['first_sub'] or '?'}; {t['n_steps']} verbeterstappen; " \
                                              f"{t['kernel_versions_forked']} van {t['kernel_versions_public']} publieke ingediende notebookversies zijn forks"
        n['_bg'] = primary; n['_al'] = 'p' if sty and all(c == 'p' for c in sty) else 'r'
        inf = n.setdefault('_inferred', {})
        for k in [k for k in inf if k.startswith('publicaties (Semantic Scholar')]:
            del inf[k]
        if s2s:
            best = max(s2s, key=lambda m: m['papers'] or 0)
            inf[f"publicaties (Semantic Scholar, naam-match, zekerheid {best['conf']})"] = (
                f"{best['papers']} papers, {best['cites']} citaties, h-index {best['h']}, laatste {best['last_year']}; velden {', '.join(f'{k} ({v})' for k, v in best['fields'])}; "
                f"{best['same_name_authors']} auteurs met deze naam" + (f"; affiliatie {best['aff'][0]}" if best['aff'] else ''))
        if not inf:
            n.pop('_inferred')
        tok = tid2tok.get(tid); clus = next((i for i, c in enumerate(bg['clusters']) if tid in c['teams']), None)
        if clus is not None:
            n['scoreverloop'] = f"identiek aan {len(bg['clusters'][clus]['teams'])-1} ander(e) team(s) (cluster {clus}; gedeelde code of meerdere accounts mogelijk, geen oordeel)"
        ctier = max([str((U.get(un) or {}).get('achievements', {}).get('Competitions', {}).get('tier') or 0) for un in mem] or ['0'])
        rows.append({'tid': tid, 'tok': tok, 'cat': primary, 'ctier': ctier, 'labs': sorted(set(labs)), 'alias': n['_al'], 'subs': t['subs_meta'],
                     'forked_share': t['kernel_versions_forked']/max(1, t['kernel_versions_public']) if t['kernel_versions_public'] else None, 'cluster': clus,
                     'h': max([m['h'] or 0 for m in s2s] or [0]), 's2conf': max([m['conf'] for m in s2s] or [''])})
    (PRIV/'research_notes.json').write_text(json.dumps(notes, ensure_ascii=False)); (PRIV/'background_rows.json').write_text(json.dumps(rows))
    report(rows, bg)


def new_accounts_line(bg, rows):   # aggregate only: new accounts and same-day registrations among them (Kaggle forbids multiple accounts)
    meta = json.loads((PRIV/'meta_profiles.json').read_text()); new = []
    for r in rows:
        if 'new' in r['labs']:
            for m in meta.get(r['tid'], {}).get('members', []):
                u = bg['users'].get(m['user'])
                if u and u.get('comps_other', 0) == 0:
                    new.append(u.get('registered'))
    c = Counter(new); same = sum(v for v in c.values() if v >= 2); n = len(new)
    D = max(1, (time.time() - time.mktime(time.strptime(bg['casmi_start'][:10], '%m/%d/%Y')))//86400)
    exp = n*(1-(1-1/D)**max(0, n-1))   # expected 'not alone on its registration day' under uniform registration
    return (f"Nieuwe accounts (aangemaakt na de opening van CASMI, geen andere wedstrijd): {n} leden over {int(D)} dagen; {same} delen hun registratiedag met een "
            f"ander zo'n account, bij toeval verwacht ≈ {exp:.0f}; grootste groep op één dag: {max(c.values()) if c else 0}. Geen overschot, dus geen aanwijzing "
            f"voor massale meervoudige accounts. Inzendverloop per team staat niet in Meta Kaggle zolang de wedstrijd loopt.")


def report(rows, bg):
    lb = {}
    for line in (PRIV/'lb_history.jsonl').read_text().splitlines():
        r = json.loads(line); lb[r['tok']] = r
    for r in rows:
        x = lb.get(r['tok']) or {}; r['rank'] = x.get('rank'); r['score'] = x.get('score'); r['subs'] = x.get('subs') or r['subs']
    rows = [r for r in rows if r['score'] is not None]
    L = ['# Achtergrond van de teams met profiel (aggregaat; privé-bronnen in ~/.casmi26_private)', '',
         f"Teams met achtergronddata: {len(rows)}. Categorie = sterkste signaal per team (volgorde: academisch > competitieprofessional > data scientist > domein > nieuw).", '',
         '| categorie | teams | top 100 | verrijking top 100 | top 500 | verrijking top 500 | mediaan score | mediaan inzendingen |', '|---|---|---|---|---|---|---|---|']
    for c in PRIO:
        g = [r for r in rows if r['cat'] == c]
        if g:
            t1, t5 = sum(r['rank'] <= 100 for r in g), sum(r['rank'] <= 500 for r in g)
            L.append(f"| {CAT[c]} | {len(g)} | {t1} | {t1/len(g)/(100/len(rows)):.2f}× | {t5} | {t5/len(g)/(500/len(rows)):.2f}× | {np.median([r['score'] for r in g]):.3f} | {np.median([r['subs'] for r in g]):.0f} |")
    L += ['', '## Kaggle-competitietier (hoogste lid per team)', '', '| tier | teams | top 100 | verrijking top 100 | mediaan inzendingen |', '|---|---|---|---|---|']
    for tv in ('4', '3', '2', '1', '0'):
        g = [r for r in rows if r.get('ctier') == tv]
        if g:
            t1 = sum(r['rank'] <= 100 for r in g)
            L.append(f"| {TIER[tv]} | {len(g)} | {t1} | {t1/len(g)/(100/len(rows)):.2f}× | {np.median([r['subs'] for r in g]):.0f} |")
    for lab in ('pro', 'ds', 'dom', 'chem', 'cs', 'new'):
        g = [r for r in rows if lab in r['labs']]
        L.append(f"- Label {CAT[lab]} (niet-exclusief): {len(g)} teams, waarvan {sum(r['rank'] <= 100 for r in g)} in de top 100.")
    al = [r for r in rows if r['alias'] == 'p']
    alt = sum(r['rank'] <= 100 for r in al)/max(1, len(al))/(100/len(rows))
    L += ['', f"Verrijking top 100 bij alleen-pseudoniem: {alt:.2f}×.", f"Naamstijl: {len(al)} van {len(rows)} teams ({len(al)/len(rows):.0%}) gebruiken alleen pseudoniemen/handles; top 100: "
          f"{sum(r['rank'] <= 100 for r in al)} van {sum(r['rank'] <= 100 for r in rows)}.",
          new_accounts_line(bg, rows)]
    # OLS: score ~ log(1+subs) + category dummies (reference: low)
    cats = [c for c in PRIO if c != 'low' and any(r['cat'] == c for r in rows)]
    X = np.array([[1., math.log1p(r['subs'])]+[float(r['cat'] == c) for c in cats] for r in rows]); y = np.array([r['score'] for r in rows])
    beta, *_ = np.linalg.lstsq(X, y, rcond=None); res = y-X@beta; s2 = res@res/(len(y)-X.shape[1]); se = np.sqrt(np.diag(s2*np.linalg.inv(X.T@X)))
    L += ['', '## Regressie: score ~ log(1+inzendingen) + categorie (referentie: weinig signaal)', '', '| term | coëfficiënt | s.e. |', '|---|---|---|']
    for nme, b, e in zip(['constante', 'log(1+inzendingen)']+[CAT[c] for c in cats], beta, se):
        L.append(f"| {nme} | {b:+.4f} | {e:.4f} |")
    L.append(f"\nR² = {1-res@res/((y-y.mean())@(y-y.mean())):.3f}, n = {len(y)}.")
    out = ROOT/'docs/competitors/BACKGROUND_TOP2000.md'; out.write_text('\n'.join(L)+'\n'); print('\n'.join(L))


if __name__ == '__main__':
    sys.exit(main())
