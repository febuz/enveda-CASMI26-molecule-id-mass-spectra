# dj_slag v2: UltraMS en de gezamenlijke externe spectra (2026-12-13T21:22:36Z, vóór elk getal van v2)

Opdracht eigenaar 13-12: GNPS, MassBank, MoNA, COCONUT en UltraMS komen terug in dj_slag; de datasets komen uit de gezamenlijke set van sessie 1907 (extlib_v2).
v1 (kernel develuse/dj-slag, dataset casmi26-dj-slag) blijft ongewijzigd en is de reserve. v2 krijgt eigen namen.

## Wat er bij komt
1. **ums**: score van ons U-hoofd op UltraMS-Unsupervised (bevroren, hoofd-sha 68971f65) voor elke kandidaat in de E5-top 250. Formules uit ums_channel.py, ongewijzigd. Richting: hoger is beter.
2. **ext_analog**: gelijkenis (Tanimoto, gewogen met cosinus^3) van de kandidaat met de 16 best passende externe spectra van dezelfde polariteit. Spectra van de kandidaat zelf tellen niet mee. Richting: hoger is beter.
3. **ext_direct**: GEEN geleerd kenmerk. De externe set bevat per definitie geen stof uit train, dus ook geen antwoord van U0 of V: een model zou leren dat een treffer fout is.
   Vaste regel: cosinus >= 0,80 met een extern spectrum van dezelfde stof en een passende precursormassa (10 ppm) zet die kandidaat op plaats 2. Plaats 1 van E5 blijft vast; het schild blijft.
   Het nut van die regel is op U0 en V niet meetbaar; alleen de schade (hoe vaak hij onterecht afgaat) wordt gemeld.

## Leren en kiezen
Zelfde model als v1 (beta 1, 7 bladeren, schild 0,70, 3 zaden, 300 rondes), alleen op U0. Varianten: A = v1 + ums, B = v1 + ext_analog, C = beide. Gekozen op U0 buiten de fold: de hoogste; bij minder dan 0,0005 verschil de variant met minder onderdelen.

## Toets (eenmalig per set voor de gekozen variant)
V en R3DEV zijn voor v1 al een keer gelezen; dit is dus een tweede blik en het bewijs is zwakker. v2 vervangt v1 alleen als alle drie gelden:
1. winst tegen v1 op U0 buiten de fold > 0;
2. gemiddelde winst tegen v1 over V en R3DEV >= 0;
3. geen klasse van R3DEV verliest meer dan 0,005 tegen v1.
Anders gaat v1 door. De niet gekozen varianten worden alleen ter uitleg gemeld.

## Tijdgrenzen (UTC)
Externe set vast om 01:00, toets klaar om 04:00, keuze v1 of v2 om 11:00. Wordt een grens gemist, dan gaat v1 door.

## Vooraf bekend
V39z (UltraMS op plaats 2-25) haalde 0,383 op de leaderboard tegen 0,385 zonder. Extra MULTIPLEX-spectra in FPNet gaven -0,013. Verwachting voor v2 tegen v1 op de leaderboard: 0,000, band -0,010 tot +0,008.

## Aanvulling 1 (2026-12-13T21:26:39Z, vóór elk MRR-getal van v2)
Het U-hoofd is getraind op 0 van de 1.126 U0-antwoorden, 0 van de 702 V-antwoorden en 39 van de 654 R3DEV-antwoorden. De eisen 2 en 3 gelden daarom ook op R3DEV zonder die 39 moleculen.

## Aanvulling 2 (2026-12-13T21:44:35Z, vóór het openen van V en R3DEV voor v2)
Uitslag op U0 buiten de fold: v1 0,70506; A (UltraMS) 0,70571; B (verwantenkanaal) 0,70486; C (beide) 0,70565. Gekozen: **A**.
De vaste regel voor directe treffers hoort bij v2 en zit in de toets. Externe set: alleen records met nagekeken licentie (294.257 spectra, 135.488 stoffen; openbaar als develuse/casmi26-extlib-v3).
