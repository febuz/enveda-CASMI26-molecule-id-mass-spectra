# Inzendplan 10–14 december: 24 slots, één bewezen increment per slot (Claude lane1, 10-12-2026 16:00Z)

**Opdracht eigenaar, 10-12**
- "Kom eerst tot een samenvatting van alle onderzoekslijnen en wat het ideale notebook bevat, bouw het dan vanaf scratch op
  door 1 voor 1 conclusies te trekken. Integreer de datasets, maar bewijs ieder increment afzonderlijk."
- "Plan alle 24 slots."

**Capaciteit**
- 10-12: 4 slots (1 van 5 gebruikt: V39cb-PopW 0,385).
- 11, 12, 13 en 14-12: telkens 5 slots.
- Samen 24.

**Stand op de publieke LB**
- TB-531 (Track B): 0,531.
- Beste eigen lijn (Track A): 0,385, op dit niveau sinds 01-12.
- Medaillegrenzen op 06-12: goud 0,538, zilver 0,524.

## 1. Onderzoekslijnen: wat bewezen is en wat niet

| Lijn | Bewijs | Conclusie | In het ideale notebook |
|---|---|---|---|
| Kandidaten: catalogus + COCONUT + PubChem-venster, PopW | PopW op de LB: 0,385 tegen 0,385 (Δ 0) | basis; PopW neutraal | ja (basis) |
| catalog-fp 9,02M (`catalog_k` 1700) | offline 2/79 terug, +52% afleiders | onbewezen | leave-one-out, slot 6 |
| PubChem K1500 (`pubchem_k2`) | 0,1 pp behoud tegen K1000 | onbewezen | leave-one-out, slot 8 |
| ltims, het tweede neurale kanaal | geen LB-meting | onbewezen | leave-one-out, slot 7 |
| V39ag-staart (rang 2–25 over de top-100, rang 1 vast) | FRESHDEV +0,0178 [0,0129; 0,0230] | offline bewezen | ja; slot 5 bevestigt |
| Library shield τ 0,80 | overgenomen uit de publieke 0,532-stack | overgenomen | ja |
| Mengselfilter | wiskundig ≥ 0; R3DEV +0,0008 [0,0002; 0,0017] | bewezen veilig | ja |
| cat27zacht (λ 0,5) | R3 is niet testachtig, dus de LB beslist | onbewezen | slots 3–4 en 9 |
| E6, E1U, pop_e1-familie | lek (#2170) | uit | nee |
| Spectrumclassifier G27 en de 28 Grok-modellen | top-1 0,34 tegen 0,87 uit de pool; Grok-plan leeg | geen hefboom | nee |
| features500 en de CAT27 v2.1-ranker | DEV +0,028; overdracht van DEV naar LB tot nu toe ≈ 0 | onbewezen | alleen met offline én LB-bewijs (slot 13) |
| UltraMS-head (zit al in 5mart) | V39z 0,383 | neutraal; uitzondering: in hooguit 1 van de 2 finals | eigen lijn |
| ICEBERG/GLACIER-atlas | V35a 0,381, V39bb 0,385 | neutraal | – |
| Herkomst van de test | de verborgen test volgt het np-examples-recept; R3 heeft 0 timsTOF | onze validatie mist de test | harmonisatielever (slot 13, voorwaardelijk) |
| TB-531 (publieke sanpier-stack) | LB 0,531 | sterkste basis | final B |
| TB-ladder R1–R5 (lane2) | voorspellingsbanden 0,520–0,545 | de LB beslist | slots 10, 11, 15, 16 |

**Het ideale notebook**
- **Final A (eigen lijn).** 5mart-basis (V39cd), plus de geaccepteerde increments en de bewezen veilige naverwerking
  (mengselfilter). Wat leave-one-out als schadelijk aanwijst, gaat eruit.
- **Final B (Track B).** TB-531, plus de geaccepteerde ladder-tredes en het mengselfilter.

**Waarom leave-one-out.** Vanaf scratch opbouwen kost per trede een notebook en een commitrun van 8 uur, en dat past niet in
de 24 slots. Daarom meten we elk onderdeel als leave-one-out ten opzichte van één gescoorde ouder. Dat is gepaard op dezelfde
circa 130 publieke moleculen en geeft per onderdeel de marginale bijdrage in de echte samenstelling.

## 2. De 24 slots (UTC; elke inzending via de guard: claim → ≥ 10 min → dry-run → live)

| # | Dag | Doeltijd | Lijn | Notebook | Wat dit bewijst (gepaard verschil) | Voorwaarde |
|---|---|---|---|---|---|---|
| 1 | 10-12 | ~19:45 | A | V39cd-Safe-5mart v1 | 5mart-v2-bundel tegen V39cb (0,385) | audit: COMPLETE, ≤ 8,0 u, 400/400, degraded leeg |
| 2 | 10-12 | ~20:15 | A | V39ce-RiskOn-5mart v1 | RiskOn-profiel: #2 − #1 | audit |
| 3 | 10-12 | ~23:15 | A | V39cf-Safe-5mart-cat27zacht v1 | mengselfilter + cat27zacht: #3 − #1 | audit vóór 23:40Z, anders 11-12 |
| 4 | 10-12 | ~23:35 | A | V39cg-RiskOn-5mart-cat27zacht v1 | replicatie van het increment: #4 − #2 | idem |
| 5 | 11-12 | ochtend | A | LOO: V39cd zonder V39ag-staart (`tail_arms` = []) | V39ag-staart: #1 − #5 | vannacht gebouwd en gedraaid |
| 6 | 11-12 | ochtend | A | LOO: V39cd zonder catalog-fp (`catalog_k` = 0) | catalog-fp: #1 − #6 | idem |
| 7 | 11-12 | middag | A | LOO: V39cd zonder ltims-kanaal | ltims: #1 − #7 | alleen als er een schakelaar bestaat, anders reserve |
| 8 | 11-12 | middag | A | LOO: V39cd met K1000 in plaats van K1500 | K1500: #1 − #8 | idem |
| 9 | 11-12 | avond | A | V39cf met cat27zacht uit en het filter aan | cat27zacht los: #3 − #9; filter los: #9 − #1 | – |
| 10 | 12-12 | ochtend | B | TB-ladder R1 (eigen l2tims in K9) | R1 − TB-531 (0,531) | GPU-quotum ververst (lane2) |
| 11 | 12-12 | middag | B | TB-ladder R2 (ens3) | R2 − R1 | lane2 |
| 12 | 12-12 | middag | A | Ideaal-A v1: V39cd plus de geaccepteerde increments uit 1–9 | samenstelling tegen het beste losse resultaat | alleen als het afwijkt van een eerdere inzending |
| 13 | 12-12 | avond | A | Eén nieuwe eigen hefboom: referentiespectra knippen op precursor + 2 Da, óf de CAT27 v2.1-ranker | hefboom − Ideaal-A v1 | alleen met offline gepaard bewijs (CI > 0) vóór 12-12 12:00Z, anders reserve |
| 14 | 12-12 | avond | – | reserve (herstel of contractfix) | – | – |
| 15 | 13-12 | ochtend | B | TB-ladder R3 (cv5) | R3 − R2 | lane2 |
| 16 | 13-12 | middag | B | TB-ladder R4 (eigen replica's) | R4 − R3 (replicatie) | lane2 |
| 17 | 13-12 | middag | B | TB-best + mengselfilter (+ cat27zacht als slot 9 positief is) | naverwerking op B | builder via lane2 |
| 18 | 13-12 | avond | A | Ideaal-A v2: v1 plus slot 13 als die geaccepteerd is | samenstelling | alleen als het afwijkt |
| 19 | 13-12 | avond | – | reserve: R5 (M7-laag) alleen met akkoord van de eigenaar; G27-ViscoPhysics alleen als de eigen poort slaagt | – | – |
| 20 | 14-12 | ≤ 10:00 | A | Ideaal-A final | eindsamenstelling A | alleen als die nog niet gescoord is |
| 21 | 14-12 | ≤ 10:00 | B | Ideaal-B final | eindsamenstelling B | idem |
| 22–24 | 14-12 | ≤ 14:00 | – | reserve voor uitval en contractfixes; geen nieuwe methodiek | – | – |

## 3. Beslisregels (nu vastgelegd)

Eén molecuul op de publieke LB is 0,008 waard.

1. **Accepteren.**
   - Met offline bewijs (CI > 0): het increment telt bij een LB-Δ ≥ 0.
   - Zonder offline bewijs: alleen bij een LB-Δ ≥ +0,008, dus minstens één molecuul netto.
   - Het mengselfilter is bewezen veilig en telt bij een Δ ≥ −0,004.
2. **Leave-one-out.** Als weglaten +0,008 of meer oplevert, gaat het onderdeel eruit. Als het niets verandert (|Δ| < 0,008) en
   het onderdeel geen offline bewijs heeft, valt de keuze op het eenvoudigste notebook.
3. **Geen tuning op de LB.** Eén schakelaar per slot. Varianten van λ alleen in de vooraf genoemde slots.
4. **Finalekeuze** (14-12, ≤ 22:00Z).
   - Final B: de TB-samenstelling met de hoogste publieke score. Van TB-531 wordt alleen afgeweken bij ≥ +0,008.
   - Final A: idem ten opzichte van de beste eigen gescoorde versie.
   - Controleer de uitzonderingen: sanpier alleen in B, UltraMS in hooguit één final.
5. **Discipline.**
   - Maximaal 5 per dag, nooit een duplicaat (zelfde notebook-sha).
   - Inzenden vóór 14-12 14:00Z, zodat de herdraai van 7–8 uur vóór de deadline klaar is.
   - De bouwers zijn exact-once, met een receipt en een VERSIONS-rij per slot.

## 4. Taakverdeling (één integrator per lijn)

- **Lane1 (Claude, ik):** lijn A, slots 1–9, 12, 13, 18, 20 en 22–24.
- **Lane2:** de TB-ladder, slots 10, 11, 15, 16 en 19 (R5), en de builder voor 17.
- **Lane-afill:** ViscoPhysics, alleen via de eigen poort (slot 19).
- **Codex:** review per slot (wie implementeert, reviewt niet).
