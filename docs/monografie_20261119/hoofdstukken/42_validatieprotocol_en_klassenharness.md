# Een toetsopzet die op de verborgen test lijkt

## Het probleem dat deze opzet moest oplossen

Tot 19 november bestond er een groot en onverklaard verschil tussen de interne metingen en de officiële score. Een interne audit op 120 apart gehouden identiteiten gaf een MRR@25 van 0,609. Een later ontwikkelpanel gaf rond 0,40. Een strikt gereserveerd panel van 256 identiteiten gaf 0,405 voor het basismodel en 0,416 na herschikking met een voorwaarts fragmentatiemodel. De officiële publieke score van dezelfde modelfamilie was 0,177.

Zo'n verschil is in een wedstrijd met een verborgen testset geen bijzonderheid, maar het is wel een waarschuwing. Het betekent dat de interne metingen iets anders meten dan de wedstrijd. Elke verbetering die op zo'n interne meting wordt gekozen, kan op de verborgen test neutraal of zelfs schadelijk uitvallen. Een team dat dit niet oplost, optimaliseert met grote precisie de verkeerde grootheid.

Dit hoofdstuk beschrijft de diagnose van dat verschil, de bouw van een toetsopzet die wel op de verborgen test lijkt, de gemeten resultaten van de eerste versie, en de manier waarop de onzekerheid in de vertaling naar de wedstrijdscore is gerapporteerd. Het hoofdstuk bevat ook een expliciete beschrijving van een keuze die achteraf is gemaakt, omdat die keuze de interpretatie van de resultaten beïnvloedt.

## De structuur van de verborgen test

De wedstrijdorganisatie beschrijft de testmoleculen als natuurproducten, gemeten op een timsTOF-instrument met ionmobiliteit. De organisatie maakt de verdeling over soorten moleculen niet bekend, maar deelnemers hebben in het forum een driedeling voorgesteld die met de beschikbare informatie overeenkomt.

**Klasse 1.** Van het testmolecuul bestaat een spectrum in de openbare trainingsbibliotheken, gemeten op een ander instrument. De juiste structuur staat in de trainingscatalogus. Een directe bibliotheekzoektocht kan het molecuul in principe vinden, maar moet daarvoor een spectrum van een ander instrumenttype herkennen.

**Klasse 2.** Van het testmolecuul bestaat geen openbaar spectrum, maar de structuur staat wel in een openbare structuurdatabase, zoals COCONUT of PubChem. Het model moet de structuur dan vinden zonder directe spectrale referentie, via analogen, fragmentatie of voorspelde deelstructuren.

**Klasse 3.** Van het testmolecuul bestaat geen openbaar spectrum, en het lijkt weinig op structuren waarvan wel spectra bestaan. Afhankelijk van de definitie staat het molecuul in een database of is het geheel nieuw.

Een forumdeelnemer schatte op basis van meerdere inzendingen de aandelen op ruwweg 28, 20 en 52 procent. Een andere deelnemer kwam voor klasse 1 lager uit, rond 16 procent. Deze schattingen zijn onzeker, maar de driedeling zelf is het belangrijkste inzicht: de verborgen test is een mengsel van situaties die elk een ander onderdeel van het model belasten.

## Waarom de eerdere panels een andere vraag stelden

Met deze driedeling werd zichtbaar wat er aan de eerdere toetsing ontbrak. De validatieprocedure van het project verborg bij elk evaluatiemolecuul **alle** spectra van de ware identiteit uit de referentiebibliotheek. Dat simuleert uitsluitend klasse 2. Klasse 1, waarin juist een spectrum van een ander instrument beschikbaar is, kwam in de evaluatie nooit voor. Tegelijk stond de ware structuur altijd in de kandidatencatalogus, omdat alle trainingsstructuren in de catalogus zaten. De dekking van de catalogus was per constructie honderd procent.

Daarbij kwam een tweede, subtieler probleem. De lerende rangschikker was getraind op kenmerken die met dezelfde procedure waren berekend. Een van die kenmerken was de spectrale overeenkomst tussen het querymolecuul en de bibliotheekspectra van de kandidaat zelf. Omdat de ware identiteit in de training altijd uit de bibliotheek was verwijderd, was dit kenmerk voor de juiste kandidaat altijd ongeveer nul. Het model heeft nooit gezien dat een sterke directe bibliotheektreffer een aanwijzing is voor de juiste identiteit. In klasse 1 van de echte test, waar die treffer wel bestaat, weet het model daar niets mee te doen. Dit is een klassieke mismatch tussen training en gebruik.

Een derde probleem lag in de referentiebibliotheek zelf. De productieversie hield per identiteit en ionisatiemodus één spectrum aan, en nam daarvan een willekeurige steekproef van 120.000. De trainingscatalogus bevat 275.810 identiteiten. Ruwweg de helft van de stoffen die in principe direct herkend zouden kunnen worden, had daardoor geen enkel referentiespectrum in het systeem. En waar wel een spectrum aanwezig was, was het er maar één, terwijl herkenning over instrumenten heen juist baat heeft bij meerdere spectra bij verschillende botsingsenergieën.

## De opzet van de klassengesimuleerde toets

De nieuwe toetsopzet bootst de drie klassen na op identiteiten die de bevroren rangschikker nooit heeft gezien. Haar onderdelen zijn de volgende.

**Identiteitspools.** De pool S1 bestaat uit stoffen uit de enveda-np-examples-bibliotheek: natuurproducten gemeten op timsTOF, die ook spectra in andere openbare bibliotheken hebben. Dit is de pool die het dichtst bij de testmoleculen staat en die klasse 1 mogelijk maakt. De pool S2 bestaat uit stoffen die alleen in de enveda-180-bibliotheek voorkomen en dus nergens anders een openbaar spectrum hebben. Dit is de pool die het meest op klasse 2 en 3 lijkt. Alle identiteiten waarop de bevroren rangschikker is ontwikkeld of geaudit, in totaal 276, zijn uitgesloten.

**Querysamenstelling.** Elke query bestaat uit één tot enkele timsTOF-spectra van dezelfde identiteit. Het aantal spectra per query wordt getrokken uit de verdeling van het aantal spectra per molecuul in de zichtbare testset, gemiddeld 3,03. De adducten zijn beperkt tot de zeven die in de testset voorkomen. Voor S1 worden per identiteit twee onafhankelijke trekkingen gedaan, omdat deze pool klein is en de variatie tussen trekkingen anders de meting domineert.

**Bibliotheekvarianten.** Alle bibliotheken volgen de prioriteringsregel van de productieversie, maar eerst worden de timsTOF-spectra van de evaluatie-identiteiten verwijderd. Dat bootst de echte situatie na, waarin het testspectrum zelf niet in de bibliotheek staat. Er zijn drie varianten: de productieversie met 120.000 spectra en één spectrum per identiteit en modus; een volledige versie zonder plafond met 371.640 spectra; en een meervoudige versie met maximaal drie spectra per identiteit en modus, in totaal 1.024.092 spectra.

**Klassensimulatie per query.** Voor klasse 1 blijven de openbare spectra van de ware identiteit in de bibliotheek. Een query telt alleen voor klasse 1 mee als de identiteit werkelijk openbare spectra heeft. Voor klasse 2 worden alle spectra van de ware identiteit verborgen. Voor klasse 3 worden bovendien alle spectra verborgen van structuren met een Tanimoto-overeenkomst van 0,7 of meer met de ware structuur.

**Dekkingscorrectie.** In klasse 2 en 3 van de echte test staan de structuren niet in de trainingscatalogus. In de toetsopzet staan ze daar wel, omdat ze uit de trainingsdata komen. Voor een eerlijke vergelijking wordt daarom naast de ruwe score ook een gecorrigeerde score gerapporteerd, waarin een molecuul alleen meetelt als zijn structuur ook in COCONUT voorkomt.

**Scoringsregels.** De productiefusie combineert een analoge-zoekscore en de rangschikker in een verhouding van 25 tot 75 via reciproke rangfusie. Daarnaast is een eenvoudige regel getest die vooraf is vastgelegd: als de beste directe bibliotheekovereenkomst van een kandidaat 0,7 of hoger is, gaat die kandidaat naar de top. Diagnostisch zijn ook de analoge score alleen, de rangschikker alleen en andere drempels berekend. Die diagnostische varianten zijn nooit voor selectie gebruikt.

**Verstoringen.** Elke query is ook verwerkt in een verstoorde versie: twintig procent van de pieken weggelaten, de m/z-waarden met 3 ppm verschoven, de intensiteiten log-normaal verstoord met spreiding 0,3, tien procent willekeurige extra pieken toegevoegd, en de precursormassa met 2 ppm verschoven.

**Statistiek.** De eenheid van analyse is de identiteit. Bij twee trekkingen wordt eerst binnen de identiteit gemiddeld. Verschillen tussen varianten zijn gepaard berekend op dezelfde identiteiten, met een bootstrap van 4.000 trekkingen voor het 95-procentsinterval.

## De gemeten resultaten

De eerste versie van de toetsopzet verwerkte 417 querygroepen in beide condities in 3.197 seconden op een Kaggle-processor. De S1-pool bevatte 110 identiteiten, de S2-pool 197.

### Klasse 1: directe herkenning over instrumenten heen

| Variant | MRR@25 | Top-1 | Verschil met productie (95%-interval) |
|---|---:|---:|---|
| Productie: 120k, één spectrum, fusie | 0,394 | 23,6% | – |
| Volledige bibliotheek, fusie | 0,356 | 19,1% | −0,038 [−0,096; +0,017] |
| Volledige bibliotheek, treffer-regel 0,7 | 0,698 | 61,4% | +0,304 [+0,231; +0,380] |
| Meervoudige bibliotheek, treffer-regel 0,7 | **0,744** | **64,5%** | **+0,350 [+0,275; +0,429]** |

Dit is het grootste effect dat in het project is gemeten. Het bevestigt de twee diagnoses tegelijk. Een grotere bibliotheek alleen helpt niet. De score daalt zelfs licht, omdat de rangschikker de nu beschikbare directe treffers niet vertrouwt en de extra spectra extra afleiders opleveren. Alleen de combinatie van een bibliotheek waarin de identiteit daadwerkelijk aanwezig is en een regel die een sterke treffer vertrouwt, levert de winst. In de productiebibliotheek was de ware identiteit maar voor 48 procent van de klasse-1-gevallen aanwezig. In de volledige en meervoudige bibliotheek is dat honderd procent.

Een diagnostische waarneming bevestigt het beeld. De analoge zoekscore alleen haalde in klasse 1 een MRR van 0,517, hoger dan de productiefusie. De rangschikker haalde alleen 0,376. De fusie, die de rangschikker drie keer zo zwaar weegt, verliest dus juist in de situatie waarin de directe bibliotheekinformatie het sterkst is.

### Klasse 2 en 3: geen spectrum van de ware stof

| Variant | S1 klasse 2 | S2 klasse 2 | S1 klasse 3 | S2 klasse 3 |
|---|---:|---:|---:|---:|
| Productie | 0,410 | 0,777 | 0,381 | 0,777 |
| Meervoudige bibliotheek, fusie | 0,489 | 0,870 | 0,452 | 0,854 |
| Meervoudige bibliotheek, treffer-regel | 0,410 | 0,696 | 0,395 | 0,693 |

In deze klassen helpt een grotere bibliotheek op een andere manier. Er zijn meer analoge stoffen beschikbaar waarvan de structuur op de ware structuur lijkt, en de analoge zoekscore wordt daardoor informatiever. De winst van de meervoudige bibliotheek met de gewone fusie is +0,080 op S1 klasse 2 [+0,035; +0,127] en +0,093 op S2 klasse 2 [+0,053; +0,134]. Beide intervallen sluiten nul uit.

De treffer-regel heeft hier een prijs. Als de ware stof geen spectrum in de bibliotheek heeft, kan een isomeer met een sterk gelijkend spectrum boven de drempel komen, en dan haalt de regel het verkeerde molecuul naar de top. Op S1 klasse 2 kost de regel 0,080 ten opzichte van de meervoudige bibliotheek met gewone fusie, op S2 zelfs 0,17. Dit is het belangrijkste open probleem van de huidige aanpak: een treffer-regel die in klasse 1 groot wint en in klasse 2 en 3 minder verliest.

Een tweede waarneming betreft de dekking. Geen enkele van de 197 S2-identiteiten bleek in COCONUT voor te komen. De ruwe scores voor S2 zijn hoog, maar in de echte test zouden zulke structuren zonder een andere database niet bereikbaar zijn. Dit illustreert de factorisatie uit hoofdstuk 5: de verwachte score is het product van de kans dat de juiste structuur in de kandidatenlijst staat en de kwaliteit van de ordening binnen die lijst. Een goede ordening helpt niets voor moleculen die niet in de lijst staan.

### Robuustheid onder verstoring

In de verstoorde conditie verliezen alle varianten iets. De meervoudige bibliotheek met gewone fusie is het stabielst: op S1 klasse 2 daalt zij van 0,489 naar 0,443. De treffer-regel is gevoeliger voor ruis. In klasse 1 daalt de meervoudige bibliotheek met treffer-regel van 0,744 naar 0,598, omdat weggevallen pieken en intensiteitsruis echte treffers onder de drempel van 0,7 duwen. De winst ten opzichte van productie blijft met +0,209 [+0,147; +0,272] echter ruim positief. De productieversie zelf verandert in klasse 1 nauwelijks, van 0,394 naar 0,389. Zij gebruikt de bibliotheekinformatie zo weinig dat zij er ook weinig van kan verliezen.

## De vertaling naar de wedstrijdscore, en een achteraf gemaakte keuze

Om de resultaten per klasse te vertalen naar een verwachting voor de wedstrijd, is een mengformule nodig met de aandelen van de drie klassen. In de code van de toetsopzet is vóór het zien van de resultaten de volgende formule vastgelegd: 0,28 maal klasse 1 uit S1, plus 0,20 maal klasse 2 uit S2 met dekkingscorrectie, plus 0,52 maal klasse 3 uit S2 met dekkingscorrectie.

Deze vooraf vastgelegde formule gaf voor de productieversie 0,110. De werkelijke officiële score is 0,177. De formule onderschat de productieversie dus aanzienlijk, vooral omdat de dekkingscorrectie op S2 alles op nul zet.

**Na het zien van de resultaten** zijn twee alternatieve formules geformuleerd. In de eerste wordt aangenomen dat de ware structuur in klasse 3 niet in de catalogus staat, zodat klasse 3 nul bijdraagt, en wordt klasse 2 uit S1 met dekkingscorrectie genomen. Die formule gaf voor de productieversie 0,190, dicht bij de werkelijke 0,177. In de tweede wordt ook klasse 3 uit S1 met dekkingscorrectie genomen. Die gaf 0,384.

Het is verleidelijk de eerste alternatieve formule als gekalibreerd te presenteren, omdat zij de bekende score goed benadert. Dat zou echter een fout zijn. Er is één bekend punt op het leaderboard en er is vrijheid in de keuze van de formule. Met één punt en een vrije keuze is een goede overeenkomst geen bewijs. Daarom worden alle drie de formules naast elkaar gerapporteerd, met de expliciete vermelding welke vooraf en welke achteraf is gekozen.

| Variant | Vooraf vastgelegd | Klasse 3 = 0 | Klasse 3 uit S1 |
|---|---:|---:|---:|
| Productie | 0,110 / 0,109 | 0,190 / 0,183 | 0,384 / 0,360 |
| Bibliotheek 120k + treffer-regel | 0,146 / 0,126 | 0,225 / 0,199 | 0,414 / 0,375 |
| Volledige bibliotheek + treffer-regel | 0,195 / 0,148 | 0,273 / 0,225 | 0,468 / 0,413 |
| Meervoudige bibliotheek + fusie | 0,094 / 0,104 | 0,190 / 0,191 | 0,420 / 0,402 |
| Meervoudige bibliotheek + treffer-regel | **0,208 / 0,167** | **0,289 / 0,244** | **0,489 / 0,440** |

De eerste waarde in elke cel is de schone conditie, de tweede de verstoorde.

Wat wel standhoudt, is de **ordening**: de meervoudige bibliotheek met treffer-regel staat onder alle drie de formules en in beide condities bovenaan. Het verschil met productie ligt tussen +0,06 en +0,11. De meervoudige bibliotheek met gewone fusie is daarentegen niet robuust beter dan productie: onder de vooraf vastgelegde formule is zij slechter, onder de andere twee gelijk of beter. Dit onderscheid tussen een robuuste en een formule-afhankelijke conclusie is de kern van de rapportage.

## Een vooraf vastgelegde voorspelling voor de wedstrijd

Op basis van deze resultaten is de meervoudige bibliotheek met treffer-regel, aangeduid als V4, als inzendingskandidaat gebouwd. De bibliotheek van ruim een miljoen spectra wordt tijdens de uitvoering uit de trainingsdata opgebouwd, in ongeveer acht en een halve minuut. De nieuwe code is eerst getoetst op gelijkheid met de productieversie: op acht moleculen gaf het nieuwe zoekpad met de oude bibliotheek exact dezelfde top 25 als de productiecode. De volledige uitvoering op de zichtbare testset verwerkte 400 moleculen en 1.213 spectra in 2.281 seconden, zonder terugval op het vereenvoudigde pad.

Vóór de officiële inzending is een verwachtingsvenster vastgelegd: een publieke score tussen 0,22 en 0,31. Dat venster is de bekende score van 0,177 plus de spreiding van de verwachte winst over de drie formules, verbreed met de ruis die bij ongeveer 130 publieke moleculen hoort. Met toestemming van de eigenaar is V4 op 19 november ingediend als inzending 58563078.

Dit venster heeft een specifieke functie. Het maakt de inzending tot een toets van de toetsopzet zelf. Valt de score binnen het venster, dan gedraagt de toetsopzet zich zoals een test-achtige validatie zich moet gedragen, en kunnen vervolgstappen op deze opzet worden gekozen. Valt de score erbuiten, dan lijkt de toetsopzet niet genoeg op de verborgen test, en moet die eerst worden hersteld voordat verdere verbeteringen erop worden afgestemd. Een tweede punt op het leaderboard maakt het bovendien mogelijk de klassenaandelen te schatten, omdat twee vergelijkingen met bekende uitkomsten meer informatie geven dan één.

## De uitkomst: een prospectieve bevestiging

Inzending 58563078 kreeg een publieke MRR@25 van **0,263**, zonder foutmelding bij de verborgen heruitvoering. Ten opzichte van de vorige score van 0,177 is dat een absolute stijging van 0,086 en een relatieve stijging van 48,6 procent. De score ligt binnen het vooraf vastgelegde venster van 0,22 tot 0,31.

De wetenschappelijke betekenis van deze uitkomst gaat verder dan de stijging zelf. Voor het eerst in dit project is een voorspelling over de wedstrijdscore vóór de inzending vastgelegd en daarna door de wedstrijd bevestigd. Alle eerdere interne metingen lagen ver boven de officiële score: 0,609, 0,40 en 0,416 tegenover 0,177. Deze toetsopzet voorspelde een score die werkelijk werd gehaald. Daarmee is zij de eerste interne maat in het project die aantoonbaar op de verborgen test lijkt. Dat rechtvaardigt het om vervolgstappen op deze opzet te kiezen, onder de voorwaarde dat de scheiding tussen ontwikkeling en bevestiging behouden blijft.

Met twee leaderboardpunten zijn de klassenaandelen voorzichtig te schatten. Stel dat klasse 3 in de huidige catalogus niet bereikbaar is en dus nul bijdraagt. Dan geven de klassenwaarden van productie en V4 twee vergelijkingen voor het aandeel van klasse 1 en klasse 2. Met de waarden uit de schone conditie komt de oplossing uit op ongeveer 25 procent klasse 1 en 20 procent klasse 2. Met de waarden uit de verstoorde conditie wordt dat ongeveer 41 en 5 procent. De werkelijke meetruis van de testset ligt vermoedelijk tussen beide condities in, en elke leaderboardscore heeft bij ongeveer 130 moleculen zelf een onzekerheid van ongeveer 0,02. Deze aandelen zijn daarom aanwijzingen en geen schattingen. Zij komen wel overeen met de forumschatting van 28, 20 en 52 procent, en zij bevestigen dat klasse 1 een substantieel deel van de test uitmaakt.

Wat de uitkomst ook laat zien, is de afstand die overblijft. De gouden grens ligt rond 0,504. Met V4 op 0,263 was op dat moment het grootste deel van die afstand nog niet overbrugd. Daarna volgde V5 met 0,284 (hoofdstuk 47), en de rangschikker R+fp werd op de holdout van het natuurproductprotocol bevestigd (hoofdstuk 49). Volgens de klassenanalyse ligt de resterende winst vooral in klasse 2 en 3: betere ordening van isomeren zonder directe bibliotheektreffer, en betere dekking van structuren die niet in de huidige catalogus staan. De tweede versie van de toetsopzet en de vingerafdruknetwerken uit hoofdstuk 43 richten zich precies daarop.

## De tweede versie van de toetsopzet

De eerste versie liet drie beperkingen zien die in de tweede versie zijn aangepakt.

De S1-pool met 110 identiteiten is klein voor klasse-1-uitspraken. De tweede versie voegt een pool S1b toe: stoffen uit de enveda-180-bibliotheek die ook in andere openbare bibliotheken een spectrum hebben. Zij zijn timsTOF-gemeten en klasse-1-geschikt, en vergroten de pool aanzienlijk.

De eerste versie gebruikte alle identiteiten tegelijk voor ontwikkeling en meting. De tweede versie splitst elke pool op basis van een hash van de identiteit in drie delen: een ontwikkeldeel waarop keuzes worden gemaakt, een bevestigingsdeel dat pas na het bevriezen van alle keuzes één keer wordt geopend, en een trainingsdeel waarop een nieuwe rangschikker kan worden getraind. De S1-identiteiten uit de eerste versie zijn verdeeld over ontwikkeling en bevestiging; omdat hun uitkomsten in de eerste versie al gezien zijn, wordt dat bij de rapportage vermeld.

De eerste versie berekende per variant alleen de eindrang van de ware structuur. De tweede versie slaat per kandidaat alle kenmerken op: de directe bibliotheekovereenkomsten, de marge tot de tweede beste treffer, het aantal spectra met een treffer boven de drempel, een entropie-overeenkomst volgens Li en collega's, de oude en nieuwe fragmentkenmerken, de descriptoren, de score van de bevroren rangschikker en de fusiescore. Nieuwe scoringsregels en een nieuw getrainde rangschikker kunnen daardoor op dezelfde kandidaatpanelen worden geëvalueerd zonder de dure berekeningen te herhalen.

De selectieregel voor de tweede versie is vóór het zien van resultaten in de analysecode vastgelegd. Het doel is de kleinste winst ten opzichte van V4 over de drie mengformules, op de schone ontwikkeldata. De nevenvoorwaarden zijn dat de winst in de verstoorde conditie niet negatief is en dat geen enkele combinatie van pool en klasse meer dan 0,03 verliest ten opzichte van V4. Alleen de winnaar, V4 en de productieversie worden daarna op het bevestigingsdeel gemeten.

## Wat deze opzet wel en niet kan

De klassengesimuleerde toetsopzet is een benadering, geen kopie, van de verborgen test. Vier beperkingen zijn expliciet.

De klassenaandelen zijn onbekend. De toetsopzet meet per klasse, maar de vertaling naar één getal hangt af van aandelen die alleen uit leaderboardscores kunnen worden geschat. Daarom worden alle formules gerapporteerd, en wordt de nadruk gelegd op conclusies die onder alle formules standhouden.

De dekking van klasse 2 en 3 is benaderd. De correctie op COCONUT-aanwezigheid gaat ervan uit dat de catalogus van de echte test overeenkomt met training plus COCONUT. Als een deel van de testmoleculen alleen in PubChem staat, onderschat de correctie de bereikbaarheid. Het forum suggereert echter dat uitbreiding met PubChem op het leaderboard eerder schaadt dan helpt, omdat het meer afleiders dan oplossingen toevoegt.

De verstoringen zijn synthetisch. Zij testen de gevoeligheid voor ontbrekende pieken, ruis en massafouten, maar zij zijn geen echte metingen. De werkelijke verschillen tussen timsTOF en andere instrumenten, in fragmentatie-efficiëntie en relatieve intensiteiten, worden alleen in klasse 1 werkelijk getoetst, omdat daar timsTOF-queries met spectra van andere instrumenten worden vergeleken.

De vooropgezette pre-registratie is intern. Zij is vastgelegd in de code, de documentatie en het versieregister vóór het openen van de resultaten, maar niet bij een onafhankelijke derde. Voor een wetenschappelijke publicatie zou een externe registratie de bewijskracht verhogen.

Binnen deze grenzen is de opzet een wezenlijke stap. Zij verklaart het verschil tussen interne en officiële scores, zij legt de grootste fout in het systeem bloot, en zij levert een kandidaat op waarvan de verwachte winst vooraf is vastgelegd en door de wedstrijd zelf kan worden getoetst.

## Een tweede ontdekking: de verkeerde chemie in de toetsopzet

De derde versie van de toetsopzet vergrootte de pool voor klasse 1 met stoffen uit de enveda-180-bibliotheek die ook in openbare bibliotheken voorkomen, en gebruikte enveda-180-stoffen zonder openbaar spectrum als benadering voor klasse 2 en 3. Kort daarna verscheen in de wedstrijdbeschrijving een zin die die keuze ondergroef: enveda-180 bestaat uit synthetische, geneesmiddelachtige screeningstoffen, "een ander gebied van de chemische ruimte dan de testmoleculen". De testmoleculen zijn natuurproducten.

Een parallel werkende tweede agent, Codex, trok daaruit dezelfde conclusie en bouwde een vangrail in de analysecode. Resultaten op de derde versie gelden voortaan uitsluitend als ontwikkelbewijs. Het bevestigingsdeel wordt niet geopend, en geen enkele modelkeuze mag op deze panelen alleen worden gebaseerd. Dit is een voorbeeld van wat een tweede paar ogen in een geautomatiseerd onderzoeksproces kan opleveren: de vangrail voorkwam dat een mogelijk gunstige maar domeinvreemde uitkomst als bewijs werd gebruikt.

De ontwikkelresultaten zijn wel leerzaam als richting. De klassengemengde rangschikker, een LightGBM-model met het LambdaRank-doel en getraind op panelen van alle drie de klassen, verbeterde de reciproke rang in klasse 2 en 3 met ongeveer 0,15 tot 0,19 ten opzichte van V4. In klasse 1 verloor hij 0,026, omdat hij een directe bibliotheektreffer minder absoluut vertrouwt dan de vaste regel. Met de foldveilige kenmerken van het vingerafdruknetwerk erbij verbeterde hij in alle drie de klassen ten opzichte van V4. Klasse 1 ging van 0,834 naar 0,847, klasse 2 van 0,616 naar 0,820 en klasse 3 van 0,612 naar 0,802. Ook het panel van isomeren verbeterde, van 0,712 naar 0,839. De vingerafdrukkenmerken voegden daarbij 0,035 tot 0,043 per klasse toe aan de rangschikker zonder die kenmerken.

Twee onderdelen voegden op deze panelen niets of weinig toe. De tweede versie van de fragmentkenmerken, met ringbreuken en spaarzaamheid, veranderde de score niet merkbaar. Dat komt waarschijnlijk doordat de bevroren rangschikker, die als kenmerk meedoet, al een groot deel van de fragmentinformatie bevat: zij droeg 61 procent van de informatiewinst. De entropie-overeenkomst voegde vooral in klasse 1 iets toe.

## De vierde versie: een protocol voor natuurproducten

De vierde versie vervangt de domeinvreemde pools door een natuurproductprotocol met een nieuwe, ongebruikte holdout. De identiteiten zijn stoffen met spectra in de openbare bibliotheken riken, gnps, massbank, mona, msdial, spectraverse en masaryk, waarvan de structuur in COCONUT staat. Alle enveda-180-stoffen, de ontwikkelidentiteiten van de bevroren rangschikker en de enveda-np-examples zijn uitgesloten. Een hash van de identiteit verdeelt de pool in vijftien procent ontwikkeling, vijftien procent holdout en zeventig procent training, met plafonds van 300, 300 en 1.200 identiteiten.

Een nieuw probleem vroeg een nieuwe maatregel. In de vorige versies kwamen de queryspectra uit de timsTOF-bibliotheken van Enveda, en die waren eenvoudig uit de referentiebibliotheek te verwijderen. Nu komen de queries uit openbare bibliotheken, waarvan de spectra juist de referentiebibliotheek vormen. Zonder ingreep zou elke query zichzelf terugvinden. Daarom worden voor elke identiteit alle spectra uit de bibliotheek waaruit de query komt, uit de referentie verwijderd. Klasse 1 telt alleen mee als de identiteit ook spectra in een andere bibliotheek heeft. De queries zijn daardoor niet op het testinstrument gemeten. De chemie klopt nu wel, en het instrumentverschil wordt een bewuste, gedocumenteerde beperking in plaats van een verborgen domeinfout.

Het vingerafdruknetwerk dat de kenmerken voor deze panelen levert, is opnieuw getraind zonder de 1.910 identiteiten van de vierde versie. De selectieregel is vóór elk resultaat vastgelegd. Ontwikkeling bepaalt de winnaar, en de holdout wordt één keer geopend voor de winnaar, V4 en de productieversie. Een addendum, ook vóór elk resultaat vastgelegd, voegt de combinatie van elke rangschikker met de beste entropie-gestuurde regel voor sterke treffers toe.

## Blootstelling: wat een voorgetraind netwerk al heeft gezien

Bij de opbouw van de vierde versie stuitten de twee agenten van dit project onafhankelijk van elkaar op hetzelfde risico. Het vingerafdruknetwerk wordt getraind op vrijwel alle openbare spectra. Elke nieuwe toetsset die uit diezelfde openbare bibliotheken wordt getrokken, bevat dus stoffen die het netwerk al heeft gezien. Codex inventariseerde de omvang. Van 22.794 kandidaat-natuurproducten uit GNPS, RIKEN, MoNA en MassBank waren er slechts 253 expliciet uit de training van het oorspronkelijke netwerk gehouden. Voor de overige 22.541 kon het netwerk de structuur in training of bij de keuze van het beste tijdperk hebben gebruikt.

Hoe groot dat effect exact is, is in de projectartefacten niet gemeten: een top-1-vergelijking van geziene tegen ongeziene structuuren bestaat niet in de rapporten (de eerder hier genoemde 97 en 40 procent waren tot geen artefact herleidbaar; correctie 21-11, zie docs/BETWISTING_MONOGRAFIE_ZCODE_2026-11-21.md, punt A1). De blootstellingsinventaris hierboven toont het risico zelf: een kenmerk uit een netwerk dat de toetsstoffen kent, lijkt sterker dan het in de wedstrijd zal zijn, en een rangschikker die op zulke kenmerken wordt getraind, leert ze te zwaar te wegen.

In dit protocol is het risico op twee manieren afgedekt. De 1.910 identiteiten van de vierde versie zijn vooraf vastgelegd en uit de training van een apart, foldveilig netwerk verwijderd. Het programma dat de kenmerken berekent, controleert per identiteit hard dat zij op die uitsluitingslijst staat, en stopt anders. Het foldveilige netwerk scoort op zijn eigen validatie nagenoeg gelijk aan de productieversie: 0,530 tegen 0,520 isomeer-MRR voor het perceptron. Het weglaten van de toetsidentiteiten kost dus geen meetbare kwaliteit, en de kenmerken op de panelen zijn representatief voor die in de wedstrijd.

Codex ging een stap verder. Zijn variant sluit niet alleen de toetsidentiteiten uit, maar ook elke trainingsstof met hetzelfde ringskelet. Dat is het Bemis-Murcko-skelet: de ringen en de ketens die ze verbinden, zonder zijgroepen. Ook de interne validatie voor de keuze van het beste tijdperk wordt per skelet gesplitst. Dat is een strengere toets. Een netwerk dat een naaste analoog met hetzelfde skelet heeft gezien, kan een nieuwe stof herkennen aan haar skelet in plaats van aan haar spectrum. Voor natuurproducten, die vaak in families met een gemeenschappelijk skelet voorkomen, kan dat verschil groot zijn. Of de skeletsplitsing de schatting merkbaar verlaagt, is op het moment van schrijven nog niet gemeten.

Het algemene punt is dat een voorgetraind onderdeel deel uitmaakt van de toetsopzet. Bij elke nieuwe toetsset hoort de vraag welke van haar stoffen, of naaste verwanten daarvan, in de training van elk gebruikt netwerk zaten.
