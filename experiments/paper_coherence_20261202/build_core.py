"""Readable technical core using the same reviewed source as the full monograph."""
from pathlib import Path
import sys,re,shutil,json
ROOT=Path(__file__).resolve().parents[2]
SOURCE=ROOT/'.paper_build/source'
CORE=ROOT/'.paper_build/core'
(CORE/'hoofdstukken').mkdir(parents=True,exist_ok=True)
(CORE/'figuren').mkdir(exist_ok=True)
shutil.copyfile(SOURCE/'figuren/fig97_dekking_rangschikking.png',CORE/'figuren/fig97_dekking_rangschikking.png')
sys.path.insert(0,str(SOURCE))
import build_monografie as b,latex_omml
from docx import Document
from docx.shared import RGBColor
rels=['hoofdstukken/00_voorspraak.md','hoofdstukken/45_finale_notebook_architectuur.md','hoofdstukken/97_resultaten_bewijs_en_bevestiging.md']
paths=[]
for i,rel in enumerate(rels,1):
 s=(SOURCE/rel).read_text()
 s=re.sub(r'hoofdstuk 45\b','de methodesectie',s,flags=re.I);s=re.sub(r'hoofdstuk 97\b','de resultatensynthese',s,flags=re.I)
 s=re.sub(r'hoofdstuk (5|49|83|112|128)\b',lambda m:'hoofdstuk '+m.group(1)+' van de volledige monografie',s,flags=re.I)
 if i==1:
  a=s.find('Het eerste deel van de monografie verklaart');z=s.find('\n\n',a)
  if a>=0:s=s[:a]+'De technische kern volgt deze redenering in drie stappen: probleemstelling, volledige inferentiemethode en resultaten met hun beperkingen. De volledige monografie bevat de aanvullende chemische verdieping en historische experimenten.'+s[z:]
 s=s.replace('Figuur 97.1','Figuur 3.1')
 p=CORE/'hoofdstukken'/f'{i:02d}_kern.md';p.write_text(s);paths.append(p)
abstract=CORE/'abstract.md'
abstract.write_text('''# Samenvatting

Dit werk onderzoekt welke combinatie van chemische beperkingen, geleerde representaties en gecontroleerde rangschikking molecuulidentificatie uit tandemmassaspectra verbetert. We beschrijven één reproduceerbare inferentieketen en onderscheiden kandidaatdekking, conditionele rangschikkingskwaliteit en uitvoerbaarheid. Het hoogste bevestigde publieke resultaat in de uitlezing van 3 december 2026 is MRR@25 0,385 voor V33a. De latere V36e, V39a, V39b en V39c behaalden 0,384, 0,380, 0,377 en 0,379; de veronderstelde ontwikkelwinsten droegen dus niet over naar een hoger officieel totaal.

Een vaste-top60-diagnose op 108 klasse-3-identiteiten buiten één training op exacte sleutel vindt 70 waarheden in de pool en 38 daarbuiten. De huidige MRR is 0,23151, tegenover een niet-inzetbaar oracle-plafond van 0,64815. Dit hergebruikte ontwikkelbewijs lokaliseert zowel dekkingstekort als onbenutte rangschikkingsruimte. Een afzonderlijke combinatieproef toont bovendien negatieve interactie tussen twee toevoegingen: de gezamenlijke winst ligt onder de som van de losse winsten.

De conclusie is methodologisch: aanvullende kandidaten en aanvullende scores moeten afzonderlijk en gezamenlijk op dezelfde queries worden getoetst, met uitsluiting van alle relevante identiteitsblootstelling en met gemeten totaalbudget. Een formulebegrensde generator en voorwaarts fragmentatiebewijs vormen een onderzoeksroute, geen bewezen productieverbetering. Open reproduceerbaarheidsgaten in trainingscode en bronherkomst worden expliciet behouden. De technische kern verbindt probleemstelling, methode en resultaten; de volledige monografie levert de aanvullende chemische en historische onderbouwing.
''')
symbols=CORE/'symbolen.md';symbols.write_text((SOURCE/'voorwerk/05_symbolen.md').read_text().replace('# Symbolen en meeteenheden','# Bijlage A Symbolen en meeteenheden'))
status=CORE/'status.md';status.write_text((SOURCE/'voorwerk/06_actuele_modelversies.md').read_text().replace('# Actuele modellen en officieel bewijs','# Bijlage B Actuele modellen en officieel bewijs'))
allpaths=[abstract,*paths,symbols,status]
latex_omml.prepare(allpaths)
d=Document();b.configure_document(d);b.add_cover(d,sum(len(p.read_text().split()) for p in allpaths))
b.add_chapter(d,abstract);d.add_page_break()
for i,p in enumerate(paths,1):
 b.add_chapter(d,p,i);d.add_page_break()
for i,p in enumerate([symbols,status]):
 b.add_chapter(d,p)
 if i==0:d.add_page_break()
d.styles['Title'].font.color.rgb=RGBColor(0,0,0)
next(p for p in d.paragraphs if p.style.name=='Title').text='Molecuulidentificatie uit tandemmassaspectra'
next(p for p in d.paragraphs if p.style.name=='Subtitle').text='Technische kern met geïntegreerde methode en bewijssynthese'
t=d.tables[0];assert t.cell(0,0).text=='Versie';t.cell(0,1).text='Technische kern 3 december 2026';t.cell(1,1).text='2026-12-03';t.cell(3,1).text='Herzien manuscript; volledige monografie als technisch achtergrondwerk'
d.core_properties.title='Molecuulidentificatie uit tandemmassaspectra';d.core_properties.author='Edwin Hauwert'
out=ROOT/'output/paper/CASMI2026_technische_kern_2026-12-03.docx';
for index, paragraph in enumerate(d.paragraphs[:-1]):
 if paragraph._p.xpath('.//w:drawing'):
  paragraph.paragraph_format.keep_with_next=True
  d.paragraphs[index+1].paragraph_format.keep_together=True
d.save(out)
print(out)
