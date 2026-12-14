# dj_slag v4: twaalf iteraties op v3 (2026-12-14T00:46:10Z)

Opdracht eigenaar 14-12: "doe nog 12 itteraties met verbeteringen". Vastgelegd vóór de eerste score. v3 gaat hoe dan ook eerst; v4 is een aparte versie.

**Blijft vast:** plaats 1 van E5 en het schild (0,70). De diagnose op de leerset geeft voor plaats 1 vrij +0,0268 (R3DEV +0,0145) en voor zonder schild +0,0109. Die winst gebruiken we niet: V39cq (plaats 1 vrij) haalde op de leaderboard 0,364 tegen 0,381 voor V39cp, en U en R3DEV gaven die volgorde toen verkeerd om. Ook geen nieuwe instellingen voor LightGBM: dat was Optuna.

**Leerset:** U0 (1.162) en R3DEV (711), buiten de vouw, 3 x 5 vouwen, 3 zaden. Start is v3 (0,63027). Set V gaat hier niet open.

| Nr | Iteratie | Wat |
|---|---|---|
| 1 | doel | afgeschermde lijsten tellen niet mee bij het leren |
| 2 | dekking | aandeel kandidaten met ISDB-spectrum, beste cosinus, ruwe cosinus |
| 3 | krimp | ISDB-kenmerken maal de dekking van de lijst (vervangt de twee van v3) |
| 4 | entropie | spectrale-entropiegelijkenis met ISDB |
| 5 | verklaard | aandeel verklaarde intensiteit en gevonden sterkste vijf voorspelde pieken |
| 6 | buren | kandidaat zonder ISDB-spectrum leent van structuurburen (Tanimoto^4) |
| 7 | burensteun | gemiddelde CAS9- en UltraMS-score van structuurburen |
| 8 | eerste | Tanimoto met plaats 1 en met de top 5 van E5 |
| 9 | samen | sommen ISDB + CAS9/UltraMS, en het minimum van CAS9 bi, jepa en UltraMS |
| 10 | stemmen | rangfusie over 7 kanalen, aantal keren top 1 en top 5 |
| 11 | gewicht | R3DEV telt dubbel |
| 12 | ensemble | 9 LightGBM-zaden plus 3 XGBoost-rankers |

**Regel per iteratie, in deze volgorde, telkens bovenop wat al is aangenomen.** Blijft alleen als: (1) gemiddeld minstens +0,0015; (2) R3DEV minstens 0; (3) U0 minstens -0,001; (4) geen klasse onder -0,005; (5) bij 4 t/m 10 beter dan de schijnversie (waarden geschud binnen de lijst, 3 keer). U0 heeft bijna geen ISDB-dekking, dus 2 t/m 6 worden feitelijk op R3DEV beoordeeld.

**Daarna:** de hele keuze nog eens genest (5 buitenvouwen; binnen 2 x 4 vouwen, 1 zaad, 1 schijnversie). Is het geneste verschil met v3 kleiner dan 0, dan stopt v4. Anders leren op alle 1.873 en set V één keer lezen. v4 wordt alleen gebouwd als V minstens gelijk is aan v3 (0,54941).

**Tijdgrens:** code bevroren uiterlijk 09:00Z. LB-verwachting van v4 vooraf: gelijk aan v3, 0,381 (0,365-0,396).

sha256 code: iter12 79b15c0316c92ad1, feat4 11508fdf1dce5b22, build4 087ac6ed8c9013f3
