# Tactiek: 1 miljard kandidaten met DreaMS, bevroren lagen, adaptieve koppen en Bruker-ruisaanpassing

Opgesteld door Claude op 28-11-2026. Opdracht van de eigenaar:

- "De 1 miljard moet met adaptieve voorspelhoofden, DreaMS en bevroren eerste transformerlagen; onderzoek dat eerst en maak de tactiek."
- "De voorspelhoofden moeten ook aangepast worden op de Bruker-hardware-ruis."
- "Schat ook hoe lang de 350 miljoen- en 1 miljard-creatieprocessen gaan duren."

## 1. Uitgangspunten

| Feit | Bron |
|---|---|
| De test bestaat voor 100% uit Bruker timsTOF: 1.213 spectra, 400 moleculen. 81% is positief, 19% negatief. Adducten: [M+H]+ 79%, [M-H]- 16%, de rest Na/NH4/K/Cl/formiaat. | `test.parquet` op node2 |
| In de train is 48% timsTOF: 1,15 miljoen spectra, vrijwel allemaal uit `enveda-180`. De rest is Orbitrap (746k), QTOF (126k) en andere. | `train.parquet` |
| FPNet-v7 haalt +0,0227 isomeer-MRR boven V6, en op FRESHDEV S1d +0,0065 (lo90 +0,0013). v8 (24 epochs) zakt op FRESHDEV (−0,0013 en −0,0073), dus v7 is overgefit op fpval. | AUDIT 28-11, bus #819 |
| V26a = 0,377. De fingerprint-scoreterm (CSI-log-odds) bracht op het LB +0,006, tegen +0,0052 op DEV. Fingerprintkwaliteit werkt dus vrijwel 1-op-1 door. | AUDIT 05:00 UTC |
| L350 = 361,5 miljoen kandidaten. De regeneratie stijgt van 46,7% (1 stap) naar 58,0% (2 stappen). Het venster bij de waarheid is mediaan 10.821 kandidaten, p90 49.283. | AUDIT, L350_report |
| Q350: verliesloze sparse 4096-bits opslag is even goed als exact, kost 88,6 B per kandidaat (zstd) en scoort in 1,8 ms per venster. Opvouwen naar 512 bits kost 2,4 pp recall@1000. | Q350_report |
| DreaMS: een transformer, zelf-gesuperviseerd voorgetraind op GeMS (ongeannoteerde MS/MS uit MassIVE/GNPS) met masked-peak- en retentievolgorde-taken. Hij gebruikt de 60 hoogste pieken, Fourier-features en Graphormer-achtige attentie, en levert embeddings van 1024 dimensies. Fijnafgesteld op Morgan-fingerprints presteert hij gelijk aan MIST. | [Nature Biotechnology 2025](https://www.nature.com/articles/s41587-025-02663-3), [PubMed](https://pubmed.ncbi.nlm.nih.gov/40410407/), [GitHub](https://github.com/pluskal-lab/DreaMS) |
| Het checkpoint is `ssl_model.ckpt` (ongeveer 1,4 GB). Gewichten onder CC BY 4.0, code onder MIT. Laden kan met `PreTrainedModel.from_ckpt(..., ckpt_cls=DreaMS, n_highest_peaks=60).model`; invoer `[batch, peaks, 2]`, de precursor-token staat op index 0. | [Zenodo](https://zenodo.org/records/10997887), [docs](https://dreams-docs.readthedocs.io/en/latest/tutorials/pre_trained_module.html), [fine-tuning](https://dreams-docs.readthedocs.io/en/latest/tutorials/fine_tuning.html) |
| Onze Proof 1 (26-11) gebruikte DreaMS volledig bevroren (TorchScript-embedding) met alleen een lineaire laag of MLP erop, op 120k spectra. Uitslag 0,43 tegen 0,67 voor FPNet-v5: NO-GO. | AUDIT #473 |

Proof 1 laat zien dat een volledig bevroren model met alleen een kop erop niet werkt. De opdracht van de eigenaar is een andere aanpak, en wel deze:

- alleen de eerste lagen bevriezen;
- de bovenste lagen meetrainen;
- adaptieve koppen erop zetten;
- de volledige 2,4 miljoen spectra gebruiken;
- het geheel aanpassen op het testdomein (timsTOF).

**Nog niet vastgesteld:** het exacte aantal transformerlagen van DreaMS. Dat staat niet in de bronnen die ik kon lezen. Stap A1 leest het rechtstreeks uit het checkpoint.

## 2. Waarom 1 miljard een betere encoder nodig heeft

- **Bij 1 miljard kandidaten** wordt het venster ongeveer 3 keer zo groot: mediaan rond 30k, p90 rond 130k.
- **Wat de score bepaalt:**
  - de recall van het voorfilter (het juiste antwoord in de top-1000);
  - het onderscheid tussen isomeren.

  Beide hangen af van hoe goed we de fingerprint uit het spectrum voorspellen.
- **Een zwakke encoder** voegt bij meer kandidaten vooral lokvogels toe, en die verdunnen de rangschikking.
- **Daarom volgorde B vóór C:** eerst een betere timsTOF-encoder (DreaMS-B), daarna de 1 miljard.

## 3. DreaMS-B: de encoder

### A. Model

1. **A1, inspectie (CPU, 10 minuten):** het checkpoint laden en opschrijven:
   - het aantal lagen, `d_model` en het aantal parameters;
   - de verwerking van pieken en precursor.

   SHA-256 vastpinnen. Het checkpoint wordt een gedeclareerde externe asset; zie punt 7.
2. **Bevroren deel:** de piekembedding (Fourier-features), plus de onderste helft van de transformerlagen. Dat zijn L/2 lagen; bij 7 lagen zou het om 3 gaan, maar het aantal is nog niet vastgesteld. Deze lagen houden de algemene spectrumkennis die uit GeMS is geleerd.
3. **Bijgetraind deel:** de bovenste lagen, met een lage leerratio en laagsgewijze afname (factor 0,7 per laag naar beneden). Varianten om te vergelijken: alleen de laatste 2 lagen open, of de bovenste helft. Die keuze valt op dev_sel, niet op blind.
4. **Adaptieve voorspelkoppen** op de precursor-token (1024 dimensies):
   - **H-fp:** 4096-bits Morgan r2, dezelfde definitie als FPNet en de driver.
     - Loss: asymmetrische BCE, zodat zeldzame bits meer gewicht krijgen.
     - Dit is de kop die de pijplijn gebruikt.
   - **H-adapt (conditionering):** FiLM-modulatie van de kop-invoer op basis van:
     - instrument (timsTOF, Orbitrap, QTOF, overig);
     - ionmodus;
     - adduct;
     - botsingsenergie (CE) in 4 groepen.

     Bij inferentie staat de conditionering altijd op timsTOF met het adduct van de test.
   - **H-aux (regularisatie):** elementtellingen (C, H, N, O, S, P, halogenen) en het NP-koninkrijk.

### B. Aanpassing aan Bruker-ruis

1. **B1, ruisprofiel meten (CPU, ongeveer 30 minuten).** Vergelijk dezelfde identiteiten tussen timsTOF (`enveda-180`) en Orbitrap/QTOF (andere bibliotheken). Per instrument meten we:
   - het aantal pieken;
   - de intensiteitsvloer (ruispieken);
   - de m/z-afwijking in ppm tegen de theoretische fragmentmassa;
   - de dekking van de lage-massakant;
   - de aanwezigheid van de precursorpiek;
   - de mate van verrijking van isotooppatronen.

   Het resultaat is het "Bruker-ruisprofiel", uitgedrukt in verdelingen.
2. **B2, ruisaugmentatie (training).** Niet-Bruker-spectra worden tijdens het trainen omgezet naar het timsTOF-profiel:
   - m/z-jitter volgens de gemeten ppm-verdeling;
   - extra ruispieken volgens de gemeten vloer;
   - intensiteitsjitter;
   - het afkappen van kleine pieken zoals bij timsTOF-centroiding.

   Echte timsTOF-spectra blijven onaangeroerd.
3. **B3, domein-adaptieve voortraining (DAPT).** De DreaMS-masked-peak-taak een korte tijd voortzetten op alleen de 1,15 miljoen timsTOF-spectra uit de train, zonder labels en vóór het fijnafstemmen.
   - **Wat erin zit:** uitsluitend train-timsTOF, met de fold-safe uitsluitingen.
   - **Wat er niet in zit:** testspectra. Transductief gebruik van de 400 zichtbare testmoleculen zou op de publieke LB passen, maar de verborgen rerun is een andere set.
4. **B4, kalibratie per instrument.** Temperature scaling van de bitkansen, alleen op timsTOF-dev_sel. Dit is belangrijk omdat de CSI-log-odds-term (het gebleken LB-effect +0,006) op gekalibreerde kansen steunt.
5. **B5, steekproefweging.** De timsTOF-spectra krijgen in de laatste epochs een hoger gewicht (×2), want het testdomein is 100% timsTOF.

### C. Evaluatie (vooraf vastleggen in de AUDIT vóór enige run)

- **Splits:** dezelfde 3.110 uitsluitingen als V6 en v7. De identiteiten worden strikt in drie delen gesplitst (zoals Pad 5+7):
  - train;
  - dev_sel (`h64%100==0`): voor epochkeuze, het aantal bevroren lagen en de kalibratie;
  - blind (`h64%100∈{1,2}`): voor één gepaarde poort.

  Elke metriek wordt **apart voor timsTOF** gerapporteerd.
- **Poort 1:** isomeer-MRR@25 op de blinde timsTOF-identiteiten. DreaMS-B moet minstens v7 + 0,01 halen, met lo90 > 0.
- **Poort 2:** FRESHDEV E5, gepaard tegen v7 met hetzelfde harnas (`worker_s1v7_node2`). Toelaten bij dLB ≥ +0,003 en lo90 > −0,003, zowel onder S1d als onder V25c.
- **Poort 3:** recall@1000 van het voorfilter op de L1B-vensters, minstens zo goed als v7.
- **Alleen als alle drie slagen:** een Kaggle-build in de vorm van V26e met DreaMS-B, en daarna een gepaarde LB-lezing tegen V26e.

## 4. De 1 miljard: L1B

### Samenstelling

L350 (361 miljoen) plus een begrensde stap 3, met ongeveer 640 miljoen nieuwe unieke kandidaten.

- **Voorrang bij stap 3:** de omzettingen die nu de meeste waarheden terugvinden. Dat zijn "terugwegen": demethylering, dehydroxylering, deglycosylering, hydrogenering en deacetylering.
- **Eerst een proef:** een gestratificeerde steekproef van 10% van de stap-2-producten.
- **Regel, dezelfde als voor L350:** stap 3 telt alleen bij +0,05 regeneratie binnen 3 stappen en een mediaan venster van hooguit 25k. Zakt de winst onder de drempel, dan stopt de groei en rapporteer ik het bereikte aantal.

### Bouwwijze: les uit de crash van 28-11

De stap-3-hoofdprocessen hielden 248 miljoen moedermoleculen in één Python-lijst vast. Op hetzelfde moment draaiden twee GPU-evaluaties en een numerai-cronjob van 444 GB. De nieuwe bouw:

- **Streamt alles:** moedermoleculen worden per massabin uit Parquet gelezen; workers schrijven deelbestanden; het hoofdproces houdt geen grote lijsten vast.
- **Bewaakt het geheugen:** boven 70% RSS pauzeert de bouw.
- **Gebruikt hooguit 64 workers met nice 10.**

### Opslag en Kaggle

Per kandidaat ongeveer 125 B (sparse 4096-bits fingerprint plus SMILES, massa en metadata). Voor 1 miljard is dat ongeveer 125 GB. Op node2 past dat ruim (761 GB vrij op pmem0), maar een privé-Kaggle-dataset waarschijnlijk niet (quotum 100–200 GB in totaal).

**De oplossing is een "virtuele miljard":**

- de gegenereerde kandidaten worden niet opgeslagen, maar per query in de notebook gegenereerd;
- dat gebeurt massagericht: alleen moedermoleculen waarvan massa plus delta (1 of 2 stappen, 43² paren) in het ±10 ppm-venster valt;
- daarvoor hoeft alleen de moederset mee (483k NP-SMILES, ongeveer 30 MB) plus de omzettingen;
- de opgeslagen laag blijft PubChem (102,8 miljoen, met sparse 4096-bits fingerprints, ongeveer 12 GB).

**Rekentijd per query** (schatting): ongeveer 10–100k reacties en Morgan-fingerprints, dus 2–10 s. Voor 400 moleculen op 4 kernen is dat 4–17 minuten. Dat past in het budget van 9 uur, zeker met de S1b-versnelling.

**Pariteitseis:** de virtuele generatie moet per venster exact dezelfde kandidaten opleveren als de opgeslagen L1B op node2. Dat toetsen we op 400 vensters.

## 5. Tijdschatting

De cijfers zijn gebaseerd op de gemeten L350-snelheden op node2: stap 2 leverde 350 miljoen ruwe rijen in 11.872 s met 52 workers, ongeveer 29,5k rijen/s.

| Proces | Wat | Geschatte duur | Basis |
|---|---|---|---|
| **350M meetbouw** (gedaan) | stap 1 + 2 + PubChem-pass + ontdubbelen + rapport | **≈ 3,6 uur** (de crash niet meegerekend) | gemeten: 576 s + 11.872 s + 463 s; PubChem liep parallel (≈ 50 min) |
| 350M productiebouw (zonder hold-out, sparse 4096) | dezelfde stappen, 64 workers, opslag als S | ≈ 3–3,5 uur | geschaald van de meting |
| 350M DEV-pijplijntoets | FRESHDEV-panelen herbouwen met L350 als bron (harness_t9_fresh) en E5 scoren | ≈ 1,5–2,5 uur | harnaslog FRESHDEV 4.890 s op Colab, node2 sneller op CPU |
| 350M upload naar Kaggle (≈ 45 GB) | dataset vanaf node2 | 15 min – 1,5 uur | hangt af van de uploadsnelheid; niet gemeten |
| **1B-proef** (10% van stap 3) | regeneratie en venstergrootte voor de beslisregel | **≈ 1 uur** | 10% van de volledige stap-3-tijd |
| **1B volledige bouw** (stap 3, ≈ 640M uniek) | streaming, 64 workers | **≈ 8–9 uur** | ≈ 1,07 mld ruw (60% uniek) / ≈ 37k rijen/s ≈ 8 uur, plus ontdubbelen ≈ 30 min |
| 1B virtueel in de notebook | per query genereren | 4–17 min per 400 moleculen | schatting (zie punt 4); wordt een pariteitstest |
| DreaMS-B: A1 inspectie + B1 ruisprofiel | CPU | ≈ 45 min | |
| DreaMS-B: DAPT op timsTOF (B3) | A6000, bf16 | ≈ 1–2 uur | 1,15M spectra, 1–2 passes |
| DreaMS-B: fijnafstemmen (bovenste lagen + koppen) | A6000, 10–15 epochs over 2,3M spectra | ≈ 3–5 uur | aanname ≈ 10–20 min per epoch bij half bevroren (niet gemeten) |
| DreaMS-B: poorten 1–3 | A5000 + CPU | ≈ 1 uur | zoals de v7-poorten (≈ 15 min + 13 min) |

**Kritiek pad tot de eerste LB-lezing van DreaMS-B:**

- ongeveer 7–10 uur GPU en CPU op node2;
- daarna een Kaggle-run van ongeveer 3,3 uur.

**Kritiek pad voor de 1B, opgeslagen:** ongeveer 9–10 uur op node2. Daar komt de bouw van de virtuele generatie in de notebook bij (bouwen plus pariteit ongeveer 0,5–1 dag werk).

## 6. Volgorde

Stap 4 staat los van stap 5 en kan op de CPU parallel lopen.

1. **Nu:**
   - V26e indienen (V26a met v7; venster [0,371, 0,389]);
   - poort A1 en B1 (CPU);
   - de AUDIT-preregistratie van DreaMS-B en L1B.
2. **Daarna (GPU, A6000):** DAPT (B3), dan het fijnafstemmen met adaptieve koppen en ruisaugmentatie (A3, A4, B2, B4, B5).
3. **Parallel (CPU, node2):** de 350M-DEV-pijplijntoets.
4. **Na poort 2 van DreaMS-B:** de 1B-proef (10%), daarna de volledige L1B-bouw met de nieuwe encoder als voorfilter.
5. **Daarna:** de virtuele miljard in de notebook, plus pariteit en een Kaggle-uitvoeringstest.

## 7. Besluit van de eigenaar nodig

Het DreaMS-checkpoint (`ssl_model.ckpt`) is een externe asset:

- de gewichten staan onder CC BY 4.0 en de code onder MIT;
- het model is voorgetraind op GeMS, afkomstig uit de publieke MassIVE/GNPS-ruwdata;
- er is geen NIST-bibliotheek gedocumenteerd.

Volgens de zero-trust-regel mag het pas in een inzending als jij het als gedeclareerde externe asset goedkeurt. Daarbij horen:

- een vastgepinde SHA-256;
- een licentie- en herkomstregel in `source_registry.json` en `ASSET_PROVENANCE.md`;
- naamsvermelding (CC BY) in de notebook.

Een volledig eigen herbouw van de voortraining is ook mogelijk (GeMS is publiek), maar kost vele GPU-dagen. Voor onderzoek op node2 is het onproblematisch. **De vraag aan jou:** mag DreaMS als gedeclareerde externe asset in een inzending?

## 8. Aanvulling na B1 en de datapagina van de organisatoren (28-11, 08:15 UTC)

**Organisatoren (Data-pagina):**

- **Verborgen test:** ongeveer 1.500 spectra van ongeveer 400 moleculen, alle op een Bruker timsTOF. Monoisotopische massa 157–1.159 Da (mediaan 348).
- **Zichtbare test:** alleen een stand-in uit de train. Een massabereik onder 500 Da geldt dus niet voor de echte test. L1B moet tot ongeveer 1.200 Da gaan.
- **`enveda-np-examples`** is "the closest library to the test set". Het zijn 250 gewone natuurstoffen (1.184 spectra) op dezelfde instrumenten en door dezelfde pijplijn, uitgegeven "to help you build a domain-adapted pipeline".
- **`enveda-180`:** hetzelfde instrument, maar synthetische, medicijnachtige verbindingen.
- **Tip van de organisatoren:** een relatieve intensiteitsvloer van 2%, 1% of 0,1%, want "very low peaks are often instrument noise".

**B1-meting** (`reports/node2_20261127/b1/b1_noise_profile.json`; steekproef van 50k spectra per familie):

| Familie | Pieken per spectrum (mediaan, p90) | Pieken < 1% van de basispiek | Intensiteit < 100 Da | Precursor aanwezig | Precursorfout ppm (p05–p95) |
|---|---|---|---|---|---|
| timsTOF (train) | 139, 597 | **89%** | 3% | 46% | −0,05 … +3,5 (MAD 0,72) |
| Orbitrap-achtig | 22, 128 | 30% | 7% | 57% | −1,7 … +1,3 (MAD 0,10) |
| QTOF-achtig | 14, 150 | 0% | 0% | 38% | −12 … +6 (MAD 0,75) |
| Zichtbare test (timsTOF, stand-in) | 230, 712 | 91% | 9% | 56% | – |

- **Massagematcht** lijken de test en `enveda-180` op elkaar: 166 tegen 167 pieken onder 300 m/z, en 256 tegen 223 bij 300–500 m/z.
- **De botsingsenergie is gelijk:** 20/40/60 eV en de ramp 20,40,60.
- **Gepaarde identiteiten timsTOF–Orbitrap** (3.000 paren): cosinus 0,59. 87,5% van de timsTOF-pieken heeft geen Orbitrap-partner.
- **De "Bruker-ruis"** is dus vooral een dicht tapijt van zeer zwakke pieken, met een kleine positieve precursorafwijking. Daarnaast zijn er verschillen in acquisitie.

**Gevolgen voor DreaMS-B:**

1. **De intensiteitsvloer wordt een te kiezen voorbewerking:** 0,1%, 1% of 2%, daarna de top-60 pieken. De keuze valt op timsTOF-dev_sel.
2. **Ruisaugmentatie** van Orbitrap- en QTOF-spectra naar het timsTOF-profiel:
   - zwakke pieken toevoegen tot het timsTOF-piekaantal per massaband;
   - een ppm-verschuiving volgens de timsTOF-verdeling.
3. **`enveda-np-examples` is de domeinset**, maar zijn identiteiten zitten in de 3.110 uitsluitingen. Daarom gebruiken we hem alleen voor kalibratie en de keuze van de vloer (fold-safe, via dev_sel), nooit om gewichten op te trainen. De blinde poort 1 rapporteert apart op timsTOF en waar mogelijk op natuurstoffen.
4. **Weging:** timsTOF uit `enveda-180` geeft het instrumentdomein; de chemie (natuurstoffen) komt uit de andere bibliotheken. De FiLM-conditionering scheidt het instrument van de chemie, en bij inferentie gebruiken we timsTOF.
