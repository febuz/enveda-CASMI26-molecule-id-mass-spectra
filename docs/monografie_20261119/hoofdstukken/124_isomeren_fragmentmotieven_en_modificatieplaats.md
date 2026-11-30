# Isomeren onderscheiden met fragmentmotieven en modificatieplaats

## Welke fouten kan een herordening herstellen?

Twee moleculen met dezelfde brutoformule hebben dezelfde theoretische neutrale massa. In de kandidatenlijst kunnen ze toch op heel verschillende plaatsen eindigen. Hun bindingen bepalen welke fragmentionen bij botsing ontstaan. Voor V30 onderzoeken we of juist die fragmenten de juiste verbinding hoger kunnen brengen. De eerdere schatting dat ongeveer 98% van de foutieve winnaars de formule van de waarheid deelt, betreft een historische foutanalyse uit hoofdstuk 53. Het percentage hangt af van de kandidatenpool, de rangschikker en de verzameling moleculen.

De basis voor deze proef is de bevroren V26e-panelrangschikker. De controle bewaart ook de oorspronkelijke rang buiten de eerste 25 en registreert ontbrekende waarheden. Vervolgens mogen uitsluitend kandidaten met de formule van de oorspronkelijke winnaar binnen hun bestaande top-25-posities wisselen. Daardoor is het effect van nieuw spectraal bewijs direct meetbaar. Een verkeerde formule op rang één, een ontbrekende kandidaat of een juiste structuur op rang 26 blijft met dit ontwerp buiten bereik.

## Wat een combinatie van pieken vertelt

Een neutraal verlies is het massaverschil tussen een precursor en een productpiek. Een verlies met afgeronde massa 18 kan bijvoorbeeld passen bij verlies van water. Zo'n verlies komt bij veel structuren voor. Twee pieken of verliezen die herhaaldelijk samen optreden kunnen meer vertellen over de groep atomen waaruit ze ontstaan. MS2LDA+ liet dit principe zien in metabolomicsgegevens [1]. Voor V30-A leren we een eenvoudigere koppeling tussen terugkerende paren en MACCS-structuurkenmerken op ontwikkeltrainingsmoleculen. Een MACCS-kenmerk geeft aan of een omschreven patroon voorkomt in de molecuulstructuur.

Per geprotoneerd spectrum gebruiken we de acht sterkste productpieken en hun verliezen, afgerond op hele daltons. Een paar moet bij ten minste acht trainingsidentiteiten voorkomen. De score vergelijkt de structuurkenmerken van elke kandidaat met de kenmerken die bij deze paren vaker of minder vaak voorkomen dan gemiddeld. We vergelijken deze rangorde met twee controles: afzonderlijke pieken en verliezen, en een vaste verwisseling van de koppeling aan structuurkenmerken. Daarmee krijgt ook een toevallige herschikking van nauw gerangschikte kandidaten een meetbare referentie.

## Waar een extra groep aan het molecuul zit

Een gemeten trainingsreferentie kan lijken op de onbekende verbinding en één methyl- of hydroxylgroep minder bevatten. Fragmenten die de gewijzigde plaats omvatten kunnen dan mee verschuiven in massa. Andere fragmenten kunnen hun oorspronkelijke massa houden. Het gepubliceerde ModiFinder combineert dit bewijs tot een waarschijnlijkheid per atoom [2]. Hoofdstuk 89 beschrijft de methode. Hier meten we of plaatsinformatie helpt om concrete kandidaten met gelijke formule te ordenen.

Voor V30-B selecteren we één lichtere referentie per query op basis van minimaal drie overeenkomstige productpieken. Voor elke kandidaat zoeken we of de referentiestructuur terugkomt met één extra terminaal koolstof- of zuurstofatoom. Van de referentie berekenen we fragmenten na één bindingsbreuk buiten een ring. Verschoven en behouden pieken steunen of weerspreken de voorgestelde plaats. De controle gebruikt dezelfde referentie en dezelfde structuurtoets met uitsluitend de spectrale overeenkomst. Deze smalle implementatie maakt de meerwaarde van lokalisatie meetbaar bij eenvoudige modificaties. Meervoudige breuken en herschikkingen vallen buiten het model.

## Meetopzet en bronnen

Alle nieuwe kenmerken worden geleerd met R3TRAIN-referenties. We verwijderen ruwe InChIKey14-overlap en overlap onder de canonieke projectmetric met de evaluatiequeries. FRESHDEV bepaalt de keuze van de eerste positieve variant in de volgorde A, B, A+B. De klassegewichten zijn 0,25, 0,20 en 0,55. FRESHDEV bevat klasse 2 en 3. We laten hun oorspronkelijke gewichten staan. R3EVAL is de bevestiging. BLIND-timsTOF gebruikt een eigen, vast L350-F-panel en geeft een afzonderlijke instrumentmeting. Het 90%-interval komt uit 4.000 gepaarde trekkingen over identiteit, met dezelfde trekking voor alle klassen.

Bij de herbouw van de V26e-panelen vonden we een reproduceerbaarheidsverschil. Historisch bedroeg de gewogen basis-MRR 0,32647 op FRESHDEV en 0,47453 op R3EVAL. De opnieuw uitgerekende panelen geven 0,32605 en 0,47349. De historische berekening van de fingerprintprior nam een steekproef uit een ongesorteerde reeks unieke structuren. De oorspronkelijke steekproefvolgorde is onbekend. We kunnen de afwijking daarom niet volledig toeschrijven of de oude waarden exact reconstrueren. De eerste Kaggle-run stopte op deze controle. De tweede controleert de hashes van alle zes invoerbestanden en reproduceert de onafhankelijk daaruit berekende basisscores tot op tien decimalen. Alle verschillen binnen de tweede proef gebruiken exact dezelfde basisvolgorde.

[1] Van der Hooft en collega's (2017). Unsupervised Discovery and Comparison of Structural Families Across Multiple Samples in Untargeted Metabolomics. Analytical Chemistry 89, 7569–7577. DOI 10.1021/acs.analchem.7b01391.

[2] Zare Shahneh en collega's (2024). ModiFinder: Tandem Mass Spectral Alignment Enables Structural Modification Site Localization. Journal of the American Society for Mass Spectrometry 35, 2564–2578. DOI 10.1021/jasms.4c00061.

## Foutverdeling en bovengrens

De proef gebruikt 1017 trainingsreferenties, 579 afzonderlijke spectrale kenmerken en 270 terugkerende paren. Op FRESHDEV omvat de evaluatie 300 molecuulidentiteiten. Op R3EVAL zijn het er 600. De kolom ‘zelfde formule’ geeft de teller en de noemer onder foutieve rang-éénkeuzes met twee berekenbare formules. De laatste kolom telt de fouten waarin de juiste kandidaat binnen de verwisselbare posities ligt.

| Set en klasse | Queries | Afwezig uit pool | Rang >25 in pool | Zelfde formule bij fout | Bereikbaar |
|---|---:|---:|---:|---:|---:|
| FRESHDEV 2 | 300 | 26 | 17 | 117/149 (78,5%) | 104 |
| FRESHDEV 3 | 300 | 51 | 44 | 180/221 (81,4%) | 124 |
| R3EVAL 1 | 309 | 35 | 4 | 62/99 (62,6%) | 58 |
| R3EVAL 2 | 600 | 40 | 36 | 254/313 (81,2%) | 227 |
| R3EVAL 3 | 600 | 108 | 90 | 419/490 (85,5%) | 286 |
| BLIND instrument | 1340 | 215 | 199 | 872/940 (92,8%) | 512 |

Voor BLIND geldt de voorselectie van L350-F als pool. Het panel heeft een andere basisrangschikker dan FRESHDEV en R3EVAL. Een identiteit kan in meerdere gesimuleerde klassen voorkomen. De tabel telt de resulterende query-klassecombinaties.

| Set en klasse | Ideaal bij verwisselbare posities | Ideaal bij onderscheidend A-signaal | Ideaal bij onderscheidend B-signaal | Referentie gevonden | Plaats onderscheidt |
|---|---:|---:|---:|---:|---:|
| FRESHDEV 2 | 0,2370 | 0,0946 | 0,0091 | 17 | 1 |
| FRESHDEV 3 | 0,3089 | 0,1459 | 0,0132 | 17 | 1 |
| R3EVAL 1 | 0,1238 | 0,0387 | 0,0000 | 13 | 1 |
| R3EVAL 2 | 0,2666 | 0,1010 | 0,0042 | 22 | 3 |
| R3EVAL 3 | 0,3573 | 0,1248 | 0,0037 | 22 | 3 |
| BLIND instrument | 0,2753 | 0,1506 | 0,0000 | 43 | 0 |

De bovengrenzen zijn de gemiddelde maximaal herstelbare MRR-punten per klasse bij perfecte keuze voor de bereikbare fouten. Ze veronderstellen dat elke bestaande juiste winnaar behouden blijft.

## Gepaard resultaat

| Set | Variant | MRR@25 | Fractie top 1¹ | Verschil | 90%-interval verschil |
|---|---|---:|---:|---:|---|
| FRESHDEV | Basis | 0,3261 | 0,2455 | 0,0000 | 0,0000 tot 0,0000 |
| FRESHDEV | Losse pieken | 0,2908 | 0,1932 | -0,0352 | -0,0484 tot -0,0218 |
| FRESHDEV | Verwisselde koppeling | 0,3002 | 0,2072 | -0,0258 | -0,0371 tot -0,0151 |
| FRESHDEV | A | 0,3103 | 0,2220 | -0,0158 | -0,0253 tot -0,0065 |
| FRESHDEV | Analoog | 0,3253 | 0,2448 | -0,0007 | -0,0020 tot 0,0000 |
| FRESHDEV | B | 0,3253 | 0,2448 | -0,0007 | -0,0020 tot 0,0000 |
| FRESHDEV | A+B | 0,3179 | 0,2310 | -0,0082 | -0,0140 tot -0,0029 |
| R3EVAL | Basis | 0,4735 | 0,3664 | 0,0000 | 0,0000 tot 0,0000 |
| R3EVAL | Losse pieken | 0,4295 | 0,3052 | -0,0440 | -0,0568 tot -0,0322 |
| R3EVAL | Verwisselde koppeling | 0,4455 | 0,3219 | -0,0280 | -0,0367 tot -0,0193 |
| R3EVAL | A | 0,4418 | 0,3192 | -0,0317 | -0,0413 tot -0,0227 |
| R3EVAL | Analoog | 0,4717 | 0,3632 | -0,0018 | -0,0039 tot -0,0003 |
| R3EVAL | B | 0,4717 | 0,3632 | -0,0018 | -0,0039 tot -0,0003 |
| R3EVAL | A+B | 0,4582 | 0,3415 | -0,0153 | -0,0214 tot -0,0097 |
| BLIND | Basis | 0,4075 | 0,2985 | 0,0000 | 0,0000 tot 0,0000 |
| BLIND | Losse pieken | 0,3469 | 0,2179 | -0,0607 | -0,0711 tot -0,0503 |
| BLIND | Verwisselde koppeling | 0,3663 | 0,2410 | -0,0412 | -0,0494 tot -0,0332 |
| BLIND | A | 0,3681 | 0,2410 | -0,0394 | -0,0478 tot -0,0310 |
| BLIND | Analoog | 0,4075 | 0,2985 | 0,0000 | 0,0000 tot 0,0000 |
| BLIND | B | 0,4075 | 0,2985 | 0,0000 | 0,0000 tot 0,0000 |
| BLIND | A+B | 0,3942 | 0,2761 | -0,0133 | -0,0188 tot -0,0078 |

¹ De eerste twee sets gebruiken wedstrijdgewichten voor zowel top 1 als MRR. Het maximum op FRESHDEV is daarom 0,75. BLIND rapporteert ongewogen waarden. Kandidaatdekking blijft voor alle varianten gelijk door het vaste panel.

| Set en klasse | A vooruit / achteruit | B vooruit / achteruit | A+B vooruit / achteruit |
|---|---:|---:|---:|
| FRESHDEV 2 | 9 / 31 | 0 / 2 | 5 / 20 |
| FRESHDEV 3 | 19 / 20 | 0 / 2 | 13 / 14 |
| R3EVAL 1 | 5 / 41 | 0 / 2 | 4 / 20 |
| R3EVAL 2 | 23 / 71 | 0 / 5 | 18 / 46 |
| R3EVAL 3 | 31 / 49 | 0 / 3 | 18 / 33 |
| BLIND instrument | 78 / 212 | 0 / 0 | 55 / 109 |

De gemeten extra berekening voor alle onderzoeksarmen samen bedroeg FRESHDEV 0,0197 s per query-klassecombinatie, R3EVAL 0,0201 s per query-klassecombinatie, BLIND 0,0313 s per query-klassecombinatie. Dit meet de binnenste evaluatielus inclusief structuurkenmerken en gedeelde caches. De volledige verborgen wedstrijdlooptijd vereist een aparte meting.

## Twee spectrale voorbeelden

**Gewonnen rangposities.** Bij AZSKHRTUXHLAHS (class3) verschoof de juiste structuur van rang 3 naar 2. De precursor bedroeg 663.4537 m/z. De paren met het grootste verschil in bijdrage tussen de twee afgebeelde structuren waren piek 91 + piek 103, piek 77 + piek 91, piek 77 + piek 95. Massa’s in de paren zijn afgerond op hele daltons.

![Gewonnen rangposities bij AZSKHRTUXHLAHS. Het spectrum is geschaald op de sterkste piek.](figuren/v30_win.png)

**Verloren rangposities.** Bij ACXLVKYMISNUFD (class1) verschoof de juiste structuur van rang 1 naar 4. De precursor bedroeg 305.2475 m/z. De paren met het grootste verschil in bijdrage tussen de twee afgebeelde structuren waren piek 93 + piek 95, piek 95 + piek 105, piek 93 + piek 119. Massa’s in de paren zijn afgerond op hele daltons.

![Verloren rangposities bij ACXLVKYMISNUFD. Het spectrum is geschaald op de sterkste piek.](figuren/v30_loss.png)

## Besluit voor het model

Geen van de drie kandidaatvarianten behaalde op FRESHDEV een positieve gewogen verbetering. De vooraf bepaalde selectieregel stopt hier. De R3EVAL-waarden dienen dan als beschrijvende controle.

De proef geeft geen grond voor promotie van V30 naar een wedstrijdinzending.

De officiële V26e-referentie 59042373 scoorde 0.381. Een relatieve winst van 2% vergt ten minste 0.38862. Bij de bijgevoegde Kaggle-uitlezing stond V29 (referentie 59161279) op PENDING zonder gepubliceerde score. Voor V30 is geen officiële score beschikbaar.

## Aanvullende strategie voor klasse 3

Op R3EVAL deelt de verkeerde winnaar in 735 van 902 foutieve rang-éénkeuzes de formule met de juiste structuur (81,5%). De verhoudingen lopen van 62,6% in klasse 1 tot 85,5% in klasse 3. Dat maakt isomeren een reëel probleem. De 270 geleerde fragmentparen leveren echter onvoldoende bewijs voor een brede herschikking. In klasse 2 gaan bij A 23 rangposities vooruit en 71 achteruit, geteld per query. Ook op de 1.340 timsTOF-identiteiten daalt A. De lokale plaatsinformatie in B verandert de geaggregeerde MRR ten opzichte van de analoogcontrole op geen van de drie sets.

De klassegewogen bovengrens voor B op R3EVAL is circa 0,0029 punt, zelfs als alle bereikbare fouten met onderscheidend B-signaal perfect worden hersteld en elke juiste winnaar behouden blijft. Een verbetering van 2% op de officiële referentie 0,381 komt overeen met 0,00762 punt. Het verschil in meetomgeving verhindert een directe voorspelling, maar de geringe dekking verklaart waarom verdere afstelling van deze smalle B-variant weinig prioriteit krijgt.

De eerste vervolgproef richt zich op kandidaatdekking. Bij klasse 3 ontbreekt de juiste structuur in 108 van 600 panelen. Traceer voor deze identiteiten achtereenvolgens de aanwezigheid in de structuurindex, het massavenster, de top-300-toelating en de uiteindelijke pool. Meet per stap hoeveel unieke waarheden uitvallen. Vergelijk op ontwikkeldata de huidige toelating met een tweede, even groot panel dat ook kandidaten toelaat via zeldzame, diagnostische fragmenten. Rapporteer per extra teruggevonden waarheid hoeveel bestaande waarheden verdwijnen en wat de verwijderde kandidaten oorspronkelijk scoorden.

Een tweede proef kan de 90 klasse-3-queries onderzoeken waarin de waarheid al aanwezig is maar onder rang 25 eindigt. Leer op andere trainingsidentiteiten welke voorspelde fragmentionen twee concrete kandidaatstructuren onderscheiden. Laat een rangwisseling alleen toe als een gemeten piek zo’n verschil ondersteunt. Bevries die regel en toets hem op nieuwe identiteiten met dezelfde decoys en kandidatenbudgetten. R3EVAL is na deze analyse geschikt als regressiecontrole. Voor een nieuwe bevestigingsclaim is een nog ongezien panel nodig.
