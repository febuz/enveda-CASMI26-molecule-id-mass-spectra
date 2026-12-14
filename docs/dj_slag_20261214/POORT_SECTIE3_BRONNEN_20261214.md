# Poort voor de bronnen uit sectie 3 van de scan (14-12-2026, 15:30Z, claude casusindex)

Opdracht eigenaar ~15:25Z: "Alle punten van 3 inbouwen, gesplitst naar SAFE en RiskOn, PR's maken en datasets op Kaggle klaarzetten waar nodig."

Eigenaar: de stapels rond 0,531 zijn overfit en niet relevant. Die vallen dus buiten deze poort.

Elke bron ging eerst door drie vragen:
1. Mag het volgens de licentie en de regels van de host?
2. Kan set V het eerlijk meten?
3. Kan het iets winnen?

| Bron | Uitslag | Bewijs | SAFE | RiskOn |
|---|---|---|---|---|
| COCONUT 12-2026 (CC0, 248 MB) | **geen winst** | 479.689 stoffen, exact dezelfde als de COCONUT van 11-2026 in onze pools: 0 nieuw, 0 verdwenen. Van de 112 V-antwoorden buiten de pool staat er 0 in COCONUT (`gate_coconut12.py`). | – | – |
| TIMS-Bench (Zenodo 20816379, CC BY 4.0) | **geen winst** | Alleen de timsTOF-bibliotheken gelezen, via een range-request op de zip: REFRAME 7.219 spectra / 5.356 stoffen en de plant-spike-in 290 spectra / 39 stoffen. Het NIST-SRM-bestand is uitgesloten. Alle stoffen staan al in train.parquet. V buiten de pool: 0. V niet op plaats 1: 1 (REFRAME) + 1 (plant), dus hooguit ~+0,002 (`gate_timsbench.py`). | – | – |
| thunderflash/casmi-scorer-timstof-v2 (Apache-2.0) | **afgewezen** | `config.json`: `refit_full: true` op de volledige train.parquet (`data_audit`: 273.833 moleculen). Het model heeft de V- en U0-antwoorden gezien, dus geen eerlijke V-meting mogelijk. Geen trainingscode in de dataset (hostregel #750330: code en data moeten beschikbaar zijn). | – | – |
| qingyu1232/enveda-075-phase3-weights-v4 (CC0) | **afgewezen** | Alleen gewichten en modelcode, geen trainingscode en geen data-audit. Valt onder de hostregel voor reproduceerbaarheid. | – | – |
| jnliang/casmi26-scorers-training-code (CC0) | **niet vandaag** | Alleen code. Inbouwen betekent hun scorers zelf trainen: uren GPU plus een V-meting. | – | na de deadline |
| korokke3/kaggle-live-leaderboard-snapshots | geen modelbron | Alleen bruikbaar om de shakeup te analyseren. | – | – |

## Gevolg voor de finales
- Geen enkele bron uit sectie 3 haalt de poort, dus er komt geen nieuwe SAFE- of RiskOn-variant bij.
- **SAFE:** de E5-lijn (V39cb 0,385 / V39co 0,384), zonder ISDB, blijft ongewijzigd.
- **RiskOn:** dj_slag-v3 (LB 0,381) of dj_slag-v4-wissel. v4-wissel is technisch klaar: de V-benchmark gaf exact 0,55615 en de commit-run was byte-gelijk aan v3.

## Wat de plafondanalyse hierover zegt
- De grootste hefboom is recall: 13,7% van de V-antwoorden staat niet in de pool.
- Geen van de nieuwe bronnen voegt één van die stoffen toe.
- De kloof tussen instrumenten zit in onze leerset en in extlib: extlib is 99% Orbitrap en R3DEV heeft geen timsTOF. train.parquet heeft wél 1,15 M timsTOF-spectra (enveda-180, 182.941 stoffen).

## Klaargezet
- **Privé-dataset `develuse/casmi26-timsbench-timstof-libs`:** REFRAME plus plant-spike-in, zonder NIST, met licentie en sha256 per bestand. Voor na de deadline; in geen enkele finale.
- **PR** met de poortscripts, de v4-wissel-bouwer en deze stukken. Label no-automerge; alleen Codex merget.
