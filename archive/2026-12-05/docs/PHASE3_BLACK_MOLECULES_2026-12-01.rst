Fase 3: ontbrekende molecuulstructuren uit spectra voorspellen
============================================================

Werkitem: https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/issues/28

Besluit en doel
--------------

De eigenaar verlegt op 1 december de onderzoeksprioriteit naar de black
molecules. Het primaire resultaat wordt het correct genereren en rangschikken
van een structuur die bij inferentie ontbreekt uit onze structuurcatalogi.
Een betere score op uitsluitend bestaande kandidaten beantwoordt deze vraag
niet. CAS9 blijft een mogelijke selecteur en rangschikker; een afzonderlijke
generator moet de ontbrekende structuur bereikbaar maken.

De hoofdroute is een eigen, formulebegrensde graafgenerator, gestuurd door
spectrale kenmerken en verfijnd met een getraind voorwaarts fragmentatiemodel.
Daarnaast toetsen we een begrensde route die bestaande analogons lokaal
verandert. Deze tweede route kan sneller resultaat geven bij nieuwe varianten
van bekende families; de graafgenerator richt zich ook op nieuwe skeletten.
Alleen uit dezelfde spectra en binnen hetzelfde rekenbudget gemeten winst
bepaalt welke route wordt opgeschaald.

Onderzoeksverdeling na de voorbereidende controles: 60 procent voor de
generator, 30 procent voor fragmentatiegestuurde correctie en 10 procent voor
selectie en integratie met de bestaande rangschikker. Dit is een prioriteit,
geen gemeten verdeling van toekomstige scorewinst. Er worden in dit werkitem
geen extra bibliotheekverzamelingen toegevoegd.

Wat de bestaande resultaten afdwingen
------------------------------------

* De nieuwste V38- en V39-CPU-pilots uit issue 25 trainden op 88 identiteiten.
  Elk deed 230 generatiepogingen. V38 leverde drie syntactisch geldige
  structuren, V39 twee; beide hadden nul massa-geaccepteerde voorstellen en
  nul nieuwe metricidentiteiten. Hun rangscores meten daardoor geen succes
  in het terugvinden van ontbrekende structuren. Eerst moet de generatie
  bruikbaar worden; meer trainingstijd alleen is geen onderbouwde oplossing.
* T1-v3 gaf op 311 structuurvreemde ontwikkelidentiteiten een paarnauwkeurigheid
  van 0,7261 versus 0,6741 voor FPNet v5. De vooraf gekozen raw-score haalde
  zijn volledige gate niet: wisselconsistentie 0,6219 bij een vereiste 0,65.
  Dit motiveert onderzoek naar complementair fragmentatiebewijs. Het is geen
  bevestiging van identificatiewinst op een ongeopend cohort.
* C1-G0 reproduceerde de bevroren V26e-uitvoer voor twaalf voorbeeldmoleculen.
  Deze uitvoeringstoets mat geen MRR en testte geen de-novogeneratie.
* V30-fragmentmotieven en V31-routers hebben hun ontwikkelgates niet gehaald.
  De nieuwe proef verandert het aanbod van structuren en gebruikt expliciet
  spectrumafhankelijke correcties; dezelfde oude router wordt niet hernoemd.

De primaire V38/V39-bron is commit
23601bbfd3d2b0a961b7e273cbf617dcdc7bbf59 op research/post-glacier-models,
reports/post_glacier/cpu_v2/pilots/V38/report.json en V39/report.json.
De broncodehash van deze pilots is
48b2852f171746132966691ec965f5c2253a19fd35db2f79326a61d4624e2629.
Andere lokale bronnen: reports/t1v3_kaggle_20261126/out/t1v3_report.json,
reports/c1_v26e_parity_20261201/v1_result/c1_g0_result.json en
reports/v31_spectral_router/RESULTAAT.md. De gepubliceerde leaderboardstand
wordt niet opnieuw vastgesteld in deze strategienotitie.

Hoe het model gaat voorspellen
-----------------------------

1. Uit precursor, adduct, polariteit en beschikbare spectra volgen maximaal
   vier formulehypothesen met scores. Een ware formule uit het antwoord is
   verboden in de primaire proef. Een afzonderlijke oracle-formuleproef mag
   alleen diagnosticeren hoeveel winst betere formule-inferentie kan geven.
   Er worden geen ontbrekende MS1-isotopenmetingen verzonnen.
2. Een op gegroepeerde trainingsdata gekalibreerde spectrumencoder voorspelt
   fingerprintkansen en substructuurkenmerken. Meerdere hypothesen komen uit
   gemeten voorspelfouten; vaste vermenigvuldiging van alle kansen met 0,8 of
   1,2 wordt niet als gekalibreerde onzekerheid gepresenteerd.
3. Een eigen graafdecoder bouwt verbindingen binnen de atoominventaris van
   een formulehypothese. Atoomaantallen en toegestane valenties begrenzen
   tussentoestanden. RDKit controleert de eindstructuur en de metricidentiteit.
   Deze beperkingen voorkomen verspilde massafoute voorstellen; zij bewijzen
   geen chemische stabiliteit of correcte identiteit. Een bestaande catalogus
   levert voor deze route geen uiteindelijke antwoorden.
4. Een afzonderlijke analoogroute verandert lokale verbindingen, substituenten
   of ringverbindingen, begrensd door dezelfde formule- en valentieregels.
   De generator kiest de verandering op basis van het spectrum. Vergelijking
   met willekeurige toegestane veranderingen meet of de spectrale sturing helpt.
5. Een eigen, foldveilig voorwaarts model voorspelt fragmenten en intensiteiten
   voor de beste kandidaten bij beschikbare energie en adduct. Zowel verklaarde
   experimentele pieken als voorspelde, slecht ondersteunde pieken leveren
   zachte kenmerken. Ontbrekende zwakke pieken zijn geen harde afwijzing.
6. Bij een spectruminconsistente kandidaat worden lokale delen opnieuw
   opgebouwd. Toets nul, een en drie correctieronden. Vergelijk met evenveel
   extra onafhankelijke monsters en willekeurige lokale correcties, bij
   gelijke compute. Dit onderscheidt slim corrigeren van simpelweg langer zoeken.
7. De bestaande rangschikking krijgt de nieuwe kandidaten met hun herkomst,
   inverse compatibiliteit en fragmentatiebewijs. Een foldveilig geleerd
   correctiemodel bepaalt hun plek. Bekendheid krijgt geen absoluut veto over
   nieuw gegenereerde structuren. De output bevat 25 unieke metricidentiteiten.

De voorwaartse en inverse modellen gelden niet automatisch als onafhankelijke
getuigen: foutcorrelatie en gedeelde trainingsblootstelling worden gemeten.
Meer rekenwerk wordt uiteindelijk toegewezen met alleen querybeschikbare
signalen, nooit met de ware nieuwheidsklasse. De eerste kwaliteitstoets gebruikt
een vast budget voor elke query, zodat adaptieve toewijzing geen confounder is.

De toets die fase 3 werkelijk meet
--------------------------------

Ontwikkeldata simuleren onbekendheid op twee afzonderlijke niveaus:

* Catalogue-masked: alle canonieke en tautomere equivalenten van een identiteit
  ontbreken uit catalogus, referenties, ouders, caches en alle modeltrainingen,
  ook uit ongelabelde decoderpretraining. Verwante trainingsstructuren mogen
  aanwezig zijn. Dit toetst nieuwe verbindingen binnen bekende families.
* Scaffold-disjoint: dezelfde uitsluitingen plus een skeletgescheiden split.
  Die scheiding geldt ook voor decoderpretraining en alle andere modellen;
  alleen toetsidentiteiten verwijderen maakt pretraining niet skeletgescheiden.
  Rapporteer ook de chemische afstand en de behandeling van acyclische structuren.
  Dit is een strengere proxy voor nieuwe skeletten; het bewijst niet dat de
  stof afwezig is uit iedere openbare database.

Reserveer minimaal 500 ontwikkelidentiteiten en 300 nieuwe
bevestigingsidentiteiten, mits de overlapaudit voldoende geschikte data oplevert.
Dit zijn minimumplanningsaantallen, geen powergarantie. Definitieve sleutels,
strata, modeluitsluitingen en hashes worden bevroren voordat training start.
Blijkt het cohort te klein, registreer dan eerst een amendement. Eerder ingeziene
FRESHDEV-, R3-, CONFIRM-200- en strikte-forward-cohorten blijven ontwikkelbewijs.
Ook alle spectra en aliassen van een toetsidentiteit blijven buiten de training.

De bevroren V26e-gewichten zijn niet automatisch geschikt voor dit cohort.
G0 controleert voor ieder gebruikt model, ook de referentie, de daadwerkelijke
trainingsblootstelling. Als de uitsluitingen niet aantoonbaar kloppen, blijft
de oude V26e-uitvoer uitsluitend een operationele vergelijking. Voor een
bevestigende vergelijking worden referentie en nieuwe modellen opnieuw
getraind op dezelfde toegestane trainingsfold. Leg die keuze en nieuwe hashes
vast voordat uitkomsten worden ingezien; noem een hertrainde referentie niet
de exact bevroren V26e. Ontbrekende trainingsprovenance is geen geslaagde audit.

Maak de twee nieuwheidsstrata niet-overlappend: bekende families zonder
toetsidentiteit tegenover volledig achtergehouden skeletten. Bevries hun
aantallen en aggregatiegewichten vooraf en tel iedere identiteit eenmaal.
Deze interne weging is geen schatting van de verborgen competitieverdeling.

De primaire generatorproef heeft geen automatisch toegevoegde waarheid en geen
catalogusfallback in haar kandidatenlijst. Een formule-onlygenerator en een
binnen massa/adduct verwisseld spectrum vormen controles voor echte spectrale
informatie. Een gemeten spectrum is de query; een structuur of ware fingerprint
uit het antwoord is geen toegestane inferentie-invoer.
Voor deze controles blijven de querymetadata en de oorspronkelijk afgeleide
formulehypothesen vast. Alleen het downstream spectrale structuursignaal wordt
weggelaten of verwisseld. De uitkomst meet dus extra informatie gegeven de
formulehypothesen, niet de waarde van alle spectrale informatie samen.

Meet drie overgangen afzonderlijk: formuledekking, exact gevonden structuur
binnen maximaal K generatiepogingen, en uiteindelijke MRR@25. Ontbrekende
waarheden en lege spectra blijven met nul in de noemer. Rapporteer K=32, 128
en 512, unieke geldige massa-passende voorstellen, top-1, Recall@25, rekentijd,
geheugen en aantal nieuw gevonden waarheden buiten de bevroren catalogus.
Toon resultaat per familie, nieuw skelet, instrument en ondersteund adduct.

K is het totale aantal voorstellen per query, over alle formulehypothesen en
correctieronden samen. Ongeldige, dubbele en afgebroken voorstellen verbruiken
ook een poging; een correctie levert geen gratis extra zoekbudget. Iedere
vergelijking rapporteert daarnaast alle voorwaartse modelaanroepen en de totale
rekentijd. Vergelijk compute op dezelfde hardware, met dezelfde meetgrenzen en
vooraf vastgelegde tijdslimieten; bij meer dan vijf procent budgetverschil is
de matched-compute-claim niet geldig. Vergelijking bij vast K en vergelijking
bij vaste tijd worden als afzonderlijke analyses gerapporteerd.

Vaste V26e-kandidaten zonder generator, alleen herordenen, alleen toevoegen,
en toevoegen plus herordenen zijn afzonderlijke end-to-endvergelijkingen.
Een verbetering op een vaste pool is geen generatiewinst. De primaire score
is fase-3-MRR@25; een all-query replay bewaakt verlies op de andere groepen.
Onbekende officiële klassegewichten worden niet ingevuld met 55 procent.

Uitvoeringsvolgorde en vooraf gekozen grenzen
-------------------------------------------

G0a, voor training: bevries cohorten, trainingsuitsluitingen, modelcode,
configuraties, referentiekeuze, stratumweging, ondersteunde chemie,
adductconventies, massatolerantie, foutafhandeling en budgetten. Controleer
dat de benodigde nieuwe referentietraining binnen een afzonderlijk vastgelegd
budget past; de zes pilot-GPU-uren zijn daarvoor niet automatisch beschikbaar.
Pas een geslaagde G0a geeft ruimte voor de begrensde training.

G0b, na training en voor de vergelijkende meting: bevries de definitieve
checkpoint-hashes, controleer daadwerkelijke trainingsuitsluitingen en
CPU/GPU-pariteit en reproduceer de referentie op dezelfde queries. Zolang een
verplicht manifest of een hash ontbreekt, blijft de bijbehorende gate
onvoltooid. Geen van beide controles geeft een kwaliteitsclaim. De bevestiging
blijft gesloten tot de aparte G3-gate.

G1: toets de generator op 64 ontwikkelqueries. Minstens 90 procent van alle
gestarte voorstellen is RDKit-geldig; minstens 95 procent van de geldige
voorstellen voldoet aan de eigen formulehypothese. Minstens 80 procent van
de ondersteunde queries krijgt 25 unieke geldige voorstellen binnen 512
pogingen. Dit is een technische haalbaarheidsgate en kan ook met de verkeerde
formule slagen. Rapporteer daarom massa- en formuleconsistentie met de
querymetingen afzonderlijk van dekking van de onafhankelijk vastgestelde
ware formule. Alleen die laatste maat meet formuleherkenning. Bij falen eerst
decoder of formule-inferentie repareren, voordat lange training begint.

G2: op alle ontwikkelidentiteiten minstens +0,010 absolute fase-3-MRR@25 boven
de vaste referentie, met ondergrens van het gepaarde 95%-interval boven nul.
Een generator moet daarnaast nieuwe juiste metricidentiteiten bereiken en de
spectrumverwisselingscontrole verslaan. Vergelijk correctie ook met gelijke
compute zonder gerichte correctie. Bootstrap over identiteit; rapporteer voor
de scaffoldanalyse ook een clusterbootstrap over scaffold/familie.

G3: kies uitsluitend op ontwikkeling een finalist en voer die eenmaal uit op
de ongeopende bevestiging. Eis een positieve fase-3-delta met positieve
95%-ondergrens. In de volledige queryreplay mag de ondergrens van het gepaarde
95%-interval voor de totale MRR-delta niet onder -0,005 vallen. Bij onvoldoende
precisie volgt meer nieuwe bevestigingsdata, geen versoepeling na inzage.

G4: alleen een bevestigde finalist krijgt een volledige offline Kaggle-run,
met uitvoerconsistentie, bronhashes, timeouts, versie-registratie en de bestaande
onafhankelijke releasecontrole. Ontwikkelwinst is geen officiële score.

De eerste training is begrensd op twee GPU-uren per afzonderlijke arm, maximaal
drie armen: graafgeneratie, analoogcorrectie en voorwaartse verfijning. Dit is een
budgetplafond, geen reeds geboekte capaciteit. Modeltests lopen remote; Colab
heeft de voorkeur voor training, Kaggle CPU voor functionele controles. Bij
bezette GPU-capaciteit blijft de taak voorbereid; andere lopende jobs worden
niet gestopt. Geen grote datasets of modeltests op de laptop.

Literatuur en eigen bijdrage
---------------------------

MSNovelist toont de route spectrum naar fingerprint naar formulebegrensde
structuurgeneratie. DiffMS gebruikt een formulebegrensde graafdiffusiedecoder en
pretraining op fingerprint-structuurparen. FRIGID beschrijft lokale correcties
op basis van een voorwaarts fragmentatiemodel. Dit ondersteunt onze ontwerpkeuze;
hun benchmarkprestaties zijn geen voorspelling van onze CASMI-score.

De actuele FRIGID-repository corrigeert eerdere resultaten: selectie van
synthetische trainingsmoleculen op testformules had testinformatie gebruikt.
De herziene tabel vervangt de eerdere cijfers. Onze structuurpretraining,
simulatieaanvragen en voorbeeldselectie gebruiken daarom uitsluitend de
trainingsfold; ook testformules sturen geen dataverzameling.

De eigen onderzoekshypothese is dat formulebegrensde generatie plus lokale,
spectrumgestuurde correcties de exact teruggevonden nieuwe identiteiten per
GPU-minuut verhoogt. De matched-compute- en shuffled-spectrumcontroles maken
die hypothese weerlegbaar. Externe architecturen zijn literatuurinspiratie;
oudergewichten blijven buiten de finale zolang de projectprovenance niet rond is.

Bronnen, geraadpleegd 1 december 2026:

* https://www.nature.com/articles/s41592-022-01486-3
* https://proceedings.mlr.press/v267/bohde25a.html
* https://github.com/coleygroup/FRIGID (actuele correctie en mechanisme)
* https://arxiv.org/abs/2410.23326 (MassSpecGym en moeilijke generalisatiesplits)

Opleverstatus
-------------

Strategie en machineleesbaar protocol zijn voorbereid. Er is in dit werkitem
nog geen generator geimplementeerd of getraind, geen nieuw cohort bevroren,
geen GPU-job gestart en geen verbetering gemeten. Het protocol blijft
prepared_requires_data_freeze; veldwaarden die nog niet zijn vastgesteld
blijven expliciet leeg.
