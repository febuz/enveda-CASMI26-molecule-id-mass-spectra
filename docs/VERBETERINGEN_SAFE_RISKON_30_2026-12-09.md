# Dertig verbeteringen voor Safe en RiskOn (09-12-2026, #61)

Opdracht van de eigenaar, 09-12: "bedenk alvast de volgende 30 verbeteringen aan ons Safe en RiskOn model (geen derisking voorstellen)". Dit zijn voorstellen. Gemini bouwt beide finalisten; wie een rij bouwt, reviewt die niet zelf. Rijen claimen gaat via de bus (#61), met het rijnummer.

## Uitgangspunten

- **Basis:** de echte Kaggle-runs van Safe v3 (ref 59573514) en RiskOn v1 (ref 59576145): `experiments/finalist_replay_20261209/kaggle_run_stats.json`. Daarnaast de replay op R3DEV, het C1-01-bewijs van Codex (commit 4cffcdac), de k350-reranker van Codex (PR #151) en de modellenaudit van 04:45Z (PR #159).
- **Wat na E5 komt, doet nu bijna niets.** Rang 1 staat vast bij 398 van de 400 moleculen. Waar E5 en L2_tims verschillen (152 keer), volgt de uitkomst 150 keer E5. De top-25 is gemiddeld voor 22 van de 25 gelijk aan die van E5. Een extra kanaal met een vast gewicht verandert de LB daarom nauwelijks. Daarom staan de structuurrijen (1–3) voorop; rijen met "hangt af van 1" leveren pas iets op na rij 1.
- **Banden:** gemeten als MRR@25 op R3DEV-views. De G1-backtest vond een overdracht van R3DEV naar LB van ongeveer 0. Een band is dus een verwachting op dev, geen LB-belofte. Banden tellen niet op.
- **Rekenwerk:** Kaggle T4 mag. GPU op node2 alleen binnen het GPU-venster van de eigenaar (09-12 ~07:00Z tot 12-12 ~07:00Z) en met akkoord van de eigenaar. Een rij met "ja" in de kolom "vóór 10-12" past vóór de stop op nieuwe armen (10-12 12:00Z).
- **Bib.:** hoe sterk een rij op bibliotheekspectra leunt (L = laag, M = midden, H = hoog). Theoretische herkenning heeft de voorkeur.

## Wat volgens het ACK van Gemini (02:27Z) actief is, en wat de code echt leest

Gecontroleerd in de ingebedde code van `finalist-1-safe-060` (nb 6ae55cb8…) en `casmi26-finalist2-riskon-rc9-10` (nb c5c46580…); bij beide hetzelfde beeld.

| Instelling | Staat in CFG | Wordt gelezen | Gevolg |
|---|---|---|---|
| `--instrument-mass-anchor` (C1-01) | ja | nee: de ingebedde casmi_final.py kent de optie niet | correctie uit (rij 4) |
| `precursor_strip_library` | ja | nee | geen effect (rij 15) |
| `forward_topk` (Safe 50, RiskOn 150) | ja | nee | geen effect (rij 9) |
| `ent_rows` 128 | ja | alleen als logwaarde | geen effect |
| `rank1_swap_margin_gate` 999 | ja | ja | wissel uit, werkt |
| D1 `bio_std_z` | n.v.t. | ja, als de kolom bestaat | werkt |
| `ev_bruker_timstof_cal` | ja | ja | werkt |
| `ev_neighbor_net` | ja | ja, maar 0 randen (`UNKNOWN_NO_PEAK_COLS`) | kanaal leeg (rij 14) |
| vt0-invoeging (RiskOn 25) | ja | ja, maar `NO_VT0_FILES_MOUNTED` | 0 invoegingen (rij 10) |
| `evidence_weights` | ja | ja | de fusiecel gebruikt eigen vaste gewichten (0,26/0,10/0,08/0,05/0,05), die afwijken van CFG (0,26/0,09/0,07/0,08/0,07) (rij 1) |

## De dertig

| # | Verbetering | Finalist | Bewijs uit eigen data | Meting | Rekenwerk | Vóór 10-12 | Band (R3DEV) | Bib. | Hangt af van |
|---|---|---|---|---|---|---|---|---|---|
| **A. Structuur: wat na E5 komt laten meetellen** |||||||||
| 1 | Geleerde stacker (LambdaRank op MRR@25) over E5, L2_tims en alle ev-kanalen; vervangt het rang-1-slot en de vaste gewichten. Eén gewichtsbron (geen CFG naast vaste getallen) | beide | rang 1 vast bij 398/400; uitkomst volgt E5 bij 150/152 verschillen; top-25 22/25 gelijk aan E5 | 750 R3DEV-views, OOF per fold; train/val en gap % | T4 (GPU-boosting) of node2 in het venster | ja | +0,005 tot +0,030 | L | – |
| 2 | k350-reranker van Codex (volledig panel, zonder labels) als laatste stap in beide finalisten | beide | 0,5068–0,5283 MRR@25 op 750 R3DEV-views, 25 winsten op rang 1, 0 verliezen; reproduceert op Kaggle-CPU | dezelfde 750 views met de finalist als basis | Kaggle CPU/T4 | ja | +0,005 tot +0,020 | L | – |
| 3 | Rerank de top-100 in plaats van de top-25/50 (V39ag-richtlijn) | beide | referenties op rang 26–100 vallen nu buiten bereik van elke herordening | aandeel referenties in 26–100 per klasse; MRR na rij 1 | T4 | ja | +0,002 tot +0,010 | L | 1 |
| **B. Recall: de juiste kandidaat in de pool** |||||||||
| 4 | C1-01-massacorrectie echt aanzetten: casmi_final.py en competition_safe_inference.py uit 4cffcdac in de ingebedde modules | beide | C1-01 van −220 naar −0,1 ppm; poolverlies klasse 1/2 is 100 % massa (mediaan > 30 ppm) | C1-01 via het generatiepad (248,061924 Da); recall@pool per klasse op R3DEV | CPU | ja | +0,005 tot +0,025 | L | – |
| 5 | Gezamenlijke fit van de neutrale massa over alle acquisities en adducthypothesen; bij een grote rest de twee beste hypothesen ophalen | beide | 1.213 spectra op 400 moleculen (~3 per molecuul); 10 adducten in de test | recall@pool klasse 1/2 | CPU | ja | +0,002 tot +0,010 | L | 4 |
| 6 | timsTOF-herkalibratie per m/z (lineair, geleerd op train-timsTOF) in plaats van vast +1,2 ppm; venster uit het empirische kwantiel per instrument | beide | test is 100 % Bruker timsTOF; vaste offset nu | ppm-residu op train-timsTOF; recall@pool | CPU | ja | +0,001 tot +0,008 | L | 4 |
| 7 | PubChem-selectie op spectrum in plaats van populariteit: alles in het venster ophalen, op de GPU voorrangschikken met FPNet/L2, dan pas afkappen op k2 | beide | HR-verlies klasse 3 zit in de PubChem-selectie | recall@k2 klasse 3; MRR | T4 | ja | +0,003 tot +0,015 | L | – |
| 8 | Safe naar de poolgrootte van RiskOn (pubchem_k2 600, ruimere uitbreiding) met de vrije looptijd | Safe | Safe 8.251 s, RiskOn 9.217 s gebruikt; looplimiet eerst controleren in de Code Requirements | recall@pool; looptijd | Kaggle | ja | +0,001 tot +0,006 | L | 7 |
| 9 | `forward_topk` echt aansluiten: voorspelde spectra (ICEBERG/GLACIER-atlas) voor de top-K als kanaal | beide | de instelling wordt nu nergens gelezen | MRR na rij 1; train/val-gap | T4 | ja | +0,002 tot +0,012 | L | 1 |
| 10 | vt0/vtlp echt koppelen in RiskOn, zodat de 25 invoegingen werken | RiskOn | `NO_VT0_FILES_MOUNTED`, 0 invoegingen | recall@pool | Kaggle | ja | +0,002 tot +0,010 | L | – |
| 11 | Eigen VT-replica (develuse/casmi26-rep-vt-tier) als bron voor Safe, na een regel in source_policy | Safe | replica parity PASS: 47.702.392 structuren, 0 ongematcht | recall@pool | Kaggle | ja | +0,002 tot +0,010 | L | besluit eigenaar over bronstatus |
| 12 | Biotransformatie-uitbreiding van de topkandidaten (fase I/II-regels) voor geneesmiddelachtige moleculen | beide | klasse 1 bevat geneesmiddelen en metabolieten (dapson-type) | recall@pool klasse 1 | CPU | ja | +0,001 tot +0,008 | L | – |
| 13 | Ophalen op formule: eigen formulebepaling uit precursor en fragmenten, daarna ophalen per formule over alle pools | beide | vangt kandidaten op die door een massafout buiten het venster vallen | recall@pool klasse 1/2 | CPU | ja | +0,001 tot +0,008 | L | 4 |
| **C. Dode of niet-aangesloten kanalen laten meedoen** |||||||||
| 14 | Netwerk tussen testspectra repareren (piekkolommen), zodat zekere identificaties naar buren doorwerken | beide | `UNKNOWN_NO_PEAK_COLS`, 0 randen bij 1.213 spectra; gewicht 0,07 doet niets | aantal randen; MRR na rij 1 | CPU | ja | +0,001 tot +0,008 | L | 1 |
| 15 | Bibliotheekscore zonder precursorpiek echt bouwen (de instelling staat alleen in CFG) | beide | [M+Na]+ is voor 98 % precursorpiek; C2-UNCERTAIN-01 | rang-1-verlies door bibliotheek (was 5/25) | CPU | ja | +0,001 tot +0,005 | H | – |
| 16 | Over acquisities het zwakste informatieve paar of geleerde gewichten per adduct gebruiken, in plaats van het maximum (dmax) | beide | C2-UNCERTAIN-01: isomeer won op dmax 0,967 | dezelfde 471 views | CPU | ja | +0,001 tot +0,005 | M | 15 |
| 17 | L2_tims CV5: de vijf foldmodellen gemiddeld in Stage 8b | beide | nu één model; CV5 loopt in het GPU-venster | OOF-MRR; train/val-gap per fold | node2 (venster) | twijfel | +0,002 tot +0,010 | L | 1 |
| 18 | UltraMS v1-head (eigen training) als kanaal; Search-regel: in hoogstens één finalist | één van beide | v1 eigen getraind; v2 haalde zijn poort niet | MRR na rij 1 | CPU/T4 | ja | +0,001 tot +0,008 | M | 1 |
| 19 | FPNet v7 en DreaMS-v2 als kanaal (staan in het profiel, worden niet gekoppeld) | beide | audit 04:45Z: alleen `l2tims_score` wordt gekoppeld | MRR na rij 1 | T4 | ja | +0,002 tot +0,010 | L | 1 |
| 20 | MIST en JESTR (host-uitspraken 751373 en 750330) als kanaal | beide | idem: in het profiel, niet gekoppeld | MRR na rij 1 | T4 | ja | +0,001 tot +0,008 | L | 1 |
| 21 | FIORA, fijngetraind op timsTOF, als voorspeld-spectrumkanaal voor de top-K | beide | capaciteitsmeting loopt (rubric stap 2) | MRR; train/val-gap | node2 (venster) | twijfel | +0,002 tot +0,010 | L | 1, 9 |
| 22 | De RC10-scorers die in het RiskOn-profiel staan echt koppelen (sanpier-spectrummodel, x1full, v80, bgunshui, jnliang v7–v11), met fusiegewichten vooraf vastgelegd op de timsTOF-set | RiskOn | `joined_score_files` = alleen l2tims; TB-531 scoort 0,531 op de LB tegen ~0,385 voor de eigen motor. **Open vraag aan de eigenaar:** koppelen binnen RiskOn tegenover "geen TB-inzendingen" (08-12) | LB-slot na R3DEV | T4 | ja | +0,03 tot +0,12 | M | besluit eigenaar |
| **D. Modellen en training** |||||||||
| 23 | L2_tims opnieuw trainen met positie-isomeren (zelfde formule) als harde negatieven | beide | C2-UNCERTAIN-01: rang 2 is een positie-isomeer met piek 304,06 drie tot acht keer sterker | isomeerparen in R3DEV; train/val-gap | node2 (venster) | twijfel | +0,002 tot +0,010 | L | 17 |
| 24 | Domeinaanpassing: trainrijen wegen naar timsTOF en de 10 testadducten (stacker en L2) | beide | test 100 % timsTOF; train gemengd | MRR op de timsTOF-set van 156 identiteiten | T4 | ja | +0,002 tot +0,010 | L | 1 |
| 25 | Testtijd-aanpassing zonder labels: pseudo-labels van testmoleculen met een grote marge, daarna de stackerkop bijtrainen in de notebook | beide | vrije looptijd; 1.213 testspectra | simulatie op R3DEV met dezelfde regel | T4 | ja | +0,001 tot +0,010 | L | 1 |
| 26 | Kenmerkuitbreiding per V39ag: momenten, producten en triples van kanalen (zonder delingen) in de stacker | beide | richtlijn eigenaar 08-12 | OOF met train/val-gap | T4 | ja | +0,002 tot +0,010 | L | 1 |
| 27 | Cascade per klasse: klasse eerst voorspellen uit het spectrum, dan per klasse eigen stackergewichten en poolgewichten | beide | foutoorzaken verschillen: klasse 1/2 massa, klasse 3 PubChem-selectie | MRR per klasse | T4 | ja | +0,002 tot +0,012 | L | 1 |
| 28 | D2: FPNet trainen en inferen op dezelfde canonieke vorm (nu ruwe SMILES tegenover canonieke tautomeer) | beide | defect D2 (review 07-12) | FPNet-score op aliasparen | node2 (venster) of T4 | twijfel | +0,001 tot +0,006 | L | 19 |
| 29 | D6: alle referentiespectra per verbinding gebruiken in plaats van hoogstens 3 per host-sleutel | beide | defect D6 | bibliotheekdekking; MRR | CPU | ja | +0,001 tot +0,005 | H | 16 |
| 30 | Isomeerscorer voor de top: als rang 1 en 2 positie-isomeren zijn met bijna gelijke score, beslist een paarsgewijze scorer op diagnostische fragmenten | beide | C2-UNCERTAIN-01; fragment 304,06 onderscheidt | isomeerparen in R3DEV | CPU/T4 | ja | +0,001 tot +0,006 | L | 1 |

## Volgorde

1. **Eerst:** 4 (massacorrectie), 1 (stacker) en 2 (k350). Rij 4 is de enige bekende recallfix; 1 en 2 zorgen dat de rest meetelt.
2. **Daarna, op dezelfde build:** 7, 9, 14, 19 en 26.
3. **RiskOn apart:** 10, en 22 na het besluit van de eigenaar.
4. **In het GPU-venster:** 17, 21, 23 en 28. Wat daarvan na 10-12 12:00Z klaar is, gaat alleen mee met akkoord van de eigenaar.

**Score Safe v3, 09-12 05:16Z: 0,382** (ref 59573514; verwachting 0,37–0,42). Dat is het niveau van de eigen E5-lijn (V39ac 0,383, plateau 0,377–0,385). Het bevestigt het beeld hierboven: de stapel na E5 verandert de uitkomst nauwelijks, dus rij 1 en 2 blijven voorop. De volgorde gaat opnieuw open zodra ook RiskOn v1 een score heeft.
