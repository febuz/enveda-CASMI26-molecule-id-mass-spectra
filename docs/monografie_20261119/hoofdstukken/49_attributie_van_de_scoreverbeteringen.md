# Attributie: wat de score omhoog bracht, gemeten

## Doel en meetkader

Dit hoofdstuk beantwoordt één vraag zo precies als de metingen toelaten: welk onderdeel van het systeem heeft hoeveel bijgedragen aan de verbetering, en wat kostte het? Elke bewering hieronder rust op een meting die in dit project is gedaan. Schattingen en vertalingen zijn als zodanig gemarkeerd.

Vier maten worden gebruikt.

- **MRR@25**, de gemiddelde reciproque rang van de juiste structuur in de lijst van 25. Dit is de wedstrijdmaat. Een juiste structuur op plaats 1 telt 1, op plaats 2 een half, op plaats 5 een vijfde, en buiten de lijst nul.
- **Accuratie**, gemeten als top-1: het aandeel moleculen waarvoor de juiste structuur bovenaan staat. Waar beschikbaar komen top-5 en top-25 erbij. Top-25 is gelijk aan de dekking van de lijst.
- **RMSE**, de wortel uit de gemiddelde gekwadrateerde fout. Die is alleen zinvol waar een model kansen of continue waarden voorspelt. In dit project is dat het vingerafdruknetwerk, dat per bit van een moleculaire vingerafdruk een kans voorspelt. Rangschikkingsregels geven geen kansen. Voor hen bestaat geen betekenisvolle RMSE, en die wordt dan ook niet gerapporteerd.
- **Robuustheid**, gemeten door elke toets twee keer te doen: op schone spectra en op verstoorde spectra. Bij verstoring vallen pieken weg, wordt ruis toegevoegd en verschuiven de intensiteiten. De maat is het verschil tussen verstoord en schoon, en de retentie: de verstoorde score als percentage van de schone.

### Vijf niveaus van bewijs

Niet elke meting weegt even zwaar. De metingen in dit hoofdstuk komen van vijf niveaus.

| Niveau | Bron | Wat het bewijst | Beperking |
|---|---|---|---|
| A | Officieel publiek klassement, drie punten | Effect op de verborgen test | Ongeveer 125 moleculen, ruis ±0,02 |
| B | Klassentoets versie 2 (S1 natuurproducten, S2 synthetisch), prospectief bevestigd | Effect per klasse, schoon en verstoord, met betrouwbaarheidsintervallen | Queries uit bibliotheken, deels andere chemie (S2) |
| C | Klassentoets versie 3, alleen ontwikkeldeel | Rangschikkers en kenmerken | Domeinvreemd: niet gebruikt voor productiebeslissingen |
| D | Natuurproductprotocol versie 4, ontwikkeldeel | Effect op natuurproducten met de juiste chemie | Holdout nog niet geopend |
| E | Validatie van het vingerafdruknetwerk | RMSE, Brier, isomeer-MRR, precisie | Isomeren uit de trainingsdata, niet de wedstrijdkandidaten |

Betrouwbaarheidsintervallen zijn gepaarde bootstrapintervallen van 95 procent, berekend over identiteiten. "W/V" geeft het aantal identiteiten dat erop vooruitgaat tegenover het aantal dat achteruitgaat.

## De ladder op het klassement

| Versie | Wat veranderde | Publieke MRR@25 | Verschil | Relatief | Vooraf vastgelegd venster |
|---|---|---:|---:|---:|---|
| Productie | Uitgangspunt | 0,177 | – | – | – |
| V4 | Bibliotheek van 1,02 miljoen spectra en vertrouwen in sterke treffers (τ = 0,7) | 0,263 | +0,086 | +48,6% | 0,22–0,31, getroffen |
| V5 | V4 plus documentatieprior (0,15 × bekendheid in PubChem) | 0,284 | +0,021 | +8,0% | 0,243–0,383, getroffen |
| V5b | V5 plus twee vlaggen (bibliotheekdepositor, natuurproduct) | 0,284 | +0,000 | 0% | getroffen |
| **Totaal** | | | **+0,107** | **+60,5%** | |

Het publieke klassement telt ongeveer 125 moleculen. Een verschil van 0,001 komt dus overeen met 0,125 eenheid reciproque rang. De stap naar V4 is ongeveer elf eenheden. Dat is bijvoorbeeld elf moleculen die van "niet gevonden" naar plaats 1 gaan, of een groter aantal kleinere verschuivingen. De stap naar V5 is ongeveer 2,6 eenheden.

Twee eigenschappen van deze ladder maken de rest van het hoofdstuk mogelijk. Elke stap lag binnen een venster dat vóór de inzending was vastgelegd. En elke stap is als configuratie van de finale driver byte voor byte gereproduceerd: de driver levert exact dezelfde inzendingsbestanden als V4 en V5. Daardoor zijn de metingen op de toetsopzet en de scores op het klassement aan dezelfde code gekoppeld.

## Stap 1 ontleed: een grotere bibliotheek en vertrouwen in de treffer

V4 veranderde twee dingen tegelijk.

- De referentiebibliotheek ging van 120.000 spectra, één per identiteit, naar 1.024.092 spectra.
- Een sterke directe treffer, met overeenkomst 0,7 of hoger, gaat voortaan naar plaats 1 in plaats van te worden overstemd door de rangschikker.

De klassentoets van versie 2 mat alle vier de combinaties. Daarmee kan de bijdrage van elk onderdeel exact worden ontleed met Shapley-waarden. Een Shapley-waarde verdeelt de totale winst eerlijk over de onderdelen. Zij neemt het gemiddelde van wat een onderdeel toevoegt wanneer het als eerste en wanneer het als tweede wordt toegevoegd. Het deel dat alleen ontstaat als beide onderdelen samen aanwezig zijn, de interactie, wordt gelijk verdeeld.

### MRR@25, schoon

| Klasse (pool) | Productie | Alleen bibliotheek | Alleen vertrouwen | Beide (V4) | Shapley bibliotheek | Shapley vertrouwen | Interactie |
|---|---:|---:|---:|---:|---:|---:|---:|
| 1 (S1) | 0,394 | −0,059 | +0,129 | **+0,350** | +0,081 | **+0,269** | **+0,280** |
| 2 (S1) | 0,410 | +0,080 | −0,010 | +0,000 | +0,045 | −0,045 | −0,069 |
| 3 (S1) | 0,381 | +0,071 | −0,006 | +0,015 | +0,046 | −0,031 | −0,050 |
| 2 (S2) | 0,777 | +0,092 | −0,036 | −0,082 | +0,023 | −0,105 | −0,139 |

Het betrouwbaarheidsinterval van V4 in klasse 1 is [+0,275; +0,429]. 74 identiteiten gaan erop vooruit en 15 achteruit.

### Accuratie (top-1), schoon

| Klasse (pool) | Productie | Beide (V4) | Shapley bibliotheek | Shapley vertrouwen | Interactie |
|---|---:|---:|---:|---:|---:|
| 1 (S1) | 23,6% | 64,5% (+40,9 pp) | +8,9 pp | **+32,0 pp** | +32,3 pp |
| 2 (S1) | 26,4% | 24,5% (−1,8 pp) | +3,6 pp | −5,5 pp | −8,2 pp |
| 3 (S1) | 24,1% | 24,5% (+0,5 pp) | +4,5 pp | −4,1 pp | −6,4 pp |
| 2 (S2) | 65,5% | 52,3% (−13,2 pp) | +3,8 pp | −17,0 pp | −22,8 pp |

Hier staat "pp" voor procentpunt. In klasse 1 gaat de top-5 van 59,1 naar 85,0 procent en de top-25 van 85,5 naar 95,5 procent.

### Wat de ontleding laat zien

**In klasse 1 is de winst vooral een interactie.** De grotere bibliotheek alleen verlaagt de score met 0,059. Er komen meer spectra van verwante stoffen bij, en de rangschikker vertrouwt bibliotheektreffers niet. Vertrouwen alleen helpt beperkt, met +0,129, omdat de juiste stof maar bij 48 procent van de moleculen in de kleine bibliotheek staat. Samen leveren ze +0,350, waarvan +0,280 interactie. Geen van beide maatregelen was afzonderlijk als verbetering herkend. Dat verklaart waarom eerdere toetsen met één maatregel tegelijk niets vonden.

**In klasse 2 en 3 werkt alleen de bibliotheek.** Een grotere bibliotheek levert betere analogen, dat wil zeggen bekende stoffen met een gelijkend spectrum. Dat geeft +0,07 tot +0,09 bij productieregels, telkens met een interval dat nul uitsluit. Vertrouwen kost hier geld. Als de juiste stof geen spectrum heeft, kan een isomeer met dezelfde formule en een gelijkend spectrum boven de drempel komen, en die wordt dan ten onrechte naar plaats 1 gehaald. In de synthetische pool S2 kost dat 0,105 aan Shapley-waarde en 17 procentpunt aan top-1.

**De drempel is een afruil, geen optimum.** De gevoeligheid voor de drempel τ, gemeten op de volledige bibliotheek:

| τ | Klasse 1 (S1) | Klasse 2 (S1) | Klasse 2 (S2) |
|---:|---:|---:|---:|
| 0,5 | 0,765 | 0,368 | 0,547 |
| 0,6 | 0,759 | 0,383 | 0,652 |
| 0,7 (vooraf vastgelegd) | 0,698 | 0,398 | 0,724 |
| 0,8 | 0,570 | 0,418 | 0,774 |
| 0,9 | 0,410 | 0,433 | 0,800 |

Een lagere drempel wint in klasse 1 en verliest in klasse 2. De drempel is niet achteraf aangepast. Deze tabel is diagnostisch en heeft geen keuze bepaald.

### Vertaling naar het klassement

Een vertaling vraagt een aanname over de verdeling van de test over de klassen. Op basis van de klassementspunten is die ongeveer een kwart in klasse 1, een vijfde in klasse 2 en de rest in klasse 3. Met die gewichten, 0,25, 0,20 en 0,55, geeft de ontleding de volgende verwachte bijdragen.

| Aanname over klasse 3 | Bibliotheek | Vertrouwen | Samen | Gemeten op het klassement |
|---|---:|---:|---:|---:|
| Klasse 3 gescoord als in de toets | +0,055 | +0,041 | +0,096 | +0,086 |
| Klasse 3 draagt niets bij (juiste stof buiten de catalogus) | +0,029 | +0,058 | +0,088 | +0,086 |

Beide vertalingen liggen dicht bij de gemeten +0,086. De tweede aanname is achteraf geformuleerd, zoals hoofdstuk 42 beschrijft, en mag daarom niet als bewijs voor de verdeling gelden. Wat wel vaststaat is de ordening. Onder elke formule is V4 de beste variant. En de ontleding verdeelt de klassementswinst ruwweg gelijk over de twee maatregelen: de bibliotheek levert 30 tot 60 procent, vertrouwen 40 tot 70 procent.

## Stap 2: de documentatieprior

De documentatieprior telt bij de spectrale score op hoe goed een stof in PubChem is beschreven: de logaritme van één plus het aantal substantierecords, plus de logaritme van één plus het aantal PubMed-artikelen. Het gewicht is 0,15.

**Op het klassement:** +0,021, binnen het vooraf vastgelegde venster.

**Op het natuurproductprotocol (niveau D).** Codex heeft de drie configuraties opnieuw doorgerekend op de opgeslagen kandidatenpanelen van het ontwikkeldeel van versie 4. Dat deel telt 300 identiteiten. Het verschil V5 min V4 is +0,033, met een clusterbootstrapinterval van [+0,022; +0,046]. 115 identiteiten gaan vooruit, 27 achteruit en 158 blijven gelijk.

| Klasse | Conditie | V4 MRR | V5 MRR | Verschil MRR | Verschil top-1 | Verschil top-25 |
|---|---|---:|---:|---:|---:|---:|
| 1 (n = 150) | schoon | 0,668 | 0,692 | +0,024 | +2,0 pp | +3,3 pp |
| 1 | verstoord | 0,638 | 0,656 | +0,018 | 0,0 pp | +2,7 pp |
| 2 (n = 300) | schoon | 0,418 | 0,458 | +0,040 | +4,3 pp | +3,0 pp |
| 2 | verstoord | 0,419 | 0,462 | +0,043 | +3,7 pp | +4,3 pp |
| 3 (n = 300) | schoon | 0,417 | 0,456 | +0,039 | +4,0 pp | +3,7 pp |
| 3 | verstoord | 0,408 | 0,450 | +0,042 | +3,3 pp | +4,3 pp |

Drie conclusies.

**De prior is robuust.** Haar winst is onder verstoring even groot als schoon, en in klasse 2 en 3 zelfs iets groter. Dat volgt uit haar aard: de prior kijkt niet naar het spectrum, dus ruis in het spectrum raakt haar niet.

**De prior werkt waar het spectrum tekortschiet.** De winst is het grootst in klasse 2 en 3, waar de juiste stof geen referentiespectrum heeft. In klasse 1 zet de regel voor sterke treffers de goed gedocumenteerde stoffen al bovenaan.

**De toets overschat de prior.** Op het protocol is de winst +0,033, op het klassement +0,021. De moleculen in de toets komen uit openbare bibliotheken en zijn daardoor juist goed gedocumenteerd. Een prior die met bekendheid samenhangt, ziet er daar sterker uit dan op de test. Een forumdeelnemer rapporteerde +0,075 met dezelfde prior in een pijplijn zonder vertrouwensregel. Het verschil met onze +0,021 is consistent met het overlappen van de twee mechanismen in klasse 1.

**De twee extra vlaggen:** op het protocol +0,003 [+0,001; +0,006], op het klassement precies nul. Een effect van deze grootte is op ongeveer 125 moleculen niet meetbaar. Voor de finale configuratie is daarom alleen de prior behouden.

## Rangschikker en kenmerken (niveau C, alleen ontwikkelbewijs)

De volgende metingen komen van domeinvreemde panelen. Ze tonen richting en grootte, maar mogen volgens de vangrail van Codex geen productiebeslissing dragen. Het natuurproductprotocol beslist. Het is nog niet doorgerekend.

### De klassengemengde rangschikker met vingerafdrukkenmerken

Ontwikkeldeel van versie 3: 347 identiteiten, getraind op 883 identiteiten met 644.000 kandidaatrijen. MRR@25, schoon.

| Variant | Klasse 1 | Klasse 2 | Klasse 3 | Isomeerpanel |
|---|---:|---:|---:|---:|
| V0 productie | 0,642 | 0,665 | 0,654 | – |
| V4 | 0,834 | 0,616 | 0,612 | 0,712 |
| R: klassengemengde rangschikker | 0,808 | 0,777 | 0,767 | 0,819 |
| **R + vingerafdruknetwerk** | **0,847** | **0,820** | **0,802** | **0,839** |
| R + entropiepoort 0,6 | 0,880 | 0,664 | 0,662 | – |

Attributie ten opzichte van V4.

- **De klassengemengde rangschikker:** klasse 1 −0,026, klasse 2 **+0,161**, klasse 3 **+0,155**, isomeerpanel +0,107. De rangschikker leert uit voorbeelden van alle drie de klassen wanneer een sterke treffer de juiste stof is en wanneer een isomeer. Daarmee herstelt hij het verlies dat de vaste regel in klasse 2 en 3 veroorzaakt.
- **Het vingerafdruknetwerk bovenop de rangschikker:** +0,039, +0,043 en +0,035 per klasse, en +0,020 op het isomeerpanel. Alleen het netwerk, zonder de overige kenmerken, scoort 0,57. Het is dus geen zelfstandige rangschikker, maar een aanvulling.
- **Samen, R + vingerafdruk tegen V4:** +0,013 in klasse 1, +0,204 in klasse 2, +0,190 in klasse 3 en +0,127 op het isomeerpanel.

### Ablaties met verstoring

Codex herhaalde de analyse op een kleinere selectie, met 134 identiteiten in het ontwikkeldeel en 214 voor training, en rapporteerde ook de verstoorde conditie. Elke cel geeft het verschil schoon / verstoord.

| Bijdrage van | Klasse 1 | Klasse 2 | Klasse 3 | Klasse 2 (S2) |
|---|---:|---:|---:|---:|
| Entropiekenmerken (R min R zonder entropie) | +0,038 / −0,002 | +0,004 / −0,010 | +0,006 / −0,008 | +0,017 / 0,000 |
| Fragmentkenmerken v2 (R min R zonder v2) | +0,009 / −0,012 | +0,025 / +0,022 | +0,022 / +0,024 | 0,000 / +0,039 |
| Herhalingskenmerken (R + herhaling min R) | −0,006 / +0,006 | −0,009 / −0,009 | −0,001 / −0,011 | −0,005 / +0,001 |
| Entropiepoort 0,6 in plaats van V4-drempel | +0,032 / +0,018 | −0,005 / +0,008 | −0,005 / +0,006 | – |
| R + entropiepoort 0,6 tegen V4 | **+0,051 / +0,051** | **+0,043 / +0,052** | **+0,047 / +0,032** | **+0,071 / +0,097** |

Op het isomeerpanel voegen de fragmentkenmerken v2 +0,019 toe: 0,723 tegen 0,704.

Wat hieruit volgt:

- **Entropiekenmerken** helpen in klasse 1 op schone spectra, maar die winst verdwijnt onder verstoring. Ze zijn dus gevoelig voor ruis.
- **Fragmentkenmerken v2** helpen in klasse 2 en 3, en blijven onder verstoring overeind (+0,022 tot +0,039). Dit is het robuustste kenmerk uit de tabel. In de grotere analyse van versie 3 was hun bijdrage echter nul. Hun effect is dus nog niet vastgesteld.
- **Herhalingskenmerken** voegen niets toe en worden niet meegenomen.
- **De combinatie van rangschikker en entropiepoort** wint in elke cel, schoon en verstoord. Zij is de kandidaat met het breedste voordeel, maar haar bevestiging moet van het natuurproductprotocol komen.

### Waar de rangschikker op leunt

De verdeling van de winst over de kenmerken in de gegroeide bomen, het gewicht van een kenmerk aan het totale modelvoordeel, is in de analyse van Codex:

| Kenmerk | Aandeel |
|---|---:|
| Score van de bevroren productierangschikker | 60,1% |
| Intensiteitsdekking van verklaarde fragmentpieken | 9,9% |
| Intensiteit verklaard door één binding (v2) | 7,6% |
| Analoge score | 3,0% |
| Massafout in ppm | 3,0% |
| Marge van de entropie-overeenkomst | 2,3% |
| Overige kenmerken | 14,0% |

De nieuwe rangschikker bouwt dus voort op de oude en corrigeert die vooral met fragmentdekking en bibliotheekmarges.

## Het neurale vingerafdruknetwerk: RMSE, Brier, isomeer-MRR en accuratie

Het vingerafdruknetwerk is het enige onderdeel met een betekenisvolle RMSE. Het voorspelt per bit van een 4.096-bit Morgan-vingerafdruk de kans dat dat bit aan staat. De referentie voorspelt voor elk bit zijn frequentie in de trainingsdata, zonder naar het spectrum te kijken. Het verschil met die referentie is dus de informatie die uit het spectrum komt.

| Training | Netwerk | Bit-RMSE | Referentie | RMSE-reductie | Brier | Isomeer-MRR@25 | Top-1 | Toeval |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Eerste (6/12 tijdperken) | Perceptron | 0,0858 | 0,0950 | −9,7% | – | 0,519 | 37,4% | 0,250 |
| Eerste | Transformer | 0,0856 | 0,0950 | −9,9% | – | 0,509 | 35,6% | 0,250 |
| Eerste | Gemiddelde | – | – | – | – | 0,530 | 38,3% | 0,250 |
| Productie (12 tijdperken) | Perceptron | 0,0857 | 0,0948 | −9,6% | 0,00735 | 0,520 | 37,8% | 0,244 |
| Productie | **Transformer** | **0,0845** | 0,0948 | **−10,9%** | **0,00713** | **0,552** | **40,9%** | 0,244 |
| Productie | **Gemiddelde** | – | – | – | – | **0,558** | **41,7%** | 0,244 |
| Foldveilig v4 | Perceptron | 0,0861 | 0,0950 | −9,4% | 0,00741 | 0,530 | 38,8% | 0,254 |

**Accuratie.** In een gemiddelde groep van twintig isomeren met dezelfde formule zou gokken de juiste structuur in vijf procent van de gevallen bovenaan zetten. Het gemiddelde van de productienetwerken doet dat in 41,7 procent, ruim acht keer zo vaak. De isomeer-MRR is 2,3 keer die van toeval.

**De bijdrage van langer trainen.** Met twaalf in plaats van zes tijdperken steeg de transformer van 0,509 naar 0,552 isomeer-MRR (+0,043). Zijn RMSE daalde van 0,0856 naar 0,0845. In de laatste vijf tijdperken nam de winst af: 0,544, 0,548, 0,551, 0,551 en 0,552. Verder trainen levert dus weinig meer op.

**De bijdrage van de architectuur.** De transformer verwerkt de pieken als verzameling, met een positiecodering van de massa. Bij gelijke trainingsduur scoort hij +0,032 isomeer-MRR en +3,1 procentpunt top-1 boven het perceptron. Hij heeft daarvoor minder dan de helft van de parameters nodig: 7,6 miljoen tegen 16,7 miljoen. Het gemiddelde van beide scoort hoger dan elk afzonderlijk (+0,006 boven de transformer). De twee netwerken maken dus deels verschillende fouten.

**RMSE en MRR lopen niet altijd samen.** In de eerste training had de transformer de laagste RMSE, maar het perceptron de hoogste isomeer-MRR. Een lagere fout op de bits garandeert dus geen betere ordening van de structuren. Wat telt, is of de bits die isomeren van elkaar onderscheiden goed worden voorspeld. Daarom wordt de RMSE altijd samen met de isomeer-MRR gerapporteerd, en nooit als vervanging ervan.

**Precisie als robuustheid.** De netwerken zijn met 16-bit gemengde precisie getraind, met 32-bit hoofdgewichten. Bij 16-bit inferentie wijken de bitkansen hoogstens 0,004 (perceptron) en 0,013 (transformer) af van 32-bit. De isomeer-MRR verandert pas in de vierde decimaal: 0,5195 tegen 0,5197, en 0,5515 tegen 0,5516. De rekenkernen op de grafische processor voor bibliotheekzoektocht, entropie en Tanimoto zijn tegen de processorversie getoetst. De bovenste 256 treffers waren identiek, het scoreverschil bleef onder 3 × 10⁻⁷, het entropieverschil onder 6 × 10⁻¹⁷ en het Tanimoto-verschil onder 3 × 10⁻⁸. De keuze van rekenplatform verandert de uitkomst dus niet.

## Robuustheid samengevat

De retentie, de verstoorde score als percentage van de schone, per regel en klasse, gemeten op de klassentoets van versie 2:

| Regel | Klasse 1 | Klasse 2 (S1) | Klasse 3 (S1) | Klasse 2 (S2) |
|---|---:|---:|---:|---:|
| Productie (120.000 spectra) | 98,6% | 92,8% | 91,8% | 90,9% |
| Grote bibliotheek, productieregels | 111,3% | 90,6% | 91,6% | 93,7% |
| **V4: grote bibliotheek en vertrouwen** | **80,3%** | 96,2% | 97,3% | 102,1% |
| Volledige bibliotheek, τ = 0,6 | 84,4% | 99,0% | 97,7% | 103,4% |
| Volledige bibliotheek, τ = 0,8 | 73,2% | 100,2% | 95,6% | 100,7% |

Wat de tabel laat zien:

- **De winst van V4 is het kwetsbaarste deel van het systeem.** In klasse 1 zakt V4 onder verstoring van 0,744 naar 0,598. Pieken die wegvallen en ruis duwen echte treffers onder de drempel. De winst ten opzichte van productie blijft wel ruim positief: +0,209 [+0,147; +0,271], en +25,5 procentpunt top-1.
- **Productie verliest weinig, omdat zij weinig wint.** Zij gebruikt het bibliotheeksignaal nauwelijks en heeft dus weinig te verliezen.
- **Een lagere drempel is robuuster in klasse 1.** Bij τ = 0,6 blijft 84 procent over. In de ablaties van Codex is de entropiepoort onder verstoring ook beter dan de V4-drempel: 0,737 tegen 0,719. De combinatie van rangschikker en entropiepoort scoort verstoord 0,770.
- **De documentatieprior is volledig robuust.** Haar winst is verstoord even groot als schoon.

De robuustheidsagenda voor de komende stappen volgt hier direct uit: de regel voor sterke treffers ruistoleranter maken, met een entropiepoort of een lagere drempel binnen een geleerde rangschikker, zonder de verliezen in klasse 2 terug te halen.

## Wat niet hielp: de negatieve attributie

Een volledige attributie noemt ook wat is geprobeerd en niets opleverde of schade deed.

| Maatregel | Gemeten effect | Niveau |
|---|---|---|
| Grotere bibliotheek zonder vertrouwen in treffers | Klasse 1 −0,059 [−0,109; −0,012] | B |
| Grote bibliotheek met productieregels (V4a) als inzending | Afhankelijk van de vertaalformule, niet robuust | B |
| Drempel 0,9 | Klassewinst vrijwel weg: +0,016, interval omvat nul | B |
| Drempel 0,5 | S2 klasse 2 −0,231 | B |
| Consensuspoort voor treffers (audit van Codex) | Klasse 1 −0,14 tegen klasse 3 +0,06, netto verlies | B |
| Vlaggen voor bibliotheekdepositor en natuurproduct | Klassement +0,000; protocol +0,003 | A en D |
| Herhalingskenmerken | −0,011 tot +0,006, geen winst | C |
| Fragmentkenmerken v2 | Nul in versie 3, +0,02 in de ablatie van Codex; niet vastgesteld | C |
| Eén-knopsvarianten in een openbare pijplijn (60 armen, alexchilton) | Hoogstens +0,006, 34 van de 60 verloren tot −0,047 | Extern |

Het patroon is duidelijk. Kleine afstellingen van bestaande regels leveren op dit niveau niets meetbaars op. De twee echte stappen kwamen van een nieuw informatiekanaal, of van het vrijgeven van een kanaal dat al bestond maar werd onderdrukt. Het nieuwe kanaal was de documentatieprior. Het vrijgegeven kanaal was de bibliotheektreffer, die er altijd al was maar niet werd vertrouwd.

## Het totaalbeeld

| Bijdrage | Gemeten of afgeleid effect op het klassement | Basis |
|---|---:|---|
| Grotere referentiebibliotheek (1,02 miljoen spectra) | +0,029 tot +0,055 | Shapley op niveau B, vertaald |
| Vertrouwen in sterke treffers (τ = 0,7) | +0,041 tot +0,058 | Shapley op niveau B, vertaald |
| *Samen V4, gemeten* | **+0,086** | Niveau A |
| Documentatieprior | **+0,021** | Niveau A; niveau D: +0,033 |
| Twee vlaggen | +0,000 | Niveau A |
| **Totaal van 0,177 naar 0,284** | **+0,107** | Niveau A |

Op de bouwstenen gemeten, maar nog niet op het klassement:

| Bouwsteen | Effect op de toets | Basis |
|---|---|---|
| Klassengemengde rangschikker | Klasse 2 en 3 +0,155 tot +0,161 tegen V4 | Niveau C |
| Vingerafdruknetwerk als kenmerk | +0,035 tot +0,043 per klasse bovenop de rangschikker | Niveau C |
| Vingerafdruknetwerk zelf | Isomeer-MRR 0,558, top-1 41,7%, RMSE −10,9% | Niveau E |
| Rangschikker en entropiepoort | Elke klasse +0,03 tot +0,10, schoon en verstoord | Niveau C |

Een ruwe verwachting voor die volgende stap volgt uit dezelfde klassengewichten als hierboven. Een winst van ongeveer 0,15 in klasse 2 levert bij een aandeel van een vijfde ongeveer +0,03 op het klassement. In klasse 3 telt de winst alleen voor moleculen waarvan de juiste structuur in de catalogus staat. Bij de huidige catalogus is dat een minderheid. Dit is een verwachting, geen meting, en zij wordt pas een bewering na de holdout van het natuurproductprotocol en een inzending met een vooraf vastgelegd venster.

Wat nog ontbreekt, is ook duidelijk. De tabellen bevatten geen onderdeel dat de juiste structuur in klasse 3 vaker in de kandidatenlijst brengt. Daar ligt, zoals hoofdstuk 47 beschrijft, het grootste deel van de afstand tot de top. Het fusienotebook, dat de kandidatenlijsten van de sterkste openbare pijplijn toevoegt, is de eerste maatregel die op dat gat mikt. Zijn effect is op het moment van schrijven nog niet gemeten.
