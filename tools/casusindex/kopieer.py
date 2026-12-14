#!/usr/bin/env python3
"""Copies the case index from the working folder into this directory, without anything that holds spectra or answers per case.
Usage: python3 tools/casusindex/kopieer.py [working folder]   Writes MANIFEST.json: what is here, and what stayed behind (name, size, sha256)."""
import base64, gzip, hashlib, json, re, shutil, sys
from pathlib import Path
DOEL = Path(__file__).resolve().parent; BRON = Path(sys.argv[1] if len(sys.argv) > 1 else Path.home()/'outputs/CASMI26/output/pdf/casmi26_455_extra_20261209')
MEE = ['00_index.html', 'testcases15k/*.js', 'testcases15k/*.css', 'testcases15k/*.mjs', 'testcases15k/bouw/*.py', 'testcases15k/bouw/*.sh', 'testcases15k/bouw/*.mjs', 'testcases15k/bouw/*.js', 'testcases15k/kennis/*.js',
       'testcases15k/v39dj/v39dj.js', 'testcases15k/v39dj/v39dj.css', 'testcases15k/v39dj/inzendingen.js', 'testcases15k/dj_slag/*.js', 'testcases15k/dj_slag/*.css']+[f'testcases15k/dj_slag/bestanden/*.{x}' for x in ('md', 'json', 'log', 'txt')]
NIET = {'testcases15k/kennis/moleculen.js': 'kandidaten, trainingsburen en het juiste antwoord per geval',
        'testcases15k/node2-u.js': 'rangen per U-geval en kandidaatsleutels (InChIKey14)',
        **{f'testcases15k/kennis/{x}.js': 'ingepakte graaf met moleculen (SMILES en sleutels); nog niet getoetst met toets_kopie.py' for x in ('smile', 'evidence', 'molgang')},
        **{f'testcases15k/bouw/{x}.py': 'noemt het encodermodel in code en is niet gereviewd (docs/issue10)' for x in ('nb_invoer', 'sim_edit')}}
BEHOUD = {'testcases15k/kennis/chemfield.js': 'nieuwere versie noemt SMILES van trainingsmoleculen; de getoetste versie uit PR #187 blijft staan',
          'testcases15k/bouw/smile_rebuild.sh': 'nieuwere versie wijst naar een ongereviewde grafiekmap van 14-12; de gereviewde versie blijft staan'}
REDEN = [(r'^testcases15k/data/', 'spectra, kandidaten en antwoorden per geval'), (r'^testcases15k/v39dj/(index|shard_\d+)\.js$', 'set V per geval; set V blijft buiten de pagina'),
         (r'^testcases15k/(v39dj|dj_slag)/bestanden/', 'code, notebook of voorspellingen; staan op node2 en op de dj_slag-tak'), (r'^testcases15k/notebooks/', 'eindlijsten per geval'), (r'\.pdf$', 'rapport per geval uit de trainingsdata'), (r'^klasse_|^audit/', 'rapport per geval uit de trainingsdata')]
KENNIS = [('lightrag_ingest.py', 'lightrag_ingest.py'), ('aanvulling.py', 'aanvulling.py'), ('kennisbewijs.json', 'kennisbewijs.json'), ('mol_graaf.py', 'mol_graaf.py'), ('maak_datasets.py', 'maak_datasets.py'), ('toets20.mjs', 'toets20.mjs'), ('vragen20.json', 'vragen20.json')]+[(f'arm_20261212/{x}', f'arm_20261212/{x}') for x in ('PREREG_KENNISGRAAF_ARM_20261212.md', 'kg_arm.py', 'toets_top.py', 'draai.sh', 'bevriezing.sha256', 'diagnose.py', 'diag2.py', 'RESULTAAT_KENNISGRAAF_ARM_20261212.md', 'uitslag/K.json', 'uitslag/K_diagnose.json')]
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
WOORD = {'SCORESCHATTING', 'BENCHMARKPOORT', 'PYTHONHASHSEED', 'PUBLICATIEPLAN'}
def maskeer(f):
    """Replaces InChIKey14 values quoted in report text (some are training identities) inside the packed graph file."""
    t = f.read_text(); n = 0
    def een(m):
        nonlocal n
        a = gzip.decompress(base64.b64decode(m[0])).decode(); b = re.sub(r'\b[A-Z]{14}\b', lambda x: x[0] if x[0] in WOORD else '[sleutel]', a); k = b.count('[sleutel]')-a.count('[sleutel]'); n += k
        return base64.b64encode(gzip.compress(b.encode(), 9, mtime=0)).decode() if k else m[0]
    t = re.sub(r'H4sI[A-Za-z0-9+/=]{40,}', een, t)
    if n: f.write_text(t)
    return n
def main():
    mee = sorted({f for p in MEE for f in BRON.glob(p) if str(f.relative_to(BRON)) not in NIET and str(f.relative_to(BRON)) not in BEHOUD}); hier = []
    oud = {r: (DOEL/r).read_bytes() for r in BEHOUD if (DOEL/r).exists()}
    for d in ('testcases15k', 'kennisgraaf'): shutil.rmtree(DOEL/d, ignore_errors=True)
    for r, b in oud.items(): q = DOEL/r; q.parent.mkdir(parents=True, exist_ok=True); q.write_bytes(b); hier.append([r, len(b), hashlib.sha256(b).hexdigest()])
    for f in mee: r = f.relative_to(BRON); q = DOEL/r; q.parent.mkdir(parents=True, exist_ok=True); shutil.copy2(f, q); hier.append([str(r), f.stat().st_size, sha(f)])
    for a, b in KENNIS:
        f = Path.home()/'Kaggle/CASMI/kennisgraaf'/a
        if f.exists(): q = DOEL/'kennisgraaf'/b; q.parent.mkdir(parents=True, exist_ok=True); shutil.copy2(f, q); hier.append([f'kennisgraaf/{b}', f.stat().st_size, sha(f)])
    f = DOEL/'testcases15k/dj_slag/data.js'
    if f.exists():  # the ten hard cases carry the answer SMILES: drop them, keep the aggregate reports
        t = f.read_text(); kop, rest = t.split('\n', 1); assert kop.startswith('window.DJ_SLAG = ') and kop.endswith(';'); d = json.loads(kop[len('window.DJ_SLAG = '):-1]); n_dj = len(d.get('cases', [])); d['cases'] = []
        f.write_text('window.DJ_SLAG = '+json.dumps(d, ensure_ascii=False)+';\n'+rest); hier[[x[0] for x in hier].index('testcases15k/dj_slag/data.js')][1:] = [f.stat().st_size, sha(f)]
    f = DOEL/'00_index.html'; t = f.read_text(); n = t.count('<tr data-team='); t, k = re.subn(r'(<tbody id="rijen455">).*?(</tbody>)', lambda m: m[1]+f'<tr><td colspan="8">Niet in deze kopie: {n} gevallen uit de trainingsdata, met hun PDF-rapporten.</td></tr>'+m[2], t, flags=re.S); assert k == 1 and '<tr data-team=' not in t; f.write_text(t)
    hier[[x[0] for x in hier].index('00_index.html')][1:] = [f.stat().st_size, sha(f)]
    gemaskeerd = []
    for x in hier:
        if x[0].startswith('testcases15k/kennis/') and (k := maskeer(DOEL/x[0])): x[1:] = [(DOEL/x[0]).stat().st_size, sha(DOEL/x[0])]; gemaskeerd.append([x[0], k])
    weg = [['00_index.html: tabel rijen455', n, '', 'identiteiten uit de trainingsdata']]+([['testcases15k/dj_slag/data.js: cases', n_dj, '', 'juiste SMILES per moeilijk geval']] if (DOEL/'testcases15k/dj_slag/data.js').exists() else [])
    for f in sorted(x for x in BRON.rglob('*') if x.is_file() and x not in mee and '__pycache__' not in x.parts and x.name != '.DS_Store'):
        r = str(f.relative_to(BRON)); weg.append([r, f.stat().st_size, sha(f), NIET.get(r) or BEHOUD.get(r) or next((t for p, t in REDEN if re.search(p, r)), 'niet nodig voor de pagina')])
    (DOEL/'MANIFEST.json').write_text(json.dumps({'hier': hier, 'gemaskeerde sleutels': gemaskeerd, 'achtergebleven': weg}, indent=0, ensure_ascii=False)+'\n'); print(len(hier), 'bestanden gekopieerd;', len(weg), 'achtergebleven,', round(sum(x[1] for x in weg if x[2])/1e6, 1), 'MB')
if __name__ == '__main__': main()
