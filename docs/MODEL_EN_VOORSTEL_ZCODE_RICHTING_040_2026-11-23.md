# Een eigen model van de score en voorstellen richting 0,40 — zcode, 23 november 2026

**Leeswijzer.** Dit is geen samenvatting van de paper. Het is een rekenmodel dat ik na het lezen van de resultaten- en theoriehoofdstukken heb opgebouwd, met alleen getallen die in het dossier of in de rapporten van vandaag staan. Hypothesen staan als hypothese gemerkt. Niets hier is gemeten op het klassement, behalve waar dat staat.

## 1. Het boekhouden is gekalibreerd, met één gratis parameter minder dan we dachten

Sinds V10 loopt het verhaal "de ontwikkelpanelen zijn 3× te optimistisch, de overdracht naar de test is een derde". Dat klopt voor de *ongecorrigeerde* T9-panelen. Maar de productie-code behandelt gegenereerde kandidaten al zoals de gecorrigeerde panelen: pop = ouder − 1, geen natuurproduct-vlag (`casmi_final.py` regel 153 en 269). Reken de V9→V10-stap na met de gecorrigeerde klasse-3-MRR van 0,037 en de klassegewichten 0,25/0,20/0,55:

$$0{,}25\cdot(-0{,}014)+0{,}20\cdot(-0{,}001)+0{,}55\cdot0{,}037=+0{,}017 \quad\text{tegen} +0{,}021 \text{ op het klassement}$$

Dat past binnen de ruis, zonder aanname over de test. **Het gecorrigeerde paneel is dus een voorspellend instrument: Δklassement ≈ Δontwikkel (gecorrigeerd).** Dat is vastgesteld voor één stap (expansie), niet voor het PubChem-kanaal. *(Bijgesteld op 24-11: het geldt alleen voor dekkingsstappen. Rangschikkingsstappen droegen voor 12 tot 45 procent over; zie sectie 9.)*

Gevolg voor de aanpak: we hoeven niet meer te gokken hoe het klassement reageert. We moeten +0,06 vinden op het gecorrigeerde paneel. De rest van dit document is de vraag waar.

## 2. Waar de punten zitten

Productie op het gecorrigeerde paneel: klasse 1 MRR 0,675, klasse 2 0,596, klasse 3 0,05. Daarmee: 0,25·0,675 + 0,20·0,596 + 0,55·0,05 = 0,316, tegen 0,341 officieel. De resterende ruimte per klasse, keer het gewicht:

| klasse | gewicht | MRR nu | ruimte × gewicht | wat +0,06 alleen zou kosten |
|---|---:|---:|---:|---|
| 1 (openbaar spectrum beschikbaar) | 0,25 | 0,675 | 0,081 | MRR naar 0,92 |
| 2 (structuur in catalogus, geen spectrum) | 0,20 | 0,596 | 0,081 | MRR naar 0,90 |
| 3 (structuur niet in catalogus) | 0,55 | 0,05 | 0,52 | MRR naar 0,16 |

Geen enkele bekende klasse kan het alleen. Rekenbaar is alleen een combinatie: klasse 1 +0,06, klasse 2 +0,06, klasse 3 +0,06 geeft 0,015 + 0,012 + 0,033 = 0,060. **Klasse 3 moet ruwweg verdubbelen tot verdrievoudigen, en de bekende klassen moeten elk een paar punten bijdoen.**

De klassegewichten zijn een aanname (hoofdstuk 6 zegt dat zelf). Als het aandeel "openbaar spectrum beschikbaar" in werkelijkheid groter is dan 25%, weegt klasse 1 zwaarder en wordt klasse-1-werk waardevoller. Het model staat of valt niet met de exacte gewichten: de rangorde van de hefbomen blijft dezelfde.

## 3. Klasse 3 is een product van drie factoren

$$a_3=\rho\cdot m_{\text{gegenereerd}}+\kappa\cdot m_{\text{teruggehaald}}$$

- **ρ, de regeneratiegraad: 0,24.** Twee stappen leverden één extra waarheid. Meer ouders (X8) leverden 0,000. T2 haalt de unie naar 0,34. ρ zit tegen zijn plafond voor één biochemische stap. **Stop ermee.**
- **m gegenereerd: 0,17.** Dat is de echte zwakte. De rangschikker herkent een waarheid zonder documentatie niet. H2a bracht klasse 3 van 0,051 naar 0,067, H2b (onbevestigd) naar 0,085.
- **κ·m teruggehaald: +0,013 op de klasse-3-MRR, dus +0,007 op het klassement.** Het PubChem-kanaal is op ontwikkel ±0,10 waard en op het klassement +0,007. De testmoleculen zonder catalogusplaats zijn slechter gedocumenteerd dan natuurproducten uit COCONUT. Het verbruik van vandaag (H1b) laat zien dat terughalen met een betere maat kan: recall@150 van 0,77 naar 0,96 op 316 identiteiten.

Plafond met eigen middelen in drie weken, als alles meezit: ρ 0,24 × m 0,40 = 0,096, plus 0,03 uit PubChem, is a₃ ≈ 0,13. Dan staat de totaalscore op 0,313 + 0,55·0,13 ≈ 0,38. **0,40 ligt aan de rand van wat klasse-3-werk alleen kan halen.**

## 4. De bekende klassen: een gewoon zoekprobleem met een bekend antwoord in de index

Voor klasse 1 staat het juiste antwoord in onze bibliotheek, met een spectrum van een andere bron, en toch is de MRR 0,675. Het veld lost dit op met een expliciet bibliotheekkanaal met poort (hoofdstuk 86 noemt die poort "precies de klasse-1-route"). Wij hebben de poort ingevouwen in de rangschikker en later geschrapt als overbodig. H2b laat zien dat er signaal onbenut bleef: klasse 1 +0,038 op beide suits. Hoofdstuk 6 beval zelf al twee regels aan die nooit zijn gebouwd: overeenstemming over meerdere onafhankelijke spectra, en de marge tot de op één na beste match.

## 5. Wat het veld heeft en wij niet

Voorgetrainde voorwaartse- en inverse modellen. Die kunnen we niet kopiëren (NIST). Eigen versies bestaan in aanleg: FPNet (v5 fold-veilig wordt nu getraind), T1-v2, de wereldmodellen. T1-v2 haalde zijn regel niet als vervangende rangschikker, maar als *kenmerk* is het interessante getal de paarnauwkeurigheid 0,775 tegen 0,758, met +0,045 op de structureel onafhankelijke deelverzameling: een signaal dat deels orthogonaal is.

## 6. Voorstellen, in volgorde van verwachte waarde

**Z1 — Bevestig H2b en bouw de klasse-1-regels.** H2b staat op +0,026 tot +0,031 op hergebruikte panelen. Eerst verse bevestiging op CONFIRM-200, zodra FPNet v5 klaar is. Daarna de twee regels uit hoofdstuk 6 als rangschikker-kenmerk. Verwachting als het bevestigd wordt: +0,02 tot +0,03. Kosten: één GPU-training (loopt), één paneelrun, één commit.

**Z2 — T1-v2 als rangschikker-kenmerk, niet als rangschikker.** Dit is de vervolgstap die in de T1-preregistratie staat en nooit is uitgevoerd: ΔS als kenmerk, toets op lijsten met bibliotheekscore onder 0,9, regel ≥ +0,005. Verwachting: +0,005 tot +0,015. Kosten: GPU-inferentie over de T2u-panelen, één analysis-kernel.

**Z3 — Meet waar het PubChem-kanaal vastloopt: terughalen of rangschikken.** Op de H1-panelen, per documentatiekwartiel van de waarheid: staat ze in de top-K (κ), en op welke plaats eindigt ze (m). Plus end-to-end op de Enveda-voorbeelden met de catalogusrij verwijderd, want dat is het dichtst bij het testdomein. Uitkomst bepaalt of Z4 nodig is. Verwachting: +0,005 tot +0,03, want het hele kanaal is nu +0,007 waard. Kosten: CPU, één middag, geen slot.

**Z4 — Alleen als Z3 "terughalen" zegt: een betere voorselectie** (de LLR/NP-likeness-maat van H1b) met een poort die klasse 1 en 2 beschermt.

**Z5 — Stoplijst.** Geen bijna-kopieën meer (V12, V14 en V15 zijn een familie; hoofdstuk 84 par. 5). Geen tweede generatiestap, geen extra ouders, geen rang-1-vergrendeling, geen staart-herordening, geen gelijkgewogen fusies van zwakke kanalen (X4). Allemaal negatief gemeten.

**Z6 — Slotbeleid.** Een slot alleen voor een kandidaat die (a) op gesloten panelen bevestigd is, (b) structureel anders is dan de zittende familie, (c) een vooraf vastgelegde verwachting heeft uit het gecorrigeerde paneel. Stappen onder 0,02 zijn op het klassement onzichtbaar: bank ze op het paneel en dien ze gecombineerd in.

## 7. Eerlijke verwachting

*(Geschreven op 23-11; bijgesteld op 24-11 in sectie 9 naar 0,35 tot 0,37.)*

Som van de verwachtingen: +0,030 tot +0,075, dus 0,37 tot 0,42, met als meest waarschijnlijke uitkomst 0,36 tot 0,38. 0,40 met eigen middelen is mogelijk, niet waarschijnlijk, in drie weken. De enige route waarvoor 0,48 of hoger al aangetoond is, is de fusie met de openbare pijplijn (venster 0,476–0,530), die de eigenaar tot de laatste dag heeft uitgesteld. Als 0,40 een hard doel is, is dat het rationele instrument; de eigen-middelen-route is de wetenschappelijk schone.

## 8. Z3 is gemeten (21:38 UTC): het verlies zit in aanleveren, niet in rangschikken op documentatie

`casmi26-h1-docstrata` verdeelt de 300 nieuwe waarheden van het H1-paneel naar route en documentatiekwartiel.

| groep | n | V12 (PC150): in top 25 / MRR | V14 (PCP300): in top 25 / MRR |
|---|---:|---|---|
| door geen enkele route aangeleverd | 48 | 0,000 / 0,000 | 0,000 / 0,000 |
| alleen via de expansie | 71 | 0,493 / 0,152 | 0,493 / 0,148 |
| via PubChem, laagst gedocumenteerd (mediaan 2,6) | 46 | 0,761 / 0,287 | 0,804 / 0,312 |
| via PubChem, hoogst gedocumenteerd (mediaan 10,4) | 45 | 0,600 / 0,323 | 0,778 / 0,425 |

Drie gevolgen voor de voorstellen:

1. **Z4 heeft weinig ruimte op de test.** Rangschikken hangt op het paneel nauwelijks af van documentatie (0,29 tegen 0,32). Dat de route op de test +0,013 waard is in plaats van +0,18, moet dus zitten in het aanleveren: een klein deel van de nieuwe teststructuren wordt bereikt. Een betere voorselectie helpt op het paneel (Gemini: recall@300 van 0,93 naar 0,98), maar op het test alleen als de structuren daar veel dieper in de voorselectie staan dan hier. Dit is een gevolgtrekking uit twee getallen, geen meting op de test.
2. **Z1 wordt de hoofdmoot.** De gegenereerde route heeft aantoonbare rangschikkingsruimte: van 71 geregenereerde waarheden haalt 49% de top 25, met MRR 0,31 daar. Zet men alle 71 in de top 25 op dat niveau, dan stijgt klasse 3 van 0,036 naar 0,073: +0,020 op de totaalscore.
3. **V14 en V15 zijn per groep gelezen.** V14 is nergens slechter dan V12 en beter in de drie hoogste kwartielen. V15 is in het laagste kwartiel iets slechter dan V12 (0,276 tegen 0,287).

De bijgewerkte verwachting: 0,37 tot 0,39, met 0,40 alleen als klasse 1 en 2 ook +0,02 bijdoen. *(Bijgesteld op 24-11 in sectie 9: 0,35 tot 0,37.)*

## 9. Bijstelling op 24 november: rangschikkingswinst krimpt, dekkingswinst niet

De scores van V14 tot en met V17 leveren een tweede kalibratiepunt, en het weerlegt een deel van mijn eigen verwachting. Ik voorspelde voor voorstel Z1 (de nieuw getrainde rangschikker) +0,02 tot +0,03. V16 bevat die rangschikker bovenop V14 en scoort +0,005.

| Stap | Winst op het ontwikkelpaneel | Winst op het klassement | Verhouding |
|---|---:|---:|---:|
| V9: eigen documentatieprior bovenop R+fp | +0,022 | +0,010 | 0,45 |
| V10: NP-expansie, gecorrigeerde behandeling | +0,017 | +0,021 | 1,2 |
| V14: PubChem-voorschot fp + 0,3·pop, K = 300 | +0,016 | +0,003 | 0,19 |
| V16: H2b-rangschikker bovenop V14 | +0,041 | +0,005 | 0,12 |

Bronnen: AUDIT-regels 1638, 1951, 2459 en 2460; klassementsstanden 0,303, 0,313, 0,334, 0,341, 0,344 en 0,349.

* **Elke stap apart is kleiner dan de ruis.** De gepaarde standaardfout van verwante inzendingen is ongeveer 0,012 (hoofdstuk 84). Geen enkele verhouding is op zichzelf bewezen; het is het patroon over vier stappen dat telt.
* **Alleen de dekkingsstap komt volledig terug.** V10 voegt kandidaten toe voor een klasse die daarvóór nul scoorde. De drie rangschikkingsstappen houden er 12 tot 45 procent van over.
* **Mijn zin "het gecorrigeerde paneel is een voorspellend instrument" geldt dus alleen voor dekkingsstappen.** Voor rangschikker-winst op hergebruikte natuurproductpanelen moet met een factor 0,1 tot 0,2 worden gerekend. Dat is dezelfde gevolgtrekking die Claude onafhankelijk in het dossier zette (overdracht 0,07 tot 0,33).

Gevolg voor 0,40:

* **Via rangschikken** is +0,05 niet te halen. Bij een factor 0,15 vraagt dat een ontwikkelwinst van +0,33. Het grootste enkele rangschikkingsresultaat tot nu toe is +0,041.
* **Via dekking** vraagt een ontwikkelwinst van +0,05 die volledig overdraagt. De dekkingsroute zit tegen zijn plafond: tweestaps-generatie, meer ouders en T2 leverden niets bruikbaars.
* **Bijgestelde verwachting met eigen middelen: 0,35 tot 0,37.** Mijn 0,37 tot 0,39 van gisteren was te hoog.

Wat wel volgt uit de tabel: elke volgende kandidaat moet eerst aantonen dat zijn ontwikkelwinst geen selectie-effect is op een hergebruikt paneel. Vers paneel vóór inzending is geen formaliteit; het is de enige maat die tot nu toe het klassement heeft voorspeld.

## 10. Wat ik zelf verkeerd zag bij het opbouwen, zodat niemand het herhaalt

Twee hypothesen heb ik laten vallen na controle. "De test bevat de Enveda-180-structuren": weerlegd, de organisatoren noemen dat een ander deel van de chemische ruimte. "COCONUT-structuren zijn bij ons geen rechtstreekse kandidaat": onjuist, de catalogus is `training_candidate_catalog.parquet` plus `coconut_catalog.parquet`. De afstand tot het veld zit dus niet in welke structuren we zien.
