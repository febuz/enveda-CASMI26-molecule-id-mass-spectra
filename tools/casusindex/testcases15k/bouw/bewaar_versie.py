#!/usr/bin/env python3
"""Backup van 00_index.html met de ipynb's, in de map met de versienaam van het notebook (verzoek eigenaar 12-12-2026).

Draait aan het eind van ververs.sh. Bewaart zodra alle open cases van de getoonde run een eindlijst en een JEV-log hebben; met --nu ook eerder.
  ~/outputs/CASMI26/<versie>_<datum>/<notebook>.ipynb              de notebooks van de run; sha256 gelijk aan runner_receipt.json
  ~/outputs/CASMI26/<versie>_<datum>/15000cases_<run>/             de hele pagina met data, los te openen, plus VERSIE.json met de maatstaven
De map is intern (antwoorden uit de trainingsdata): niet publiceren. Kopieën zijn APFS-klonen en kosten bijna geen schijfruimte.
"""
import argparse
import base64
import datetime as dt
import gzip
import hashlib
import json
import re
import shutil
import subprocess
from pathlib import Path

PAGINA = Path(__file__).resolve().parents[2]
DOEL = Path.home() / 'outputs/CASMI26'
PUNT = {'V39cp': 'V39cp eindlijst', 'V39cq': 'V39cq eindlijst', 'V39cu': 'V39cu eindlijst', 'production': 'voor de zoo-stap (V39co)'}
ZOEK = r'''
import glob, hashlib, json, sys
from pathlib import Path
sha, nb = {}, set()
P = '/shard_*/work/runner_receipt.json'
for f in glob.glob(f'/dev/shm/testcases15k*/runs/{sys.argv[1]}{P}') or glob.glob(f'/media/knight2/claude-data/knight1/testcases15k_*/runs/{sys.argv[1]}{P}'):
    r = json.load(open(f)); nb.add(r['nb'])
    for k, v in r.items():
        if k.endswith('nb_sha256'): sha.setdefault(v, []).append(Path(f).parts[-3])
have = {}
for p in {q for n in nb for q in Path(n).parents[1].glob('*/*.ipynb')}: have[hashlib.sha256(p.read_bytes()).hexdigest()] = str(p)
print(json.dumps({'hoofd': sorted(nb), 'nb': [{'sha256': s, 'pad': have.get(s), 'shards': len(x)} for s, x in sha.items()]}))
'''


def lees():
    t = (PAGINA / 'testcases15k/data/index.js').read_text()
    return json.loads(gzip.decompress(base64.b64decode(re.search(r'"([A-Za-z0-9+/=]{100,})"', t).group(1))))


def maatstaven(rows):
    """MRR@25 and hit rates per measuring point, over the open cases that have a score there."""
    uit = {}
    for p in sorted({k for r in rows for k in r[7]}):
        rk = [r[7][p] for r in rows if r[2] != 4 and p in r[7]]
        if rk:
            n = len(rk)
            uit[PUNT.get(p, p)] = {'cases': n, 'mrr25': round(sum(1 / x for x in rk if x) / n, 4), **{f'top{k}': round(sum(bool(x) and x <= k for x in rk) / n, 4) for k in (1, 5, 25)}}
    return uit


ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument('--nu', action='store_true', help='ook bewaren als de run nog niet klaar of niet geldig is')
a = ap.parse_args()
d = lees()
meta, rows = d['meta'], d['rows']
run, stand = meta['run']['name'], [sum(r[2] == i for r in rows) for i in range(5)]
klaar = stand[0] + stand[1] + stand[2] == 0 and stand[3] > 0
if not a.nu and (not klaar or meta['run']['status'] != 'geldig'):
    raise SystemExit(f"backup: nog niet, run {run} is {meta['run']['status']} en {stand[0] + stand[1] + stand[2]} open cases missen nog een deel van het log (nu bewaren kan met bewaar_versie.py --nu)")
bron = json.loads(subprocess.run(['ssh', '-o', 'BatchMode=yes', 'node2', 'python3', '-', run], input=ZOEK, capture_output=True, text=True, check=True).stdout)
assert bron['nb'] and all(x['pad'] for x in bron['nb']), f'notebook van {run} is na de run gewijzigd of verplaatst: {bron}'
nbs = []
for x in sorted(bron['nb'], key=lambda x: x['pad'] not in bron['hoofd']):      # main notebook first
    b = subprocess.run(['ssh', '-o', 'BatchMode=yes', 'node2', 'cat', x['pad']], capture_output=True, check=True).stdout
    assert hashlib.sha256(b).hexdigest() == x['sha256']
    m = re.search(r"'candidate': *'([^']+)'", ''.join(''.join(c['source']) for c in json.loads(b)['cells'] if c['cell_type'] == 'code'))
    nbs.append({**x, 'naam': Path(x['pad']).name, 'kandidaat': m and m.group(1), 'bytes': b})
versie = re.match(r'V\d+[a-z]*', nbs[0]['kandidaat'] or run).group(0)
oud = sorted(p for p in DOEL.iterdir() if p.is_dir() and re.fullmatch(re.escape(versie) + r'_\d{8}', p.name))
map_ = oud[-1] if oud else DOEL / f"{versie}_{dt.datetime.now(dt.timezone.utc):%Y%m%d}"
map_.mkdir(exist_ok=True)
for x in nbs:
    b, p = x.pop('bytes'), map_ / x['naam']
    if any(hashlib.sha256(q.read_bytes()).hexdigest() == x['sha256'] for q in map_.glob('*.ipynb')):
        continue
    if p.exists():      # same name, other content: keep both
        p = p.with_name(f"{p.stem}_{x['sha256'][:8]}.ipynb")
    p.write_bytes(b)
naam = f'15000cases_{run}' + ('_eindtoets' if meta['set'].get('eindtoets_open') else '')
nieuw, doel = map_ / f'.{naam}.nieuw', map_ / naam
shutil.rmtree(nieuw, ignore_errors=True)
nieuw.mkdir()
for p in sorted(PAGINA.iterdir()):
    if p.name not in ('.DS_Store', '00_index_20261209_origineel.html'):
        subprocess.run(['cp', '-cRp', str(p), str(nieuw / p.name)], check=True)
info = {'versie': versie, 'run': meta['run'], 'testset': meta['set']['naam'], 'test_sha256': meta['set']['test_sha256'], 'stand_logs': meta['made'], 'bewaard': dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%dT%H:%MZ'),
        'volledig': klaar, 'cases': dict(zip(('alleen_invoer', 'stage5', 'eindlijst', 'volledig_log', 'dicht'), stand)), 'notebooks': nbs,
        'maatstaven_open_cases': maatstaven(rows), 'let_op': 'Intern. Alleen de open cases tellen mee; de dichte cases blijven dicht tot de eindkeuze.'}
(nieuw / 'VERSIE.json').write_text(json.dumps(info, indent=1, ensure_ascii=False))
h = lambda m: {str(p.relative_to(m)): hashlib.sha256(p.read_bytes()).hexdigest() for p in m.rglob('*') if p.is_file() and p.name not in ('.DS_Store', 'VERSIE.json', '00_index_20261209_origineel.html')}
assert h(nieuw) == h(PAGINA), 'kopie wijkt af'
shutil.rmtree(doel, ignore_errors=True)      # only the earlier backup of this same run
nieuw.rename(doel)
print(f"backup: {doel}/00_index.html, notebooks {', '.join(x['naam'] for x in nbs)}, {'volledig' if klaar else 'TUSSENSTAND'}")
