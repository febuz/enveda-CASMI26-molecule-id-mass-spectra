"""Build the complete paper from a hashed source union; never edit shared WIP."""
import hashlib
import importlib.util
import json
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PAPER = ROOT / 'docs/monografie_20261119'
STAGE = ROOT / '.paper_build/source'
OUT = ROOT / 'output/paper'
REPORT = ROOT / 'reports/paper_coherence_20261202'
OUT.mkdir(parents=True, exist_ok=True)
REPORT.mkdir(parents=True, exist_ok=True)
assert STAGE.is_dir(), 'Create the input working-source snapshot before building'
# The working tree may lag committed chapters; add only missing inputs first.
added = []
for src in PAPER.rglob('*'):
    if src.is_file() and src.suffix in ('.md', '.py', '.json', '.svg', '.png'):
        dst = STAGE / src.relative_to(PAPER)
        if not dst.exists():
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dst)
            added.append(str(src.relative_to(PAPER)))
revised = [
 'voorwerk/00_leeswijzer.md', 'voorwerk/02_summary.md', 'voorwerk/03_samenvatting.md',
 'voorwerk/05_symbolen.md', 'hoofdstukken/00_voorspraak.md',
 'hoofdstukken/45_finale_notebook_architectuur.md',
 'hoofdstukken/97_resultaten_bewijs_en_bevestiging.md',
 'hoofdstukken/127_resolutie_van_het_klassement_en_de_biologische_laag.md',
 'metadata/definitions.json', 'build_monografie.py',
 'hoofdstukken/128_notatie_definities_en_de_koppeling_theorie_code.md',
 'hoofdstukken/74_wiskundige_grondslagen_en_matrixalgebra.md',
 'hoofdstukken/83_biosynthetische_kandidaatgeneratie.md',
 'hoofdstukken/84_statistiek_van_het_klassement.md',
 'hoofdstukken/88_uitzonderlijke_technieken_in_het_openbare_veld.md',
 'hoofdstukken/89_theoretische_onderbouwing_van_de_uitzonderlijke_technieken.md',
 'figuren/fig97_dekking_rangschikking.png',
 'figuren/fig97_dekking_rangschikking.svg']
for rel in revised:
    shutil.copyfile(PAPER / rel, STAGE / rel)
snap = json.loads((REPORT / 'official_readback.json').read_text())
rows = snap['submissions']
for x in rows:
    x['version'] = x['label'].split('-')[0]
latest = {}
for x in rows:
    latest.setdefault(x['version'], x)
known = [x for x in rows if x['status'] == 'COMPLETE' and x['public_score'] is not None]
best = max(known, key=lambda x: float(x['public_score']))
# A changed result requires prose review, not a silent front-table refresh.
assert float(best['public_score']) == .385 and best['version'] == 'V33a', 'New record: revise current conclusion before building'
assert all(latest[v]['status'] == 'COMPLETE' for v in ['V36e', 'V39a', 'V39b', 'V39c']), 'Reconcile current official-result prose'
for v, expected in [('V26e', .381), ('V33a', .385), ('V34a', .379), ('V35a', .381), ('V28b', .378), ('V32c', .344), ('V36e', .384), ('V39a', .380), ('V39b', .377), ('V39c', .379)]:
    assert float(latest[v]['public_score']) == expected, (v, latest[v])
# Single source for the live front matter, plot and managed ladder.
selected = ['V26e', 'V33a', 'V34a', 'V35a', 'V28b', 'V32c', 'V36e', 'V39a', 'V39b', 'V39c', 'V39e', 'V39f']
lines = ['# Actuele modellen en officieel bewijs', '',
         'Peildatum van deze herziening: ' + snap['captured_utc'] + '.', '',
         'Deze tabel bevat officiële publieke MRR@25. De score is geen top1-percentage. Een lege score blijft onbekend; zij wordt niet door nul of door een ontwikkelverwachting vervangen.', '',
         '| Model | Publieke MRR@25 | Status | Officiële referentie |', '|---|---:|---|---|']
for v in selected:
    x = latest[v]
    score = x['public_score'].replace('.', ',') if x['public_score'] is not None else 'Nog geen score'
    lines.append(f"| {v} | {score} | {x['status']} | {x['ref']} |")
lines += ['', 'Het hoogste bevestigde resultaat is V33a met 0,385. De volledige officiële uitlezing is gehasht in het herzieningsverslag. Deze selectie geeft recente referenties; de historische meetreeks blijft in hoofdstuk 49 beschreven.', '',
          'Sinds 2 december vereist een volgend modelhoofdnummer eerst een officiële scoregrens: de V39-reeks moet minimaal 0,390 halen voordat V40 is toegestaan. Voorspellingen, DEV-resultaten en PENDING-inzendingen ontgrendelen dat nummer niet. Technische slugs die eerder een te hoog nummer kregen blijven herkenningscodes; een modelalias legt de bedoelde versie vast.', '',
          'De technische kernelidentificator, het modelalias en de papereditie blijven afzonderlijk vastgelegd voor herleidbaarheid.']
front = '\n'.join(lines) + '\n'
(STAGE / 'voorwerk/06_actuele_modelversies.md').write_text(front)
(PAPER / 'voorwerk/06_actuele_modelversies.md').write_text(front)
# Preserve every paragraph outside the managed current-score block.
p = STAGE / 'hoofdstukken/47_route_naar_de_top.md'
s = p.read_text()
a = '<!-- VERSION_FACTS:START official_ladder -->'
b = '<!-- VERSION_FACTS:END official_ladder -->'
if a in s and b in s:
    s = s[:s.index(a)+len(a)] + '\n' + '\n'.join(lines[2:-4]) + '\n' + s[s.index(b):]
    p.write_text(s)
official = {'source': snap['source'], 'observed_utc': snap['captured_utc'], 'submissions': rows}
for target in [PAPER / 'metadata/official_scores.json', STAGE / 'metadata/official_scores.json']:
    target.write_text(json.dumps(official, indent=1) + '\n')
facts = {'schema_version': '1.0', 'score_snapshot_utc': snap['captured_utc'],
         'source_snapshot_sha256': hashlib.sha256((REPORT/'official_readback.json').read_bytes()).hexdigest(),
         'versions': [{'version':x['version'], 'label':x['label'], 'public_mrr25':float(x['public_score']) if x['public_score'] is not None else None,
                       'source_ref':x['ref'], 'scope':'official_public' if x['public_score'] is not None else 'not_yet_scored',
                       'status':x['status'], 'observed_at':snap['captured_utc']} for x in latest.values()],
         'policy': {'null_is_not_zero':True, 'public_dev_forecast_distinct':True, 'historical_prose_immutable_by_automation':True}}
for target in [PAPER / 'metadata/version_facts.json', STAGE / 'metadata/version_facts.json']:
    target.write_text(json.dumps(facts, ensure_ascii=False, indent=2))
# No model inference: generate a figure only from the verified official rows.
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
fig, ax = plt.subplots(figsize=(7.8, 4.0))
observed = [latest[v] for v in selected if latest[v]['public_score'] is not None]
for i, x in enumerate(observed):
    v = float(x['public_score'])
    ax.barh(i, v, color='#25485d' if x['version'] == 'V33a' else '#86a8b7', height=.6)
    ax.text(v + .001, i, f"{v:.3f}".replace('.', ','), va='center', fontsize=10)
ax.set_yticks(range(len(observed)), [x['version'] for x in observed]); ax.invert_yaxis()
ax.set_xlim(0, .42); ax.set_xlabel('Officiële publieke MRR@25'); ax.set_title('Bevestigde recente resultaten', loc='left', fontweight='bold')
ax.spines[['top','right']].set_visible(False); ax.grid(axis='x', alpha=.15); ax.set_axisbelow(True)
fig.text(.02,.015,'Bron: geauthenticeerde Kaggle-uitlezing ' + snap['captured_utc'][:16] + ' UTC\nVolledige recepten; verschillen zijn geen geïsoleerde causale modeleffecten.',fontsize=8)
fig.tight_layout(rect=[0,.1,1,1])
for ext in ['png','svg']:
    p = STAGE / f'figuren/fig01_klassement_ladder.{ext}'
    fig.savefig(p,dpi=180)
plt.close(fig)
# Reuse the current author's builder without modifying its production symbols.
sys.path.insert(0, str(STAGE))
import build_monografie as builder
builder.OUTPUT = OUT / 'Molecuulidentificatie_CASMI2026_technisch_herzien_2026-12-03.docx'
builder.PARTS = [p for p in builder.PARTS if p[0] < 126] + [(126,999,'Deel VII','Synthese en recente validatie')]
builder.main()
from docx import Document
from docx.shared import RGBColor
book = Document(builder.OUTPUT)
assert book.tables and book.tables[0].cell(0,0).text == 'Versie'
first = book.tables[0]
assert [r.cells[0].text for r in first.rows] == ['Versie','Datum','Omvang','Status']
first.cell(0,1).text = 'Technische herziening 3 december 2026'
first.cell(1,1).text = '2026-12-03'
first.cell(2,1).text = f"{sum(len(p.read_text().split()) for p in (STAGE/'hoofdstukken').glob('*.md')):,} woorden in hoofdstukken".replace(',', '.')
first.cell(3,1).text = 'Onderzoek in uitvoering; officieel bewijs en ontwikkelresultaten apart'
book.styles['Title'].font.color.rgb = RGBColor(0,0,0)
book.core_properties.title = 'Molecuulidentificatie uit tandemmassaspectra'
book.core_properties.subject = 'Technische herziening met samenhangende methode en bewijssynthese'
for index, paragraph in enumerate(book.paragraphs[:-1]):
    if paragraph._p.xpath('.//w:drawing'):
        paragraph.paragraph_format.keep_with_next = True
        book.paragraphs[index+1].paragraph_format.keep_together = True
book.save(builder.OUTPUT)
manifest = {'edition': 'Technische herziening 2026-12-03', 'official_snapshot_utc': snap['captured_utc'],
            'source_files': {str(p.relative_to(STAGE)):hashlib.sha256(p.read_bytes()).hexdigest() for p in STAGE.rglob('*') if p.is_file() and p.suffix in ('.md','.py','.json','.png','.svg')},
            'chapters':len(list((STAGE/'hoofdstukken').glob('*.md'))), 'committed_missing_sources_added':added,
            'revised_source_paths':revised, 'docx_sha256':hashlib.sha256(builder.OUTPUT.read_bytes()).hexdigest(),
            'preserved_working_source_inputs':True, 'model_jobs_started':False, 'official_submission':False}
(REPORT / 'build_manifest.json').write_text(json.dumps(manifest, indent=2))
# Verify native equations in the rewritten core, rather than silently accepting plaintext.
new_paths = [STAGE/rel for rel in revised if rel.endswith('.md')]
math_misses=[]
import latex_omml
for p in new_paths:
    text=p.read_text()
    fs=[(x,True) for x in latex_omml.display_blocks(text)]
    rest=re.sub(r'\$\$.*?\$\$', ' ',text,flags=re.S)
    fs += [(m.group(1),False) for m in latex_omml.INLINE.finditer(rest)]
    math_misses += [{'file':p.name,'formula':f,'display':disp} for f,disp in fs if (f,disp) not in latex_omml._CACHE]
(REPORT/'math_qa.json').write_text(json.dumps({'missing_native_core_formulas':math_misses},indent=2))
assert not math_misses, math_misses
print(json.dumps({'docx':str(builder.OUTPUT),'chapters':manifest['chapters'],'core_math_missing':len(math_misses)}))
