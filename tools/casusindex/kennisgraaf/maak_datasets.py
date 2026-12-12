#!/usr/bin/env python3
"""Datasets from the knowledge graphs (plan 12-12-2026, part 3). Deterministic; text only, no spectra and no answers per case.
  preflight/  lineage.jsonl (notebook, source, visibility, licence, competition data, run time), functions.jsonl (notebook, function, sha of its code)
  rule_facts/ claims.jsonl (claim, evidence, verdict, source); fragment facts follow only if backlog item 6 passes
  methods/    methods.jsonl (ChemField methods with our own measurement where one exists)
Each folder gets MANIFEST.json (rows, sha256, sources). Nothing is uploaded. Input: the files of testcases15k/kennis/ and kennisbewijs.json.

Compare a new notebook with its predecessor before the push:  python3 maak_datasets.py --vergelijk nieuw.ipynb oud.ipynb"""
import ast, base64, datetime as dt, difflib, gzip, hashlib, json, re, sys
from pathlib import Path
KG = Path(__file__).resolve().parent; P = Path.home()/'outputs/CASMI26/output/pdf/casmi26_455_extra_20261209/testcases15k/kennis'; UIT = KG/'datasets'
sha = lambda b: hashlib.sha256(b).hexdigest()
def lees(n): return json.loads(gzip.decompress(base64.b64decode(re.search(r"'([^']+)'", (P/f'{n}.js').read_text())[1])))
def bomen(src, diep=0):
    """Parsed code of a cell, and of long strings in it that hold code (%%writefile, embedded modules)."""
    try: t = ast.parse('\n'.join('' if re.match(r'\s*[%!]', l) else l for l in src.split('\n')))
    except SyntaxError: return
    yield t
    if diep < 2:
        for x in ast.walk(t):
            if isinstance(x, ast.Constant) and isinstance(x.value, str) and len(x.value) > 300 and 'def ' in x.value: yield from bomen(x.value, diep+1)
def functies(f):
    f = Path(f); src = [''.join(c['source']) for c in json.loads(f.read_text())['cells'] if c['cell_type'] == 'code'] if f.suffix == '.ipynb' else [f.read_text()]; o = {}
    for s in src:
        for t in bomen(s):
            for x in ast.walk(t):
                if isinstance(x, (ast.FunctionDef, ast.AsyncFunctionDef)): o.setdefault(x.name, set()).add(sha(ast.dump(x, annotate_fields=False).encode())[:16])
    return o, src
def vergelijk(nieuw, oud):
    (a, sa), (b, sb) = functies(nieuw), functies(oud); paden = lambda s: set(re.findall(r'/kaggle/input/(?:datasets/[\w-]+/|notebooks/[\w-]+/)?([\w-]+)', '\n'.join(s)))
    r = {'nieuwe functies': sorted(set(a)-set(b)), 'verdwenen functies': sorted(set(b)-set(a)), 'gewijzigde functies': sorted(k for k in set(a)&set(b) if a[k] != b[k]), 'gelijke functies': sum(a[k] == b[k] for k in set(a)&set(b)), 'nieuwe bronnen in paden': sorted(paden(sa)-paden(sb)), 'verdwenen bronnen in paden': sorted(paden(sb)-paden(sa)), 'cellen nieuw en oud': [len(sa), len(sb)], 'gewijzigde regels': [l[:200] for l in difflib.unified_diff('\n'.join(sb).split('\n'), '\n'.join(sa).split('\n'), lineterm='', n=0) if l[:1] in '+-' and l[:3] not in ('+++', '---')][:40], 'sha256 nieuw': sha(Path(nieuw).read_bytes()), 'sha256 oud': sha(Path(oud).read_bytes())}
    print(json.dumps(r, indent=1, ensure_ascii=False))
def schrijf(m, bestanden, bronnen):
    d = UIT/m; d.mkdir(parents=True, exist_ok=True); man = {'gemaakt': dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%dT%H:%MZ'), 'bronnen': bronnen, 'bestanden': {}}
    for n, rijen in bestanden.items(): b = ''.join(json.dumps(r, ensure_ascii=False, sort_keys=True)+'\n' for r in rijen).encode(); (d/n).write_bytes(b); man['bestanden'][n] = {'rijen': len(rijen), 'sha256': sha(b)}
    (d/'MANIFEST.json').write_text(json.dumps(man, indent=1, ensure_ascii=False)+'\n'); print(m, {k: v['rijen'] for k, v in man['bestanden'].items()})
def main():
    C, X = lees('catalogus'), lees('chemfield'); DS = {d['id']: d for d in C['ds']}; LT = {}
    for r in C.get('lt', {}).get('rij', []): LT.setdefault(r['k'], []).append(r)
    ln, fn = [], []
    for n in C['nb']:
        t = LT.get(n['k'], [{}])[0]; f = Path(n['f']) if n['f'] else None
        for s in n['src']: d = DS[s]; ln.append({'notebook': n['k'], 'versie': n['v'], 'lijn': n['lijn'], 'beste_publieke_score': n['b'], 'bron': s, 'wat': d['wat'], 'zichtbaar': d['zicht'], 'licentie': d['lic'], 'mb': d['mb'], 'wedstrijddata': bool(d['wd']), 'publicatie': d['pub'], 'run_uur': t.get('u'), 'geschat_uur_1000': t.get('h10')})
        if f and f.exists(): fn += [{'notebook': n['k'], 'versie': n['v'], 'functie': k, 'code_sha': h} for k, v in sorted(functies(f)[0].items()) for h in sorted(v)]
    schrijf('preflight', {'lineage.jsonl': ln, 'functions.jsonl': fn}, ['kennis/catalogus.js', 'de ipynb-bestanden van de notebooks'])
    J = json.loads((KG/'kennisbewijs.json').read_text()); schrijf('rule_facts', {'claims.jsonl': [dict(zip(('bewering', 'getest', 'paneel', 'effect', 'oordeel', 'cijfer_nagelezen', 'bron'), r)) for r in J['rij']]}, ['kennisbewijs.json'])
    S = X['soorten']; bij = {}; [bij.setdefault(x, []).append((r, y)) for a, b, r, *_ in X['e'] for x, y in ((a, b), (b, a))]; M = []
    for i, n in enumerate(X['n']):
        if S[n[1]] == 'Methode': v = bij.get(i, []); eigen = sorted({X['n'][y][0] for _, y in v if S[X['n'][y][1]] in ('Proef', 'Officiële score', 'Voorstel')}); M.append({'methode': n[0], 'omschrijving': n[2].get('t', ''), 'openbare_notebooks': sum(S[X['n'][y][1]] == 'Openbaar notebook' for _, y in v), 'eigen_meting': eigen, 'status': 'gemeten' if eigen else 'nog niet gekoppeld', 'stand': 'ChemField-momentopname 2026-11-22'})
    schrijf('methods', {'methods.jsonl': sorted(M, key=lambda m: -m['openbare_notebooks'])}, ['kennis/chemfield.js'])
if __name__ == '__main__': vergelijk(*sys.argv[2:4]) if sys.argv[1:2] == ['--vergelijk'] else main()
