# dj_slag-SAFE: v3 met begrensd verlies tegen E5 (vastgelegd 2026-12-14T08:40:41Z, vóór elke score)

Opdracht eigenaar 14-12 ca. 08:30Z: "kunnen we ook de dj-slag-SAFE versie maken". Bouwer: claude 1907 (niet de bouwer van v3). Claim bus #3299.

## Waarom
dj_slag v3 wint op set V +0,0123 tegen E5, maar alleen als het antwoord een ISDB-spectrum heeft (+0,0154, n=427); zonder ISDB verliest hij -0,0068 [-0,0113; -0,0024] (n=392). Buiten de vouw verliezen klasse 1 en 2 licht tegen E5. Winst van rangschikkers op V kwam eerder niet aan op de leaderboard. SAFE moet het verlies tegen E5 begrenzen en een deel van de winst houden.

## Wat verandert (alleen de volgorde in stap 10d; zelfde v3-modellen, kenmerken en pakket)
score = -ln(E5-rang) + lambda * afwijking_v3, waarbij afwijking_v3 = gemiddelde van de drie v3-boosters (die zijn geleerd met init_score = -ln(rang), beta 1).
Per molecuul een poort: voldoet de lijst niet, dan blijft de E5-volgorde. Plaats 1 vast en het schild (0,70) blijven zoals in v3.

Rooster (28 instellingen):
- lambda in {1,0; 0,75; 0,5; 0,25}
- poort in {geen; dekking (minstens een kandidaat op E5-plaats 2-25 heeft een ISDB-spectrum); maximale ISDB-cosinus in de lijst >= tau, tau in {0,2; 0,3; 0,4; 0,5; 0,6}}

## Keuze, alleen op U0 + R3DEV buiten de vouw (v4/v3_oof_scores.npy, 3 herhalingen x 5 vouwen; V blijft dicht)
Tegen E5, gemiddeld over de drie herhalingen. Toelaatbaar als: klasse 1 >= -0,002, klasse 2 >= -0,002, groep "antwoord zonder ISDB-spectrum" >= -0,002 en R3DEV >= 0. Uit de toelaatbare kies ik de hoogste gemiddelde MRR@25 over alle 1.873; bij minder dan 0,0005 verschil de kleinste lambda, dan de strengste poort. Is geen enkele instelling toelaatbaar met winst >= +0,002 tegen E5, dan is SAFE gelijk aan E5 en wordt er geen notebook gebouwd.
U0 heeft bijna geen ISDB-dekking; de poort wordt dus feitelijk op R3DEV (711) gekozen. Klasse 1, 2, 3 = cov_class uit het paneel.

## Toets op set V, één keer (exacte uitvoer van de v3-benchmark, notebook e089bde0, 9 delen, n=819)
SAFE slaagt als: (1) V >= E5 (0,53707); (2) groep antwoord zonder ISDB >= -0,002 tegen E5; (3) aantal moleculen met lagere RR dan E5 kleiner dan bij v3 (42).
Verwachting vooraf: V tussen E5 en v3 (0,537-0,549), verlies zonder ISDB rond 0. LB-verwachting: 0,382 (0,370-0,394), dichter bij E5 (0,383) dan v3 (0,381).

## Daarna
Notebook = v3 met alleen cel 0, 1 (naam, lambda, poort) en de volgorde in cel 26 gewijzigd; staptest op de v3-uitvoer (de volgorde moet exact gelijk zijn aan de simulatie), benchmark van exact dat notebook op V, review door een andere sessie, guard.

## Amendement 1 (2026-12-14T08:44:34Z, na het rooster buiten de vouw, vóór set V)
Uitslag van de oorspronkelijke regel: alle 28 instellingen toelaatbaar, keuze = lambda 1 zonder poort = v3 zelf. Daarmee faalt toets 3 op V per constructie; SAFE volgens de oorspronkelijke regel = v3, geen nieuw notebook.
Reden: de groep "antwoord zonder ISDB" buiten de vouw (1.473) is vooral U0, dat op train lijkt; v3 wint daar +0,0138, terwijl dezelfde groep op V -0,0068 verliest. De leerset ziet het risico dus niet.
Aanvulling, de rest van de regel blijft: een instelling is alleen toelaatbaar als ook R3DEV ∩ antwoord zonder ISDB >= -0,002 tegen E5. Dit is de enige groep buiten de vouw die lijkt op de verliezende V-groep.
Blijft lambda 1 zonder poort toelaatbaar, dan is SAFE = v3 en stopt de bouw (geen Kaggle-uren). Wint een andere instelling met minstens +0,002, dan lees ik V één keer, na de controle dat de herbouw E5 0,53707, v3 0,54941 en de verdeling 427/392 exact geeft.
