# Methodologische positionering: hoe deze aanpak zich verhoudt tot de gangbare methodiek

## De vraag

Een monografie die een wedstrijdresultaat wil verklaren, moet ook verantwoorden of de gekozen aanpak logisch is in het licht van wat elders gebruikelijk is. Dit hoofdstuk legt de aanpak van dit project naast drie referentiekaders:

- de analytisch-chemische praktijk van structuuridentificatie uit MS/MS-spectra;
- de recente benchmarkliteratuur voor machinaal leren op massaspectra;
- de algemene methodologie van machinaal leren voor validatie, onzekerheid en modelkeuze.

Per onderdeel wordt vastgesteld waar de aanpak aansluit, waar zij sterker is en waar zij tekortschiet. Elk tekort krijgt een concrete aanbeveling.

## 1. De getrapte opbouw volgt de chemische praktijk

In de analytische chemie is het gebruikelijk een identificatie in betrouwbaarheidsniveaus uit te drukken. De schaal van Schymanski en collega's (2014) onderscheidt vijf niveaus:

- niveau 1: bevestigd met een referentiestandaard;
- niveau 2a: waarschijnlijke structuur via een overeenkomend bibliotheekspectrum;
- niveau 3: voorlopige kandidaat, bijvoorbeeld uit een in-silicomethode;
- niveau 4: alleen een eenduidige formule;
- niveau 5: alleen een exacte massa.

Softwarepakketten als SIRIUS volgen dezelfde trap. Eerst komt een spectrale bibliotheekzoektocht, dan een vingerafdrukvoorspelling met structuurzoektocht in een database (CSI:FingerID), en voor stoffen die nergens staan methoden die nieuwe structuren voorstellen.

De drie klassen van dit project passen daar direct op.

| Klasse | Situatie in de test | Analytisch niveau | Onderdeel in dit project |
|---|---|---|---|
| 1 | Een openbaar spectrum van de juiste stof bestaat | Niveau 2a | Bibliotheek van 1,02 miljoen spectra, regel of rangschikker voor sterke treffers |
| 2 | Geen spectrum, wel een databasestructuur | Niveau 3 | Kandidaten uit de catalogus, vingerafdruknetwerk, fragmentverklaring, geleerde rangschikker |
| 3 | Nieuwe of moeilijke stof | Niveau 3 tot 4 | Nog nauwelijks gedekt; de kandidatenbron is het knelpunt |

De cascade die in dit project wordt getoetst, eerst een router voor klasse 1, dan een router voor dekking en dan rangschikkers per niveau, is dus geen ad-hocvinding. Zij is de machinaal-lerende vorm van een werkwijze die de analytische chemie al jaren hanteert.

**Aanbeveling.** Rapporteer de resultaten ook per analytisch niveau. Gebruik de kalibratie van de klasse-router om per antwoord een niveau toe te kennen. Daarmee wordt het systeem leesbaar voor chemici, en niet alleen voor de wedstrijd.

## 2. Wat de gangbare methoden anders doen

**Formule eerst.** SIRIUS bepaalt eerst de molecuulformule, uit fragmentatiebomen en isotooppatronen, en zoekt pas daarna structuren met die formule. Dit project selecteert kandidaten op neutrale massa binnen een venster. Dat is een zwakkere filter: kandidaten met een andere formule maar een bijna gelijke massa blijven in de lijst.

Een expliciete formulestap is in de literatuur een van de sterkste filters. Die is vooral belangrijk voor uitbreiding met grote databases als PubChem, waar het aantal kandidaten per massa explodeert. Het negatieve resultaat van de naïeve catalogusvereniging (hoofdstuk 49) past in dit beeld: meer kandidaten zonder scherpere filter kostten 0,07 MRR.

**Aanbeveling, met een correctie.** In deze wedstrijd heeft ongeveer 98 procent van de verkeerde winnaars dezelfde formule als de juiste stof. Een formulestap verbetert de ordening daarom nauwelijks: het werkelijke probleem is het onderscheid tussen isomeren. Wel waardevol is een formulestap als begrenzing bij uitbreiding met PubChem, waar het aantal kandidaten per massa explodeert, en als bescherming tegen een verkeerd toegekend adduct binnen het massavenster. Een formuleniveau hoort dus in de kandidatengeneratie, niet in de rangschikking.

**Retrieval via gezamenlijke inbedding.** Recente methoden zetten spectra en moleculen in dezelfde vectorruimte en zoeken op afstand. Voorbeelden zijn MIST, contrastieve modellen en de zelf-gesuperviseerde DreaMS-transformer, die op miljoenen ongeannoteerde spectra is voorgetraind. Dit project gebruikt een vingerafdruknetwerk, het CSI:FingerID-paradigma, en een geleerde rangschikker over handgemaakte en geleerde kenmerken. Dat is een beproefde, verklaarbare route.

De literatuur laat echter zien dat zelf-gesuperviseerde voortraining vooral helpt bij nieuwe chemie, dus in klasse 2 en 3. Codex' plan voorziet in een toets met één externe representatie (dag 7). Methodologisch is dat de juiste volgorde: eerst de verklaarbare basis meten, dan één representatie tegelijk toevoegen.

**Voorwaartse simulatie.** ICEBERG, CFM-ID en vergelijkbare modellen voorspellen het spectrum van een kandidaat en vergelijken dat met de meting. De fragmentkenmerken van dit project zijn een combinatorische benadering in de geest van MetFrag. *(Correctie 21-11: de eerder genoemde "winst van ongeveer 0,003 die openbare teams melden" berustte op één forumpost van één team over een GLACIER-*rerank* — geen voorwaartse simulatie en geen reproduceerbare bron; zie docs/BETWISTING_MONOGRAFIE_ZCODE_2026-11-21.md, punt A3.)* Gezien de kosten is een lage prioriteit verdedigbaar, maar op grond van de eigen toetsen, niet van forumposts.

**Analoge zoektocht met een geleerde herschikker.** MS2Query combineert een analoge zoektocht in een spectrale bibliotheek met een random forest dat beslist hoe betrouwbaar een treffer is. Dat ligt dicht bij de combinatie van de kenmerken `analog`, `dmax`, `dmargin` en de rangschikker in dit project. De aanpak sluit hier dus aan bij een gepubliceerde, gevalideerde methode.

## 3. Validatie: sterker dan de wedstrijdpraktijk, zwakker dan de benchmarkpraktijk

**Sterker dan gebruikelijk in wedstrijden.** In Kaggle-wedstrijden wordt vaak geselecteerd op het publieke klassement. Dit project koos een andere route:

- een klassengesimuleerde toetsopzet;
- vooraf vastgelegde selectieregels en verwachtingsvensters;
- een holdout die één keer wordt geopend;
- vangrails die domeinvreemde panelen van productiebeslissingen uitsluiten.

Twee voorspellingen van de toetsopzet zijn vooraf vastgelegd en daarna door het klassement bevestigd. Een vertaling die later is gekozen, reproduceert twee klassementspunten op een vers protocol. Zo'n prospectieve kalibratie komt in de literatuur zelden voor.

**Zwakker dan de huidige benchmarkpraktijk: de splitsing.** MassSpecGym splitst trainings- en toetsdata op structurele afstand, met een drempel op de maximale gemeenschappelijke deelstructuur (MCES). Zo kan een model een toetsstof niet herkennen aan een naaste verwant. Dit project splitst op identiteit: geen toetsstof zit in de training, maar wel haar naaste analogen. Dat geeft een optimistische schatting, vooral voor een vingerafdruknetwerk.

**Aanbeveling.** Voer de skeletsplitsing van Codex door, of een MCES-drempel, voor het verse bevestigingspaneel. Rapporteer het verschil tussen de splitsing op identiteit en die op structuur als maat voor hoeveel van de winst op herkenning van analogen berust.

**Adaptieve data-analyse.** Het ontwikkeldeel van het natuurproductprotocol is voor zes of meer analyses gebruikt. Elke analyse is afzonderlijk correct, maar de reeks keuzes op dezelfde data vergroot de kans op een toevallige winnaar. De statistische literatuur heeft hier specifieke methoden voor. De *reusable holdout* van Dwork en collega's (2015) laat een holdout herhaald bevragen met een ingebouwde ruisdrempel, zodat de bevragingen niet stilzwijgend de selectie sturen. Een eenvoudiger alternatief is de werkwijze die dit project nu volgt:

- een grootboek van verbruikte panelen;
- een correctie voor meervoudig toetsen (Holm);
- bevestiging op een vers paneel.

**Aanbeveling.** Bouw het grootboek in de code, zoals de vangrail, in plaats van alleen in de documentatie. Gebruik een minimale detecteerbare winst als drempel: ongeveer 0,011 bij 300 identiteiten.

## 4. Onzekerheid: van vensters naar gegarandeerde banden

Dit project geeft vóór elke inzending een verwachtingsvenster en schat sinds kort per antwoord de kans dat de eerste kandidaat juist is. Daarmee sluit het aan bij COSMIC, de betrouwbaarheidsscore die bij CSI:FingerID wordt gebruikt om per annotatie een kans op juistheid te geven en zo een foutfractie te beheersen.

Er is een sterkere, verdelingsvrije methode beschikbaar: *conformal prediction*. Uit een kalibratieset volgt een drempel waarmee voor elk nieuw molecuul een kandidatenverzameling wordt gevormd die met een vooraf gekozen waarschijnlijkheid, bijvoorbeeld 90 procent, de juiste structuur bevat. Daarvoor is alleen uitwisselbaarheid van kalibratie- en testdata nodig. De grootte van die verzameling is zelf een informatieve bandbreedte. Eén kandidaat betekent een zeker antwoord. Twintig kandidaten betekenen een onzeker antwoord, en precies daar kan de fusie meer gewicht aan de openbare pijplijn geven.

**Aanbeveling.** Voeg conforme kandidatenverzamelingen toe aan de antwoordbanden. Gebruik de grootte ervan als routeringskenmerk in de cascade en als gewicht in de fusie, in plaats van de vaste gewichten 0,6 en 0,4.

## 5. Modelkeuze en architectuurzoektocht

De vingerafdruknetwerken zijn tot nu toe met de hand ontworpen: een perceptron van twee lagen en een transformer van vier lagen, met vaste breedtes. Dat is verdedigbaar als startpunt, maar niet als eindpunt. De literatuur over automatische architectuurzoektocht (*neural architecture search*) geeft drie lessen.

1. **Willekeurig zoeken met vroege stop is een sterke basislijn.** Li en Talwalkar (2019) lieten zien dat willekeurig zoeken, gecombineerd met het vroeg afbreken van slechte kandidaten, de meeste geavanceerde zoekmethoden evenaart. Hyperband en ASHA zijn de standaardvormen van dat afbreken: veel configuraties kort trainen en alleen de beste langer.
2. **Methoden met gedeelde gewichten, zoals DARTS, zijn instabiel** en vragen veel afstemming. Bij een beperkte rekenbegroting zijn ze minder geschikt.
3. **De score van de gekozen architectuur is optimistisch,** omdat zij de beste van vele is. Een eerlijke schatting vraagt een aparte toetsset die de zoektocht nooit heeft gezien, of geneste kruisvalidatie.

De zoektocht die nu in `fpnet_train.py` is ingebouwd, volgt deze drie lessen.

- **Zoekruimte perceptron:** breedte 1.024 tot 3.072, één tot vier lagen, uitval en leersnelheid.
- **Zoekruimte transformer:** breedte 128 tot 384, twee tot zes lagen, vier of acht aandachtskoppen, het aantal frequenties van de massacodering, uitval en leersnelheid.
- **Procedure:** willekeurig gekozen configuraties worden in rondes getraind, met *successive halving*. Elke ronde krijgt drie keer zoveel tijdperken en data, en houdt het beste derde over.
- **Eerlijke score:** de selectie gebruikt alleen de ene helft van de isomeerspectra in de validatie. De gekozen architectuur wordt daarna volledig getraind en op de andere helft gerapporteerd.
- **Log:** elke proef wordt met configuratie, ronde, score en rekentijd vastgelegd. Zo is het aantal geprobeerde varianten achteraf controleerbaar.
- **Bestaande modellen:** de standaardwaarden geven exact de huidige architecturen. Bestaande gewichten laden daarom ongewijzigd, en het notebook leest een gevonden architectuur uit het configuratiebestand.

Dezelfde zoektocht is het logische gereedschap voor de volgende stap, het neurale netwerk dat de cascade nabootst. Daarin is per niveau een kop te leren, met aandacht tussen de kandidaten en terugkoppeling tussen router en scores. Het aantal lagen, de breedte van de lijsttransformer en het aantal terugkoppelrondes zijn dan dimensies van de zoekruimte, en de cascade met beslisbomen is de basislijn die het netwerk moet verslaan.

## 6. Ensembles en fusie

Het samenvoegen van ranglijsten met reciproque-rangfusie (Cormack en collega's, 2009) is een standaardmethode uit de information retrieval. Zij is robuust, omdat zij alleen rangen gebruikt en geen gekalibreerde scores vraagt. Het middelen van meerdere paden na standaardisatie binnen de lijst is een eenvoudige vorm van *stacking* zonder geleerde gewichten. Dat is verstandig zolang er weinig onafhankelijke validatiedata is om gewichten op te leren.

Methodologisch is het belangrijkste punt hier dat de gewichten vooraf zijn vastgelegd en niet op het klassement zijn afgesteld. Zodra een vers paneel beschikbaar is, kunnen gewichten per molecuul uit de antwoordbanden komen. Een geleerde combinatie op ontwikkeldata is dan een volgende stap, met dezelfde scheiding tussen ontwikkelen en bevestigen.

## Samenvatting

| Onderdeel | Oordeel | Belangrijkste aanbeveling |
|---|---|---|
| Getrapte klassenopbouw | Sluit aan bij de chemische praktijk (Schymanski-niveaus, SIRIUS) | Resultaten ook per analytisch niveau rapporteren |
| Kandidaatselectie | Massavenster in plaats van formule-eerst; voor de ordening weinig verschil, in de oorspronkelijke foutanalyse deelde circa 98% van de verkeerde winnaars de formule. Hoofdstuk 124 toetst die verhouding opnieuw per klasse op de V26e-panelen | Formulestap als begrenzing bij PubChem-uitbreiding |
| Representatie | Beproefd en verklaarbaar, nog zonder zelf-gesuperviseerde voortraining | Eén externe representatie toetsen, apart |
| Validatie | Sterker dan de wedstrijdpraktijk, splitsing zwakker dan MassSpecGym | Splitsing op skelet of MCES voor het verse paneel |
| Herhaald gebruik van het ontwikkeldeel | Gemitigeerd, niet opgelost | Grootboek in de code, Holm, vers paneel |
| Onzekerheid | Vensters en kansen per antwoord | Conforme kandidatenverzamelingen, grootte als fusiegewicht |
| Architectuurkeuze | Was handmatig, nu automatisch | Willekeurig zoeken met successive halving, eerlijk gerapporteerd; daarna het cascadenetwerk |
| Fusie | Standaard en robuust | Gewichten per molecuul uit banden, pas na een vers paneel |

De aanpak is in de kern logisch en op enkele punten strenger dan gebruikelijk. De zwaktes liggen niet in het ontwerp van de validatie, maar in twee inhoudelijke stappen die de analytische chemie al wel zet: een expliciete formulebepaling en het systematisch vergroten van de kandidatenbron voor nieuwe stoffen.
