Technologiefusie richting 0,57
=============================

Werkitem: https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/issues/36
Datum: 2 december 2026. Onderzoek, geen nieuwe officiële inzending.

Besluit
-------

De best onderbouwde onderzoeksroute verbindt vier functies: meerdere manieren
om kandidaten te vinden, formulebegrensde generatie voor ontbrekende structuren,
voorwaarts fragmentatiebewijs, en een op groepsgescheiden voorspellingen geleerde
rangschikker. Multi-spectrumverwerking voedt deze functies vanuit dezelfde query.
BIO5 blijft een zacht kenmerk. Alleen extra modelnamen of vaste z-scoregewichten
toevoegen heeft tot nu toe te weinig en te onzekere winst opgeleverd.

Dit is een toetsbare architectuurhypothese, geen bewezen recept voor 0,57.
Zonder het actuele kandidaatplafond kan niet worden besloten dat generatie
wiskundig noodzakelijk is: ook betere rangschikking kan veel ruimte hebben.
De eigenaar heeft wel expliciet prioriteit gegeven aan black molecules; daarom
blijft de generatieroute leidend binnen fase 3, zonder nieuwe cataloguscampagne.

Officiële afstand en wat deze niet vertelt
-----------------------------------------

De authentieke Kaggle-export van 2 december 17:45:16 UTC geeft:

* pjmathematician: 0,573; Shehab Alshehabi: 0,570; Legends: 0,551.
* develuse: 0,385, plaats 4074, 48 inzendingen.
* Naar 0,570 ontbreekt 0,185, circa 48,1 procent van onze huidige score.
  Naar de koploper ontbreekt 0,188.
* Het afzonderlijke dagelijkse doel van relatief twee procent is 0,3927.
  Dat is een tussenstap, geen voorspelling van het eindniveau.

De export bewijst scores, geen gebruikte architecturen. De technologie van de
twee koplopers is hiermee niet vastgesteld. Historische publieke versieclaims
in onze competitor-notities mogen niet als gecontroleerde ablaties of als
bewijs voor hun huidige 0,57-systemen worden gebruikt.

Bron: https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/leaderboard
Exact exportbestand en SHA-256: reports/fusion_capacity_20261202/leaderboard_snapshot.json.

Wat de bestaande combinaties daadwerkelijk laten zien
-----------------------------------------------------

V39c vergelijkt binnen één run op hergebruikt FRESHDEV:

* Bayesiaanse multi-spectrumaccumulatie: +0,002961 W_COMP.
* IDF/LogOdds-fingerprintweging: +0,005135.
* Beide samen: +0,004932, dus 0,000203 lager dan alleen fingerprintweging.
* De interactie, gezamenlijk minus beide losse winsten, is -0,003164.
  Dit is rekenkundig uit afgeronde puntwaarden; een interval voor de interactie
  is niet beschikbaar. Het is geen nieuwe modelproef of officiële scorewinst.

De gecombineerde arm verschuift klasse 2 met -0,012658 en klasse 3 met +0,013571.
Onder de alternatieve W_C2-weging is de totale verandering -0,004248. Daarmee
is de klasseverdeling wezenlijk voor het teken van de winst. W_COMP en W_C2
zijn interne scenario's; zij zijn hier niet vastgesteld als verborgen officiële
klasseverdeling. Geen van deze proxy-delta's mag bij 0,385 worden opgeteld om
een nieuwe leaderboardscore te claimen.

Het eerdere vaste-top60 BIO/forward-onderzoek gaf op 108 exact-key non-MSG
identiteiten bovenop BIO: ICE +0,003772 (CI90 -0,004882 tot +0,012870) en
ICE+GL +0,002073 (-0,009740 tot +0,013950). Dat meet dezelfde beperkte DEV-pool,
geen volledige V33a-productie, geen klasse 1 en geen cataloguszwart cohort.
V35a met ICE+GL scoorde officieel 0,381; V33a bleef 0,385. Dat is een vergelijking
van volledige inzendingen en geen geïsoleerde schatting van het forward-effect.

Twee meetproblemen moeten voor verdere sterke claims worden opgelost:

1. De uit cand_wcomp minus d_wcomp gereconstrueerde referenties verschillen:
   V39 circa 0,332015, V39b 0,329812, V39c 0,330926. Dit is geen bewijs voor een
   specifieke oorzaak, maar wel reden om de referentievector, priors, checkpoint,
   groepvolgorde en kandidaatpanel exact te hashen en gelijkheid te eisen.
   Vergelijk combinaties uitsluitend binnen dezelfde run totdat dat klopt.
2. bootstrap() in V39b/c trekt klassen onafhankelijk. Als dezelfde identiteit
   meerdere klassen draagt, blijft hun covariantie daardoor niet behouden.
   Herbereken intervallen door identiteiten met al hun klassen samen te trekken.
   Bovendien zijn de beste armen op dezelfde DEV gekozen; een kleine positieve
   ondergrens na veel armen is geen onafhankelijke bevestiging.

Bronnen: de drie gekopieerde verdicts en interaction_meta_audit.json in
reports/fusion_capacity_20261202; eerdere controle in
reports/reviews/codex_submission_20261201/INTERACTION_RESULTAAT.rst (PR32).

Welke technologieën inhoudelijk moeten samenwerken
--------------------------------------------------

1. Spectrumencoder + formuleposterior + onzekerheid

   Verwerk alle beschikbare botsingsenergieën en polariteiten, met expliciete
   ontbrekende-metadata-indicatoren. Kalibreer fingerprintkansen uitsluitend op
   trainingsfolds. Maak maximaal vier formulehypothesen uit gemeten precursor,
   adduct en spectrum; gebruik geen ware formule of fingerprint. Meerdere
   gekalibreerde fingerprinthypothesen bewaren onzekerheid die één drempelvector
   weggooit. Eerst afzetten tegen huidige pooling bij gelijk rekenbudget.

2. Bestaande retrieval + aanvullende retrieval + beperkte kandidaatunie

   Gebruik de beste bestaande V33a-route als operationele referentie. Voeg een
   tweede route alleen toe als zij waarheden vindt die de eerste mist of op
   andere identiteiten een betere rang heeft. CAS9 is een kandidaat voor een
   andere compatibiliteitsscore; de slechte officiële V28b-score bewijst nog
   geen bruikbare fusie. Meet foutoverlap en oracle-unie vóór hertraining.
   Twee encoders met dezelfde fouten leveren weinig extra waarde.

   Ontdubbel de unie met de officiële metricidentiteit. Bewaar herkomst,
   formulehypothese en ontbrekende scores per kandidaat. Een grotere pool zonder
   gekalibreerde herordening kan de waarheid juist verdringen. Geen nieuwe
   bibliotheekverzameling voor deze fase-3-route.

3. Formulebegrensde generator + lokale analoogbewerkingen

   De eigen graafgenerator uit issue28 krijgt de atoominventaris en meerdere
   gekalibreerde fingerprinthypothesen. Valentie- en formulebeperkingen gelden
   tijdens generatie, gevolgd door RDKit-controle. Een tweede arm verandert
   spectrumgestuurd lokale delen van bestaande analogons. Meet beide routes
   apart: een onbekend skelet en een nieuwe variant van een bekende familie
   zijn verschillende generalisatieproblemen.

   De eerdere V38/V39-pilots leverden nul massa-geaccepteerde voorstellen.
   De eerste noodzakelijke mijlpaal is dus bruikbare generatie; opschalen van
   parameters voordat dit werkt heeft geen aangetoonde waarde. Ook een correcte
   formule garandeert geen correcte structuur.

4. Voorwaarts fragmentatiemodel + inverse score + residuele rangschikking

   Laat een eigen, qua herkomst gecontroleerd forwardmodel de beste kandidaten
   bij de beschikbare energie/adduct voorspellen. Gebruik piekovereenkomst,
   onverklaarde intense pieken en onzekerheid als kenmerken; afwezigheid van
   zwakke pieken is geen hard veto. Bij onvoldoende ondersteunde chemie blijft
   het kenmerk gemaskeerd, geen verzonnen nulscore.

   Leer op out-of-fold productiepanelen wanneer forwardbewijs iets toevoegt
   aan inverse retrieval, fingerprints en BIO5. Een residuele correctie op de
   bestaande rangschikker beperkt onnodige wijzigingen, maar garandeert geen
   verbetering. Hooguit drie lokale correctieronden bij de generator vergelijken
   met evenveel extra onafhankelijke monsters en willekeurige toegestane edits.
   Alle mislukte en dubbele voorstellen tellen mee in hetzelfde budget.

5. Onzekerheid + rekenbudget

   Begin de kwaliteitstoets met een vast budget per query. Pas daarna adaptieve
   compute onderzoeken met querybeschikbare kenmerken: formule-entropie,
   meningsverschil tussen modellen, precursor/adduct-onzekerheid en spectrale
   informatierijkdom. Ware nieuwheidsklasse en doelidentiteit zijn nooit inputs.
   Meet nieuwe correct gevonden identiteiten per GPU-minuut naast totale MRR.

Nieuwe literatuur: bruikbaar mechanisme, strenge overdrachtsgrens
---------------------------------------------------------------

MS-GPT v2 van 29 oktober beschrijft formule- en fingerprintgeconditioneerde
generatie met een gekalibreerde band van fingerprintvragen, plus LoRA voor de
mismatch tussen berekende en voorspelde fingerprints. De actuele paper noemt
MassSpecGym top1/top10 10,2/13,2 procent. De oude zoekindex noemt 23,9/28,7;
die oude cijfers worden niet gebruikt. Bekende formule en een andere benchmark
maken dit geen CASMI-scorevoorspelling. Te toetsen mechanisme: meerdere
posteriorhypothesen versus één fingerprint bij gelijke compute.
https://arxiv.org/abs/2607.23607v2
https://github.com/VIKI623/MS-GPT

DiffMS gebruikt een door atoomsamenstelling begrensde graafdiffusiedecoder en
voortraining op fingerprint-structuurparen. Dat motiveert de verbinding met onze
eigen fase-3-graafroute. Ook dit werk veronderstelt een bekende formule; onze
primaire proef moet formule-inferentiefouten blijven meetellen.
https://proceedings.mlr.press/v267/bohde25a.html

GLACIER v2 modelleert fragmentvoorspelling als één gezamenlijke detectiestap.
De paper rapporteert 70,0 procent top1-retrieval op MassSpecGym. Retrieval uit
een aangeboden pool is een andere taak dan volledige onbekende structuur-
generatie en een andere metric dan de CASMI-score; 70 procent is geen argument
dat wij direct boven 0,57 komen.
https://arxiv.org/abs/2606.29161v2

De primaire FRIGID-repository meldt vervangen MIST-encoders: eerder werden
synthetische trainingsmoleculen geselecteerd op formulegelijkenis met testdoelen.
De nieuwe resultaten vervangen de oude. Onze uitsluitingen moeten daarom ook
molecule-only pretraining, synthetische spectra en de selectie van hun bron-
structuren omvatten. Een testmolecuul alleen uit labels verwijderen is te zwak.
https://github.com/coleygroup/FRIGID

Volgende toetsen en beslissingen
--------------------------------

F0, capaciteit: de nieuwe Kaggle-CPU-proef meet het plafond van de bevroren
V26e-top60 per klasse en MSG-blootstelling. Perfect herordenen is een oracle,
geen inzetbaar model. Het resultaat wordt afzonderlijk vastgelegd in
reports/fusion_capacity_20261202/capacity_audit.json. Dit is een lokale
pooldiagnose; geen plafond voor V33a of de verborgen competitiepopulatie.

Uitslag F0: Kaggle v1 COMPLETE, 600/600 groepen en 300 identiteiten, alle
inputhashes gelijk. Klasse3/non-MSG (108 identiteiten) bevat de waarheid in
70/108 top60-pools (64,81 procent); 38 ontbreken. De bestaande MRR@25 is
0,23151 en Recall@25 57,41 procent: acht aanwezige waarheden vallen buiten de
eerste25. Perfect vrij herordenen geeft als diagnostisch plafond 0,64815;
zelfs met behoud van formule-slots is het plafond 0,64352. Het verschil tussen
huidige rangschikking en het vrij-rangschikkenplafond is 0,41664 binnen dit
stratum. De fout zit dus zowel in ontbrekende kandidaten als in selectie van
al aanwezige structuren; alleen formulegroepen anders ordenen is niet de
voornaamste onbenutte ruimte. De conditionele MRR bij aanwezigheid is circa
0,3572. Dit weerlegt de stelling dat een beperkte pool per definitie geen
ruimte richting0,57 heeft, maar bewijst geen haalbare modelscore of officiële
overdracht. Geen van de 108 identiteiten is hiermee cataloguszwart bewezen.

Ter vergelijking binnen dezelfde cache: klasse2/non-MSG heeft poolrecall
83,33 procent en MRR0,50352; klasse3/all 76,33 procent en MRR0,36820.
Geen klasse1 gemeten, geen verborgen competitieverdeling geschat. Dit is
een andere referentie dan V39/V33a. De prioriteit wordt: betere spectrale
isomeerdiscriminatie naast formulebegrensde generatie, niet uitsluitend
nieuwe kandidaten produceren en evenmin uitsluitend scoregewichten tunen.

F1, volledige productiereferentie: bevries een nieuw identiteitsgescheiden
cohort en exact V33a-recept, inclusief modeltraining/alias-provenance, kandidaat-
unie, priors en rangschikker. Bewaar per-query waarheid aanwezig vóór selectie,
in top60 en in top25. Test ook precursor/adduct-fouten; geen truth-injection.
Als uitsluitingen niet aantoonbaar zijn, gebruik een apart geregistreerde,
fold-hertrainde referentie. Noem die niet exact dezelfde bevroren V33a.

F2, kandidaatcomplementariteit: vergelijk huidige pool, aanvullende retrieval,
generator en hun unie vóór en na ranking. Oracle-unie meet alleen beschikbare
ruimte; de echte ranker moet die benutten. Gebruik fase3-cohorten en controles
uit issue28, inclusief catalogue-masked en scaffold-disjoint, zonder nieuwe
bibliotheekcampagne.

F3, minimale 2x2-integratietoets: op dezelfde queries en vaste referentie:
(A) basis, (B) alleen nieuwe kandidaten, (C) alleen forward/ranker-correctie,
(D) beide. Rapporteer D-B-C+A met identiteitsbootstrap, foutoverlap, nieuwe
waarheden, verlies op bestaande goede queries en beide gewichtsensitiviteiten.
Eerst bevroren eenvoudige fusie, daarna geleerde fusie op uitsluitend OOF-
trainingsdata; bevestiging op nieuwe identiteiten. De finale is geen selectie
uit het voorbeeldtestbestand of uit herhaald bekeken DEV.

F4, runtime en release: identieke bron/chemische metric, exact-versie CPU/GPU-
pariteit waar van toepassing, 25 unieke identiteiten per query, alle verwachte
queries, nul degradatie en volledige walltime/geheugenmeting. Gebruik het
bestaande canonical releasepad met onafhankelijke review. Geen extra Kaggle-
inzending door deze onderzoeksnotitie.

Een bruikbaar rekenkader is S = R * A: R is gewogen poolrecall en A de onder
precies dezelfde queryweging gemeten gemiddelde reciprocal rank, conditioneel
op aanwezigheid. R=0,75 vraagt A=0,76 voor S=0,57; R=0,90 vraagt A=0,6333.
Dit zijn scenario's, geen gemeten waarden. Als het relevante poolplafond onder
0,57 ligt, kan alleen herordenen het doel niet halen. Ligt het erboven, dan
moet eerst worden gemeten welke rangfouten het doel blokkeren. Historische
92,33-procent-catalogusdekking uit een ander NP-cohort is daarvoor geen bewijs.

Status
------

Literatuur en bestaande kleine bewijsbestanden opnieuw gecontroleerd. De
Kaggle-CPU-capaciteitsproef is nieuw en afzonderlijk geregistreerd. Geen nieuw
model getraind, geen bevestigingscohort geopend, geen grote data lokaal geladen,
geen bestaande V39/V36-job overgenomen en geen nieuwe officiële score geclaimd.
De onderzoeksuitkomst vervangt geen release-goedkeuring.
