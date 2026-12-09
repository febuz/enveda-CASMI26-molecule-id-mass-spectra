"""Build source-bound Dutch taxonomy case PDFs and a cohort overview."""
import json, hashlib, math, sys, zipfile
from pathlib import Path
from collections import Counter
from html import escape
from io import BytesIO
from rdkit import Chem
from rdkit.Chem import Draw
from pypdf import PdfReader, PdfWriter
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, PageBreak, KeepTogether

HERE=Path(__file__).resolve().parent
REPO=HERE.parents[1]
sys.path.insert(0,str(REPO/'experiments/c104_context_ranking_20261208'))
from build_case_pdf import styles, table, WIDTH, TEAL, RULE

style=styles()
style['body'].fontSize=9.6; style['body'].leading=13.1
style['title'].fontSize=23; style['title'].leading=27
style['table'].fontSize=8.2; style['table'].leading=10.4
EVIDENCE=HERE/'taxonomy_case_evidence.json'
receipt=json.loads(EVIDENCE.read_text())
digest=lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
OUT=REPO/'output/pdf/taxonomie_klasse2_klasse3_20261208'
OUT.mkdir(parents=True,exist_ok=True)
GROUP={'fungi':'Schimmel','plant':'Plant','uncertain':'Onduidelijk'}
STAGES=(('mass','Massa'),('e5','E5'),('e0','E0 met BIO'),('e1u','E1U / UltraMS'))

def fmt(value,n=4):
    return 'niet beschikbaar' if value is None else f'{value:.{n}f}'.replace('.',',')

def rr(rank):
    return 1/rank if rank is not None and 1<=rank<=25 else 0.

def P(text,kind='body'):
    return Paragraph(text,style[kind])

def grid(rows,widths):
    return table(rows,widths,style)

def footer(canvas,doc):
    canvas.setStrokeColor(RULE); canvas.line(44,44,A4[0]-44,44)
    canvas.setFont('Body',8); canvas.setFillColor(TEAL)
    canvas.drawString(44,29,'CASMI26 | R3DEV | brongebonden diagnose | 08-12-2026')
    canvas.drawRightString(A4[0]-44,29,str(doc.page))

def recommendations(r):
    acq=r['acquisitions']; ref=r['reference']; stages=r['stages']; items=[]
    if any('QQ' in str(a['instrument']).upper() for a in acq):
        items.append('QQ/massavenster (#11): toets een instrumentgestuurd tweede venster; rapporteer pool-recall na echte kandidaatgeneratie.')
    if any(abs(a['signed_ppm'])>50 for a in acq):
        items.append('Acquisitiecontrole (#12): minimaal een referentieresidu is groter dan 50 ppm. Onderzoek adduct, registratie en resolutie; dit residu is alleen een evaluatiediagnose.')
    if len(acq)>1:
        items.append('Multi-acquisities (#2, #6, #7): combineer neutrale massas op basis van instrumentprecisie en behoud adduct-, energie- en polariteitskanalen.')
    top=stages['e0']['top']
    if top and top['dmax'] is not None and .5<=top['dmax']<.85:
        items.append('Library-bewijs (#5, #13): de koploper heeft een middelmatige match. Geen harde identiteitslock; weeg fragment- en isomeerbewijs mee.')
    if 'fenol' in ref['graph_tags']:
        items.append('Regio-isomerie (#16): toets ringklieving en fragmentstructuren voor de fenolhoudende graph. Een SMARTS-match bewijst geen specifieke RDA-reactie.')
    if not r['prepared_hit']:
        items.append('Kandidaatdekking (#11, #15): de referentie is afwezig na voorbereiding. Analyseer generatie en filters voordat de ranker wordt aangepast.')
    elif stages['e0']['truth_rank']>25:
        items.append('Rangbereik (#15, #19): de referentie zit buiten top-25. Toets een bredere bewijsselectie en herweging op een vooraf vastgelegde validatieset.')
    elif stages['e0']['truth_rank']>1:
        items.append('Isomeeronderscheid (#6, #14, #16): vergelijk dezelfde-formule kandidaten met fragmentscores en gedempte populariteit, zonder labelgestuurde promotie.')
    items.append('Massaprecisie (#1, #3): bereken exacte structuurmassa in float64. Een cast van eerder afgeronde float32-waarden herstelt verloren precisie niet.')
    items.append('Bewijsopslag (#10, #18): bewaar volledige kandidaat- en UltraMS-scores met hashes; laat ontbrekende kanalen expliciet ontbreken.')
    return items[:6]

def pages(r):
    v=r['selection']; ref=r['reference']; tag=v['case']; group=GROUP[v['stratum']]
    label=' + '.join(ref['catalogue_categories']) or 'geen categorieannotatie gevonden'
    yield P(f"CASMI26 / KLASSE {v['cls'][-1]} / {group.upper()}",'kicker')
    yield P(f"{tag}: structuur en bron",'title')
    if v['cls']=='class2':
        yield P('Klasse 2 in deze replay: de exacte referentie is gemaskeerd in de spectrale bibliotheek; de catalogusvariant all laat de structuur als kandidaat toe.')
    else:
        yield P('Klasse 3 in deze replay: de exacte spectrale referentie is gemaskeerd; variant novel sluit een uitsluitend in de basiscatalogus aanwezige referentie uit. Terugkeer via toegestane uitbreiding blijft mogelijk. Dit bewijst geen wereldwijd onbekende molecule.')
    yield grid([['Referentieveld','Brongebonden waarde'],['Metrische identiteit',ref['metric_key']],
        ['Formule / exacte graphmassa',f"{ref['formula']} / {fmt(ref['neutral_exact_mass'],9)} Da"],
        ['Cataloguscategorie',label],['Catalogusrij / mask',f"{ref['catalogue_row']} / {ref['kingdom_mask']}"],
        ['Casuslokale alias',r['reference_alias'] or 'afwezig in voorbereide pool'],
        ['Eerdere casuscode',v['previous_case'] or 'nieuwe bronselectie']], [153,WIDTH-153])
    yield Spacer(1,9)
    top=r['stages']['e0']['top']; alias=f"k{top['candidate']}" if top else None
    alternative=r['candidate_details'].get(alias)
    mols=[Chem.MolFromSmiles(ref['smiles'])]
    captions=['Referentiestructuur (evaluatielabel)']
    if alternative:
        mols.append(Chem.MolFromSmiles(alternative['smiles'])); captions.append(f'E0-koploper {alias}')
    drawing=Draw.MolsToGridImage(mols,molsPerRow=2,subImgSize=(700,430),legends=captions)
    stream=BytesIO(); drawing.save(stream,format='PNG'); stream.seek(0)
    yield Image(stream,width=WIDTH,height=WIDTH*430/1400 if len(mols)>1 else WIDTH*430/700)
    yield P('Annotatie en chemische kenmerken','heading')
    if v['stratum']!='uncertain':
        yield P(f"De referentie valt uitsluitend in de projectcatalogus-shard <b>{group}</b>, zonder andere van de vier getoetste organismecategorieën. Dit is een bronannotatie van de structuur, geen bewijs dat deze specifieke meetacquisitie uit een {group.lower()}monster komt.")
    else:
        reason='Er is geen categorieannotatie in de getoetste catalogus gevonden.' if not ref['catalogue_categories'] else 'Meerdere organismecategorieën overlappen; een exclusieve toewijzing is niet onderbouwd.'
        yield P(reason+' Onduidelijk betekent hier ontbrekend of tegenstrijdig categoriebronbewijs. Het betekent niet dat de chemische structuur of alle substructuren onbekend zijn.')
    yield P('SMARTS-kenmerken: '+escape(', '.join(ref['graph_tags']) or 'geen match met het beperkte getoetste patroonwoordenboek')+'. Een patroonmatch is een graphkenmerk; geen producent- of familiecertificaat.')
    yield P('De isomerische bronstructuur is behouden. De wedstrijdidentiteit is stereo-gereduceerd; de referentierang certificeert daarom geen volledig stereochemische identificatie.','small')
    yield PageBreak()
    yield P(f'{tag}: rang en meetcontext','title')
    rows=[['Stap','Top-1','Ref. rang','RR@25','Score top-1','|ppm| top-1']]
    for key,name in STAGES:
        s=r['stages'][key]; t=s.get('top')
        rows.append([name,f"k{t['candidate']}" if t else '-',str(s['truth_rank']) if s['truth_rank'] is not None else ('afwezig' if s['scored'] is not None else 'niet gemeten'),
            fmt(rr(s['truth_rank'])) if s['scored'] is not None else '-',fmt(t['score']) if t else '-',fmt(t['abs_error_ppm'],3) if t else '-'])
    yield grid(rows,[99,49,66,61,WIDTH-340,65])
    yield P(f"Pool: {r['original_pool']} unieke sleutels vóór voorbereiding → {r['prepared_pool']} na voorbereiding. Referentie aanwezig: {'ja' if r['original_hit'] else 'nee'} → {'ja' if r['prepared_hit'] else 'nee'}. Massa en E0 zijn opnieuw uit de opgeslagen kandidaatrijen uitgelezen; dit is geen nieuwe modelrun.")
    yield P('E5 en E1U zijn historische scores uit het vastgelegde casusbewijs als een eerdere casuscode beschikbaar is. Anders ontbreken ze. De individuele UltraMS-kanaalwaarden zijn hier niet beschikbaar; een opgeslagen rang of eindscore vult die niet aan.','small')
    yield P('Acquisities en gelabelde massaresiduen','heading')
    acq=[['TRAIN-rij','Bibliotheek','Adduct / instrument','ppm','Pieken']]
    for a in r['acquisitions']:
        acq.append([a['source_row'],a['library'],f"{a['adduct']} / {a['instrument']}",fmt(a['signed_ppm'],3),a['num_peaks']])
    yield grid(acq,[60,100,WIDTH-264,60,44])
    yield P(f"Referentie-RMSE = sqrt(sum(residu²)/N) = <b>{fmt(r['reference_rmse_ppm'],6)} ppm</b>. Residuen vergelijken waargenomen precursor-m/z met de theoretische ionmassa van de gelabelde structuur; deze waarden dienen voor diagnose en zijn geen toegestane voorspellende testlabels.",'small')
    yield P('Koploper en referentie: opgeslagen features','heading')
    features=[['Kandidaat','Rol','dmax','emax','fp_mlp','v2_int12w']]
    aliases=list(dict.fromkeys([alias,r['reference_alias']]))
    for key in aliases:
        c=r['candidate_details'].get(key)
        if c:
            fs=c['raw_features']; features.append([key,'top + ref' if key==alias==r['reference_alias'] else 'top' if key==alias else 'referentie',*[fmt(fs.get(n),3) for n in ('dmax','emax','fp_mlp','v2_int12w')]])
    yield grid(features,[65,72,80,80,80,WIDTH-377])
    yield P('Featurewaarden komen uit het oorspronkelijke raw-panel; de FPNet-invoer kan in latere E5-voorbereiding opnieuw zijn berekend. Daarom mogen deze kolommen niet als exacte verklaring van een latere expertscore worden opgeteld. dmax is cosinusbewijs; emax is een afzonderlijk entropiekanaal. Nul of ontbrekende entropie wordt niet vervangen door een afgeleide dmax-score.','small')
    yield PageBreak()
    yield P(f'{tag}: diagnose en herkomst','title')
    yield P('Gerichte vervolgcontroles','heading')
    for item in recommendations(r): yield P('• '+escape(item))
    yield P('Definities voor deze PDF','heading')
    yield P('<b>Referentierang:</b> 1-gebaseerde positie van de vooraf gelabelde metrische identiteit na de genoemde stap, binnen deze pool en bronversie. Het label wordt pas voor evaluatie gebruikt. <b>Alias:</b> k-nummer is een casuslokale index op gesorteerde kandidaatidentiteiten; geen PubChem-ID of rang. <b>RR@25:</b> 1/r voor rang 1–25, anders 0. Afwezig in de pool en niet beschikbaar als meting worden apart weergegeven. <b>Pool-recall:</b> aandeel referenties dat de kandidaatpool bereikt, onafhankelijk van de uiteindelijke rang.')
    yield P('Lineage en controle','heading')
    yield P('Meetbron: <b>train.parquet</b>, met de exacte rijnummers op pagina 2. Kandidaatpad: <b>runs/r3/panels</b> → <b>runs/c1_residual_20261201/prepared</b>. Taxonomie: <b>casmi26-quantized-np-library/out/meta.parquet</b> plus de vier shard-indexen. De annotatie is projectcatalogusbewijs; de onderliggende specimenpublicatie is in deze extractie niet geverifieerd.','small')
    yield P(f"Bron-TRAIN SHA-256: <font face='Courier' size='7'>{receipt['files_sha256']['/home/knight2/casmi26/data/train.parquet']}</font>",'small')
    yield P(f"Gedeeld casusbewijs SHA-256: <font face='Courier' size='7'>{digest(EVIDENCE)}</font>",'small')
    yield P(f"RDKit {receipt['rdkit']}. Selectie: vaste hashvolgorde, vijf per klasse/categorie, voorkeur voor reeds beschikbare historische rangbonnen. De 30 rapporten bevatten verschillende metrische identiteiten. Identiteitsconflicten tussen bronstructuren en benchmarksleutels zijn uitgesloten en vastgelegd in de bewijs-JSON.",'small')
    yield P("<link href='https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra' color='#155B51'>Projectrepository (privé)</link> · Reproduceerbaar uit extract.py, inventory.py, build.py en taxonomy_case_evidence.json. Alle bronbestandhashes staan in dat gedeelde bewijsbestand.",'small')
    yield P('Dit is een gerichte ontwikkelset voor foutanalyse. De categorie-indeling gebruikt referentieannotaties en is geen prestatiemeting op een geblindeerde set. Geen leaderboardwinst, nieuwe stereochemische identificatie of betrouwbaarheid van een hard library-slot wordt hiermee aangetoond.','small')

files=[]
for r in receipt['records']:
    folder=OUT/f"klasse_{r['selection']['cls'][-1]}"/GROUP[r['selection']['stratum']].lower()
    folder.mkdir(parents=True,exist_ok=True)
    path=folder/f"casmi26_{r['selection']['case'].lower()}_rangdiagnose_nl.pdf"
    SimpleDocTemplate(str(path),pagesize=A4,leftMargin=44,rightMargin=44,topMargin=40,bottomMargin=58).build(list(pages(r)),onFirstPage=footer,onLaterPages=footer)
    reader=PdfReader(path)
    assert len(reader.pages)==3,(path,len(reader.pages))
    assert all(len(p.extract_text())>200 for p in reader.pages)
    files.append(path)

def overview():
    yield P('CASMI26 / 30 CASUSSEN / BRONGEBONDEN SELECTIE','kicker')
    yield P('Klasse 2 en 3: schimmel, plant en onduidelijk','title')
    yield P('Per klasse vijf gevallen in elk van drie categorieën: 15 klasse-2- en 15 klasse-3-PDFs. Alle 30 referentie-identiteiten verschillen. Schimmel/plant betekent exclusieve projectcatalogusannotatie; het gemeten specimenorganisme is daarmee niet bewezen.')
    yield P('Performance binnen deze gerichte selectie','heading')
    matrix=[['Klasse / groep','N','Pool-recall','E0 top-1','E0 top-25','E0 MRR@25']]
    for cls in ('class2','class3'):
        for group in ('fungi','plant','uncertain'):
            rows=[r for r in receipt['records'] if r['selection']['cls']==cls and r['selection']['stratum']==group]
            n=len(rows); ranks=[r['stages']['e0']['truth_rank'] for r in rows]
            matrix.append([f"{cls[-1]} / {GROUP[group]}",n,fmt(sum(r['prepared_hit'] for r in rows)/n,2),fmt(sum(x==1 for x in ranks)/n,2),fmt(sum(x is not None and x<=25 for x in ranks)/n,2),fmt(sum(rr(x) for x in ranks)/n)])
    yield grid(matrix,[128,28,83,78,83,WIDTH-400])
    yield P('Dit zijn historische E0-ontwikkelresultaten op een gerichte taxonomische selectie, geen nieuwe modelprestatie of schatting van de competitieverdeling. De selectie is niet op rang of succes gestuurd; historische scorebeschikbaarheid krijgt wel voorrang.','small')
    yield P('Bronstatus en ontbrekende kanalen','heading')
    available=sum(r['stages']['e1u']['scored'] is not None for r in receipt['records'])
    yield P(f'Massa en E0 beschikbaar: 30/30. Historische E5- en E1U-rangbonnen: {available}/30. Ontbrekende metingen zijn niet ingevuld. {len(receipt["excluded_identity_mismatches"])} benchmarkviews met een bron-/metrische identiteitsmismatch zijn vóór selectie uitgesloten; dit aantal kan dezelfde identiteit in meerdere klassen omvatten.')
    yield P('Mapindeling: klasse_2 en klasse_3, ieder met schimmel, plant en onduidelijk. Elk casusrapport telt drie pagina’s. De losse PDF’s blijven zelfstandig leesbaar; de bundel bevat alle 90 casuspagina’s.','small')
    yield PageBreak()
    yield P('Inhoud: klasse 2','title')
    for cls in ('class2','class3'):
        if cls=='class3': yield PageBreak(); yield P('Inhoud: klasse 3','title')
        for group in ('fungi','plant','uncertain'):
            yield P(GROUP[group],'heading')
            rows=[['Casus / eerder','Formule','E0 ref. rang','Catalogusannotatie']]
            for r in receipt['records']:
                v=r['selection']
                if v['cls']==cls and v['stratum']==group:
                    rows.append([v['case']+(' / '+v['previous_case'] if v['previous_case'] else ''),r['reference']['formula'],str(r['stages']['e0']['truth_rank']) if r['prepared_hit'] else 'afwezig',', '.join(r['reference']['catalogue_categories']) or 'ontbreekt'])
            yield grid(rows,[182,105,82,WIDTH-369]); yield Spacer(1,10)

index=OUT/'00_overzicht_en_performancematrix.pdf'
SimpleDocTemplate(str(index),pagesize=A4,leftMargin=44,rightMargin=44,topMargin=40,bottomMargin=58).build(list(overview()),onFirstPage=footer,onLaterPages=footer)
assert len(PdfReader(index).pages)==3
bundle=OUT/'01_alle_30_casusrapporten.pdf'
writer=PdfWriter()
for path in files: writer.append(str(path))
writer.write(str(bundle)); assert len(PdfReader(bundle).pages)==90
(OUT/'taxonomy_case_evidence.json').write_bytes(EVIDENCE.read_bytes())
manifest={'reports':[{ 'path':str(p.relative_to(OUT)), 'sha256':digest(p),'pages':3} for p in files],
    'evidence_sha256':digest(EVIDENCE),'builder_sha256':digest(Path(__file__)),
    'overview_sha256':digest(index),'bundle_sha256':digest(bundle)}
(OUT/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
archive=OUT.parent/'CASMI26_30_taxonomie_casusrapporten_20261208.zip'
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
    for p in sorted(OUT.rglob('*')):
        if p.is_file(): z.write(p,p.relative_to(OUT))
print(json.dumps({'reports':len(files),'pages':90,'overview':str(index),'bundle':str(bundle),'zip':str(archive)},indent=2))
