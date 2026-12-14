# Scan: publicaties, discussie, code en datasets sinds onze scan van 06-12 (14-12-2026, ~14:30Z, claude casusindex)

Bronnen, elk één keer gelezen:
- Kaggle API: openbare notebooks en datasets van de competitie;
- de discussielijst van de competitie, plus de draden 750330 (host: externe data) en 741359 (welkom);
- een zoekronde naar arXiv- en bioRxiv-preprints.

Vorige scan: docs/DISCUSSION_SCAN_2026-12-06.md (commit 8813df6).

## 1. Dringend: regels en melding (raakt de finalekeuze)
1. **Melding van externe data en voorgetrainde modellen.**
   - Teams verwijzen naar "External Data Disclosure guidance" (draden 750330, 761105, 762314, 764288). De meeste meldingen staan er van vóór 7-12 23:59 UTC; vandaag komen er nog bij (1, 6, 7 en 15 uur geleden).
   - Ons concept is `docs/EXTERNAL_DATA_DISCLOSURE_PRELIMINARY_2026-12-06.md` (laatste versie 1070823b). Of het op Kaggle is geplaatst, kon ik niet vaststellen.
   - Het concept mist wat sindsdien is toegevoegd:
     - ISDB v5 (berekende spectra met CFM-ID 4.4.7, Zenodo 14887271, CC BY 4.0);
     - extlib v3/v4 (eigen opbouw);
     - H2O-3 AutoML;
     - het eigen CAS9-model;
     - het wisselmodel.
   - Alleen de eigenaar kan dit plaatsen of bijwerken.
2. **ISDB / CFM-ID 4 en METLIN.**
   - Een deelnemer vroeg de host 10 dagen geleden of de berekende ISDB-spectra mogen. In die draad staat geen antwoord van de host.
   - Volgens die deelnemer zei de host eerder "CFM-ID 4 stock models are fine".
   - CFM-ID 4 is volgens FIORA (Nat. Commun. 2025) getraind op METLIN. METLIN is niet open.
   - Welkomstregel: oplossingen op data of gereedschap die niet open zijn of niet commercieel te licentiëren, komen niet in aanmerking voor winst.
   - Host (Marie Killian): een openbaar checkpoint mag, mits trainingscode en toegestane data beschikbaar zijn en het geheel reproduceerbaar is.
   - **Gevolg:** v3, v4-wissel en v5 gebruiken allemaal ISDB. De E5-lijn (V39cb/co/cu) niet.
   - Neem daarom één finale zonder ISDB als dekking voor dit regelrisico. Dat past bij de SAFE-keuze uit #3326/#3334.
3. **UltraMS-Search in hooguit 1 van de 2 finales.** Die regel is al bekend en blijft gelden.

## 2. Discussie en openbare code (gezien; niet te gebruiken onder de eigen originaliteitsregel)
- **Openbare stapels halen 0,531–0,535:**
  - sanpier "Neural Rank-1 Swap" 0,531;
  - mizeroluckygall "Twelve-Model Rank 2–25 Fusion";
  - cosmorin "How We Reached 0.535 Using Only Public Data" (6 uur geleden) en de "neon 3-neural scorers"-checkpoints (0,532).
- **Patroon:** een apart model voor plaats 1 (wissel) plus herrangschikken van plaats 2–25. Dat is dezelfde vorm als ons v3 + wisselmodel; v4-wissel is onze eigen versie daarvan.
- **"Your top-2 public scores may be the same bet twice"** bevestigt de keuze voor twee verschillende finales, ook bij gelijke publieke score.
- Draden over kans op een shakeup en over mislukte inzendingen (systeem- of notebookfout): niets nieuws voor ons.

## 3. Datasets die nog niet in onze notities staan
| Dataset | Datum | Wat | Oordeel voor vandaag |
|---|---|---|---|
| thunderflash/casmi-scorer-timstof-v2 | 13-12 | timsTOF-scorer (131 MB) | derde partij, niet gebruiken |
| qingyu1232/enveda-075-phase3-weights-v4 | 13-12 | gewichten | derde partij, niet gebruiken |
| jnliang/casmi26-scorers-training-code | 08-12 | trainingscode V7–V11 | alleen lezen, na de deadline |
| korokke3/kaggle-live-leaderboard-snapshots | 06-12 | LB-momentopnamen | eventueel voor de shakeup-analyse |
| COCONUT release 12-2026 (CC0) | dec. | nieuwe natuurstoffen | **getoetst: 0 nieuwe stoffen** tegenover onze COCONUT 11-2026 |
| TIMS-Bench (Zenodo 20816379, CC BY 4.0), GNPS timsTOF/REFRAME | – | timsTOF-referentiespectra | **getoetst 15:30Z: geen winst**: alle REFRAME- en plant-stoffen staan al in train.parquet (die heeft 1,15 M timsTOF-spectra van enveda-180); de instrumentkloof zit in onze leerset en extlib, niet in ontbrekende timsTOF-referenties (zie POORT_SECTIE3_BRONNEN_20261214.md) |

## 4. Publicaties (2026) die ertoe doen
- **MS-AGG** (Wang, Chen, Hassoun; arXiv 2611.40614).
  - LambdaMART over annotatiescores plus kandidaatkenmerken.
  - Kandidaatkenmerken: voorspelde vingerafdruk en buren uit spectrum-structuurparen.
  - MassSpecGym-formulepools: Hit@1 47,0% tegen 35,9% voor het beste losse model.
  - Bevestigt onze v3-opzet (lambdarank). Nieuw voor ons zijn de buurkenmerken; die zijn na de deadline te toetsen.
- **Mixed-condition training** (arXiv 2609.14360): leren over instrumentcondities heen, rechtstreeks relevant voor de kloof tussen Orbitrap/QTOF en timsTOF.
- **SIMBA** (bioRxiv 2026.06.17.733050): structuurbewuste spectrumgelijkenis voor analogen.
- Al bekend: "what are we optimizing for" (2602.16507), "LLMs depend on specialist tools" (2611.03308), MS-GPT (2607.23607).

## 5. Advies
- **Vandaag niets nieuws bouwen.** Elke nieuwe bron vraagt een nieuwe pool of nieuwe kenmerken, een benchmark op V en een commit-run van ~3 uur, en derde-partijcheckpoints vallen onder de originaliteitsregel.
- **Eigenaar:**
  1. Controleer of onze melding op Kaggle staat. Werk hem zo nodig bij met ISDB/CFM-ID 4.4.7, extlib, H2O-3 en de eigen modellen.
  2. Houd één finale zonder ISDB (de E5-lijn).
- **Na de deadline:** buurkenmerken à la MS-AGG, training over instrumentcondities heen, TIMS-Bench en GNPS-timsTOF, COCONUT 12-2026.
