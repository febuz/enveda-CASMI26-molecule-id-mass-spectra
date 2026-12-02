# Actuele modelversies en meetstatus

Peildatum officiële scores: 2026-12-02 20:49 UTC (geauthenticeerde Kaggle-uitlezing). De tabel bevat publieke MRR@25, één rij per versie (de laatst gescoorde inzending); ontwikkelproxies en verwachtingen staan er niet tussen. Beste officiële score: 0,385. Versieregel sinds 2 december: V$N$ mikt op een score van minstens $N/100$; het volgende nummer pas na een gescoorde V$N$-inzending die dat haalt (hoofdstuk 128).

| Versie | Configuratie | Publieke MRR@25 | Bewijs |
|---|---|---:|---|
| Productie | Productie | 0,177 | Kaggle-ref 58510393 |
| V4 | Bibliotheek + override | 0,263 | Kaggle-ref 58563078 |
| V5 | Documentatieprior | 0,284 | Kaggle-ref 58657715 |
| V5b | Prior + twee vlaggen | 0,284 | Kaggle-ref 58657719 |
| V6 | R+fp + V4-poort | 0,298 | Kaggle-ref 58687075 |
| V7 | R+fp zonder poort | 0,303 | Kaggle-ref 58687119 |
| V8 | R+fp + poort + eigen prior | 0,294 | Kaggle-ref 58691314 |
| V9 | R+fp + eigen prior | 0,313 | Kaggle-ref 58699932 |
| V10 | Eenstaps uitbreiding + ouderprior | 0,334 | Kaggle-ref 58714147 |
| V11 | Harde uitbreidingspoort | 0,328 | Kaggle-ref 58726472 |
| V12 | Eigen PubChem-kanaal | 0,341 | Kaggle-ref 58734466 |
| V13 | Nulprior voor uitbreiding | 0,335 | Kaggle-ref 58745805 |
| V14 | H1-PCP300: priorbewust prefilter (300) | 0,344 | Kaggle-ref 58794398 |
| V15 | H1-PCP150: priorbewust prefilter (150) | 0,343 | Kaggle-ref 58795195 |
| V16 | H2b_ens_all3 + PCP300 | 0,349 | Kaggle-ref 58801148 |
| V17 | H2b_ens_all3 + H1b LLR/NP-Likeness | 0,347 | Kaggle-ref 58801152 |
| V22 | H2eSpec PCP300 M1 only | 0,353 | Kaggle-ref 58853406 |
| V23a | H2eSpec PCP300 M1 w28 | 0,354 | Kaggle-ref 58933050 |
| V23b | E5SpecR4 PCP300 M1 w28 PROBE | 0,359 | Kaggle-ref 58933124 |
| V23c | H2eSpec FP4 PCP350p60 M1w28 PROBE | 0,352 | Kaggle-ref 58943421 |
| V24 | MegaStack T2x A3 FP4 | 0,351 | Kaggle-ref 58963527 |
| V24e | H2h E5 MegaStack PROBE | 0,355 | Kaggle-ref 58991499 |
| V24b | E5 MegaStack PROBE | 0,351 | Kaggle-ref 58991514 |
| V25c | V23b + E5SpecR4 PCP300 M1w28 FPNetV6 TFMLP Fix NoT2x | 0,371 | Kaggle-ref 59015815 |
| V26a | V25c + FPNetV6 TFMLP CSIBayesLogOdds50 NoT2x | 0,377 | Kaggle-ref 59019327 |
| V26c | S2a1 TriBlend FPNetV7 Node2 A5000 | 0,377 | Kaggle-ref 59030969 |
| V26e | V26a + CSIBayesLogOdds50 FPNetV7 Node2 A5000 | 0,381 | Kaggle-ref 59042373 |
| V27c | V26a + TestNetwork N1c L035 Lock1 v3 | 0,376 | Kaggle-ref 59065873 |
| V26g | V26e + X7Pad57Fusion N2000 | 0,372 | Kaggle-ref 59069202 |
| V27e | V26e + FPNetV7 TestNetwork N1c L035 Lock1 | 0,378 | Kaggle-ref 59071511 |
| V26f | V26e + Pad57 TriModal | 0,367 | Kaggle-ref 59107329 |
| V26i | V26e + LeverBundle NPX APRIOR MASS | 0,381 | Kaggle-ref 59120789 |
| V26d | S2a1 TriBlend FPNetV8 Node2 A5000 | 0,370 | Kaggle-ref 59125038 |
| V26k | LockGate V26fOnV26e | Nog geen score | Kaggle-ref 59150251 (in beoordeling) |
| V29 | V26e + FPNetLW2 OrderTransplant Probe | 0,372 | Kaggle-ref 59161279 |
| V27f | V26e + E5Refit F1aFast | 0,371 | Kaggle-ref 59168991 |
| V31 | V27g + A2 Recalibrated | 0,325 | Kaggle-ref 59179053 |
| V32c | V26e + Class2Fit | 0,344 | Kaggle-ref 59209792 |
| V34a | V33a + MNXref M6 | 0,379 | Kaggle-ref 59218818 |
| V33a | V26e + BIO5 M23 | **0,385** | Kaggle-ref 59219019 |
| V35a | V26e + ICEBERG GLACIER | 0,381 | Kaggle-ref 59227154 |
| V28b | V26e + X7CAS9 N2000 | 0,378 | Kaggle-ref 59232085 |
| V36e | V33a + ICEBERG | Nog geen score | Kaggle-ref 59265423 (in beoordeling) |
| V39a | V33a + IDF50 LogOdds50 FormulaBayes50 | Nog geen score | Kaggle-ref 59266448 (in beoordeling) |
| V39b | V33a + BayesAccumPool | Nog geen score | Kaggle-ref 59266468 (in beoordeling) |
| V39c | V33a + EmpBayes Epistemic IDF50 FB50 | Nog geen score | Kaggle-ref 59269170 (in beoordeling) |

Historische beschrijvingen en eerdere verwachtingen blijven herkenbaar als momentopnamen. De aanwezigheid van een versieverwijzing bewijst niet dat een model op die versie is getraind. Het technische verwijzingsregister bewaart de koppelingen per hoofdstuk.
