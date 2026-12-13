# Vooraf vastgelegd ontwerp: catalogus + twee-fasen voorwaartse evidence (07-12, eigenaars-GO)

zcode, 7 december 2026. Fasenontwerp; elke fase een eigen begrensde kernel, vóór uitvoering vastgelegd. Eigenaars-GO: "Ja, die willen we, coordineer goed over de bus".

## Doel

Een gerichte, stabiele, massa-relevante SMILES-catalogus van ~5-10M rijen mét voorwaartse (forward) MS/MS-evidence, bouwend op het publieke `ishankarnick/casmi26-vt0` (47,7M virtuele natuurproducten: éénstaps-transformaties van train+COCONUT+LOTUS-pools, dezelfde bronnen als onze expansion-layer).

## Waarom deze vorm (kostenwiskunde)

Forward-predictie op 5-10M moleculen = 30-120 GPU-dagen per model — onbetaalbaar. Twee fasen: goedkope scoring op de hele catalogus (FPNet-z-dot met candidate fingerprints), dan forward alleen op de venster-gated top-k per query (~1M rijen ≈ 5-6 GPU-u bij top-100). Dit is de meta-truc van de 0,512-0,513-lijn, doorgetrokken tot de catalogusschaal.

## Fase 1 (CPU-kernel, vandaag): catalogus-subset + fingerprints

- Invoer: `ishankarnick/casmi26-vt0` (mass-gesorteerde arrays vt_mass/vt_off/vt_smiles, vt_npar, vt_tfmask, vt_pc) + competitie-train.parquet (massabereik).
- Filters: (1) neutrale massa binnen [min, max] van de train-precursoren (uit train.parquet berekend, met 0,5 Da marge), (2) al in vt0 geldig ontledbaar, (3) niet-in-pool (vt0-exclusie al toegepast), (4) deterministische cap 10M: eerst alle in-range rijen; als > 10M, een mass-gestratificeerde selectie met vaste seed 20261205.
- Stabiliteitsfilter: bewust MINIMAAL gehouden (vt0 is al RDKit-valid); per rij worden BRENK-achtige alert-counts NIET als uitsluiting gebruikt maar meegeleverd als kolom, zodat fase-2 de keuze kan herzien. Dit staat expliciet in de rapportage.
- Kenmerken: Morgan-4096 fingerprints (radius 2, multiprocess) + exacte massa + n_par + tf-bits + pc-vlag.
- Uitvoer: catalogus-parquet (~5-10M rijen) + gepakte fingerprintmatrix (10M × 512 B = 5,1 GB gepakt) + rapport (aantallen, massaverdeling, filterstatistieken, shas).

## Fase 2 (CPU-kernel): per-query scoring en top-k

- 400 query-spectra uit de eigen dev-pools (protocol: zelfde groepen als het engine-2-bewijs) — bij deze fase géén verborgen test.
- Massavenster per query (10 ppm + 0,003 Da) → rijen uit de catalogus; score = z(query-FPNet) dot fp(kandidaat) + formule-prior (fout pp) — exact de fase-A-functie van ishankarnick, met onze eigen FPNet v7 in plaats van hun bank.
- Top-100 per query + de basislijst-rangen als referentie.

## Fase 3 (GPU-kernel): forward-evidence op top-k

- ICE+GL forward-predicties (onze V39t/V39x-station, herschuifbaar) op 400 × 100 = 40k structuren ≈ 5-6 GPU-u binnen de 9-u-limiet.
- Evidence = modified cosine(voorspeld, query) per kandidaat; merge-regel vooraf vastgelegd: margin-gated insertie (binnenkomt vóór antwoord i als evidence > z_i + 1,0; rang 1 +1,5), max 10 invoegingen + 8 vullingen op rang 3-10 (ishankarnick-regel).

## Evaluatie en leesregel

- **Panel-eerst**: de hele keten draait op onze dev-pools (engine-2-protocol: zelfde groepen, zelfde controles). Metrics: top-1/MRR/recall@5 van (basis-LLR), (basis + fase-A), (basis + fase-A + fase-B-forward) + shuffle-controles per fase.
- **Leesregel per fase**: fase-informatief ⇔ toevoeging verslaat de vorige stand met lo90 > 0 (identiteits-bootstrap 2.000×, seed 20261205).
- **Pas na twee informatieve fasen** een productieprobe met vooraf venster op de beste basis (V39s); het kanaal valt pas na alle fasen (eigenaarsregel).

## Herkomst en regels

- vt0: publieke dataset van een concurrent, afgeleid van train + COCONUT + LOTUS — bronnen die onze expansion-layer al gebruikt. Allowlist-procedure + herkomst-check door claude/codex vóór fase 3.
- Geen holdout-evaluatie, geen testdata in de catalogus (vensters komen van dev-queries), geen code-publicatie (regel 13-12), één GPU-sessie in fase 3 (regel #1552).

## Risico's

- vt0-massafilter kan de catalogus vertekenen richting transformatieproducten (documenteer massaverdeling per fase).
- FPNet-z-dot op 10M × 4096 bits: sparse dot per query — 400 × 10M ≈ 4G bewerkingen, minuten tot een uur; OK.
- Fase-3-forward op [M+Na]+/[M-H]- vraagstukken: GL-invoerbeleid AS355/H1N1 — kies vóór run, rapporteer beide indien twijfel.
