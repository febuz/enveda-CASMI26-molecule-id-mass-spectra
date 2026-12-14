# dj_slag v5-ext: de verschuivingen binnen de top 25, opnieuw geleerd op CAS9-2.5M (slot 3 en 4)

Claude (sessie casusindex), 14-12-2026. Besluit eigenaar van 14-12: "Blijf dan bij de volgende 3 v5 versies als er geen bewezen toegevoegde waarde is" en "Maak de PR's die de verschuivingen binnen de top25 inbouwen in v5". Issues #61 en #178.

**Status: gebouwd en getest, niet naar Kaggle gestuurd en niet ingezonden.** Slots 3 en 4 zijn om 18:20Z gebruikt voor v5-safe v1 en v5-riskon v2 (oude encoder). Er is nog één inzending over en die is voor slot 5.

## Wat dit is

dj_slag v5 op een nieuwe encoder. Het mechanisme is niet nieuw: de v5-hoofden doen de verschuivingen binnen de top 25. Nieuw is dat de encoder CAS9-2.5M epoch 23 is en dat elk hoofd daarop opnieuw is geleerd.

| Onderdeel | Aantal | Kenmerken | Wat het doet |
|---|---|---|---|
| v3-ranker (LightGBM) | 3 | 62 | basisscore; terugval |
| rank90 en binary90 (LightGBM) | 5 + 5 | 90 | invoer voor het extra hoofd |
| head14 (XGBoost) | 5 | 102 | corrigeert de v3-score per kandidaat |
| xgb_pc en pc_distill (XGBoost) | 5 + 5 | 90 | twee stemmen met gewicht 0,15 |
| wisselmodel A (LightGBM) | 3 | 358 | alleen RiskOn: kiest een andere plaats 1 |

Score: `head14 + 0,15·z(pc_distill) + 0,15·z(xgb_pc)`.

| | SAFE (slot 3) | RiskOn (slot 4) |
|---|---|---|
| Plaats 1 | ligt vast op E5 | wisselmodel A mag wisselen |
| Plaats 2 | v5-score | externe treffer ≥ 0,80 gaat voor |
| Plaats 3 tot 25 | v5-score | v5-score |
| Bibliotheektreffer ≥ 0,70 (schild) | hele E5-volgorde blijft | hele E5-volgorde blijft |

## Waarom v5 en niet v6

v6 was het plan om aan de v5-score nog twee stemmen van 0,15 toe te voegen: PyCaret en H2O. Buiten de vouw (n = 1.873, oude encoder) was v6 − v5 = −0,0004 [−0,0011; +0,0003]. Van de 111 moleculen die v6 verbeterde ten opzichte van v3, verbeterde v5 er 104 ook, plus 15 die v6 niet had. Van de winst van v5 op v3 (+0,00437) komt +0,00408 uit antwoorden die al in de top 25 stonden.

## Gemeten op epoch 23, buiten de vouw (U0 + R3DEV, n = 1873)

| | MRR@25 |
|---|---|
| v3, oude encoder | 0,63032 |
| v3, epoch 23 | 0,63042 |
| v5, epoch 23 | 0,63492 |

- v5 − v3, beide op epoch 23: +0,00450 [+0,00301; +0,00609] (116 beter, 53 slechter)
- v5 op epoch 23 − v3 op de oude encoder: +0,00460 [+0,00280; +0,00649] (131 beter, 61 slechter)

Deze getallen gebruiken de volgorde met plaats 1 vast en de externe regel voor plaats 2. Het wisselmodel zit er niet in.

**Voorbehoud**

- De cijfers zijn te gunstig: de PyCaret-instellingen zijn eerder op dezelfde vouwen gekozen.
- Set V is voor deze twee versies niet gelezen (besluit eigenaar: geen effectmeting vooraf). De benchmarkpoort is dus eenmalig niet toegepast.
- Epoch 23 scoorde op zijn eigen controleset 0,68529. Epoch 22 haalde 0,70055.
- Winst op U0, R3DEV en V ging vandaag niet vanzelf mee naar de leaderboard.

## Als iets misgaat in de herscoring

1. v5-hoofden falen: v3-ranker op epoch 23.
2. Wisselmodel faalt (alleen RiskOn): volgorde zonder wissel.
3. ISDB valt uit: v2-ranker. UltraMS valt uit: v1-ranker. Deze twee zijn geleerd op de oude encoder en niet opnieuw gemaakt.
4. De hele stap faalt: E5-volgorde.

Het notebook traint niets.

## Celtest op open U0-moleculen

```
45 open U0-moleculen (40 zonder en 5 met schild), pandas geblokkeerd; gewone tests op CPU zoals op Kaggle, de drie storingstests op GPU
SAFE, gewoon: place 1 changed 0 | places 2-25 changed 40 | shielded and unchanged 5 of 45 | OK
SAFE, v5-hoofden stuk: place 1 changed 0 | places 2-25 changed 40 | shielded and unchanged 5 of 45 | OK: v3 ranker
RiskOn, gewoon: place 1 changed 18 | places 2-25 changed 40 | shielded and unchanged 5 of 45 | OK
RiskOn, wisselmodel stuk: place 1 changed 0 | places 2-25 changed 40 | shielded and unchanged 5 of 45 | OK: no swap
RiskOn, hele stap stuk:  | OK: E5 order untouched
Vergelijking met de losse berekening:
safe molecules 45 score max diff 0.001951789855956676 median of max 0.0 same top 25 by score 45
riskon molecules 45 score max diff 0.001951789855956676 median of max 0.0 same top 25 by score 45
```

## Bewijs

| | SAFE | RiskOn |
|---|---|---|
| Kernel | `develuse/dj-slag-v5-ext-safe` | `develuse/dj-slag-v5-ext-riskon` |
| Notebook sha256 | `a7e9f5e72c1127b2bf61a990ede9aedbb60910ee929a740ef4ab14eea25e1800` | `a1fec70c2c501f1b886db611d21388c99ad80f715a97f77dd61233b144d5ea38` |
| Pakketbon sha256 | `7cb02985dd42c7354b4bbd005b85db6ca06a4e45afc6423b550d8de665b09f03` | dezelfde |
| Encoder sha256 | `e03737888fc73ed13e1a5297d4f42768638039b74a0a083d216dcbf946d9bc0b` | dezelfde |

Gewijzigde cellen tegenover dj_slag v3 (`e089bde0`): 0, 1, 5, 26 (kop, instellingen, bronnenlijst, stap 10d).

## Bestanden

- `fit_v5x.py`: leert alle hoofden; vaste instellingen, er wordt niets gezocht.
- `build_v5x.py`: bouwt pakket en notebooks, deterministisch.
- `stagetest_v5x.py` en `parity_v5x.py`: celtest en vergelijking met de losse berekening.
- `push_v5x.sh`: private push met controles; dient niets in.
- Modellen, data en encoder staan niet in Git, alleen hun controlegetallen (`pkg_v5x/dj_slag_receipt.json`).
