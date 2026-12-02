# De route naar de top van het klassement

## Waar de punten vandaan moeten komen

Met twee scores op het publieke klassement, 0,177 voor de productieversie en 0,263 voor V4, en met de metingen per klasse uit de toetsopzet, is een ruwe boekhouding van de wedstrijdscore mogelijk. Onder de aanname dat stoffen van klasse 3 in onze huidige catalogus niet te vinden zijn, komen de twee leaderboardpunten overeen met ongeveer een kwart van de test in klasse 1 en een vijfde in klasse 2. De resterende ruim vijftig procent valt in klasse 3.

Voor V4 levert dat de volgende verdeling op. Klasse 1, met een gemiddelde reciproke rang van ongeveer 0,74, draagt ruwweg 0,18 bij aan de score. Klasse 2, met ongeveer 0,40, draagt 0,08 bij. Klasse 3 draagt vrijwel niets bij. Samen is dat de gemeten 0,263.

De openbare notebooks scoren rond 0,49, en de gouden grens ligt rond 0,50. Zelfs met een perfecte score in klasse 1 en een sterke verbetering in klasse 2 komt een systeem dat in klasse 3 niets scoort niet boven ongeveer 0,35. De top van het klassement moet dus in klasse 3 een substantiële score halen. Dat betekent dat de juiste structuur voor een groot deel van die moleculen wel in de kandidatenlijst van de sterkste teams staat, en dat zij die structuur ook redelijk hoog weten te plaatsen.

Deze redenering verschuift de vraag. Het gaat niet primair om een beter model voor de moleculen die we al vinden, maar om het vinden van moleculen die we nu helemaal missen, en om het juist ordenen van de kandidaten die daarbij binnenkomen.

## Wat de sterkste openbare pijplijn anders doet

De openbare notebooks die rond 0,49 scoren, zijn omhulsels rond een bevroren basispijplijn die op 0,465 scoorde. Die basispijplijn is als gecodeerd notebook in de openbare versies opgenomen en kon voor deze analyse worden ontleed. Zij combineert vier onderdelen die in dit project ontbraken.

**Een documentatieprior.** Voor elke kandidaat wordt een maat berekend voor hoe goed de stof in PubChem is gedocumenteerd: de logaritme van één plus het aantal substantierecords, plus de logaritme van één plus het aantal gekoppelde PubMed-artikelen. Die maat wordt met een gewicht van 0,15 opgeteld bij een gestandaardiseerde spectrale score. De achterliggende waarneming is opvallend. Onder alle PubChem-structuren binnen 10 ppm van de juiste massa is de juiste structuur bij 66 procent van de natuurproducten uit het panel de best gedocumenteerde. Bij andere trainingsmoleculen is dat slechts 2 procent. De testmoleculen komen uit biologische extracten, en natuurproducten in extracten zijn vaak bekende, veel bestudeerde stoffen.

**Een PubChem-kanaal.** Naast de kandidaten uit de trainingsset en COCONUT doorzoekt de pijplijn een PubChem-laag van ruim 105 miljoen structuren op massa, en ordent de structuren met de juiste formule op een combinatie van vingerafdrukovereenkomst en documentatieprior. Een sterk kandidaat uit dit kanaal kan onder strikte voorwaarden naar de eerste plaats worden verplaatst. Dit is de route waarlangs stoffen buiten onze catalogus kunnen worden gevonden.

**Een vingerafdruknetwerk op alle data.** De openbare FPNet is op de volledige trainingsset getraind. Een foldveilige versie, getraind zonder de toetsidentiteiten, haalt op haar eigen validatie vrijwel dezelfde isomeer-MRR als de productieversie (0,530 tegen 0,520 voor het perceptron), maar dat zegt niets over structuuren die het netwerk wél heeft gezien. Een exacte top-1-vergelijking van geziene tegen ongeziene structuren is niet in de projectartefacten vastgelegd. De blootstellingsinventaris uit hoofdstuk 42 — slechts 253 van 22.794 kandidaat-natuurproducten expliciet buiten de oorspronkelijke training — illustreert waarom een score op geziene moleculen weinig zegt. *(Correctie 21-11: eerder stonden hier 97/68/33 procent; die getallen waren tot geen enkel artefact herleidbaar en de twee hoofdstukken noemden verschillende companion-getallen. Zie docs/BETWISTING_MONOGRAFIE_ZCODE_2026-11-21.md, punt A1.)*

**Voorwaartse simulatie.** De voorspelde spectra van de beste kandidaten, met ICEBERG en GLACIER, worden vergeleken met het gemeten spectrum om de bovenste plaatsen te herschikken.

## De afweging tussen overnemen en zelf bouwen

> **Status 21-11 (eigenaarsbesluit, zero-trust):** de onderstaande route — openbare pijplijnonderdelen (ICEBERG/GLACIER, foldveilige openbare netwerken, fusie met de publieke 0,496-lijn) overnemen of fuseren — is op 21-11 door de eigenaar **teruggetrokken voor inzendingen** ("beschouw het als grote boobytrap totdat elk detail verklaard is en herengineerd"); de fusiekernel is verwijderd en niets is ingediend. De officiële route is uitsluitend eigen inputs (zie docs/ASSET_PROVENANCE.md). De tekst hieronder blijft staan als beschrijving van de overweging van vóór dat besluit en als leermateriaal; de opvolger is een fusie van eigen motoren, die nog niet is getoetst. *(Correctie 21-11, zie docs/BETWISTING_MONOGRAFIE_ZCODE_2026-11-21.md, punt B4. Status 23-11, eigenaar 14:00 UTC: de fusieroute staat buiten beschouwing tot de laatste dag (14-12), alleen als dan GPU-capaciteit overblijft; zie ook hoofdstukken 45, 54, 55 en 58.)*

Er zijn twee manieren om deze onderdelen te benutten. De eerste is de openbare pijplijn integraal overnemen en daarop verder bouwen. Veel teams doen dat: honderden teams staan op precies dezelfde publieke score van 0,492. De tweede is de onderdelen afzonderlijk in het eigen systeem opnemen en elk ervan toetsen.

Voor de tweede route pleiten drie argumenten. Het eerste is methodologisch. De openbare lijn is grotendeels op het publieke klassement geoptimaliseerd, dat slechts ongeveer 130 moleculen bevat. Een forumbijdrage documenteerde dat geen van de latere toevoegingen met kruisvalidatie was bevestigd. Bij de overgang naar het private klassement, met de overige moleculen, kan een deel van die winst verdwijnen. Een team dat elk onderdeel op een toetsopzet heeft getoetst, die zelf door het klassement is bevestigd, heeft daar een voordeel.

Het tweede argument is inhoudelijk. Het eigen systeem heeft inmiddels een onderdeel dat de openbare lijn niet in deze vorm heeft: een gemeten, klassenafhankelijke behandeling van directe bibliotheektreffers, met een bibliotheek van ruim een miljoen spectra. Of de openbare lijn klasse 1 even goed behandelt, is niet bekend. Twee systemen met verschillende sterktes kunnen samen meer opleveren dan elk afzonderlijk.

Het derde argument is wetenschappelijk. Deze monografie wil kunnen uitleggen waarom elk onderdeel werkt. Een overgenomen pijplijn met tientallen handmatig afgestelde regels laat zich moeilijk zo verantwoorden.

De keuze is daarom de onderdelen van de openbare lijn één voor één op te nemen, te beginnen met de onderdelen waarvan de verwachte winst het grootst en de toetsing het eenvoudigst is.

## De volgorde van de stappen

**Stap één: de documentatieprior.** Dit is de goedkoopste toevoeging, omdat de prior voor de bestaande kandidatencatalogus al als openbare tabel beschikbaar is. V5 is daarom gedefinieerd als V4 met de prior toegevoegd: een gestandaardiseerde fusiescore plus 0,15 maal de prior, met de regel voor sterke bibliotheektreffers ongewijzigd bovenaan. De toetsopzet kan deze stap niet beoordelen, omdat haar moleculen uit bibliotheken komen en daardoor juist goed gedocumenteerd zijn. Een prior die met bekendheid samenhangt, zou er onterecht sterk uitzien. Het oordeel komt daarom van het klassement. Vóór de inzending is een verwachtingsvenster van 0,243 tot 0,383 vastgelegd.

**Stap twee: de klassengemengde rangschikker met vingerafdrukkenmerken.** Dit is de stap die de toetsopzet wel kan beoordelen, omdat zij de ordening binnen een gegeven kandidatenlijst betreft. Een rangschikker die op alle drie de klassen is getraind, kan leren wanneer een sterke bibliotheektreffer de juiste identiteit is en wanneer een isomeer met een gelijkend spectrum. De vaste regel van V4 kan dat onderscheid niet maken: in de toetsopzet kost de bibliotheekoverride in klasse 2 op paneel S1 0,080 en op paneel S2 0,17 aan reciproke rang, tegenover een klasse-1-winst van ongeveer +0,30 tot +0,38. *(Correctie 21-11: de eerder genoemde symmetrie "0,17 verlies in klasse 2 en 3, 0,17 winst in klasse 1" klopte niet met de AUDIT; de 0,17 gold alleen voor S2-klasse-2 en de klasse-1-winst is aanzienlijk groter. Zie docs/BETWISTING_MONOGRAFIE_ZCODE_2026-11-21.md, punt A2.)*

**Stap drie: het PubChem-kanaal.** Voor moleculen zonder sterke bibliotheektreffer worden kandidaten uit de PubChem-laag gehaald, binnen 5 ppm, geordend op de vingerafdrukovereenkomst van het eigen netwerk plus de documentatieprior. De beste van deze kandidaten doorlopen dezelfde kenmerkberekening en rangschikker als de overige kandidaten. Dit is de stap die klasse 3 bereikbaar moet maken.

**Stap vier: verfijning bovenaan.** Voorwaartse simulatie van de beste twintig kandidaten, en het combineren van het eigen vingerafdruknetwerk met de foldveilige openbare netwerken.

Elke stap krijgt dezelfde behandeling: een vooraf vastgelegde verwachting, een meting op de toetsopzet waar die zinvol is, en een inzending als de verwachting dat rechtvaardigt. Zo wordt de afstand tot de top niet door gokken overbrugd, maar door een reeks gecontroleerde stappen, elk met een meetbare bijdrage.

## De gemeten ontwikkeling van V5 tot de actuele kandidaat

De documentatieprior was de eerste gemeten stap: V5 en V5b scoorden beide 0,284 tegenover 0,263 voor V4. Dat is een waargenomen totaalverschil van +0,021 publieke MRR. De gelijke afgeronde score levert geen aantoonbaar extra voordeel van de twee V5b-vlaggen; zij bewijst niet dat iedere voorspelling identiek bleef. Deze cijfers beschrijven samengestelde versies op het openbare beoordelingsdeel, geen geïsoleerde causale bijdrage van iedere interne stap.

<!-- VERSION_FACTS:START official_ladder -->
Peildatum officiële scores: 2026-12-02 20:49 UTC (geauthenticeerde Kaggle-uitlezing). De tabel bevat publieke MRR@25, één rij per versie (de laatst gescoorde inzending); ontwikkelproxies en verwachtingen staan er niet tussen. Beste officiële score: 0,385. Versieregel sinds 2 december: V$N$ mikt op een score van minstens $N/100$; het volgende nummer pas na een gescoorde V$N$-inzending die dat haalt (hoofdstuk 128).

| Versie | Configuratie | Publieke MRR@25 | Bewijs |
|---|---|---:|---|
| Productie | Productie | 0,177 | Kaggle-ref 58510393 |
| V4 | Bibliotheek + override | 0,263 | Kaggle-ref 58563078 |
| V5 | Documentatieprior | 0,284 | Kaggle-ref 58657715 |
| V5b | Prior + twee vlaggen | 0,284 | Kaggle-ref 58657719 |
| V6 | R+fp + V4-poort | 0,298 | Kaggle-ref 58687075 |
| V7 | R+fp zonder poort | 0,303 | Kaggle-ref 58687119 |
| V8 | R+fp + poort + eigen prior | 0,294 | Kaggle-ref 58691314 |
| V9 | R+fp + eigen prior | 0,313 | Kaggle-ref 58699932 |
| V10 | Eenstaps uitbreiding + ouderprior | 0,334 | Kaggle-ref 58714147 |
| V11 | Harde uitbreidingspoort | 0,328 | Kaggle-ref 58726472 |
| V12 | Eigen PubChem-kanaal | 0,341 | Kaggle-ref 58734466 |
| V13 | Nulprior voor uitbreiding | 0,335 | Kaggle-ref 58745805 |
| V14 | H1-PCP300: priorbewust prefilter (300) | 0,344 | Kaggle-ref 58794398 |
| V15 | H1-PCP150: priorbewust prefilter (150) | 0,343 | Kaggle-ref 58795195 |
| V16 | H2b_ens_all3 + PCP300 | 0,349 | Kaggle-ref 58801148 |
| V17 | H2b_ens_all3 + H1b LLR/NP-Likeness | 0,347 | Kaggle-ref 58801152 |
| V22 | H2eSpec PCP300 M1 only | 0,353 | Kaggle-ref 58853406 |
| V23a | H2eSpec PCP300 M1 w28 | 0,354 | Kaggle-ref 58933050 |
| V23b | E5SpecR4 PCP300 M1 w28 PROBE | 0,359 | Kaggle-ref 58933124 |
| V23c | H2eSpec FP4 PCP350p60 M1w28 PROBE | 0,352 | Kaggle-ref 58943421 |
| V24 | MegaStack T2x A3 FP4 | 0,351 | Kaggle-ref 58963527 |
| V24e | H2h E5 MegaStack PROBE | 0,355 | Kaggle-ref 58991499 |
| V24b | E5 MegaStack PROBE | 0,351 | Kaggle-ref 58991514 |
| V25c | V23b + E5SpecR4 PCP300 M1w28 FPNetV6 TFMLP Fix NoT2x | 0,371 | Kaggle-ref 59015815 |
| V26a | V25c + FPNetV6 TFMLP CSIBayesLogOdds50 NoT2x | 0,377 | Kaggle-ref 59019327 |
| V26c | S2a1 TriBlend FPNetV7 Node2 A5000 | 0,377 | Kaggle-ref 59030969 |
| V26e | V26a + CSIBayesLogOdds50 FPNetV7 Node2 A5000 | 0,381 | Kaggle-ref 59042373 |
| V27c | V26a + TestNetwork N1c L035 Lock1 v3 | 0,376 | Kaggle-ref 59065873 |
| V26g | V26e + X7Pad57Fusion N2000 | 0,372 | Kaggle-ref 59069202 |
| V27e | V26e + FPNetV7 TestNetwork N1c L035 Lock1 | 0,378 | Kaggle-ref 59071511 |
| V26f | V26e + Pad57 TriModal | 0,367 | Kaggle-ref 59107329 |
| V26i | V26e + LeverBundle NPX APRIOR MASS | 0,381 | Kaggle-ref 59120789 |
| V26d | S2a1 TriBlend FPNetV8 Node2 A5000 | 0,370 | Kaggle-ref 59125038 |
| V26k | LockGate V26fOnV26e | Nog geen score | Kaggle-ref 59150251 (in beoordeling) |
| V29 | V26e + FPNetLW2 OrderTransplant Probe | 0,372 | Kaggle-ref 59161279 |
| V27f | V26e + E5Refit F1aFast | 0,371 | Kaggle-ref 59168991 |
| V31 | V27g + A2 Recalibrated | 0,325 | Kaggle-ref 59179053 |
| V32c | V26e + Class2Fit | 0,344 | Kaggle-ref 59209792 |
| V34a | V33a + MNXref M6 | 0,379 | Kaggle-ref 59218818 |
| V33a | V26e + BIO5 M23 | **0,385** | Kaggle-ref 59219019 |
| V35a | V26e + ICEBERG GLACIER | 0,381 | Kaggle-ref 59227154 |
| V28b | V26e + X7CAS9 N2000 | 0,378 | Kaggle-ref 59232085 |
| V36e | V33a + ICEBERG | Nog geen score | Kaggle-ref 59265423 (in beoordeling) |
| V39a | V33a + IDF50 LogOdds50 FormulaBayes50 | Nog geen score | Kaggle-ref 59266448 (in beoordeling) |
| V39b | V33a + BayesAccumPool | Nog geen score | Kaggle-ref 59266468 (in beoordeling) |
| V39c | V33a + EmpBayes Epistemic IDF50 FB50 | Nog geen score | Kaggle-ref 59269170 (in beoordeling) |
<!-- VERSION_FACTS:END official_ladder -->

**Duiding bij de momentopname van 23 november 2026.** De reeks bevat ook regressies. V8 haalde 0,294 en bleef onder V7 met 0,009. Zonder de V4-poort kwam V9 op 0,313. V10 voegde kandidaatuitbreiding en een ouderprior toe en bereikte 0,334. De hardere uitbreidingspoort van V11 kostte tegenover V10 0,006. V12 met het eigen PubChem-kanaal staat op 0,341, de hoogste officiële score van deze momentopname. V13 met nulprior voor uitbreidingskandidaten haalde 0,335: +0,001 tegenover V10 en −0,006 tegenover V12. Verschillende ingrepen en referentieversies mogen niet als één gecontroleerde groeireeks worden geïnterpreteerd.

De vernieuwde ontwikkelmetingen maken bovendien duidelijk waarom de oude proxywaarden te optimistisch waren. In de novel-conditie kon de waarheidsrij eigen catalogusmetadata behouden. De gecorrigeerde HX-00-behandeling verwijdert die voordelen, houdt de klasseweging op 0,25/0,20/0,55 en registreert identiteit-/modelblootstelling. Het schone ontwikkelpaneel levert nog geen stressbevestiging. Hogere ontwikkelscores worden daarom niet rechtstreeks naar een voorspeld leaderboardgetal vertaald. *(Correctie 24-11: de gecorrigeerde behandeling verwijderde die voordelen niet helemaal. De kenmerken rk en fusion droegen nog de COCONUT-vlag van de waarheid. De herberekening in HX-00b verandert klasse 3 met hoogstens 0,003 en de H2b/H2c-delta's met hoogstens 0,002. De productierangschikker scoort in klasse 3 0,0508 → 0,0498 op T2u en 0,243 → 0,241 op H1-PCP300. De conclusies blijven staan, maar het blijven hergebruikte DEV-panelen zonder onafhankelijke bevestiging. Bron: AUDIT, "HX-00 result"; bus #282.)*

V14-H1-PCP300 (Kaggle-ref 58794398) en de zusterproef V15-H1-PCP150 (Kaggle-ref 58795195) onderzoeken een vast, priorbewust PubChem-prefilter: respectievelijk 300 en 150 kandidaten uit het volledige massavenster op z(fp) plus 0,3 maal de prior. De finale rangschikkingsprior blijft 0,15. De gecorrigeerde vergelijking van PCP300 met de PC150-ontwikkelbaseline gaf +0,01586 gewogen MRR-proxy; de vooraf gebruikte bootstrapondergrens was +0,00956. Deze cijfers zijn ontwikkeldiagnostiek. De officiële scores van V14 en V15 zijn nog in beoordeling (`PENDING`); een geslaagde ontwikkelgrens is geen reeds behaalde leaderboardwinst.

De negatieve proeven blijven eveneens onderdeel van de onderbouwing. De vaste LambdaRank/XE-NDCG-menging verloor op de conservatiefste ontwikkelproxy 0,02180 schoon en 0,01584 onder verstoring. R+fp gebruikte al drie LambdaRank-seeds. Meer modellen combineren bleek in die proef dus geen verbetering. De neurale student, de conditionele route en de historische LLM-vergelijking uit hoofdstukken 106–107 blijven afzonderlijke onderzoekslijnen totdat hun uitvoer en effectmetingen beschikbaar zijn.

![Figuur 47.1. Officiële publieke MRR@25 tot en met V13, uit het centrale versieregister. V14 en V15 zijn apart vermeld zonder balk of fictieve score zolang hun beoordeling loopt. De figuur bevat geen goudgrens of ontwikkelproxies.](figuren/fig01_klassement_ladder.png)

## Een tussenstap: twee systemen samenvoegen

De stappen hierboven bouwen het eigen systeem onderdeel voor onderdeel uit. Dat kost tijd, en de wedstrijd heeft een einddatum. Daarom is parallel een tweede route voorbereid: het beste openbare notebook en het eigen systeem samen laten draaien en hun antwoordlijsten volgens een vooraf vastgelegde regel samenvoegen.

**Waarom samenvoegen kan helpen.** De openbare pijplijn en het eigen systeem zijn op verschillende sterktes gebouwd. De openbare lijn heeft een PubChem-kanaal, een documentatieprior, voorwaartse simulatie en vele lagen herschikking. Zij vindt dus stoffen die het eigen systeem nooit in zijn kandidatenlijst krijgt. Het eigen systeem heeft een bibliotheek van ruim een miljoen spectra en een gemeten regel voor directe bibliotheektreffers. Daarmee is het in klasse 1 sterk. Als de fouten van de twee systemen deels onafhankelijk zijn, is een samengevoegde lijst beter dan elk van beide.

**De regel.** Voor elke kandidaat wordt een score berekend uit de plaats in beide lijsten:

  score = 0,6 / (3 + rang in de openbare lijst) + 0,4 / (3 + rang in de eigen lijst).

Een kandidaat die in een van beide lijsten ontbreekt, krijgt voor die lijst nul. Dit heet gewogen reciproque-rangfusie. Het openbare systeem krijgt het grootste gewicht, omdat het op het klassement veel hoger scoort. De constante 3 zorgt ervoor dat het verschil tussen rang 1 en rang 2 telt, maar niet alles beslist. Er geldt één uitzondering. Is de eigen eerste kandidaat zelf een sterke directe bibliotheektreffer, met een overeenkomst van minstens 0,7 met een referentiespectrum, dan komt die kandidaat op plaats 1 en de openbare eerste kandidaat op plaats 2. Kandidaten worden samengevoegd op de officiële wedstrijdsleutel: de eerste veertien tekens van de InChIKey, na tautomeernormalisatie en zonder stereochemie.

Deze regel is vastgelegd voordat er één fusieresultaat bestond. Er is niets aan afgesteld op het klassement. De verwachting is ook vooraf vastgelegd: een publieke score tussen 0,476 en 0,530. De ondergrens laat toe dat de fusie iets kost. De bovengrens ligt boven de gouden grens.

**Het tijdsprobleem.** Het eerste ontwerp liet het eigen systeem na de openbare pijplijn draaien. Bij nadere lezing bleek dat ontwerp onbruikbaar. De openbare pijplijn begrenst haar eigen stappen op 8,2 tot 8,8 uur na de start van haar sessieklok. Binnen de limiet van negen uur blijft daarna geen tijd over. In de verborgen herberekening zou het eigen systeem dus altijd zijn overgeslagen, en de "fusie-inzending" zou ongemerkt gelijk zijn aan de openbare. Een uitvoeringstest op de zichtbare data had dat niet laten zien. Die test is kort, en de openbare pijplijn rekent dan maar op twaalf moleculen.

Het ontwerp is daarom omgedraaid. Het eigen systeem draait eerst, met een vaste begroting van veertig minuten. Daarna volgen de openbare cellen ongewijzigd. Er is één ingevoegde regel, die de sessieklok van de openbare pijplijn op het echte begin van de sessie zet. Zo tellen alle tijdsbewakingen van de openbare pijplijn de tijd van het eigen systeem mee, en houden haar eigen stappen op tijd op. Tot slot volgt de fusie, met een harde deadline. Lukt zij niet op tijd, of faalt zij om een andere reden, dan blijft het openbare antwoord ongewijzigd staan.

Dit voorbeeld laat iets algemeens zien over het hergebruik van andermans pijplijnen. Een notebook dat uit vele lagen van verschillende auteurs bestaat, heeft impliciete aannames, hier over de beschikbare tijd. Die aannames zijn niet zichtbaar in de korte proefrun, maar beslissen wel over het resultaat van de echte herberekening. Wie zo'n pijplijn opneemt, moet haar tijdsbewaking lezen, niet alleen haar uitvoer.

**De proefrun.** De herziene versie van het fusienotebook draaide in vijftig minuten op een T4. Alle vooraf vastgelegde controles slaagden.

- Het eigen systeem leverde voor alle 400 voorbeeldmoleculen een lijst. In de proefrun deden het volledig 24 moleculen, de rest kreeg de eenvoudige bibliotheekscore.
- De verschoven sessieklok was zichtbaar in de uitvoer.
- De fusie verwerkte alle moleculen in minder dan drie seconden.
- Bij 20 moleculen was de eigen eerste kandidaat een sterke bibliotheektreffer. In 10 daarvan verving die het openbare antwoord op plaats 1.

De proefrun liet ook een knelpunt zien. Het eigen systeem besteedde 975 van zijn 1.501 seconden aan het voorbereiden van kandidaten en fragmentberekeningen voor alle moleculen. Dat gebeurde vóórdat de begroting werd bewaakt, ook voor moleculen die daarna toch de eenvoudige route kregen. Bij een verborgen test die veel groter is dan de voorbeeldtest, zou die voorbereiding de tijdslimiet van het eigen systeem kunnen overschrijden. Daarom bereidt het systeem kandidaten nu pas voor wanneer een molecuul aan de beurt is, binnen de begroting. De eenvoudige route gebruikt bovendien de bibliotheekkern op de grafische processor. Omdat de berekening per molecuul gelijk blijft, moet de uitvoer zonder tijdsdruk byte voor byte gelijk zijn aan V5. Een proefrun op de centrale processor controleert dat.
