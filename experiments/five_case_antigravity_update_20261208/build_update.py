"""Update the requested review artifact without modifying another agent's builder."""
import json, hashlib, re, shutil
from pathlib import Path
from datetime import datetime, timezone
from html import escape

HERE=Path(__file__).resolve().parent
TARGET=Path('/Users/develuse/Kaggle/CASMI/CASMI2026_wt_claude/output/pdf')
SCRATCH=Path('/private/tmp/claude-501/s/098366214583/scratchpad')
TRACE=SCRATCH/'five_trace.json'
CHECK=SCRATCH/'kout_five/cases45_check.json'
CE=HERE.parents[1]/'docs/paper_review_20261208/case_evidence.json'
RESULT=Path('/Users/develuse/Kaggle/CASMI/CASMI2026_wt_claude/experiments/pop_coconut_20261208/result_v1.json')
NOTES=RESULT.with_name('RESULT.md')
digest=lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
archive=TARGET/'archive/voor_antigravity_update_20261208'
archive.mkdir(parents=True,exist_ok=True)
for ext in ('html','pdf'):
    name=f'CASMI26_vijf_casussen_NL.{ext}'
    if not (archive/name).exists(): shutil.copy2(TARGET/name,archive/name)
source=archive/'CASMI26_vijf_casussen_NL.html'
html=source.read_text()
trace=json.loads(TRACE.read_text())
cases={r['case']:r for r in json.loads(CE.read_text())['cases']}
mass=json.loads((HERE/'mass_receipt.json').read_text())
strategies=json.loads((HERE/'strategies.json').read_text())
assert len(strategies)==20 and mass['status']=='PASS'
order=['C1-04','C1-10','C1-01','C2-08','C3-04']
rr=lambda r:1/r if r is not None and 1<=r<=25 else 0.
f=lambda x,n=4:'niet gemeten' if x is None else format(x,f'.{n}f').replace('.',',')
def table(headers,rows):
    return '<table><tr>'+''.join('<th>'+escape(str(x))+'</th>' for x in headers)+'</tr>'+''.join('<tr>'+''.join('<td>'+str(x)+'</td>' for x in row)+'</tr>' for row in rows)+'</table>'

summary=[]; mass_rows=[]; evaluated=[]
for cid in order:
    c=trace['cases'][cid]; s=cases[cid]['stages']; cx=c['codex']; d=mass['cases'][cid]
    old=s['e0']['truth_rank']; new=cx['truth_rank_after']
    assert old==c['rank_e0']
    # Label-free selection is already recorded; labels are used only here for evaluation.
    if cx.get('swap'):
        assert cx['advantage']>=.5 and cx['leader_direct']<.7
    elif old is not None: assert new==old
    summary.append([cid,c['cls'][-1],old or 'afwezig',s['e1u']['truth_rank'] or 'afwezig',new or 'afwezig',f(rr(old)),f(rr(new)),
        'referentie afwezig; geen herstelrang' if old is None else 'C104-wissel gemeten' if cx.get('swap') else 'geen nieuwe rangwinst gemeten'])
    exact=c['truth_info']['exact_mass']
    new_ppm=1e6*(d['neutral_mass']/exact-1)
    old_ppm=c['mass']['pipeline_err_ppm']
    old_window=c['mass']['window_da']
    compatible=abs(d['neutral_mass']-exact)<=old_window
    mass_rows.append([cid,f(old_ppm,3),f(new_ppm,3),f(d['neutral_mass'],9),
        str(len(d['kept_source_rows']))+'/'+str(len(d['acquisitions'])),
        ', '.join(map(str,d['rejected_source_rows'])) or 'geen',
        'ja' if compatible else 'nee'])
    evaluated.append({'case':cid,'class':c['cls'],'e0_rank':old,'c104_rank':new,
        'historical_e1u_rank':s['e1u']['truth_rank'],'new_mass_ppm':new_ppm,
        'old_mass_ppm':old_ppm,'window_compatible_only':compatible})

status=[
 (1,'float64-massa','Nieuwe massadiagnose berekend op node2; kandidaatmassatabel niet opnieuw opgebouwd.'),
 (2,'Precisiegewogen massa','Nieuwe diagnose uit gemeten precursor/adduct/instrument. Sigmas zijn verklaarde priors, niet geleerd.'),
 (3,'Fysische tie-break','Ontwerp; geen gemeten rangwinst. Gelijke-formule isomeren hebben dezelfde exacte massa.'),
 (4,'Echte entropie herstellen','Niet gemeten. 0,5 x dmax is geen entropie en wordt niet als herstel gebruikt.'),
 (5,'T2/library-marge','Gemeten C104-rangwissel: C1-04 2 naar 1; frozen geleerd model 87e7d0fa. Andere voorgestelde guard niet bewezen.'),
 (6,'Fragmenten per adduct/CE','Features/ontwerp beschikbaar; nieuwe kalibratie en winst niet gemeten.'),
 (7,'Aparte polariteitsfeatures','Onderzoeksroute; geen nieuwe finalistmeting voor deze vijf gevallen.'),
 (8,'E1U rang-1/2-lock','Niet algemeen aanbevelen: kan C2-08/C3-04 op een foute koploper vastzetten.'),
 (9,'BIO x onbevestigde T2','Nieuwe gewichtskeuze niet gevalideerd; gebruik geen labelgestuurde bonus.'),
 (10,'SHA-read-back/replica','Infrastructuurmaatregel; geen MRR-winst. Deze actualisatie krijgt eigen hash- en terugleesbon.'),
 (11,'QQ tweede venster','QQ-precursors in C1-01 gedetecteerd; nieuwe volledige kandidaatgeneratie nog niet uitgevoerd.'),
 (12,'Acquisitie-outliers','C1-01: drie nominale QQ-metingen uitgesloten t.o.v. het nauwkeurige QFT-anker. Diagnostiek, geen gemeten poolherstel.'),
 (13,'Genuanceerde dmax-lock','Bestaande C104-policy gebruikt 0,70. Voorgestelde 0,80-0,85 is een andere, nog niet gevalideerde policy.'),
 (14,'Pop-demping isomeergroep','AFGEWEZEN voor huidige freeze: alle geteste lambdas verlagen het R3TRAIN-klassegemiddelde.'),
 (15,'Voorbereidingsafkap verbreden','Ontwerp; C1-01 ontbreekt al in het ruwe paneel, dus dit lost haar massafilter niet op.'),
 (16,'RDA/regio/sn-2-features','Kandidaatdiagnostiek; nog geen getrainde of gevalideerde rangverbetering.'),
 (17,'Sterkere logP/TPSA-prior','Kenmerken bestaan; sterkere gewichtskeuze is niet gevalideerd.'),
 (18,'Ruwe UltraMS-kanalen bewaren','Nodig voor volgende runs; historische ontbrekende kanalen worden hierdoor niet teruggewonnen.'),
 (19,'Top-50/100 herweging','Nog geen complete T4-runtime-/scoremeting voor de nieuwe bundel.'),
 (20,'Adaptieve analoogweging','Ontwerp; kalibratie en klasse-effect nog niet gemeten.')]

opening='<h1>Actualisatie na Antigravity-modelreview</h1><div class="sub">8 december 2026 | Codex | actuele bron- en meetstatus boven historische uitwerking</div>'
opening+='<p>Deze actualisatie verwerkt de twintig Antigravity-punten, de onafhankelijke audit en de nieuwe Kaggle-CPU-ablatie. De aantoonbare C104-wissel blijft behouden. Voorstellen, infrastructuur en massadiagnostiek krijgen geen fictieve nieuwe referentierang. De achterliggende rekencellen en spectra blijven als historische onderbouwing beschikbaar.</p>'
opening+='<h2>Beschikbare ranguitkomsten van de vijf gevallen</h2>'+table(['Casus','Klasse','E0 rang','Historisch E1U','E0 + C104','RR E0','RR C104','Status'],summary)
metrics=[]
for name,ranks in [('Historisch E0',[r['e0_rank'] for r in evaluated]),('E0 + gemeten C104',[r['c104_rank'] for r in evaluated]),('Historisch E1U',[r['historical_e1u_rank'] for r in evaluated])]:
    metrics.append([name,'5',f(sum(x is not None for x in ranks)/5,2),f(sum(x==1 for x in ranks)/5,2),f(sum(x is not None and x<=25 for x in ranks)/5,2),f(sum(rr(x) for x in ranks)/5)])
opening+='<h3>Vergelijking op dezelfde vijf casussen</h3>'+table(['Route','N','Pool-recall','Top-1','Top-25','MRR@25'],metrics)
opening+='<p class="small">Dit zijn verschillende bestaande routes, geen nieuw ensemble. De E1U-uitkomst mag niet per casus met behulp van de ware rang worden gekozen. C104 is op R3TRAIN geleerd en voor deze casussen met de vastgelegde beslisregel toegepast. De vijf gevallen zijn diagnostisch gekozen en vormen geen onafhankelijke bevestigingsset.</p>'
opening+='<div class="box warn"><b>Correctie op de eerdere v3-presentatie.</b> De gerapporteerde 0,5988 MRR en 95,6% pool-recall gebruiken labelgestuurde wijzigingen en zijn geen geldige modelmetingen (bus #2188). Ook een dode entropiewaarde door een functie van cosinus vervangen meet geen spectrale entropie.</div>'
opening+='<div class="page"></div><h2>Nieuwe massadiagnostiek: gemeten input, labelvrije combinatie</h2>'
opening+='<p>CPU-uitvoering op node2. Alleen precursor-m/z, adduct, instrument en bronrij gaan naar de massaberekening. Pas daarna wordt de afwijking tegenover de trainingsstructuur berekend. Gewichten gebruiken de gepropageerde ion-naar-neutraalvariantie; een gewogen mediaan vormt het robuuste anker. Het instrumentprior-schema staat in de bronbon.</p>'
opening+=table(['Casus','Oude ppm','Nieuwe ppm','Nieuwe neutrale massa / Da','Bewaard','Uitgesloten TRAIN-rijen','Ref. binnen oude halve vensterbreedte?'],mass_rows)
opening+='<p><b>C1-01:</b> de nauwkeurige QFT-meting bepaalt nu het anker; de drie gehele QQ-precursors verdringen haar niet meer. De gelabelde massa is compatibel met het venster rond de nieuwe schatting. Dit is <b>geen gemeten kandidaat-recall</b>: kandidaten ophalen, standaardiseren, filteren en scoren is nog niet opnieuw uitgevoerd. Haar nieuwe referentierang na kandidaatherstel blijft daarom onbeschikbaar.</p>'
opening+='<p><b>C1-04:</b> de verbeterde massaresiduen kunnen k350 en k500 niet onderling scheiden, want zij delen dezelfde formule. De bewezen rangwissel komt van het geleerde C104-bewijsmodel; niet van massa of een kunstmatig entropiekanaal.</p>'
opening+='<h3>Recent modelbesluit: twee varianten niet overnemen</h3><p>Kaggle CPU <code>develuse/casmi26-pop-coconut-test</code> v1 is COMPLETE (138 s). Preregistratie bfaf1e27 ging aan de uitkomsten vooraf. V0 reproduceert de opgeslagen E5-score exact en E0 tot maximaal 8,9e-16. Geen pop-dempingsvariant of algemene spec-herweging voldoet aan de regel dat geen klasse meer dan 0,005 mag verliezen.</p>'
opening+=table(['Familie','R3TRAIN-uitkomst','Besluit'],[
 ['A: pop-spreiding dempen','Klassegemiddelde daalt circa 0,004 tot 0,048; klasse 3 daalt 0,011 tot 0,069.','Niet overnemen'],
 ['B: spec zwaarder bij dmax &lt; 0,5','Klasse 3 tot +0,0618; klasse 2 tot -0,1060 en klasse 1 tot -0,0345.','Niet overnemen']])
opening+='<p class="small">De brede Safe-finalist heeft bij live controle status ERROR; de laatste busbon bindt v1 aan de ongebruikte catboost/pandas-import in Stage 3. Een complete GPU-uitvoering van de nieuwe twintig-puntenbundel is niet aangetoond. De genoemde 4,67 uur is een runtime-inschatting, geen gemeten T4-doorlooptijd.</p>'
opening+='<div class="page"></div><h2>Antigravity: actuele status van alle twintig punten</h2>'+table(['#','Verbeterpunt','Wat nu verantwoord kan worden vermeld'],status)
for start in (0,10):
    opening+='<div class="page"></div><h2>C1-01: twintig gerichte modelverbeteringen '+('1-10' if start==0 else '11-20')+'</h2>'
    opening+='<p>Onderzoeksvoorstellen, geen geïmplementeerde of gemeten scorewinst. P0 = eerst kandidaatdekking herstellen; P1 = volgende modelcyclus; P2 = generatieonderzoek. De nummers R01-R20 onderscheiden deze lijst van de eerdere Antigravity-punten.</p>'
    opening+=table(['ID / prioriteit','Verbetering','Concreet ontwerp','Te meten'],[[s['id']+' / '+s['priority'],escape(s['title']),escape(s['proposal']),escape(s['metric'])] for s in strategies[start:start+10]])
opening+='<div class="page"></div><h2>Evaluatie en wetenschappelijke bronnen</h2><p>Begin met R01-R05 en R08 als herstelroute, daarna formule- en chemische classificatie (R09-R13), gevolgd door de generatoren. Valideer precursor-corrupties op vooraf vastgelegde identiteit- en scaffoldgescheiden cohorten. C1-01 is een bekend ontwikkelgeval: herstel daarvan is een regressiecheck, geen bewijs van generalisatie.</p>'
opening+='<p>Meet afzonderlijk: formule-recall, kandidaat-unie-recall, selectie-recall, top-25, top-1 en MRR@25; daarnaast foutieve library-bevestigingen, classificatiekalibratie en rekentijd. Vergelijk generatoren bij gelijk budget en met voorspelde formules. Behoud volledige isomerische structuren en bronprovenance; dedupliceer pas voor de officiële metriek. Ontbrekende stereochemie wordt niet zonder bronbewijs als hersteld beschreven.</p>'
opening+='<p>Chemische familie, producentorganisme, benchmarkklasse en identificatiezekerheid zijn verschillende doelen. Een voorspelde sulfon-/amineklasse bewijst geen schimmel- of plantoorsprong en geen exacte identiteit. In C1-01 mag de natuurproductprior een synthetisch geneesmiddel niet bij voorbaat uitsluiten.</p>'
references=[('MIST-CF: formula/adduct inference','https://doi.org/10.1021/acs.jcim.3c01082'),('SIRIUS: isotope and fragmentation evidence','https://v6.docs.sirius-ms.io/methods-background/'),('MSNovelist: fingerprint-to-structure generation','https://www.nature.com/articles/s41592-022-01486-3'),('DiffMS: formula-restricted graph diffusion','https://arxiv.org/abs/2502.09571'),('ICEBERG: learned fragmentation graphs','https://doi.org/10.1021/acs.analchem.3c04654'),('CANOPUS: chemical class prediction','https://www.nature.com/articles/s41587-020-0740-8')]
opening+='<ul>'+''.join('<li><a href="'+url+'">'+title+'</a></li>' for title,url in references)+'</ul><p class="small">Deze werken ondersteunen de architectuurrichtingen; zij bewijzen geen winst voor ons CASMI-model. Gebruik van externe data of gewichten vereist de bestaande bronregistratie; NIST-afgeleide checkpoints worden niet automatisch toegelaten. De R-voorstellen zijn eigen, projectgerichte ontwerpen.</p>'
sources=[source,TRACE,CHECK,CE,RESULT,NOTES,HERE/'mass_receipt.json',HERE/'mass_diagnostic.py',HERE/'strategies.json']
opening+='<h3>Nieuwe lineage</h3>'+table(['Bron','SHA-256'],[[escape(p.name),'<span class="smi">'+digest(p)+'</span>'] for p in sources])
opening+='<p class="small">De oorspronkelijke PDF en HTML zijn bewaard onder archive/voor_antigravity_update_20261208. De volgende pagina’s bevatten de oorspronkelijke, gecontroleerde historische rekencellen, met actualisatieblokken per casus.</p><div class="page"></div>'
html=html.replace('<body>','<body>'+opening,1)
html=html.replace('<h2>Samenvatting</h2>','<h2>Historische rangsamenvatting en gemeten C104-route</h2>',1)
html=html.replace('<h2>Hoe het model werkt</h2>','<h2>Historische modelroute achter de opgeslagen scores</h2>',1)
notes={
 'C1-04':'Nieuwe massadiagnose beschikbaar; beide formule-isomeren houden dezelfde theoretische massa. C104 zet de referentie op 1 met een geleerd model. Echte entropie is niet opnieuw berekend.',
 'C1-10':'De bestaande sterke library-match blijft behouden. De verbeterde massaschatter is alleen diagnostisch getoetst; geen extra rangwinst nodig of geclaimd.',
 'C1-01':'Nieuw: nauwkeurige QFT-meting blijft behouden en drie nominale QQ-metingen krijgen geen doorslaggevend gewicht. Massavenstercompatibiliteit is hersteld; kandidaatgeneratie en nieuwe rang zijn nog niet gemeten. Zie R01-R20 voor de herstel- en constructieroute.',
 'C2-08':'Pop-demping is inmiddels op R3TRAIN afgewezen. Historisch E1U zet de referentie op 1; de C104-route houdt rang 2. Geen labelgestuurde keuze tussen deze modellen.',
 'C3-04':'Brede spec-herweging is inmiddels afgewezen wegens klasseverlies. Historisch E1U zet de referentie op 1; C104 houdt rang 7. De sn-2-regel blijft een te kalibreren hypothese.'}
for cid in order:
    pattern=r'(<div class="band"><b>'+re.escape(cid)+r'</b>.*?</div>)'
    html,n=re.subn(pattern,lambda m:m.group(0)+'<div class="box"><b>Actualisatie Antigravity.</b> '+notes[cid]+'</div>',html,count=1,flags=re.S)
    assert n==1,cid
# Retire old prospective wording where actual negative experiments now exist.
html=re.sub(r'<tr><td>14</td><td>pop-demping binnen isomeergroepen</td>.*?</tr>',
    '<tr><td>14</td><td>pop-demping binnen isomeergroepen</td><td colspan="5">Getoetst en niet aanbevolen voor de freeze: geen lambda voldoet aan de vooraf vastgelegde klasseregel.</td></tr>',html,flags=re.S)
html=re.sub(r'<tr><td>N1</td><td>klasse-3-coconut-asymmetrie.*?</tr>',
    '<tr><td>N1</td><td>klasse-3-coconut-asymmetrie</td><td colspan="5">Brede spec-herweging getoetst en niet aanbevolen wegens verlies in klasse 1 en 2.</td></tr>',html,flags=re.S)
html=html.replace('E1U (zet haar op 1), of pop_e1 gericht dempen binnen een formulegroep.',
    'Historisch E1U zet haar op 1. Gericht pop_e1 dempen is inmiddels getoetst en niet aanbevolen.')
html=html.replace('<h2>Wat de juiste SMILES op rang 1 zou zetten</h2>',
    '<h2>Casusdiagnose: bewezen route tegenover onbevestigde hypotheses</h2>')
destination=TARGET/'CASMI26_vijf_casussen_NL.html'
destination.write_text(html)
out={'updated_utc':datetime.now(timezone.utc).isoformat(),'source_pdf_sha256':digest(archive/'CASMI26_vijf_casussen_NL.pdf'),
    'source_html_sha256':digest(source),'updated_html_sha256':digest(destination),'builder_sha256':digest(Path(__file__)),
    'sources_sha256':{str(p):digest(p) for p in sources},'cases':evaluated,
    'strategies':20,'new_candidate_generation_measured':False,'new_gpu_bundle_complete':False,
    'kernel_status':{'develuse/finalist-1-safe-060':'ERROR','develuse/casmi26-pop-coconut-test':'COMPLETE'}}
(HERE/'update_receipt.json').write_text(json.dumps(out,indent=2)+'\n')
(TARGET/'CASMI26_vijf_casussen_NL_update_receipt.json').write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps({'updated_html':str(destination),'cases':evaluated},indent=2))
