# De CASMI-reeks 2012–2022 als theorie

## In gewone taal: wat eerdere edities ons al vertelden

CASMI 2026 is niet de eerste wedstrijd in kleine-molecuulidentificatie. De gedocumenteerde eerdere edities zijn die van 2012, 2013, 2014, 2016, 2017 en 2022. Elke editie stelde een iets andere vraag. Samen vormen ze een reeks natuurlijke experimenten: dezelfde soort taak, met wisselende regels over wat deelnemers kregen en wat ze mochten gebruiken.

Dit hoofdstuk leest die reeks als bewijs voor vier wetmatigheden en vertaalt ze naar toetsbare verwachtingen voor ons eigen werk. Hoofdstuk 95 behandelt CASMI 2022 en het NIST-beleid in detail; hier staat 2022 alleen in de vergelijking.

De bronnen zijn de overzichtsartikelen van de organisatoren en één latere heranalyse over vijf edities door de Amerikaanse EPA. Waar een getal alleen in de heranalyse staat, staat dat erbij. Voor CASMI 2014 en 2017 hebben we geen eigen overzichtsartikel van de organisatoren kunnen lezen; die edities kennen we hier alleen via de heranalyse.

## Wat per editie gevraagd en gemeten werd

| Editie | Taak en omvang | Wat deelnemers kregen | Maat | Kernuitslag |
|---|---|---|---|---|
| 2012 | LC-HRMS/MS: 14 uitdagingen voor formule en structuur; GC-MS: 16 | Spectra bij meerdere botsingsenergieën; geen kandidatenlijsten | Absolute rang in het slechtste geval | Bibliotheekzoeken won de structuurcategorie; geautomatiseerd plus expertkennis won de formulecategorie |
| 2013 | 16 unieke structuren (heranalyse) | Niet in eigen bron gelezen | Niet in eigen bron gelezen | Georganiseerd door een Japans team (aangekondigd in het artikel over 2012) |
| 2014 | 42 structuren met LC-MS (heranalyse) | Niet in eigen bron gelezen | Niet in eigen bron gelezen | Winnaar volgens de heranalyse: 57% eerste plaatsen, 71% in de top-5 |
| 2016 | 208 uitdagingen (188 stoffen), Q Exactive, plus 18 natuurstoffen in een aparte categorie | Spectra, precursor, ionmodus, retentietijd en een kandidatenlijst uit ChemSpider (±5 ppm) | Rang van de juiste kandidaat; medailles per uitdaging; top-1/top-10 | Alleen in-silico: ruim 30% eerste plaatsen; met metadata: 70% |
| 2017 | 243 structuren, gericht op natuurstoffen (heranalyse) | Niet in eigen bron gelezen | Niet in eigen bron gelezen | Winnaar volgens de heranalyse: 37% eerste plaatsen, 74% in de top-5 |
| 2022 | 500 doelen in twee groepen van 250, ruwe LC-MS/MS met retentietijd | Ruwe data, positieve en negatieve ESI | Beste antwoord per doel | Sterkste groepen: ongeveer een kwart van hun pogingen juist, bijvoorbeeld 58 van 228 (hoofdstuk 95) |

Drie verschuivingen springen eruit. De taak ging van een handvol zorgvuldig gekozen uitdagingen naar honderden. De organisatoren gaven in 2016 een kandidatenlijst, zodat alleen de rangschikking werd gemeten. En de doelgroep verschoof in 2017 naar natuurstoffen, de groep waar CASMI 2026 ook over gaat.

## Vier wetmatigheden

### 1. Een bibliotheekspectrum wint, als het er is

Het overzicht van 2012 is daar ondubbelzinnig over: geen geautomatiseerde methode kon in de structuurcategorie op tegen spectraal zoeken, "if the challenge was present in a spectral library". De winnaar van die categorie zocht in vier spectrale bibliotheken. De auteurs vatten het samen als "database searching is unbeatable for structure identification". Tegelijk gold: "Automated methods alone are still unlikely to rank the correct structure among the top candidates". Twee in-silico-inzendingen van de organisatoren zelf, MetFrag en MetFusion, hadden in de structuurcategorie een gemiddelde rang rond 300.

Voor ons is dit de theorie achter klasse 1. Een molecuul met een referentiespectrum is vrijwel opgelost (klasse 1 in hoofdstuk 49). De vraag die overblijft is hoeveel testmoleculen in een openbare bibliotheek staan maar niet in de trainingsdata. M3 (AUDIT, 24 november) mat dat voor MassBank 2026.11: 95% van de bruikbare identiteiten staat al in `train.parquet`. Alle 250 voorbeeldnatuurstoffen van de organisator, gemeten op het testinstrument, hebben al een openbaar spectrum in de trainingsdata. De organisator heeft de openbare bibliotheken dus vrijwel volledig opgenomen; meer referenties toevoegen is hier geen verborgen hefboom. GNPS kon vanaf Kaggle niet worden opgehaald en is niet gemeten.

*(Correctie 24-11, M3b.)* De voorbeeldnatuurstoffen staan met opzet in de trainingsdata. Daarom kan die meting niet zien of de organisator juist de verborgen testmoleculen uit de trainingsdata heeft gehaald. Een tweede meting (M3b, vooraf vastgelegd) keek daarom naar de 358 MassBank-identiteiten die ontbreken, en naar het jaar waarin hun spectra zijn gepubliceerd:

- **Tot en met 2022:** 4.130 identiteiten staan in de trainingsdata, 8 ontbreken.
- **2023:** 99,5% staat erin.
- **2024 en later:** de gaten zitten vrijwel allemaal in deze recente publicaties, vooral zware natuurstoffen rond 740 Da.

De gaten komen uit een paar bijdragers die de organisator grotendeels niet opnam: EAWAG voor 21%, MUI voor 30%, MLU voor 33% en Qingdao voor 7%. Daarnaast ontbreken recente aanvullingen binnen de grote Eawag-collectie.

De bronnen van natuurstofstandaarden staan wél vrijwel volledig in de trainingsdata: RIKEN, IPB Halle en mFam voor 98 tot 100%. Haalt een organisator testmoleculen weg die op de voorbeelden lijken, dan verwacht je juist bij die bronnen gaten, en die zijn er nauwelijks. Het patroon past dus bij onvolledig opgenomen bijdragers, niet bij het gericht weghalen van testmoleculen. Niet gemeten is uit welke jaren en van welke bijdragers de MassBank-spectra van de voorbeelden zelf komen. De vooraf vastgelegde regel sloeg formeel wel aan (153 gaten bleven over na aftrek van filter en nieuwe records), maar alleen omdat de grensdatum te laat was gekozen.

### 2. Documentatie wint bij "bekende onbekenden"

In 2016 kregen deelnemers een kandidatenlijst en mochten ze in categorie 3 alles gebruiken, inclusief literatuur- en referentietellingen. Het verschil was groot: ruim 30% eerste plaatsen voor de beste methoden op basis van fragmentatie alleen, 70% met metadata. De organisatoren schrijven dat referentietellingen "outperformed all individual metadata categories". Na de wedstrijd haalde een combinatie van MetFrag, CFM-ID, retentietijd en referenties 163 eerste plaatsen en 199 top-10-plaatsen op 208 uitdagingen.

De EPA-heranalyse bevestigt dit over vijf edities. Ze koppelde CFM-ID-voorspellingen aan het aantal databronnen per stof in de CompTox-database. In 2014 steeg het aantal eerste plaatsen daardoor van 9 naar 20 (van 42); in 2016 steeg het aandeel in de top-5 van 66% naar 94%. De auteurs concluderen: "Database boosting is critical for correct compound identification in many workflows".

Het organisatorenartikel concludeert dat de resultaten "clearly demonstrate the value of using metadata when identifying 'known unknowns'": stoffen die onbekend zijn voor de analist, maar wel in databases en literatuur staan. Precies daar werkt documentatie.

### 3. Bij natuurstoffen kan documentatie schaden

De EPA-heranalyse bevat één uitzondering, en die is voor ons de belangrijkste. Voor de natuurstofgerichte editie van 2017 daalde het aandeel in de top-5 door de documentatieterm, van 59% naar 53%. De auteurs: "This is the only dataset where the addition of metadata decreased performance". Ook PubChem-tellingen maakten het daar slechter.

Onze lezing, niet die van de auteurs: de documentatiebron en de doelgroep pasten niet bij elkaar. Een database die is opgebouwd rond milieu- en toxicologische stoffen geeft synthetische concurrenten met dezelfde massa veel bronnen. Een minder bestudeerde natuurstof krijgt er weinig. De prior duwt dan de verkeerde kandidaat omhoog.

### 4. Verschillende methoden vullen elkaar aan

Het overzicht van 2016 merkt op dat machine-learning- en chemiegebaseerde methoden "perform in complementary ways". De winnaar op aantal gewonnen uitdagingen (CSI:IOKR) was niet de methode met de meeste eerste plaatsen (CSI:FingerID). De beste combinatie na de wedstrijd was een samenstelling van vier informatiebronnen. Ook in 2012 won geen enkele methode alles: "Every participant topped at least one challenge".

## Een klein model: wanneer helpt een documentatieprior?

Wetmatigheden 2 en 3 lijken tegenstrijdig, maar volgen uit één eenvoudige regel. Neem een score per kandidaat:

$$
S(c) = s(c) + \beta\, d(c)
$$

met $s(c)$ het spectrale bewijs, $d(c)$ de logaritme van de documentatie en $\beta \ge 0$ het gewicht. Stel dat een concurrent $c$ spectraal een voorsprong $\Delta s = s(c) - s(t) > 0$ heeft op de waarheid $t$. De prior zet de waarheid alleen boven die concurrent als

$$
\beta\,\bigl(d(t) - d(c)\bigr) > \Delta s .
$$

Het teken van het effect hangt dus af van één vraag: is de waarheid gemiddeld beter gedocumenteerd dan de concurrenten die haar spectraal bedreigen?

- **Bekende onbekenden (2016).** De waarheden waren stoffen met een referentiestandaard, dus per definitie bestudeerd. De kandidatenlijsten uit ChemSpider bevatten veel obscure isomeren. $d(t) - d(c)$ is dan meestal positief, en de prior wint groot.
- **Natuurstoffen met een domeinvreemde documentatiebron (2017).** $d(t) - d(c)$ is vaak negatief, en de prior verliest.
- **Catalogusblinde deelconditie van klasse 3 (CASMI 2026).** Een gegenereerde structuur die in de bevroren documentatiebron ontbreekt, krijgt in die bron de minimumwaarde. Een positieve $\beta$ bevoordeelt dan een beter gedocumenteerde concurrent bij gelijk spectraal bewijs. Dit geldt niet automatisch voor iedere scaffold-holdout van klasse 3; zie hoofdstuk 136.

Het model voorspelt daarom geen vaste waarde van $\beta$. Het voorspelt een gewicht dat afhangt van de situatie: positief voor herkenning en catalogus, nul of zelfs negatief zodra de kandidaat buiten de catalogus valt. Dat is een routeringsvraag (hoofdstuk 108), geen afstelvraag.

## Wat onze eigen metingen hiervan bevestigen

Onze gegevens volgen dit patroon, met het voorbehoud dat het grotendeels hergebruikte ontwikkelpanelen zijn (hoofdstuk 112).

- **De prior werkt voor bekende stoffen.** De documentatieprior bovenop de geleerde rangschikker verbeterde de ontwikkelpanelen in klasse 1 (+0,051) en klasse 2 (+0,062). Op het klassement steeg V5 met de prior van 0,263 naar 0,284.
- **De catalogusvlag en de prior werken tegen nieuwe moleculen.** Na de correctie van de nieuwe waarheid wint een rangschikker zonder catalogusvlag in klasse 3 tot +0,16, maar verliest in klasse 2 0,07 tot 0,12 (hoofdstuk 112). De diagnose van H2b is dat vlag en prior catalogusconcurrenten bevoordelen. Dat is wetmatigheid 3 in onze eigen data.
- **Een ensemble lost het dilemma deels op.** Het H2b-ensemble combineert de productierangschikker met een rangschikker zonder catalogusvlag. Het won op beide ontwikkelsuites zonder verlies in klasse 1 of 2. Dat is wetmatigheid 4. V16 en V17 toetsten het op het klassement: V16 scoorde 0,349 en V17 0,347, beide binnen de vooraf vastgelegde bandbreedte (AUDIT, 24 november). De stap is kleiner dan de ruis van het klassement; het ensemble is dus in grootte bevestigd, maar het teken van het effect niet.
- **Documentatie in de voorselectie.** V14 liet documentatie meewegen in de PubChem-voorselectie en won +0,003 op V12, binnen het vooraf vastgelegde venster maar onder het oplossend vermogen van het klassement. In de ontwikkelproef waren de waarheden gedocumenteerde natuurstoffen; het model hierboven voorspelt dat het effect op echt nieuwe testmoleculen kleiner is.

## Van rang naar MRR@25: wat de maat verandert

De reeks laat ook zien hoe sterk de maat de strategie stuurt.

- **2012: absolute rang in het slechtste geval.** Een gelijke score met een concurrent telde als verlies, omdat de rang werd berekend als het aantal betere plus het aantal gelijke kandidaten. Een methode met veel gelijke scores werd dus gestraft. De organisatoren vonden deze maat "both simple and most realistic".
- **2016: medailles per uitdaging, naast top-1 en top-10.** Een winnaar kon worden aangewezen "even if no method ranked the correct candidate in the Top 1". De maat beloonde relatieve prestaties per uitdaging, niet de absolute kwaliteit van de lijst.
- **2022: het beste antwoord per doel.** Alleen de eerste plaats telde.
- **2026: MRR@25.** Een juiste tweede plaats levert nog 0,5 op, een vijfde plaats 0,2. Dat beloont goede lijsten, niet alleen goede eerste keuzes. Een prior die de waarheid van plaats 40 naar plaats 8 brengt, is onder MRR@25 waardevol en onder top-1 onzichtbaar.

Een gevolg voor de vergelijking: getallen uit eerdere edities zijn niet rechtstreeks om te rekenen naar een MRR@25. De heranalyse rapporteert top-1 en top-5; wij rapporteren MRR met een deterministische tiebreak (hoofdstuk 112).

## Kandidaten gegeven of zelf gemaakt

In 2016 kregen deelnemers de kandidatenlijst. Daarmee mat de wedstrijd zuiver de rangschikking. In 2012 en in CASMI 2026 maakt de deelnemer de lijst zelf. Dan gaat het niet meer alleen om rangschikken, maar ook om dekking: de juiste structuur moet eerst in de lijst staan.

Voor klasse 3 schrijven we dat als (hoofdstukken 83 en 112):

$$
m_3 = c \cdot r_K \cdot M
$$

met $c$ de dekking van de catalogus, $r_K$ de kans dat de voorselectie de waarheid binnen $K$ kandidaten houdt, en $M$ de MRR gegeven dat de waarheid in de lijst staat. De wedstrijd van 2016 mat alleen $M$, bij een vaste $c$ en $r_K$. Haar 70% eerste plaatsen is dus een bovengrens voor de rangschikking van gedocumenteerde stoffen, geen voorspelling voor een wedstrijd waarin je de lijst zelf maakt.

## Wat de reeks niet beantwoordt

- **Echte onbekenden.** De organisatoren van 2016 schrijven zelf: "The true 'unknown unknowns' remain to be evaluated in future CASMI contests." Klasse 3 van CASMI 2026 is precies die vraag. Er bestaat dus geen eerder wedstrijdgetal dat we als verwachting mogen overnemen.
- **Kleine aantallen.** De edities hadden 14 tot 243 uitdagingen, op verschillende instrumenten en met verschillende regels. Absolute percentages zijn tussen edities niet vergelijkbaar; alleen de richting van effecten binnen één editie is bruikbaar.
- **Heranalyse is geen wedstrijd.** De EPA-cijfers zijn achteraf berekend met een eigen kandidatenbron. Zij tonen het effect van documentatie, niet wat een deelnemer toen had kunnen halen.

## Toetsbare verwachtingen voor CASMI 2026

Uit de vier wetmatigheden volgen verwachtingen die we met eigen metingen kunnen toetsen. Elk heeft al een plek in het programma.

1. **Bibliotheken.** Als openbare bibliotheken testmoleculen bevatten die in de trainingsdata ontbreken, is dat de goedkoopste winst (wetmatigheid 1). M3 vond voor MassBank vrijwel geen ontbrekende identiteiten. M3b laat zien dat de gaten die er zijn bij recente publicaties horen, niet bij weggehaalde testmoleculen. Een klassementstoets met die spectra als extra referenties is voorgesteld, maar heeft een lage verwachte waarde. Winst in klasse 1 moet dus uit betere matching komen, niet uit meer referenties.
2. **Prior per route.** Een documentatieprior met één vast gewicht verliest in klasse 3 wat ze in klasse 2 wint (wetmatigheid 3 en het model). Een rangschikker die per route een ander gewicht gebruikt, moet op CONFIRM-200 klasse 3 verbeteren zonder klasse 2 te verliezen.
3. **Ensembles.** Een ensemble van rangschikkers met verschillende informatiekanalen moet elk afzonderlijk lid verslaan (wetmatigheid 4). H2b en H2e zijn daar de eerste ontwikkelbewijzen van. V16 (0,349) is de eerste toets op het klassement en de hoogste eigen score tot nu toe.
4. **Geen overdracht van absolute getallen.** We nemen geen percentage uit een eerdere editie over als verwachting voor het klassement. Vensters blijven gebaseerd op onze eigen gepaarde metingen.

## Bronnen bij dit hoofdstuk

- Schymanski, E. L. & Neumann, S. *The Critical Assessment of Small Molecule Identification (CASMI): Challenges and Solutions*. Metabolites 3(3), 517–538, 2013. https://doi.org/10.3390/metabo3030517
- Schymanski, E. L. & Neumann, S. *CASMI: And the Winner is ...*. Metabolites 3(2), 412–439, 2013. https://doi.org/10.3390/metabo3020412
- Schymanski, E. L. et al. *Critical Assessment of Small Molecule Identification 2016: automated methods*. Journal of Cheminformatics 9, 22, 2017. https://doi.org/10.1186/s13321-017-0207-1
- McEachran, A. D. et al. *Revisiting Five Years of CASMI Contests with EPA Identification Tools*. Metabolites 10(6), 260, 2020. https://doi.org/10.3390/metabo10060260
- CASMI 2022: officiële pagina en resultaten, zie hoofdstuk 95.
