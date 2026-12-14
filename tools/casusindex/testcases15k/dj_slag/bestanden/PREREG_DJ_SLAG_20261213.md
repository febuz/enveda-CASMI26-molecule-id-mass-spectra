# dj_slag: vooraf vastgelegd (13-12-2026, vóór de eerste uitslag van de herranker)

Opdracht eigenaar 13-12: V39dj aanpassen tot **dj_slag**; alle JEV-regels met verwacht positief effect toevoegen, tien snoeirondes met LightGBM,
akkoord op het parametervoorstel ("Ja heel goed idee"). V39dj blijft reserve als dj_slag de toets niet haalt.

## Vast
- Lijst: E5 top 250 (was 100). JEV en de CAS9-encoder over de hele lijst (JEV was top 25).
- Plaats 1 van E5 staat vast. Schild: max(library, emax, dmax) >= 0,70 in de lijst houdt de E5-volgorde (was 0,80).
- Score = -beta * ln(E5-rang) + LightGBM. Het model leert dus de afwijking van E5.
- Eruit: library, emax, dmax, mol_best_library (7 kenmerken) en de 11 spectrumkenmerken.
- Erbij: 6 samenvattende JEV-scores uit de regels die na tien snoeirondes op set S overblijven.
- Richting: meer bewijs verlaagt de score nooit (monotone voorwaarden); massafout als -|ppm|, straffen met minteken.
- LightGBM lambdarank: lr 0,03, 300 rondes, diepte 4, min 200 per blad, lambda_l2 20, 3 zaden (17, 41, 83).

## Gekozen op U0, buiten de fold (5 folds op group_key)
beta in {0,5; 1; 2} x bladeren in {7; 15}. De hoogste MRR@25 wint; binnen 0,0005 wint de voorzichtigste (hogere beta, dan minder bladeren).

## Toets (V 00-08 n=819 en R3DEV n=750, één lezing van de gekozen versie)
1. winst tegen E5 op V én op R3DEV (puntschatting > 0);
2. geen klasse van R3DEV verliest meer dan 0,005 tegen E5;
3. gemiddelde winst over V en R3DEV minstens die van V39dj (V +0,0063; R3DEV +0,0044).
Haalt dj_slag een punt niet, dan blijft V39dj de inzending. Er wordt niet opnieuw gekozen op V of R3DEV.

## Alleen ter uitleg, niet om op te kiezen
Zonder JEV-samenvatting; zonder monotone voorwaarden; schild 0,80; lijst 100.

## Beperkingen
V en R3DEV zijn eerder gelezen voor V39dj. De startregels zijn op S en de 15.000 cases voorgeselecteerd, dus de winst op S is te gunstig.
Eerdere offline winst ging op de leaderboard vaak verloren (V39cz: V +0,019, LB -0,026).

## Aanvulling 1 (13-12-2026, 20:36Z, vóór elke uitslag van de herranker en vóór het einde van snoeironde 1)
- **Punt 2 van de toets** wordt: geen klasse van R3DEV verliest meer dan 0,005 tegen **V39dj**. Reden: V39dj is het echte alternatief en haalt de oude
  eis tegen E5 zelf niet (klasse 1 -0,0085, klasse 2 -0,0069). De uitkomst tegen E5 wordt per klasse wel gemeld.
- **Overlap**: de antwoorden van U0 en V staan 0 keer in het JEV-domein. Van R3DEV staan er 34 van 660 in (L 21, S 9, C1 3, C2 1). Alle punten van de
  toets moeten ook gelden op R3DEV zonder die 34 moleculen.
- **Tijdslimiet**: is het snoeien om 22:45Z niet klaar met tien rondes, dan gelden de regels van de laatste volledige ronde. Is er dan geen
  volledige ronde, dan gaat de toets door zonder JEV-samenvattingen (variant "zonder JEV-samenvatting", zelfde eisen).
- **Lichter snoeien** is toegestaan (minder moleculen van S, minder bomen per ronde, GPU), zolang de afvalregel gelijk blijft; het rapport noemt
  wat er is gedraaid.
