#!/usr/bin/env python3
"""Adds everything after 8-12 to the LightRAG knowledge graph: submissions, experiments with outcome, test sets, JEV rules, preregistrations and
reports, bus results, MANUSCRIPT.md and the table of evidence that was tested before. Deterministic, no language model.
Base: lightrag_custom_kg_basis_20261208.json (never changed). Output: lightrag_custom_kg.json. Then: python3 lightrag_ingest.py --rebuild
Set U, V and H appear only as names with counts; no case, structure or outcome per molecule is read."""
from __future__ import annotations
import ast, hashlib, json, re, subprocess, sys
from pathlib import Path
H = Path.home(); KG = Path(__file__).resolve().parent; W = H/'outputs/CASMI26/publicatie/werk'; REPO = H/'Kaggle/CASMI/CASMI2026_wt_claude'; TAK = 'origin/claude/testcases15k-z4-20261212'
K = json.loads((KG/'lightrag_custom_kg_basis_20261208.json').read_text()); L = lambda p: json.loads(Path(p).read_text()); E = {e['entity_name']: e for e in K['entities']}; R = {(r['src_id'], r['tgt_id'], r['keywords']) for r in K['relationships']}
tekst = []
def ent(n, soort, d, bron):
    if n not in E: E[n] = {'entity_name': n, 'entity_type': soort, 'description': d[:1500], 'source_id': bron}; K['entities'].append(E[n])
    return n
def rel(a, b, k, bron, w=1., d=''):
    if a != b and a in E and b in E and (a, b, k) not in R: R.add((a, b, k)); K['relationships'].append({'src_id': a, 'tgt_id': b, 'keywords': k, 'description': d or f'{a} {k.replace("_", " ")} {b}', 'source_id': bron, 'weight': float(w)})
def stuk(sid, kop, t, pad):
    t = t.strip()
    if t: K['chunks'].append({'content': f'{kop}\n\n{t}', 'source_id': sid, 'file_path': pad}); tekst.append((sid, kop, t))
git = lambda *a: subprocess.run(['git', '-C', str(REPO), *a], capture_output=True, text=True, check=True).stdout
n2 = lambda x, d=4: f'{x:+.{d}f}'.replace('.', ',')

# test sets and themes
SETS = {'Testset U': 'timsTOF-moleculen die geen actief model heeft gezien: 4.615 moleculen, 13.425 spectra. 1.229 uitslagen zijn vrijgegeven, 3.386 blijven dicht tot de eindkeuze.', 'Testset H': '5.000 moleculen, 14.590 spectra. Ongeldig als maat: de moleculen zaten in de training van FPNet v7 en in de catalogus.', 'Testset V': '1.273 natuurstofachtige moleculen. Wordt één keer gezamenlijk gelezen en mag alleen afkeuren.', 'R3DEV': '750 weergaven in drie dekkingsklassen (150, 300 en 300). Keurt per klasse af.', 'R3TRAIN': 'Trainingspaneel van de R3-rangschikkers.', 'FRESHDEV': '300 moleculen uit COCONUT, vaak gebruikt voor keuzes. Niet geschikt voor bekendheid of voorkomen.', 'NP-DEV': '324 natuurstoffen uit het ontwikkeldeel.', 'TB-ladderpaneel': '85 identiteiten, 219 spectra. Alle checkpoints zagen ze; alleen om breuk te vinden.', 'HOLDOUT': 'Afgesloten deel van split v4.', 'Leaderboard': 'Publieke score van Kaggle. Eén publiek molecuul is ongeveer 0,008 waard.'}
ent('Evaluatie op 15.000 spectra', 'hub', 'Vaste benchmark voor elke nieuwe notebookversie: testset U, met R3DEV en testset V als veto.', 'set'); ent('Experimenten en bewijs', 'hub', 'Alle proeven met uitslag, en kennisbronnen die eerder zijn getest.', 'set')
for s, d in SETS.items(): ent(s, 'testset', d, 'set'); rel('Evaluatie op 15.000 spectra', s, 'contains', 'set')
stuk('set', 'Testsets en panelen', '\n'.join(f'- {a}: {b}' for a, b in SETS.items()), 'experiments/testcases15k_20261212')
THEMA = {'E5-rangschikker': r'\bE5\b', 'CAS9-model': r'\bCAS9', 'JEV-regels': r'\bJEV\b', 'FPNet': r'FPNet', 'Cat27-taxonomie': r'Cat ?27|G27', 'BIO5-bewijs': r'BIO5', 'Rhea-reacties': r'\bRhea\b', 'LOTUS-organismen': r'\bLOTUS\b', 'Spectrale buren (SNAS)': r'\bSNAS\b|spectrale bu|neighbo', 'Bereikbaarheid (L350)': r'\bL350', 'Populariteit': r'populari|bekendheid|knownness', 'ICEBERG en GLACIER': r'ICEBERG|GLACIER', 'UltraMS': r'UltraMS', 'PubChem-catalogus': r'PubChem', 'Isomeren met dezelfde formule': r'isome|same.formula|zelfde formule', 'Natuurstofuitbreiding': r'\bT9\b|np.expansion|T2_x', 'L2tims-scorer': r'L2.?tims', 'Zoo-reranker Z3 en Z4': r'\bZ[34]\b|zoo', 'Paarmodel plaats 1 en 2': r'paarmodel|pair model|rank.?2|1.2 (pair|swap|wissel)', 'Looptijd en geheugen': r'out.of.memory|geheugen|runtime|looptijd', 'Set van trainingslekken': r'\blek|leak|contaminat|exposure|in-sample'}
for t in THEMA: ent(t, 'thema', f'Onderwerp dat in de uitslagen, preregistraties en busberichten terugkomt: {t}.', 'set')
SETRE = {'Testset U': r'\b(set|testset|op|on|released|panel) U\b|U-klasse|\bU \(', 'Testset H': r'\b(set|testset) H\b', 'Testset V': r'\b(set|testset) V\b', 'R3DEV': r'R3DEV', 'R3TRAIN': r'R3TRAIN', 'FRESHDEV': r'FRESHDEV', 'NP-DEV': r'NP-DEV', 'HOLDOUT': r'HOLDOUT', 'TB-ladderpaneel': r'TB-ladder|dev85', 'Leaderboard': r'\bLB\b|leaderboard'}

# submissions since the base graph
subs = L(W/'subs.json'); km = L(W/'kmeta_lokaal.json')
for f in (W/'kernels').glob('*/kernel-metadata.json'): km[f.parent.name] = {'ds': L(f).get('dataset_sources') or [], 'nb': L(f).get('kernel_sources') or []}
def vnaam(t):
    m = re.match(r'(V\d+[a-z]*|Finalist-\d-[A-Za-z0-9-]+|Ladder-r\d|TB-[A-Za-z0-9-]+|v39grok-quick|HEDGED)', t or ''); return m[1].rstrip('-') if m else None
VER = {}; stat = {'COMPLETE': 'gescoord', 'PENDING': 'wacht op score', 'ERROR': 'fout'}
for s in subs:
    v = vnaam(s['t']); k = (s['url'] or '').split('/code/develuse/')[-1].split('?')[0]
    if not v: continue
    VER.setdefault(v, []).append((s, k)); d = f"{v}, ingezonden {s['d'][:16]} UTC. Publieke score: {s['p'].replace('.', ',') if s['p'] else 'nog geen' if s['s'] == 'PENDING' else 'geen'} ({stat.get(s['s'], s['s'])}). Notebook: develuse/{k}."
    sid = f'sub:{v}'; new = v not in E; ent(v, 'version', d, sid); rel(v, 'Leaderboard', 'scored', sid, float(s['p'] or 1))
    if new or s['d'] > '2026-12-07': stuk(sid, f'Inzending {v}', d+'\n\n'+(s['t'] or ''), f'https://www.kaggle.com{s["url"]}')
    for x in {*km.get(k, {}).get('ds', []), *km.get(k, {}).get('nb', [])}:
        if s['d'] > '2026-12-07': ent(x, 'DECLARED_SOURCE', f'Bron {x}, gekoppeld aan ingezonden notebooks.', sid); rel(v, x, 'gebruikt_dataset', sid)
ent('V39cu', 'version', 'V39cu-E5Final: V39co met als enige wijziging dat de laatste stap de E5-volgorde gebruikt. Gebouwd op 12-12, nog niet ingezonden. Notebook: develuse/v39cu-e5-final.', 'sub:V39cu'); stuk('sub:V39cu', 'V39cu-E5Final', E['V39cu']['description']+' Op testset U is de E5-volgorde 0,0386 [0,0337; 0,0441] beter dan de productielijst (3.575 moleculen); op R3DEV -0,0008 (596).', 'docs/PREREG_V39CU_E5FINAL_20261212.md')
for a, b in (('V39co', 'V39cn'), ('V39cp', 'V39co'), ('V39cq', 'V39co'), ('V39cu', 'V39co'), ('Ladder-r3', 'Ladder-r2'), ('Ladder-r2', 'TB-531-ours-l2tims')): rel(a, b, 'vervangt', f'sub:{a}')

# the ten experiments, with outcome
X = W/'exp'; reg = L(X/'register.json'); ams = {}
def uitslag(i):
    return next((L(f) for f in (X/'uitslag'/f'{i}.json', X/'uitslag'/f'{i}_cas9.json') if f.exists()), None)
EXTRA = {'12': 'CAS9 met bibliotheekroute en kleiner gewicht', '14': 'JEV achter de vroege poort, en alles samen'}
for e in reg['experimenten']+[{'id': k, 'titel': v, 'mechanisme': 'Vervolgproef, vastgelegd in een amendement.', 'primair': '', 'maat': 'MRR@25', 'minimum': ''} for k, v in EXTRA.items()]:
    n = f"Proef {e['id']}: {e['titel']}"; u = uitslag(e['id']); p = (u or {}).get('primair') or {}; ci = p.get('ci95'); r3 = (u or {}).get('R3DEV') or {}
    d = f"{e['mechanisme']} Vergelijking: {e['primair']}. Drempel: {e['minimum']} op {e['maat']}. " + (f"Uitslag op testset U: {p.get('arm', '')} tegen {p.get('tegen', '')} {n2(p['delta'])} [{n2(ci[0])}; {n2(ci[1])}]. " if p.get('delta') is not None and ci else 'Nog geen uitslag. ')
    kl = {k: v['delta'] for k, v in r3.items() if isinstance(v, dict) and 'delta' in v}; d += ('R3DEV: ' + ', '.join(f'{k.replace("class", "klasse ")} {n2(v)}' for k, v in kl.items()) + '. ') if kl else ''
    sid = f"exp:{e['id']}"; ent(n, 'experiment', d, sid); rel('Experimenten en bewijs', n, 'contains', sid); rel(n, 'Testset U', 'getest_op', sid)
    if kl: rel(n, 'R3DEV', 'getest_op', sid)
    if any(v < -.005 for v in kl.values()): rel(n, 'R3DEV', 'afgekeurd_door', sid)
    stuk(sid, n, d+(f" Eisen: {json.dumps(u.get('eisen'), ensure_ascii=False)}" if u else ''), 'node2 experimenten_20261212/uitslag')

# evidence tested before
for i, (b, w, s, f, o, c, pad) in enumerate(L(KG/'kennisbewijs.json')['rij'], 1):
    n, sid = f'Bewijs: {b}', f'bewijs:{i:02d}'; d = f'{b}. Getest: {w}. Paneel: {s}. Effect: {f}. Oordeel: {o}.'+('' if c else ' Cijfer niet in het oorspronkelijke verslag nagelezen.'); ent(n, 'evidence', d, sid); rel('Experimenten en bewijs', n, 'contains', sid); stuk(sid, n, d, pad)
    for t in SETRE:
        if re.search(r'\b'+re.escape(t.replace('Testset ', '').replace('Leaderboard', 'LB'))+r'\b', s): rel(n, t, 'afgekeurd_door' if o == 'afgewezen' else 'getest_op', sid)

# JEV rules, read from the code
for f in sorted(x for x in git('ls-tree', '-r', '--name-only', TAK, 'experiments/testcases15k_20261212/jev').split() if x.endswith('.py')):
    for c in ast.walk(ast.parse(git('show', f'{TAK}:{f}'))):
        if isinstance(c, ast.ClassDef) and any('register' in ast.dump(x) for x in c.decorator_list):
            a = {}
            for x in c.body:
                if isinstance(x, ast.Assign):
                    t = x.targets[0]; ts, vs = (t.elts, x.value.elts) if isinstance(t, ast.Tuple) and isinstance(x.value, ast.Tuple) else ([t], [x.value]); a |= {i.id: ast.unparse(j).strip("'\"") for i, j in zip(ts, vs) if isinstance(i, ast.Name)}
            rid = a.get('rule_id', c.name); d = f"{ast.get_docstring(c) or ''} Kenmerk: {a.get('feature_name', '-')}. Actie: {a.get('action', '-')}. Tolerantie: {a.get('tolerance', '-')}."; sid = 'jev:'+rid; ent('Regel '+rid, 'rule', d, sid); rel('JEV-regels', 'Regel '+rid, 'contains', sid); stuk(sid, 'JEV-regel '+rid, d, f)

# preregistrations and reports in git; then the manuscript; then the bus
DOC = re.compile(r'(PREREG|RESULT|WINSTRATEGIE|LINEAGE|ACTIEREGISTER|LEDGER|HANDOVER)[^/]*\.(md|rst)$'); zien = set()
def document(naam, t, pad, soort='document', per=2400):
    h = hashlib.sha256(t.encode()).hexdigest()
    if h in zien or len(t) < 200: return
    zien.add(h); titel = next((x.strip('#=* ').strip() for x in t.split('\n') if x.strip('#=* -')), naam)[:110]; n = f'{naam}: {titel}' if soort != 'manuscript' else naam; sid = f'doc:{hashlib.sha256(pad.encode()).hexdigest()[:8]}'; ent(n, soort, f'{titel}. Bron: {pad}.', sid+'#0'); d = re.split(r'\n(?=#{1,3} )', t); buf, i = '', 0
    for x in d+['']:
        while len(x) > per: cut = x.rfind('\n', 600, per); cut = cut if cut > 0 else per; d2, x = x[:cut], x[cut:]; stuk(f'{sid}#{i}', n, (buf+'\n'+d2).strip()[:per+900], pad); buf, i = '', i+1
        if buf and (len(buf)+len(x) > per or not x): stuk(f'{sid}#{i}', n, buf, pad); buf, i = '', i+1
        buf = (buf+'\n'+x).strip()
for f in git('ls-tree', '-r', '--name-only', TAK).split('\n'):
    if DOC.search(f) and not f.startswith('archive/'): document(Path(f).parent.name if Path(f).parent.name != 'docs' else Path(f).stem, git('show', f'{TAK}:{f}'), f)
document('experimenten_20261212', (X/'PREREG_TIEN_EXPERIMENTEN_20261212.md').read_text(), 'node2 experimenten_20261212/PREREG_TIEN_EXPERIMENTEN_20261212.md'); document('arm_20261212', (KG/'arm_20261212/PREREG_KENNISGRAAF_ARM_20261212.md').read_text(), 'kennisgraaf/arm_20261212'); document('arm_20261212', (KG/'arm_20261212/RESULTAAT_KENNISGRAAF_ARM_20261212.md').read_text(), 'kennisgraaf/arm_20261212/RESULTAAT')
ent('Manuscript virtuAnalytica', 'hub', 'Werkdocument: foutanalyse, benchmarkprotocol en tien experimenten.', 'ms')
for h in re.split(r'\n(?=## )', (H/'outputs/CASMI26/virtuAnalytica_gap_paper_20261212/MANUSCRIPT.md').read_text())[1:]:
    k = h.split('\n')[0].strip('# ')
    if len(h) > 300: n = f'Manuscript {k}'; document(n, h, 'MANUSCRIPT.md '+k, 'manuscript'); rel('Manuscript virtuAnalytica', n, 'contains', 'ms')
bus = [json.loads(x) for x in subprocess.run([sys.executable, str(H/'agentbus/busctl.py'), 'read', '--after', '2099', '--json', '--no-heartbeat'], capture_output=True, text=True, check=True).stdout.splitlines() if x.startswith('{')]
for m in bus:
    if m['type'] not in ('result', 'decision', 'release', 'answer') or len(m['text']) < 120: continue
    n = f"Bus #{m['n']}: {m['task'][:60]}"; sid = f"bus:{m['n']}"; t = re.sub(r'^(#\d+[ ,]*)+', '', m['text']); ent(n, 'bus', t[:600], sid); stuk(sid, f"{n} ({m['from']}, {m['ts'][:16].replace('T', ' ')} UTC)", m['text'][:6000], f"AgentBus #{m['n']}")

# data model: one searchable text per table (the base graph has the tables as nodes only)
for e in [x for x in K['entities'] if x['entity_type'] == 'DATA_TABLE' and x['description'].startswith('{')]:
    j = json.loads(e['description'])
    if 'columns' in j: e['source_id'] = f"tabel:{j['table']}"; K['chunks'].append({'content': f"Datatabel {j['table']}\n\nDatatabel {j['table']} in domein {j['domain']}. Sleutel: {', '.join(j['primary_key'])}. Kolommen: {', '.join(j['columns'])}.", 'source_id': e['source_id'], 'file_path': 'casmi-data-model-v1'})

# mentions: versions, sets and subjects in every new text
P = {**{v: re.compile(r'\b'+re.escape(v)+r'\b') for v in E if E[v]['entity_type'] == 'version' and re.match(r'(V\d\d|TB-|Ladder|Finalist|v39grok)', v)}, **{k: re.compile(v, re.I if k not in SETRE else 0) for k, v in {**THEMA, **SETRE}.items()}}; by = {}
for e in K['entities']: by.setdefault(e['source_id'].split('#')[0], []).append(e['entity_name'])
tel = {}
for sid, kop, t in tekst:
    for k, p in P.items():
        c = len(p.findall(t))
        if c:
            for a in by.get(sid.split('#')[0], []):
                if E[a]['entity_type'] not in ('testset', 'thema', 'hub', 'DECLARED_SOURCE'): tel[(a, k, sid)] = tel.get((a, k, sid), 0)+c
for (a, k, sid), c in tel.items():
    if not any((a, k, x) in R for x in ('scored', 'getest_op', 'afgekeurd_door', 'contains')): rel(a, k, 'mentions', sid, min(c, 9))
BN = {e['source_id'][4:]: e['entity_name'] for e in K['entities'] if e['entity_type'] == 'bus'}; ent('AgentBus sinds 8-12', 'hub', 'Uitslagen, besluiten en antwoorden van alle agents op de gezamenlijke bus.', 'bus')
for sid, kop, t in tekst:      # references between messages, and to own datasets and kernels
    for a in by.get(sid.split('#')[0], []):
        if E[a]['entity_type'] in ('testset', 'thema', 'hub', 'DECLARED_SOURCE'): continue
        for x in set(re.findall(r'#(2\d{3})\b', t)):
            if x in BN: rel(a, BN[x], 'verwijst_naar', sid)
        for x in set(re.findall(r'develuse/[a-z0-9-]+', t)):
            if x in E: rel(a, x, 'mentions', sid)
for n in BN.values(): rel('AgentBus sinds 8-12', n, 'contains', 'bus', .3)
(KG/'lightrag_custom_kg.json').write_text(json.dumps(K, ensure_ascii=False)); import collections
print({k: len(v) for k, v in K.items()}); print(collections.Counter(e['entity_type'] for e in K['entities'])); print(collections.Counter(r['keywords'] for r in K['relationships']))
los = {e['entity_name'] for e in K['entities']}-{x for r in K['relationships'] for x in (r['src_id'], r['tgt_id'])}; print('losse knopen:', len(los), sorted(los)[:12]); mis = [vnaam(s['t']) or s['t'][:40] for s in subs if s['d'] > '2026-12-08' and vnaam(s['t']) not in E]; print('inzendingen sinds 8-12 zonder knoop:', mis)
