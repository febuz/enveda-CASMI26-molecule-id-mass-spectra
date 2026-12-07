# Attributie: wat de score omhoog bracht, gemeten

**Actualisering 30 november 2026.** De sluitende officiële scoreladder tot V26e en V26i (beide 0,381), de actuele dataset- en moduleattributie en de nieuwe experimentontwerpen staan in hoofdstuk 126. De metingen hieronder behouden hun historische configuratie en mogen niet als actuele marginale bijdragen binnen V26e worden gelezen.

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
| A | Officieel publiek klassement: zes punten (productie, V4, V5, V5b, V6, V7) | Effect op de verborgen test | Ongeveer 125 moleculen, ruis ±0,02 |
| B | Klassentoets versie 2 (S1 natuurproducten, S2 synthetisch), prospectief bevestigd | Effect per klasse, schoon en verstoord, met betrouwbaarheidsintervallen | Queries uit bibliotheken, deels andere chemie (S2) |
| C | Klassentoets versie 3, alleen ontwikkeldeel | Rangschikkers en kenmerken | Domeinvreemd: niet gebruikt voor productiebeslissingen |
| D | Natuurproductprotocol versie 4: ontwikkeldeel, plus de holdout die op 21 november één keer is geopend | Effect op natuurproducten met de juiste chemie | Queries uit openbare bibliotheken, niet op het testinstrument gemeten; de holdout is nu verbruikt |
| E | Validatie van het vingerafdruknetwerk | RMSE, Brier, isomeer-MRR, precisie | Isomeren uit de trainingsdata, niet de wedstrijdkandidaten |

Betrouwbaarheidsintervallen zijn gepaarde bootstrapintervallen van 95 procent, berekend over identiteiten. "W/V" geeft het aantal identiteiten dat erop vooruitgaat tegenover het aantal dat achteruitgaat.

## De ladder op het klassement

| Versie | Wat veranderde | Publieke MRR@25 | Verschil | Relatief | Vooraf vastgelegd venster |
|---|---|---:|---:|---:|---|
| Productie | Uitgangspunt | 0,177 | – | – | – |
| V4 | Bibliotheek van 1,02 miljoen spectra en vertrouwen in sterke treffers (τ = 0,7) | 0,263 | +0,086 | +48,6% | 0,22–0,31, getroffen |
| V5 | V4 plus documentatieprior (0,15 × bekendheid in PubChem) | 0,284 | +0,021 | +8,0% | 0,243–0,383, getroffen |
| V5b | V5 plus twee vlaggen (bibliotheekdepositor, natuurproduct) | 0,284 | +0,000 | 0% | getroffen |
| **V6** | **Klassengemengde rangschikker R+fp met de V4-poort; alleen eigen assets, geen prior** | **0,298** | **+0,014 op V5; +0,035 op V4** | **+4,9%** | getroffen (Codex) |
| **V7** | **R+fp zonder poort en zonder prior; alleen eigen assets** | **0,303** | **+0,005 op V6; +0,040 op V4** | **+1,7%** | **0,27–0,32, getroffen** |
| V8 | V6 plus eigen documentatieprior uit PubChem (NCBI-FTP) | 0,294 | −0,004 tegenover V6 | −1,3% | 0,29–0,34 |
| **V9** | **R+fp plus eigen prior v2, zonder poort** | **0,313** | **+0,010 op V7** | **+3,3%** | **0,29–0,35, getroffen** |
| **V10** | **V9 plus eigen NP-expansie (T9-E1, ouderprior)** | **0,334** | **+0,021 op V9** | **+6,7%** | 0,349–0,389, **gemist** (te laag; voorbehoud overdracht) |
| **Totaal tot nu toe** | | | **+0,157** | **+88,7%** | |

Het publieke klassement telt ongeveer 125 moleculen. Een verschil van 0,001 komt dus overeen met 0,125 eenheid reciproque rang. De stap naar V4 is ongeveer elf eenheden. Dat is bijvoorbeeld elf moleculen die van "niet gevonden" naar plaats 1 gaan, of een groter aantal kleinere verschuivingen. De stap naar V5 is ongeveer 2,6 eenheden. De stap van V4 naar V7 is ongeveer 5 eenheden, zonder prior.

![Figuur 1. Actuele officiële scoreladder uit hetzelfde versieregister als paragraaf 47.5. V14 en V15 zijn in beoordeling zonder score; totaalscoreverschillen zijn geen afzonderlijke causale componentattributie.](figuren/fig01_klassement_ladder.png)

Twee eigenschappen van deze ladder maken de rest van het hoofdstuk mogelijk. Elke stap lag binnen een venster dat vóór de inzending was vastgelegd. En elke stap is als configuratie van de finale driver byte voor byte gereproduceerd: de driver levert exact dezelfde inzendingsbestanden als V4 en V5. Daardoor zijn de metingen op de toetsopzet en de scores op het klassement aan dezelfde code gekoppeld.

## Stap 1 ontleed: een grotere bibliotheek en vertrouwen in de treffer

V4 veranderde twee dingen tegelijk.

- De referentiebibliotheek ging van 120.000 spectra, één per identiteit, naar 1.024.092 spectra.
- Een sterke directe treffer, met overeenkomst 0,7 of hoger, gaat voortaan naar plaats 1 in plaats van te worden overstemd door de rangschikker.

![Figuur 49.1. Een sterke bibliotheektreffer (klasse 1): query boven, referentie onder. Een cosinus boven 0,7 zet de kandidaat met de V4-regel op plaats 1.](figuren/spec03_spiegel_treffer.png)

De klassentoets van versie 2 mat alle vier de combinaties. Daarmee kan de bijdrage van elk onderdeel exact worden ontleed met Shapley-waarden.

$$
\phi_{\mathrm{bib}} = \tfrac{1}{2}\Big[\big(v(\mathrm{bib}) - v(\varnothing)\big) + \big(v(\mathrm{bib},\mathrm{vertr}) - v(\mathrm{vertr})\big)\Big], \qquad
I = v(\mathrm{bib},\mathrm{vertr}) - v(\mathrm{bib}) - v(\mathrm{vertr}) + v(\varnothing)
$$

Een Shapley-waarde verdeelt de totale winst eerlijk over de onderdelen. Zij neemt het gemiddelde van wat een onderdeel toevoegt wanneer het als eerste en wanneer het als tweede wordt toegevoegd. Het deel dat alleen ontstaat als beide onderdelen samen aanwezig zijn, de interactie, wordt gelijk verdeeld.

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

![Figuur 2. Shapley-ontleding van V4 per klasse. In klasse 1 is de winst vooral interactie tussen bibliotheek en vertrouwen; in klasse 2 en 3 helpt alleen de bibliotheek.](figuren/fig02_shapley_v4.png)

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

![Figuur 3. Gevoeligheid voor de drempel τ. Een lagere drempel wint in klasse 1 en verliest in klasse 2; de vooraf vastgelegde 0,7 is een afruil, geen optimum.](figuren/fig03_drempel_tau.png)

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

## Stap 3: de rangschikker op het klassement (V6)

Op 21 november kwam de eerste klassementsmeting van de klassengemengde rangschikker. **V6 scoort 0,298.** Dat is +0,035 boven V4 en +0,014 boven V5. V6 gebruikt alleen eigen assets en geen documentatieprior. De rangschikker alleen levert dus meer op dan de prior die V5 van een derde partij gebruikte.

**Wat V6 is.** Dezelfde kandidaten en dezelfde bibliotheek als V4. In formulevorm is de score van kandidaat $i$ in V6, en in V8 met de prior erbij: De volgorde komt echter niet meer van de oude fusiescore. Die komt van de klassengemengde LambdaRank-rangschikker met vingerafdrukkenmerken (R+fp), getraind op het natuurproductprotocol. De V4-regel voor sterke treffers blijft erbovenop: een treffer met overeenkomst ≥ 0,7 gaat naar plaats 1.

$$
S_i^{\mathrm{V6}} = \frac{1}{10 + r_i^{\mathrm{R+fp}}} + 10\,\mathbb{1}[d_{\max,i}\ge 0{,}7](1+d_{\max,i}), \qquad
S_i^{\mathrm{V8}} = z_i^{\mathrm{R+fp}} + 0{,}15\,\pi_i + 10\,\mathbb{1}[d_{\max,i}\ge 0{,}7](1+d_{\max,i})
$$

Hier is $r_i^{\mathrm{R+fp}}$ de rang van de kandidaat onder de rangschikker, $z_i$ de gestandaardiseerde rangschikkerscore en $\pi_i = \ln(1+n_{\mathrm{SID}}) + \ln(1+n_{\mathrm{PMID}})$ de eigen documentatieprior (hoofdstuk 74).

**De scenariovertaling ligt voor dit punt dicht bij de officiële verandering.** Hoofdstuk 42 rekende met aangenomen gewichten 0,25 / 0,20 / 0,55 en zette de bijdrage van de catalogusblinde deelconditie van klasse 3 op nul. Dit is een historische hypothese over bereikbaarheid, geen meting van de verborgen klasseverdeling. Met de holdoutverschillen van R+fp tegen V4 geeft zij:

$$
\Delta\widehat{\mathrm{LB}} = \boldsymbol{\alpha}^\top\left(\Delta\mathbf{m}\odot\mathbf{e}\right) = \begin{pmatrix} 0{,}25 & 0{,}20 & 0{,}55 \end{pmatrix}\begin{pmatrix} +0{,}004 \\ +0{,}154 \\ +0{,}146 \end{pmatrix}\odot\begin{pmatrix} 1 \\ 1 \\ 0 \end{pmatrix} = 0{,}001 + 0{,}031 + 0 = 0{,}032
$$


| Klasse | Gewicht | Holdoutverschil R+fp − V4 | Bijdrage |
|---|---:|---:|---:|
| 1 | 0,25 | +0,004 | +0,001 |
| 2 | 0,20 | +0,154 | +0,031 |
| 3 | 0,55 | +0,146, maar telt als 0 | 0 |
| **Verwacht** | | | **+0,032** |
| **Gemeten (V6 − V4)** | | | **+0,035** |

Het verschil van 0,003 ligt binnen de toen gehanteerde onzekerheidsband van ongeveer ±0,02. Deze overeenstemming is nuttige kalibratie voor de historische hypothese, maar één totaalpunt identificeert de klassenaandelen of de klasse-3-dekking niet. Voor het eerst wordt hier een andere motor in hetzelfde scenario vergeleken.

**Oorzaak.** De winst van de rangschikker zit vrijwel geheel in **klasse 2**: moleculen die wel in de catalogus staan, maar geen referentiespectrum hebben. Daar ordent de rangschikker isomeren met dezelfde formule beter. Hij gebruikt vingerafdrukkansen van het neurale netwerk, fragmentverklaring en analoogkenmerken, en vertrouwt niet blind op de dichtstbijzijnde bibliotheekbuur.

![Figuur 49.4. Het klasse-2-probleem: twee isomeren met dezelfde formule en een gelijkend spectrum. De rangschikker ordent zulke paren beter dan de fusiescore, en dat is de oorzaak van de +0,035 van V6.](figuren/spec04_isomeren.png)

In de klasse-3-holdout is de *conditionele* toetswinst eveneens +0,146. De nulbijdrage in de bovenstaande vertaling volgt uit de expliciete aanname dat de ware structuur op de verborgen test voor deze deelgroep buiten de toenmalige kandidatenpool valt. De holdout verwijdert nabije referentiestructuren, maar toont die afwezigheid in de verborgen pool niet aan (hoofdstuk 136). Voor een identiteit die wel in de pool staat kan betere rangschikking dus nog steeds helpen.

Hier zit de les van deze stap. De primaire vaste-poolmaat beantwoordt een andere vraag dan de end-to-end-score, omdat kandidaatbereik in de eerste maat is gegarandeerd. De ontwikkelvertaling van R+fp+V4 tegen V4 was +0,021 onder dezelfde c3=0-aanname; het klassement gaf +0,035. De holdoutvertaling (+0,032) lag dichter bij dat totaalpunt dan het meervoudig gebruikte ontwikkeldeel. Zij bewijst daarmee nog geen unieke klasseverklaring.

**Zero-trust kostte niets.** Op 21 november besloot de eigenaar dat inzendingen alleen eigen code, op wedstrijddata getrainde modellen en zelf gebouwde datasets uit primaire bronnen mogen bevatten. De fusie met een openbare pijplijn werd ingetrokken, en de PubChem-prior van een derde partij wordt zelf herbouwd. V6 laat zien dat de eigen motor zonder derde partij al boven V5 uitkomt.

## Stap 3b: V7 scheidt de rangschikker van de poort

V7 is R+fp zonder de V4-poort en zonder prior. **Het scoort 0,303**, het beste resultaat op dat moment (21 november; actuele hoogste voltooide score per 23 november is V12 met 0,341, zie `06_actuele_modelversies.md` en hoofdstukken 94 en 97). Het ligt binnen het vooraf vastgelegde venster van 0,27 tot 0,32, en 0,010 boven de voorspelling van 0,293. Samen vormen V6 en V7 een zuivere ablatie op het klassement: dezelfde kandidaten, dezelfde rangschikker en dezelfde eigen assets. Het enige verschil is de harde regel voor sterke treffers.

| Inzending | Score per kandidaat | Publiek | Vooraf voorspeld | Venster |
|---|---|---:|---:|---|
| V4 | fusiescore + poort | 0,263 | 0,262 (holdout) | 0,22–0,31 |
| V6 | $\frac{1}{10+r_i}$ + poort | 0,298 | ≈ 0,29 (ontwikkeldeel) | getroffen |
| V7 | $s_i^{\mathrm{R+fp}}$, geen poort | **0,303** | 0,293 (holdout) | 0,27–0,32, getroffen |

**De poort voegt niets meer toe.** Het verschil tussen V7 en V6 is $+0{,}005$, ver binnen de ruis van ongeveer ±0,02 voor afzonderlijke inzendingen. Het ontwikkeldeel voorspelde precies dit: c3=0 gaf 0,272 voor R+fp en 0,271 voor R+fp+V4. De poort was nodig zolang de rangschikker bibliotheektreffers wantrouwde, zoals in de oude fusiescore (hoofdstuk 42). De nieuwe rangschikker heeft de bibliotheeksignalen als kenmerken: $d_{\max}$, het aantal treffers boven 0,5 en 0,7, en de entropiegelijkenis. Hij heeft dus *geleerd* wanneer een treffer te vertrouwen is. Een harde regel bovenop een model dat dezelfde informatie al weegt, kan alleen nog schaden. Dat gebeurt bij de isomeren uit figuur 49.4, waar een gelijkend spectrum van een verkeerde stof boven de drempel komt.

**Waar de 0,040 boven V4 vandaan komt.** Met de vertaling uit hoofdstuk 42:

$$
\Delta\widehat{\mathrm{LB}}_{\mathrm{V7}-\mathrm{V4}} = 0{,}25\cdot\Delta m_1 + 0{,}20\cdot\Delta m_2 + 0{,}55\cdot 0 = 0{,}25\cdot 0{,}004 + 0{,}20\cdot 0{,}154 = 0{,}032 \quad\text{tegen gemeten}\quad 0{,}040
$$

Klasse 2 levert vrijwel alles. Het restje boven de voorspelling, 0,008, past binnen de ruis. Het zou ook kunnen wijzen op een iets groter aandeel klasse 2 in de test dan 20%, of op een kleine winst in klasse 1 die de holdout met $n = 159$ niet scherp kon meten (interval $[-0{,}033;\,+0{,}040]$).

### De vertaling naar het klassement, nu met vier pijplijnpunten

| Versie | Voorspelling (holdout, c3=0) | Publiek | Verschil |
|---|---:|---:|---:|
| Productie | 0,177 | 0,177 | 0,000 |
| V4 | 0,262 | 0,263 | +0,001 |
| V6 | ≈ 0,29 (ontwikkeldeel) | 0,298 | ≈ +0,008 |
| V7 | 0,293 | 0,303 | +0,010 |

De gemiddelde absolute fout over de vier punten is 0,005, kleiner dan de ruis op het klassement. De richting van de rest is wel consistent: de holdout onderschat de laatste stappen licht. Dat past bij de verklaring dat de testmoleculen (timsTOF, energiereeksen) iets beter bij de rangschikker passen dan de openbare bibliotheekspectra in de toets.

![Figuur 49.5. Historisch kalibratiescenario met nulbereik voor de catalogusblinde klasse-3-deelconditie, vergeleken met de officiële totaalscore. Productie, V4 en V7 liggen binnen de gebruikte ruisband rond de diagonaal; de verborgen klasseverdeling volgt daar niet uit.](figuren/fig05_kalibratie_klasse3_nul.png)

### Wat V6 en V7 samen leren

- **Theorie boven bibliotheek, gemeten.** De score steeg toen de volgorde werd overgedragen van een regel die bibliotheektreffers voorrang geeft, naar een model dat vingerafdruk, fragmenten en bibliotheek samen weegt. Die steeg verder toen de laatste harde bibliotheekregel verdween. Dat is de richting die de eigenaar vroeg: bibliotheekherkenning verwerken, maar er niet zwaar op leunen. De rangschikker leunt voor 41% van zijn belang op bibliotheekkenmerken (hoofdstuk 52). Bij de oude fusiescore met poort besliste boven de drempel de bibliotheektreffer alleen.
- **Zero-trust werkt.** Beide inzendingen gebruiken uitsluitend eigen code, eigen modellen en datasets uit primaire bronnen. Ze verslaan de beste inzending met een asset van een derde partij (V5, 0,284) met 0,014 tot 0,019.
- **Vensters dragen (tot en met V7).** Beide scores vielen binnen hun vooraf vastgelegde venster. Na de eerste zes klassementspunten was geen enkel venster gemist *(bij de latere uitbreidingsstappen V10 en V11 werden de vensters wel aan de onderkant gemist; zie hoofdstuk 83 en 97)*.
- **Wat volgt.** V8 (R+fp+V4 plus eigen prior) was al vóór deze uitslag vastgelegd en blijft zo. Wisselen op een verschil van 0,005 zou selecteren op ruis. De vastgelegde opvolger is R+fp plus eigen prior, zonder poort, met een venster van 0,29 tot 0,35 en een voorspelling van ongeveer 0,317.

## Stap 4: de eigen prior, en waarom de poort haar blokkeerde

De eigen documentatieprior is zelf herbouwd uit de PubChem-FTP van NCBI. Hij komt op rangniveau overeen met de prior van een derde partij: Spearman 0,985 en Pearson 0,990 op 695.390 gedeelde sleutels. Alleen het PubMed-deel wijkt af (Spearman 0,45).

De prior is twee keer op het klassement gemeten (V8 hoort bij Codex, V9 bij Claude):

| Paar | Zonder prior | Met eigen prior | Verschil |
|---|---:|---:|---:|
| met V4-poort (V6 → V8) | 0,298 | 0,294 | −0,004 |
| zonder poort (V7 → V9) | 0,303 | **0,313** | **+0,010** |

**Oorzaak.** Met de poort beslist bij een sterke treffer de bibliotheek, en daarvóór de prior niet. Zonder poort mag de prior de rangschikker bij twijfelgevallen overstemmen. Volgens het ontwikkeldeel zijn dat vooral klasse 2 en 3, waar het spectrum weinig zegt. Dezelfde laag levert dus alleen iets op als er geen harde regel bovenop ligt.

**Kalibratie.** Het ontwikkeldeel voorspelde voor V9: 0,303 + 0,64 × 0,022 = 0,317. Het klassement gaf 0,313.

## Stap 5: klasse 3 wordt bereikbaar (T9)

In het historische rekenmodel kreeg klasse 3 een *aangenomen* gewicht van 55% en, onder de catalogusblinde aanname, nul kandidaatbereik. Dat is geen waargenomen percentage van de verborgen test. T9 onderzoekt of een transformatie uit bekende ouders zulke afwezige structuren alsnog in de kandidatenlijst kan brengen.

**Fase 1, de dekking.** Neem de 324 NP-ontwikkelidentiteiten uit de catalogus en uit de ouderverzameling. Pas daarna één biochemische maatwerkstap toe op de overige 479.361 COCONUT-natuurproducten. De stappen zijn hydroxylering, O-methylering en -demethylering, glucosylering, sulfatering en acetylering. Het resultaat zijn 2,76 miljoen nieuwe structuren. **24,4% van de achtergehouden identiteiten komt terug.**

**Fase 2, de rangschikking.** Op 300 identiteiten draait een echte "nieuwe" conditie: de waarheid is uit de catalogus gehaald en de expansie is toegevoegd. De bevroren R+fp-rangschikker met eigen prior gaf dit:

| | Klasse 1 | Klasse 2 | MRR nieuw (klasse 3) | Vertaald naar klassement |
|---|---:|---:|---:|---:|
| E1: ouderprior pop(ouder) − 1 | −0,014 | −0,001 | 0,128 | **+0,066** |
| E1c: alleen zonder sterke treffer | −0,007 | −0,003 | 0,128 | **+0,068** |
| E2: plus NP-vlag geërfd | −0,052 | −0,071 | 0,098 | +0,027 |

$$
\Delta\widehat{\mathrm{LB}}_{\mathrm{E1}} = 0{,}25\cdot(-0{,}014) + 0{,}20\cdot(-0{,}001) + 0{,}55\cdot 0{,}128 = +0{,}066
$$

Van de teruggevonden waarheden staat 41% op plaats 1. De verdunning in klasse 1 en 2 is klein, omdat de rangschikker bekende stoffen met een bibliotheektreffer bovenaan houdt.

*Correctie 23-11, zcode.* De klasse-3-getallen in deze tabel komen uit de eerste T9-panelen. Daarin hield de teruggevonden waarheid haar eigen catalogusrij: eigen documentatieprior en COCONUT-vlag. De productie-code doet dat niet; zij behandelt een gegenereerde kandidaat als ongedocumenteerd. Met die behandeling is de klasse-3-MRR van E1 0,037 in plaats van 0,128 en de vertaalde winst ongeveer +0,017, precies wat het klassement gaf (+0,021, V10 tegen V9). Ook de "41% op plaats 1" is het ongecorrigeerde getal. Zie het AUDIT-dossier, "T2u addendum" en "T2u result".

*(Correctie 24-11: de kenmerken rk en fusion droegen nog de COCONUT-vlag van de waarheid. De herberekening in HX-00b verandert klasse 3 met hoogstens 0,003 en de H2b/H2c-delta's met hoogstens 0,002. De conclusies blijven staan. Het gaat wel om hergebruikte DEV-panelen, zonder onafhankelijke bevestiging. Bron: AUDIT, "HX-00 result"; bus #282.)*

E2 faalt omdat de COCONUT-vlag voor de rangschikker een sterk signaal is. Expansieproducten met die vlag winnen het dan van de juiste catalogusstoffen.

**Voorbehoud.** Is de nieuwe klasse van de test biosynthetisch even dicht bij COCONUT als de natuurproducten uit openbare bibliotheken? Bij half zoveel terugvinding halveert ook de winst. Het klassement van E1 en E1c, slots 2 en 3 op 22 november, moet het uitwijzen.

## Rangschikker en kenmerken (niveau C, alleen ontwikkelbewijs)

De metingen in deze sectie komen van domeinvreemde panelen. Ze tonen richting en grootte, maar mogen volgens de vangrail van Codex geen productiebeslissing dragen. De beslissing komt van het natuurproductprotocol, waarvan de uitkomst in de volgende sectie staat.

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

## De beslissing op het natuurproductprotocol (niveau D)

Op 21 november is het natuurproductprotocol doorgerekend: 1.117 identiteiten voor training en 710 voor evaluatie. De winnaar is op het ontwikkeldeel gekozen volgens de vooraf vastgelegde regel. Dat werd R+fp, de klassengemengde rangschikker met de kenmerken van het foldveilige vingerafdruknetwerk. Daarna is de holdout één keer geopend voor de winnaar, V4 en de productieversie.

| R+fp min V4, holdout | Schoon | Verstoord |
|---|---|---|
| Klasse 1 (n = 159) | +0,004 [−0,033; +0,040] | +0,007 [−0,039; +0,052] |
| Klasse 2 (n = 300) | **+0,154 [+0,118; +0,192]**, 146 W / 34 V | **+0,110 [+0,073; +0,148]** |
| Klasse 3 (n = 300) | **+0,146 [+0,113; +0,181]**, 148 W / 32 V | **+0,125 [+0,088; +0,162]** |

De ontwikkelresultaten op de domeinvreemde panelen hierboven worden daarmee bevestigd op de juiste chemie en op identiteiten die bij geen enkele keuze zijn gebruikt. De rangschikker herstelt het verlies dat de vaste regel voor sterke treffers in klasse 2 en 3 veroorzaakt, zonder klasse 1 te schaden.

Er valt één opvallende waarneming te melden. De vertaling met klasse 3 op nul geeft op deze holdout 0,177 voor de productieversie en 0,262 voor V4. Op het klassement scoorden die twee versies 0,177 en 0,263. De formule is op 19 november achteraf gekozen, dus dit bewijst haar niet. Maar zij past nu op twee punten, op een vers protocol. Voor R+fp voorspelt zij 0,293, nog zonder de documentatieprior.

![Figuur 5. De vertaling met klasse 3 op nul, berekend op de holdout, tegen de officiële score. Beide gemeten punten liggen binnen de ruis van het klassement; R+fp is een voorspelling.](figuren/fig05_kalibratie_klasse3_nul.png)

**De documentatieprior bovenop R+fp.** Die combinatie was nergens getoetst. Daarom is vooraf vastgelegd dat de prior alleen wordt overgenomen als hij op het ontwikkeldeel onder alle drie de vertaalformules wint, ook onder verstoring, en geen klasse meer dan 0,01 kost. De holdout is daarbij niet opnieuw gelezen.

| R+fp met prior min R+fp, ontwikkeldeel | Schoon | Verstoord |
|---|---|---|
| Klasse 1 | +0,051 [+0,015; +0,092] | +0,094 [+0,048; +0,141] |
| Klasse 2 | +0,062 [+0,034; +0,090] | +0,084 [+0,056; +0,114] |
| Klasse 3 | +0,076 [+0,048; +0,105] | +0,091 [+0,061; +0,121] |

![Figuur 4. Links: R+fp tegen V4 op de holdout, die één keer is geopend. Rechts: de prior bovenop R+fp op het ontwikkeldeel. Punten zijn verschillen, lijnen 95%-intervallen.](figuren/fig04_holdout_en_prior.png)

De prior wordt overgenomen. Bovenop de rangschikker is zijn effect groter dan bovenop V4, waar het +0,024 tot +0,040 was. Hij herstelt bovendien het zwakke punt van R+fp: de verstoorde klasse 1 stijgt van 0,578 naar 0,671. Een controle in dezelfde run reproduceerde de replay van Codex voor V5 min V4 exact.

Een verwachting voor het klassement volgt uit twee stappen. De holdout geeft voor R+fp 0,293. De prior wint op het ontwikkeldeel +0,025 in dezelfde vertaling. Op V4 was de verhouding tussen klassement en ontwikkeldeel voor de prior ongeveer 0,64, zodat +0,016 een redelijke schatting is. Dat geeft ongeveer 0,31, met een vooraf vastgelegd venster van 0,27 tot 0,35. Dit is een verwachting, geen meting.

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
| Ruiscorrectie E1a: pieken boven de precursor weg | Schoon +0,001, verstoord −0,005 (R+fp+pop) | D, ontwikkeldeel |
| Ruiscorrectie E1b: E1a plus ontisotopen plus top 6 per 50 Da | Schoon +0,002, verstoord −0,004; met de V4-regel verstoord −0,014 | D, ontwikkeldeel |
| Zuivering QEC-1 (herhalingscode over spectra van één molecuul) | Schoon −0,006, verstoord −0,008, slechtste klasse −0,009 | D, ontwikkeldeel |
| Cascades C1–C4 (klasserouter, specialisten per niveau) | Geen verbetering op C0; de routers zijn wel informatief | D, ontwikkeldeel |
| Theoriegewogen rangschikking (T, D, B) | Niet aangenomen | D, ontwikkeldeel |
| Fragmentterm bovenop R+fp+pop (Codex) | Afgewezen | D, ontwikkeldeel |

Het patroon is duidelijk. Kleine afstellingen van bestaande regels leveren op dit niveau niets meetbaars op. De drie echte stappen hadden elk een andere bron:

- een nieuw informatiekanaal: de documentatieprior;
- het vrijgeven van een kanaal dat al bestond maar werd onderdrukt: de bibliotheektreffer, die er altijd al was maar niet werd vertrouwd;
- een betere combinatie van bestaande kanalen per kandidaat: de rangschikker, die vingerafdruk, fragmenten en analogen samen weegt.

**Waarom de filters faalden.** Alle drie de filters op de spectra vóór het model (E1a, E1b en QEC-1) verloren onder verstoring. Ze gooien zwakke pieken weg, en de rangschikker en het vingerafdruknetwerk gebruiken juist die zwakke pieken. Wat voor het oog ruis is, draagt gemiddeld toch informatie over de structuur.

QEC-1 faalde om een tweede, theoretische reden. Een herhalingscode met meerderheidsbeslissing heeft minstens drie onafhankelijke kopieën nodig. De openbare natuurproductspectra in de panelen hebben meestal één of twee spectra per adduct. Met twee kopieën is een echt fragment dat bij één energie hoort niet te onderscheiden van ruis. De les staat in hoofdstuk 58: zuiveren via redundantie heeft alleen zin bij echte energiereeksen, zoals die van de test (20/40/60 eV bij 70 procent van de moleculen). Daar is de route een expert per energie met een poort, niet een filter.

## Het totaalbeeld

| Bijdrage | Gemeten of afgeleid effect op het klassement | Basis |
|---|---:|---|
| Grotere referentiebibliotheek (1,02 miljoen spectra) | +0,029 tot +0,055 | Shapley op niveau B, vertaald |
| Vertrouwen in sterke treffers (τ = 0,7) | +0,041 tot +0,058 | Shapley op niveau B, vertaald |
| *Samen V4, gemeten* | **+0,086** | Niveau A |
| Documentatieprior | **+0,021** | Niveau A; niveau D: +0,033 |
| Twee vlaggen | +0,000 | Niveau A |
| Klassengemengde rangschikker R+fp met de V4-poort, in plaats van de fusiescore, zonder prior (V6 − V4) | **+0,035** | Niveau A; voorspeld +0,032 met de vertaling c3=0 |
| De V4-poort weghalen bovenop R+fp (V7 − V6) | **+0,005** (ruis) | Niveau A; ontwikkeldeel voorspelde 0 |
| **Totaal van 0,177 naar 0,303 (t/m V7, 21-11)** | **+0,126** | Niveau A (latere stappen V9–V15: zie hoofdstukken 94 en 97) |

Op de bouwstenen gemeten, maar nog niet op het klassement:

| Bouwsteen | Effect op de toets | Basis |
|---|---|---|
| Klassengemengde rangschikker met vingerafdruk (R+fp) | Holdout: klasse 2 +0,154, klasse 3 +0,146 tegen V4 | Niveau D, holdout |
| Documentatieprior bovenop R+fp | Ontwikkeldeel: +0,051 tot +0,076 per klasse | Niveau D, ontwikkeldeel |
| Vingerafdruknetwerk als kenmerk | +0,035 tot +0,043 per klasse bovenop de rangschikker | Niveau C |
| Vingerafdruknetwerk zelf | Isomeer-MRR 0,558, top-1 41,7%, RMSE −10,9% | Niveau E |
| Rangschikker en entropiepoort | Elke klasse +0,03 tot +0,10, schoon en verstoord | Niveau C |

De holdout heeft de rangschikker bevestigd, en het klassement inmiddels ook: V6 haalt 0,298 en V7 0,303. De eigen prior uit de PubChem-FTP van NCBI werd op het ontwikkeldeel geselecteerd. V8 (R+fp+V4 plus eigen prior) scoort officieel 0,294, binnen het vooraf vastgelegde venster 0,29–0,34 maar 0,021 onder de puntvoorspelling 0,315. Ten opzichte van V6 met dezelfde poort is dat −0,004. Deze publieke meting geeft geen bevestiging van de ontwikkelwinst voor de eigen prior; zij is op zichzelf te klein om het algemene effect te schatten.

Wat nog ontbreekt, is ook duidelijk. De tabellen bevatten geen onderdeel dat de juiste structuur in klasse 3 vaker in de kandidatenlijst brengt. Daar ligt, zoals hoofdstuk 47 beschrijft, het grootste deel van de afstand tot de top.

V6 maakt dat scherp. De rangschikker wint in klasse 3 net zoveel als in klasse 2, maar op het klassement telt alleen klasse 2. Zolang de juiste structuur niet in de lijst staat, levert een betere volgorde in klasse 3 niets op.

Het fusienotebook met de lijsten van een openbare pijplijn mikte op dat gat. Het is op 21 november ingetrokken onder het zero-trustbesluit en nooit ingediend *(status 23-11, eigenaar 14:00 UTC: buiten beschouwing tot de laatste dag, 14-12, alleen als GPU-capaciteit overblijft; zie hoofdstukken 45, 54, 55 en 58)*. De eigen routes naar klasse 3 zijn:

- de biochemische uitbreiding van natuurproducten (eigen bouw uit COCONUT, CC0);
- het eigen PubChem-kanaal met formulegrens (T10);
- op de server een eigen voorwaarts spectrummodel (backlog G5).

Pas een maatregel die de dekking in klasse 3 verhoogt, kan de score richting de goudgrens van ongeveer 0,504 brengen.
