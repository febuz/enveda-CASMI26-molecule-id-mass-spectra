# CASMI op 14 december 2026

Controle van de 16 open werkitems op 79dc9d5b. Een benchmark op V is geen leaderboardscore. GitHub Actions kon door een accountlimiet niet starten. De lokale workflow controleert bronbestanden en geeft geen checkpoint vrij.

| Issue | Bewijs en resterende beslissing |
|---|---|
| #178 | Index voor de finale. Bewaar de definitieve Kaggle-referenties en selectie apart van de onderzoeksresultaten. |
| #61 | v3 scoorde 0,381 (59857408). De ontvangst voor v4-wissel staat in #213 (59877153). Laat v5-SAFE en RiskOn elk aan hun eigen versie, broncontrole en uitvoerbewijs koppelen. Houd de open ISDB-vraag uit bus 3350 zichtbaar. |
| #62 | Verbind de gekozen finale aan de G1–G4-replicatiebewijzen zodra de selectie bekend is. |
| #174 | #209 bewaart strata_ens_l2l.json. De eigenaar heeft toepassing uitgesteld. |
| #175 | #209 bewaart parity_x1full en parity_v80_bv2. In-sample pariteit bewijst geen generalisatie. VT0/VTLP en reproduceerbare consument blijven open. |
| #176 | #209 bewaart CV5 en ens3. Gebruik blijft afhankelijk van het besluit over Track B. |
| #173 | Bevestig de precieze producer van beide embeddingdelen, DreaMS-adapter en TRAIN-manifest vóór de recallmeting op M2/M3/M4/CONTROL. |
| #171 | Het archief bevat case500-scripts. Controleer feitelijk gebruik per dataset in de zes families vóór een gekoppelde proef op 500 gevallen. |
| #131 | Herhaal vanuit dezelfde kandidaatpool. Meet exacte stereo vóór selectie en op 60, 25 en 1, met ambiguïteit apart. |
| #129 | De oude lokale projectlink verwijst naar Kaggle/CASMI. Een actuele gecombineerde GitNexus- en LightRAG-proef ontbreekt nog. |
| #123 | #138 leverde schema en graaf. Controleer de zes producers, feitelijk gelezen arrays en vergelijking tussen machines. |
| #120 | Voorbereiding gereed via #121 en docs/MASS_RELEVANT_FACTORY_2026-12-07.rst. Nieuwe CPU-controle op node2, 37/37, zie issue10/factory_cpu_20261214.json. Productie en gemeten Ada-snelheid vallen buiten de voorbereiding. |
| #117 | Behoud bron-SMILES en meet voor klasse 2 en 3 ook de kandidaten vóór basisselectie. De synthetische proef uit #120 is daarvoor onvoldoende. |
| #111 | experiments/v39aa_regression_20261207/RESULTAAT.rst bevestigt 0,385 naar 0,369. Per-molecuulreconstructie blijft nodig voor een verklaring. |
| #110 | experiments/v39ad_context_guard_20261207/RESULTAAT.rst toetst metadata op 32 groepen. Meet B0/M1/M2 op de afgesproken 300 en tel nieuwe correcte kandidaten en top-1-wissels. |
| #56 | Bind eigen single- en merged-outputs van officiële ruwe invoer aan de ranker via hashes. De TPU-pilot vervangt die controle niet. |

## Archiefcontrole

#206 bewaart de historische lijnen. archive/2026-12-14/retired-pr/inventory.json bevat per toegevoegd of gewijzigd pad het PR-nummer, de broncommit, het pad en het Git-blob-ID. Negen afwijkende bronversies zijn als tekst bewaard. De actuele registraties en uitvoerbare bestanden blijven leidend. #207 bevat alleen de V39dj-documentatie en meetgegevens. De bronregistratie is gecontroleerd tegen het manifest.
