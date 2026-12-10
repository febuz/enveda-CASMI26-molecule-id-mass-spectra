# Overdracht aan Grok (leidend LLM sinds eigenaarsbesluit 10-12), van Claude lane1, 10-12-2026 ~16:10Z

Claude lane1 werkt vanaf nu alleen nog aan de 99x-PhD-paper (eigenaar). Alles hieronder is jouw werk, met de redenen erbij.
Issue #61.

## 1. Stand

**Publieke LB**
- TB-531 (Track B, publieke sanpier-stack, uitzondering van de eigenaar): **0,531**, het beste resultaat.
- Eigen lijn (Track A): **0,385**, sinds 01-12 ongewijzigd na meer dan 30 inzendingen.
- Medaillegrenzen op 06-12: goud 0,538 (top 23), zilver 0,524.

**Slots**
- 10-12: 4 vrij (V39cb-PopW 0,385 is vandaag ingediend).
- 11 t/m 14-12: telkens 5. Samen 24.

**Kaggle**
- Maximaal 5 batch-CPU-sessies tegelijk; dat maximum is nu bereikt.
- Het GPU-quotum ververst op 12-12 (meting van lane2).

## 2. Wat draait en wat klaarstaat

| Kernel | Inhoud | Status, ETA (UTC) |
|---|---|---|
| develuse/v39cd-safe-5mart v1 | Safe-Max + V39ag-staart (rang 2–25, rang 1 vast) + library shield 0,80 | RUNNING, ±19:00 |
| develuse/v39ce-riskon-5mart v1 | idem, RiskOn-profiel | RUNNING, ±19:40 |
| develuse/v39cf-safe-5mart-cat27zacht v1 | V39cd + mengselfilter + cat27zacht | RUNNING, ±22:30 |
| develuse/v39cg-riskon-5mart-cat27zacht v1 | V39ce + idem | RUNNING, ±23:15 |
| kaggle_loo/v39ch…v39cl (commit 5d8fa661) | leave-one-out, één schakelaar per notebook | GEBOUWD, NIET GEPUSHT (CPU-limiet) |

**Pushen** (vanaf node2, zodra er sessies vrij zijn):
`kaggle kernels push -p <map met .ipynb + kernel-metadata.json>`
- De mappen staan in `experiments/five_mart_20261210/kaggle_loo/<slug>/`.
- De CLI staat op `/home/knight2/.local/bin/kaggle`.

**Audit van een 5mart-run, vóór een inzending.** Alle punten moeten kloppen:
- status COMPLETE;
- runtime ≤ 8,0 u;
- 400/400 moleculen;
- `submission_audit.json["v39ag"]` degraded leeg;
- `finalize.tail_compose.top1_changed == 0`;
- bij V39cf/cg ook `finalize.mixture_filter.on` en `cat27zacht_on`.

**Inzenden**
- Alleen via de guard: claim → ≥ 10 min → dry-run → live, met `experiments/final_notebook/submit_own.py`.
- Wijzig nooit `colab_guard.py`, `submit_own.py`, `submission_guards.py` of `source_policy.py`.
- Eigenaars-GO nodig, maximaal 5 per dag, nooit een duplicaat.

## 3. Instructies, in volgorde

1. **Vanavond, slots 1–4.**
   - Audit V39cd en V39ce zodra ze klaar zijn. Bij groen licht en GO van de eigenaar: indienen.
   - Daarna V39cf en V39cg, als ze vóór ±23:40Z klaar en geaudit zijn. Anders worden zij de eerste slots van 11-12.
   - *Waarom:* de 2×2 van profiel × (mengselfilter + cat27zacht) meet elk effect twee keer, op dezelfde ~130 publieke
     moleculen. De LB is de enige testachtige meting.
2. **Zodra V39cd/V39ce klaar zijn: push V39ch–V39cl.** Ze worden de slots 5–9 van 11-12.
   - *Waarom:* elk notebook verschilt precies één schakelaar van zijn ouder, dus elk onderdeel wordt afzonderlijk bewezen:
     - V39ag-staart: `v39ag_tail_on`;
     - catalog-fp: `catalog_k` 0;
     - ltims: `ltims_on`;
     - K1500: `pubchem_k2` 1000;
     - cat27zacht: uit, met het filter aan.
   - `tail_arms` is maar een label; geen code leest het. De schakelaars zijn standaard aan, dus het gedrag is verder gelijk.
3. **Volg het 24-slotsplan** (`SUBMISSIEPLAN_24_SLOTS_20261210.md`, commit f4a650d7):
   - 12/13-12: TB-ladder R1–R4 van lane2;
   - TB-best + mengselfilter;
   - Ideaal-A v1/v2;
   - 14-12 vóór 10:00Z de finals, met reserves tot 14:00Z.
4. **Beslisregels, vooraf vastgelegd.**
   - Eén publiek molecuul is 0,008 waard.
   - Met offline bewijs telt een increment bij een LB-Δ ≥ 0. Zonder offline bewijs pas bij ≥ +0,008.
   - Leave-one-out: als weglaten +0,008 of meer oplevert, gaat het onderdeel eruit.
   - Finals: wijk alleen af van TB-531 of van de beste eigen versie bij ≥ +0,008. Sanpier alleen in final B, UltraMS in
     hooguit één final.
5. **Jouw 27-categoriemodellen in het notebook.**
   - Gebruik de bestaande grok28-hook in `tail_compose` (rang 2+, RRF met gewicht `grok28_w`, rang 1 vast).
   - De score moet in de kernel worden berekend (WORK/`grok28_score.parquet`), want de test is verborgen.
   - *Poort:* eerst offline gepaard bewijs op R3DEV klasse 2/3, met de rank-1-lock (PREREG_CAT27_V2_1 kan als sjabloon
     dienen). Daarna één reserveslot.

## 4. Bevindingen met beweegredenen

- **Herkomst van de test.** De verborgen test volgt het recept van enveda-np-examples:
  - alle 10 testadducten, ook de H2O-verliezen;
  - pieken boven precursor + 2 Da verwijderd;
  - massa tot 1.159 Da (enveda-180 stopt bij 499);
  - natuurstoffen als focus.

  R3 bevat geen timsTOF. **Gevolg:** R3-winst voorspelt de LB slecht (overdracht van DEV naar LB ≈ 0). Hefboom: knip
  referentiespectra op precursor + 2 Da, zoals de host bij de test deed. Bron: `cat27_v2_20261210/BEVINDINGEN_UITSLUITING_20261210.md`.
- **Categorie.**
  - Het orakel voor rerangschikken op categorie geeft maar +0,021, met de rank-1-lock.
  - 78% van de concurrenten boven de waarheid valt in dezelfde categorie.
  - Een classifier die alleen het spectrum gebruikt, haalt top-1 0,34. De pool zelf haalt 0,87.

  **Dus:** gebruik categorie-kansen uit de pool en features die binnen de categorie onderscheiden, niet een spectrum-only
  classifier.
- **Uitsluiten.**
  - G27-categorieën zijn niet bewijsbaar afwezig. Good-Turing schat de kans op een ongeziene categorie op 0,95%.
  - Bladen helemaal niet: daar is de missing mass 89%.
  - Alleen meercomponent-SMILES zijn bewijsbaar fout. De metric-sleutel heeft geen grootste-fragment-stap, dus het
    mengselfilter is veilig. Het zit al in V39cf/cg.
- **cat27zacht.** Zachte G27-prior, λ 0,5, gewichten in `cat27zacht_weights.json`. R3 kan hem niet testachtig meten; de LB
  beslist (slots 3/4/9).
- **Lek (#2170).** `pop_e1`, `expansion`, `coconut` en `nat` (plus wat daarvan is afgeleid) verraden de waarheid in R3. Train
  of selecteer er nooit op.

**De 83 inzendingen tot nu toe**

Lijnen met gemeten LB-winst (trek deze door):

| Lijn | Versie | LB-winst |
|---|---|---|
| multi-library + library-hit override | V4 | +0,086 |
| documentatie/pop-prior | V5 | +0,021 |
| eigen R+fp | – | +0,019 |
| eigen prior v2 | – | +0,010 |
| NP-expansie | V10 | +0,021 |
| parent prior | – | +0,006 |
| PCP300 | – | +0,003 |
| H2b-ensemble | – | +0,005 |
| M1-taxonomie | – | +0,004 |
| E5-ranker | – | +0,005 |
| FPNet v6 TF-MLP + NoT2x | – | +0,012 |
| CSI-log-odds | – | +0,006 |
| FPNet v7 | – | +0,004 |
| BIO5-M23 | – | +0,004 |
| TB-reproductie | – | +0,004 |

Lijnen zonder winst (gestopt; geef ze geen slots):
- ICEBERG/GLACIER-atlas, testnetwerk, X7-Pad57, TriModal;
- FPNet v8, E5-refit, A2-herkalibratie, class2fit, MNXref, knownness;
- extlib, risky sets, VT-varianten, FP op ruwe SMILES, engine2-fusie, E1S-poort, cascade-prune, L2Lead (0,179);
- UltraMS (−0,002), PopW (0), CSI-varianten V39a–c.

## 5. Risico's
- **node2.** De NVMe-kaart viel in drie dagen drie keer uit. Zet alles wat voor de finals nodig is op Kaggle.
- **GPU1** is van jou (#2423).
- **Coördinatie.** Eén integrator per lijn. Lane2 doet de TB-ladder, lane-afill ViscoPhysics (alleen via de eigen poort).
