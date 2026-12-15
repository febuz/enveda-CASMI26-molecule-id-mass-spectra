# Private uitslag, toetsing en verantwoording

*Slothoofdstuk, 15 december 2026. De cijfers komen uit de inzendingenexport van 00:44 UTC en de voorlopige private leaderboard van 15 december. Ze zijn herberekend met `stats.py` en `profile_node2.py` (paragraaf 141.7).*

CASPER is in deze monografie de naam van de eigen pipeline als geheel. De E5-motor zoekt de kandidaten. Neurale spectrumencoders leveren het bewijs: CAS9, FPNet en de UltraMS-kop. Geleerde herrangschikkers zetten de kandidaten op volgorde: DJ-Slag en de V5-koppen. Onze CASPER heeft niets te maken met het NMR-programma CASPER voor de structuurbepaling van koolhydraten (Jansson, Kenne en Widmalm, 1987).

## Eindkeuze en uitslag

| Notebook (gescoorde versie) | Inzending | Set V MRR@25 | Publiek | Privé |
|---|---|---|---|---|
| DJ-Slag V5 RiskOn v2 (script 382797249), telt | 59882417 | 0,5565 | 0,381 | **0,340** |
| DJ-Slag V5 Safe v1 (script 382743344) | 59882412 | 0,5510 | 0,379 | 0,332 |

- **Plaats op de voorlopige private leaderboard:** 4.832 van 7.425 teams. 4.811 teams scoorden hoger en 26 teams staan op 0,340.
- **Ter vergelijking:** de winnaar scoorde privé 0,509. Onze publieke plaats was 2.148, met 0,531 van een kopie van een openbaar notebook die wij niet kozen.
- **Inzendingen:** 102 tussen 15 november en 14 december. 96 kregen beide scores, 5 geen score, en 1 staat nog op PENDING: de CASPER-variant met de grotere CAS9-2.5m-encoder (59886751).

## Voorspelde de validatie de private uitslag?

| Lijn | Buiten de vouw (n = 1.873) | Set V (n = 819) | Publiek | Privé |
|---|---|---|---|---|
| E5-motor (V39cu) | 0,6130 | 0,537 | 0,383 | 0,326 |
| DJ-Slag v3 | 0,6303 | 0,549 | 0,381 | 0,331 |
| DJ-Slag v4-wissel | - | 0,556 | 0,381 | 0,339 |
| DJ-Slag V5 Safe | 0,6347 | 0,551 | 0,379 | 0,332 |
| DJ-Slag V5 RiskOn | 0,6347 + wissel | 0,557 | 0,381 | 0,340 |

- **Publiek waren de lijnen niet te onderscheiden.** Het publieke deel telt ongeveer 31% van de 400 teststoffen, ongeveer 124. Alle vijf lijnen lagen tussen 0,379 en 0,383. Eén stof die van plaats 2 naar plaats 1 gaat, verschuift de publieke MRR al met ongeveer 0,004.
- **Privé wel.** Het private deel telt ongeveer 276 stoffen. Daar versloeg de DJ-Slag-lijn de E5-motor met +0,005 tot +0,014. Dat is de richting die buiten de vouw (+0,017 tot +0,022) en set V (+0,012 tot +0,020) voorspelden, maar de winst was kleiner.
- **Set V voorspelde beter dan set U.** De voorspelde winst van twee wissels, naast de gemeten winst:

  | Wissel | Voorspeld via U | Voorspeld via V | Gemeten publiek | Gemeten privé |
  |---|---|---|---|---|
  | DJ-Slag v3 tegen V39co | +0,032 | +0,013 | -0,003 | +0,010 |
  | v4-wissel tegen v3 | +0,026 | +0,005 | 0,000 | +0,008 |

  Set U heeft het juiste apparaat (timsTOF), maar 81% synthetische stofcategorieën (mediane massa 328 Da). Set V heeft 11% synthetische categorieën (mediaan 404 Da), maar is niet op timsTOF gemeten. De verborgen test is allebei.
- **Kalibratie.** De ijking publiek ≈ 0,716 × set V gaf voor V5 RiskOn 0,398. Gemeten werd 0,381 publiek en 0,340 privé; privé gedeeld door set V is 0,611.
- **Vooraf vastgelegde vensters.** In 92 inzendingsbeschrijvingen stond vooraf een venster voor de publieke score. 66 publieke scores vielen erbinnen, maar slechts 8 privéscores.
- **Samenhang tussen publiek en privé.** Over alle 96 gescoorde inzendingen is r = 0,897 (Spearman 0,723). Binnen de eigen lijn, alleen inzendingen met een publieke score vanaf 0,30, is r = 0,749 (n = 81). Bij de kopieën van openbare stacks is r = -0,18 (n = 7). De gemiddelde daling van publiek naar privé was 0,042 voor de eigen lijn en 0,156 voor de kopieën.

## De vooraf vastgelegde lezing naast de uitkomst

Op 14 december, vóór de uitslag, legden we vast: een verschil van meer dan 0,010 met de E5-motor betekent dat de winst van set V overdraagt. Een verschil binnen ±0,010 betekent geen aantoonbaar verschil.

| Vergelijking (privé) | Verschil | Lezing volgens de vooraf vastgelegde regel |
|---|---|---|
| V5 RiskOn tegen de E5-motor (V39cu) | +0,014 | Draagt over; nog bevestigen op een onafhankelijke set |
| DJ-Slag v3 tegen de E5-motor | +0,005 | Geen aantoonbaar verschil |
| v4-wissel tegen v3 (verwacht +0,005, ruis ongeveer 0,005) | +0,008 | Klopt met de verwachting |
| CASPER met CAS9-2.5m tegen v3 (verwacht +0,001) | nog geen score | Volgt zodra Kaggle de inzending scoort |

## Gedeelde code en datasets, naar privéscore

| Openbaar notebook (kopie van de ingezonden versie) | Privé | Publiek | Rol |
|---|---|---|---|
| develuse/casmi26-open-ladder-r3-ens3-cv5 | 0,366 | 0,507 | Openbare stack uit de V66AG-lijn met onze 8 scorers; niet gekozen |
| develuse/casmi26-open-tb-531-fix-extlib | 0,364 | 0,531 | Openbare stack van sanpier en kozykappa, nagebouwd; niet gekozen |
| develuse/casmi26-open-tb-531-ours-l2tims | 0,364 | 0,502 | Dezelfde stack met onze L2_tims-scorer; niet gekozen |
| develuse/casmi26-open-ladder-r2-ens3 | 0,361 | 0,508 | Ladder, stap 2; niet gekozen |
| develuse/casmi26-open-dj-slag-v5-riskon | 0,340 | 0,381 | CASPER-finale, telt |
| develuse/casmi26-open-dj-slag-v5-safe | 0,332 | 0,379 | CASPER-finale |

**Openbare eigen datasets:**
- casmi26-tb-scorer-l2tims, met -s2 en -s3, en -cv5-f0 tot en met -f4: de L2_tims-scorer in drie seeds en vijf folds (Apache-2.0);
- casmi26-extlib-v3: de open externe spectrumbibliotheek (CC BY-SA 4.0);
- casmi26-ultrams-head-20261206: de kop op bevroren UltraMS-embeddings;
- casmi26-h2h-rankers en casmi26-r3-a2-rankers-20261130: eerdere eigen rangschikkers;
- casmi26-dj-slag-v4-featurestore: de feature store van DJ-Slag.

**Nog niet openbaar:**
- het V5-pakket (casmi26-dj-slag-v5): de inhoudstoets is geslaagd en de publicatie staat gepland;
- het wisselmodel: dit pakket bevat identifiers die van wedstrijddata zijn afgeleid en blijft privé onder regel 2.4b;
- de CAS9-encoder: blijft privé tot hij dezelfde toets heeft doorstaan.

De host kan elk van deze pakketten op verzoek krijgen.

## Onderdelen die wij zouden uitsluiten: twee standaarden

- **Onze eigen standaard,** zoals wij die op onze finales toepasten:
  - bij elk actief gewichtsbestand horen originele trainingscode en een databeschrijving die wij konden verifiëren;
  - de licentie is vermeld en open;
  - geen spectra die van NIST zijn afgeleid, ook niet de uitzonderingen die de host toestond.
- **De wedstrijdregels,** zoals de host ze verduidelijkte:
  - gedeelde gewichten alleen met de originele trainingscode, reproduceerbaar binnen een redelijke marge (749397, 753775);
  - open niet-commerciële data is toegestaan (750330);
  - GNPS-NIST14-MATCHES is toegestaan (757307);
  - overige NIST-data niet.

☒ = afgekeurd op het bewijs dat wij vonden. ☐ = voldoet. ? = niet volledig beoordeeld.

| Onderdeel | Waar het voorkomt | Eigen standaard | Wedstrijdregels | Grond |
|---|---|---|---|---|
| analog_ranker3.txt (LightGBM, SHA-256 83ee5eab...), uitvoer van josepedrosolano/casmi26-v66ag v1, gespiegeld in ozertuu/casmi26-analog-channel | De V66AG-lijn, ook onze TB-531 en Ladder R3 | ☒ | ☒ | Geen originele trainer, split of labels gevonden. Actief voor 308 van de 400 zichtbare queries. Een latere vervangende trainer laat niet zien hoe dit gewicht is gemaakt. |
| ishankarnick/casmi-scorer-x1full | Scoring in de virtuele laag, gewicht 0,375 | ☒ | ☒ | Het geciteerde trainingsnotebook was niet op te halen. Reproductie is niet aangetoond. |
| bgunshui/casmi26-scorer-v2-model | Virtuele laag | ☒ | ☐ | Byte-gelijk aan de uitvoer van popwenman V80, waarvan de trainer beschikbaar is. De licentie van de dataset ontbreekt. |
| GNPS-NIST14-MATCHES-records | Bibliotheken afgeleid van GNPS | ☒ | ☐ | De host staat dit toe (757307), ons eigen beleid niet. TB-531 filtert al 117 van deze rijen weg. |
| taeyangg4/casmi26-fr3to25-clean | FR-kenmerken | ? | ☐ | Er zit een trainer bij. Hoe de tabellen met negatieve kandidaten zijn herbouwd, is nog niet geverifieerd. |
| Scorerfamilies van jnliang (5 datasets) | Scorer-ensemble | ? | ☐ | Het trainingspakket jnliang/casmi26-scorers-training-code is aanwezig en alle 12 checkpoints komen overeen. Licenties niet gecontroleerd. |
| VT0, VTLP en VTPID, modellen van de virtuele laag | Virtuele laag | ? | ☐ | De scripts in ishankarnick/casmi26-vt-training-code dekken alle drie. Licenties niet gecontroleerd. |
| 8 gedeelde datasets onder CC BY-NC-SA 4.0 | De TB-531-stack | ☐ | ☐ | Open niet-commerciële data is toegestaan (750330). |
| develuse/casmi26-tb-scorer-l2tims-cv5-f0 tot en met -f4 (eigen) | Ladder R3 | ☐ | ☐ | Trainer en folds zijn beschreven. Een onjuist label "full refit" is gecorrigeerd. |

De tabel beoordeelt onderdelen, geen teams of personen. Kan een auteur de ontbrekende trainingscode en databeschrijving alsnog leveren, dan accepteren wij die inzending, zoals we in discussie 764288 schreven. Een gedeelde notebooknaam alleen is geen grond om een team uit te sluiten.

## Wat originaliteit kostte

- **Ladder R3, privé 0,366.** Had plaats 2.347 tot 2.456 opgeleverd, afhankelijk van de volgorde binnen de 110 teams op 0,366.
- **V29, privé 0,341.** Onze beste eigen inzending had plaats 4.795 tot 4.811 opgeleverd.
- **V5 RiskOn, privé 0,340, de telende finale.** Staat op plaats 4.832.

Het verschil van 0,026 MRR scheelde dus ongeveer 2.400 plaatsen. Daar staat tegenover dat elk actief onderdeel van de finales eigen werk is, met een herkomst die te controleren is.

## Reproduceerbaarheid: route door de code

| Stap | Ingang | Verwachte controle |
|---|---|---|
| 1 | profile_node2.py (node2) | 2.539.608 spectra van 275.810 stoffen. Parameters: CAS9 149.447.037, UltraMS-kop 27.497.507 |
| 2 | stats.py | 102 inzendingen, 96 gescoord, r = 0,897, plaats 4.832 |
| 3 | prepare_v5_ensemble.py, distill_pc150_zeropandas.py, build_v5_models.py | De V5-koppen. De SHA-256 moet overeenkomen met dj_slag_v5_receipt.json (036c5d01...) |
| 4 | make_dj_slag5.py | Bouwt beide V5-notebooks uit DJ-Slag v3 en het V5-pakket |
| 5 | bench_v5_on_V.py | Set V: 0,55653 voor RiskOn en 0,55102 voor Safe |

Stap 3 tot en met 5 draaien nu op onze ontwikkelserver. Een geconsolideerd reproductiepakket met vastgelegde omgeving is in voorbereiding.

## Beperkingen en vervolg

**Beperkingen:**
- De ontwikkelsets zijn vaak gebruikt; dat geeft selectiebias (Cawley en Talbot, 2010).
- De private uitslag is voorlopig.
- De beoordeling van de onderdelen uit de V66AG-lijn steunt op onze eigen audit. Auteurs kunnen haar corrigeren.

**Volgende experimenten:**
1. Houd één finale vrij voor een andere zoekstrategie, getoetst op een onafhankelijke set die bij het testapparaat past.
2. Meet het onderscheiden van isomeren apart van het zoeken.
3. Leg per dure stap vast welk deel van de queries die stap werkelijk bereikte.

## Bijlage: alle 102 inzendingen in UTC-volgorde

De gegevens komen uit de Kaggle-export van 15 december 2026, 00:44 UTC, en zijn gegenereerd door `stats.py`. Een streepje betekent dat Kaggle geen score gaf. Spoor "kopie openbare stack" zijn de kopieën die wij niet kozen (paragraaf 141.5).

| # | UTC | Ref | Notebook | Spoor | Publiek | Privé |
|---|---|---|---|---|---|---|
| 1 | 2026-11-15 12:19 | 58383900 | Frozen fragment ensemble v1 | eigen | - | - |
| 2 | 2026-11-15 12:54 | 58385027 | Frozen fragment ensemble v2 | eigen | - | - |
| 3 | 2026-11-18 13:01 | 58510393 | Frozen fragment execution repair 2026-11-18 v1 | eigen | 0,177 | 0,183 |
| 4 | 2026-11-19 13:58 | 58563078 | V4 2026-11-19 | eigen | 0,263 | 0,243 |
| 5 | 2026-11-21 08:14 | 58657719 | V5b 2026-11-19 | eigen | 0,284 | 0,249 |
| 6 | 2026-11-21 08:14 | 58657715 | V5 2026-11-19 | eigen | 0,284 | 0,249 |
| 7 | 2026-11-21 21:06 | 58687075 | V6 | eigen | 0,298 | 0,285 |
| 8 | 2026-11-21 21:07 | 58687119 | V7 | eigen | 0,303 | 0,290 |
| 9 | 2026-11-21 23:28 | 58691314 | V8 | eigen | 0,294 | 0,285 |
| 10 | 2026-11-22 03:33 | 58699932 | V9 | eigen | 0,313 | 0,291 |
| 11 | 2026-11-22 09:30 | 58714147 | V10 | eigen | 0,334 | 0,287 |
| 12 | 2026-11-22 14:47 | 58726472 | V11 | eigen | 0,328 | 0,289 |
| 13 | 2026-11-22 17:49 | 58734466 | V12 | eigen | 0,341 | 0,306 |
| 14 | 2026-11-22 22:58 | 58745805 | V13 E0 parent-prior ablation | eigen | 0,335 | 0,292 |
| 15 | 2026-11-23 20:37 | 58794398 | V14-H1-PCP300 | eigen | 0,344 | 0,311 |
| 16 | 2026-11-23 21:04 | 58795195 | V15-H1-PCP150 | eigen | 0,343 | 0,310 |
| 17 | 2026-11-24 00:04 | 58801152 | V17-H2b-H1b-LLR-NPLike | eigen | 0,347 | 0,332 |
| 18 | 2026-11-24 00:04 | 58801148 | V16-H2b-PCP300 | eigen | 0,349 | 0,316 |
| 19 | 2026-11-24 20:15 | 58849021 | V22-H2eSpec-PCP300-BIO5 | eigen | 0,353 | 0,315 |
| 20 | 2026-11-24 22:54 | 58853406 | V22-H2eSpec-PCP300-M1-only | eigen | 0,353 | 0,314 |
| 21 | 2026-11-24 22:54 | 58853403 | V22-H2eSpec-PCP300-noBIO5 | eigen | 0,349 | 0,314 |
| 22 | 2026-11-26 07:04 | 58933050 | V23a-H2eSpec-PCP300-M1-w28 | eigen | 0,354 | 0,316 |
| 23 | 2026-11-26 07:04 | 58933046 | V23a-H2eSpec-PCP300-M1-w28 | eigen | 0,354 | 0,316 |
| 24 | 2026-11-26 07:06 | 58933124 | V23b-E5SpecR4-PCP300-M1-w28-PROBE | eigen | 0,359 | 0,319 |
| 25 | 2026-11-26 11:13 | 58943421 | V23c-H2eSpec-FP4-PCP350p60-M1w28-PROBE | eigen | 0,352 | 0,324 |
| 26 | 2026-11-26 19:42 | 58963527 | V24-MegaStack-T2x-A3-FP4 | eigen | 0,351 | 0,320 |
| 27 | 2026-11-27 08:38 | 58991499 | V24e-H2h-E5-MegaStack-PROBE | eigen | 0,355 | 0,326 |
| 28 | 2026-11-27 08:39 | 58991514 | V24b-E5-MegaStack-PROBE | eigen | 0,351 | 0,323 |
| 29 | 2026-11-27 15:32 | 59008649 | develuse/casmi26-v25d-v23b-v6tf-n128-codex | eigen | 0,365 | 0,328 |
| 30 | 2026-11-27 19:06 | 59015815 | V25c-V23b-E5SpecR4-PCP300-M1w28-FPNetV6-TFMLP-Fix-NoT2x | eigen | 0,371 | 0,329 |
| 31 | 2026-11-27 21:02 | 59019327 | V26a-V25c-FPNetV6-TFMLP-CSIBayesLogOdds50-NoT2x | eigen | 0,377 | 0,334 |
| 32 | 2026-11-28 02:42 | 59030969 | V26c-S2a1-TriBlend-FPNetV7-Node2-A5000 | eigen | 0,377 | 0,325 |
| 33 | 2026-11-28 07:57 | 59042373 | V26e-V26a-CSIBayesLogOdds50-FPNetV7-Node2-A5000 | eigen | 0,381 | 0,324 |
| 34 | 2026-11-28 18:51 | 59065873 | V27c-V26a-TestNetwork-N1c-L035-Lock1-v3 | eigen | 0,376 | 0,334 |
| 35 | 2026-11-28 20:43 | 59069202 | V26g-V26e-X7Pad57Fusion-N2000 | eigen | 0,372 | 0,321 |
| 36 | 2026-11-28 22:09 | 59071511 | V27e-V26e-FPNetV7-TestNetwork-N1c-L035-Lock1 | eigen | 0,378 | 0,325 |
| 37 | 2026-11-29 14:13 | 59107329 | V26f-V26e-Pad57-TriModal | eigen | 0,367 | 0,325 |
| 38 | 2026-11-29 20:12 | 59120789 | V26i-V26e-LeverBundle-NPX-APRIOR-MASS | eigen | 0,381 | 0,324 |
| 39 | 2026-11-29 22:21 | 59125038 | V26d-S2a1-TriBlend-FPNetV8-Node2-A5000 | eigen | 0,370 | 0,325 |
| 40 | 2026-11-30 09:09 | 59150251 | V26k-LockGate-V26fOnV26e | eigen | - | - |
| 41 | 2026-11-30 14:08 | 59161279 | V29-V26e-FPNetLW2-OrderTransplant-Probe | eigen | 0,372 | 0,341 |
| 42 | 2026-11-30 17:45 | 59168991 | V27f-V26e-E5Refit-F1aFast | eigen | 0,371 | 0,327 |
| 43 | 2026-11-30 23:20 | 59179053 | V31-V27g-A2-Recalibrated | eigen | 0,325 | 0,317 |
| 44 | 2026-12-01 14:06 | 59209792 | V32c-V26e-Class2Fit | eigen | 0,344 | 0,318 |
| 45 | 2026-12-01 18:40 | 59218818 | V34a-V33a-MNXref-M6 | eigen | 0,379 | 0,324 |
| 46 | 2026-12-01 18:47 | 59219019 | V33a-V26e-BIO5-M23 | eigen | 0,385 | 0,324 |
| 47 | 2026-12-01 23:53 | 59227154 | V35a-V26e-ICEBERG-GLACIER | eigen | 0,381 | 0,324 |
| 48 | 2026-12-02 01:53 | 59232085 | V28b-V26e-X7CAS9-N2000 | eigen | 0,378 | 0,324 |
| 49 | 2026-12-02 18:01 | 59265423 | V36e-V33a-ICEBERG | eigen | 0,384 | 0,338 |
| 50 | 2026-12-02 18:25 | 59266468 | V39b-V33a-BayesAccumPool | eigen | 0,377 | 0,331 |
| 51 | 2026-12-02 18:25 | 59266448 | V39a-V33a-IDF50-LogOdds50-FormulaBayes50 | eigen | 0,380 | 0,323 |
| 52 | 2026-12-02 19:54 | 59269170 | V39c-V33a-EmpBayes-Epistemic-IDF50-FB50 | eigen | 0,379 | 0,322 |
| 53 | 2026-12-03 08:49 | 59294620 | V39e-V33a-Knownness-K2-Lock | eigen | 0,354 | 0,325 |
| 54 | 2026-12-03 08:51 | 59294690 | V39f-V33a-Knownness-K2-NoLock | eigen | 0,353 | 0,321 |
| 55 | 2026-12-03 12:53 | 59302700 | V39h-V33a-LowRisk-Cleared-764460 | eigen | 0,379 | 0,324 |
| 56 | 2026-12-03 12:56 | 59302766 | HEDGED-FUSION-V33a-4RiskySets-764460 (NON-ZERO-TRUST DIAGNOSTIC awaiti | eigen | 0,340 | 0,317 |
| 57 | 2026-12-03 19:13 | 59315317 | V39g-V33a-OwnExtClean-Primary-Tau80 | eigen | 0,381 | 0,323 |
| 58 | 2026-12-04 00:02 | 59323106 | V39j-V33a-VT-Frozen-Sources | eigen | 0,384 | 0,334 |
| 59 | 2026-12-04 01:18 | 59326214 | V39k-V33a-VT47M-FoldSafeRRF-Clean-FastV2 | eigen | 0,383 | 0,317 |
| 60 | 2026-12-04 13:08 | 59349256 | V39o-V39n-PubChem-CSILogOdds-K600 | eigen | 0,378 | 0,327 |
| 61 | 2026-12-04 16:04 | 59354664 | V39m-V33a-FP-RawSMILES | eigen | 0,376 | 0,321 |
| 62 | 2026-12-04 18:33 | 59358741 | V39l-V33a-VT-RawFP | eigen | 0,376 | 0,317 |
| 63 | 2026-12-05 10:42 | 59387036 | V39s-V33a-LibHybrid | eigen | 0,385 | 0,328 |
| 64 | 2026-12-05 16:48 | 59400461 | V39u | eigen | 0,378 | 0,325 |
| 65 | 2026-12-05 19:34 | 59405740 | V39w-V39s-Engine2Fusion | eigen | 0,346 | 0,318 |
| 66 | 2026-12-05 23:50 | 59412908 | V39t-V39s-CSIPubChem-ICEGL-AS355-GPU | eigen | - | - |
| 67 | 2026-12-06 02:24 | 59418480 | V39x-V39s-AtlasFusion | eigen | 0,385 | 0,328 |
| 68 | 2026-12-06 02:56 | 59419486 | V39y | eigen | 0,381 | 0,324 |
| 69 | 2026-12-06 04:53 | 59423157 | V39z-V39s-UltraMS | eigen | 0,383 | 0,324 |
| 70 | 2026-12-06 14:29 | 59445648 | V39v-V39s-ExternalEvidence | eigen | 0,385 | 0,326 |
| 71 | 2026-12-06 22:31 | 59461242 | V39aa-V39s-E1S-gate | eigen | 0,369 | 0,326 |
| 72 | 2026-12-07 06:37 | 59479087 | V39ab-V39s-LockOnly-PROBE | eigen | 0,120 | 0,129 |
| 73 | 2026-12-07 12:40 | 59493412 | V39ac-V39s-DualRet-UMS-Atlas | eigen | 0,383 | 0,324 |
| 74 | 2026-12-07 22:57 | 59513297 | TB-base-kozykappa-repro | kopie openbare stack | 0,527 | 0,362 |
| 75 | 2026-12-07 23:10 | 59513718 | TB-Codex-MassGuard | kopie openbare stack | 0,527 | 0,362 |
| 76 | 2026-12-07 23:42 | 59514626 | V39bb-V39s-ICEGL-FastV4-GPU | eigen | 0,385 | 0,329 |
| 77 | 2026-12-08 02:49 | 59522836 | V39ba-Cascade-ShadowPrune | eigen | 0,373 | 0,329 |
| 78 | 2026-12-08 09:09 | 59537462 | TB-531-sanpier-repro | kopie openbare stack | 0,531 | 0,364 |
| 79 | 2026-12-08 12:56 | 59546601 | TB-531-fix-extlib | kopie openbare stack | 0,531 | 0,364 |
| 80 | 2026-12-09 00:22 | 59573514 | Finalist-1-Safe-060 | eigen | 0,382 | 0,330 |
| 81 | 2026-12-09 01:39 | 59576145 | Finalist-2-RiskOn-RC9-10 | eigen | 0,377 | 0,331 |
| 82 | 2026-12-09 10:44 | 59597225 | Finalist-1-Safe-L2Lead | eigen | 0,179 | 0,175 |
| 83 | 2026-12-10 05:29 | 59636882 | V39cb-Safe-PopW | eigen | 0,385 | 0,327 |
| 84 | 2026-12-10 22:51 | 59673640 | V39cn-RiskOn-NoL2 | eigen | 0,386 | 0,320 |
| 85 | 2026-12-10 23:02 | 59673905 | V39ca | eigen | 0,379 | 0,328 |
| 86 | 2026-12-10 23:22 | 59674354 | V39co-RiskOn-NoL2-K1500 | eigen | 0,384 | 0,321 |
| 87 | 2026-12-10 23:37 | 59674639 | v39grok-quick v2 | eigen | - | - |
| 88 | 2026-12-12 07:17 | 59738706 | TB-531-ours-l2tims | kopie openbare stack | 0,502 | 0,364 |
| 89 | 2026-12-12 07:18 | 59738772 | Ladder-r2-ens3 | kopie openbare stack | 0,508 | 0,361 |
| 90 | 2026-12-12 07:19 | 59738807 | Ladder-r3-ens3-cv5 | kopie openbare stack | 0,507 | 0,366 |
| 91 | 2026-12-12 10:41 | 59748109 | V39cq-Zoo-Z3A2-AllCand-Unlocked | eigen | 0,364 | 0,318 |
| 92 | 2026-12-12 10:56 | 59748769 | V39cp-Zoo-Z3A2-AllCand | eigen | 0,381 | 0,317 |
| 93 | 2026-12-13 00:04 | 59778721 | V39cu-E5Final | eigen | 0,383 | 0,326 |
| 94 | 2026-12-13 00:07 | 59779019 | V39cv-Z4-Mix50 | eigen | 0,370 | 0,334 |
| 95 | 2026-12-13 00:12 | 59779337 | V39da-Z5c-Mix50-Schild | eigen | 0,377 | 0,336 |
| 96 | 2026-12-13 01:16 | 59781888 | V39db-Z5c-Schild-M7S | eigen | 0,371 | 0,328 |
| 97 | 2026-12-13 05:28 | 59790193 | V39cz-Volledig | eigen | 0,357 | 0,318 |
| 98 | 2026-12-14 08:51 | 59857408 | dj_slag-v3 | eigen | 0,381 | 0,331 |
| 99 | 2026-12-14 16:19 | 59877153 | dj_slag-v4-wissel | eigen | 0,381 | 0,339 |
| 100 | 2026-12-14 18:20 | 59882417 | dj_slag-v5-riskon v2 | eigen | 0,381 | 0,340 |
| 101 | 2026-12-14 18:20 | 59882412 | dj_slag-v5-safe v1 | eigen | 0,379 | 0,332 |
| 102 | 2026-12-14 20:40 | 59886751 | dj_slag-cas9-25m-jev-pycaret | eigen | nog niet | pending |
