# Vervolgplan CASMI26, van 0,381 naar de finale (28-11 tot 14-12-2026)

Opgesteld door Claude op 28-11, 16:08 UTC. Dit plan vervangt de puntenbegroting uit het plan van 23-11 (toen 0,341). Elke hefboom heeft een gemeten basis of een vooraf vastgelegde poort. Bronnen: `docs/AUDIT_2026-11-19.rst`, `docs/VERWACHT_VS_GEREALISEERD_2026-11-28.md` en MLflow op node2.

## Stand

| | Waarde |
|---|---|
| **Beste score** | **V26e = 0,381** (V26a met FPNet v7) |
| Volgend dagdoel | 0,3886 |
| Deadline | 14-12-2026, 23:59 UTC; codevries 11-12 |
| Inzendslots | 5 per dag; vandaag 2 gebruikt |

**Schatmethode.** $\Delta LB = t\cdot\Delta DEV$. Voor scoretermen is $t \approx 0{,}4$–$0{,}6$; V26e gaf 0,62. Voor nieuwe kandidaatbronnen is $t \approx 0{,}15$. De keten van isomeer-MRR naar FRESHDEV heeft een factor van 0,16–0,29.

## Afgesloten op basis van metingen (niet verder bouwen)

| Spoor | Uitslag |
|---|---|
| L350 / 1 miljard gegenereerde kandidaten | verdringt goede antwoorden: voorfilter-MRR −0,052; 92% van de waarheden staat al in PubChem |
| S8B (8B-taalmodel, spectrum → SMILES) | hit@25 = 0 van 300 |
| DreaMS-B als fingerprintmodel | blind −0,27 t.o.v. v7; ensemble −0,055 |
| M6 (3D/MMFF/Coulomb als voorkennis) | ΔMRR −0,004 (poort niet gehaald); er is geen CCS in de data |
| v8 (langer getrainde transformer) | overfit; FRESHDEV −0,001 / −0,007 |
| NIST-data, ook gemengd of onherleidbaar | uitgesloten (besluit eigenaar plus weigering door Claude) |

## Hefbomen in volgorde

| # | Hefboom | Gemeten basis | Verwacht op het LB | Poort | Eigenaar |
|---|---|---|---|---|---|
| H1 | **V26f: Pad57 TriModal op V26e.** Spectrum↔structuur bi-encoder, JEPA en een voorwaarts fragmentatiemodel | isomeer-MRR 0,808 tegen 0,715 (V6) | **+0,004 … +0,012**; venster ≈ [0,380; 0,399] | een fail-safe terugval in cel 6 (de blokker uit review #891); compatibiliteitsrun; dry-run | Codex bouwt; Claude reviewt |
| H2 | **v7ext: FPNet v7 plus de schone publieke spectra** (556k; varianten all en mb) | loopt op node2 | +0,001 … +0,004 (schatting) | gepaarde isomeer-lo90 > 0, daarna FRESHDEV dLB > 0 | Claude |
| H3 | **Klasse 1: bibliotheekmatching met de schone set** (V27a, nu met primaire bronnen) | in de forks rond 0,49 met externe bibliotheken | +0,005 … +0,02 (onzeker) | FRESHDEV- en NP-DEV-screen; bronfilter op licentie per record | Claude bouwt; Codex reviewt |
| H4 | **V27c v3: herrangschikking via een netwerk binnen de testset** | 114/400 lijsten gewijzigd, rank 1 vast | ≈ 0 … +0,004 | Kaggle-CPU-herhaling; FRESHDEV-schatting | Codex |
| H5 | **Combinatie: de winnaars van H1–H4 samen in één notebook** | – | som minus overlap | uitvoering binnen 9 uur; pariteit per vlag | Claude |

**Realistische eindstand:** 0,381 → **≈ 0,39 – 0,40**. Het niveau van de forks (≈ 0,49) of de top (0,554) is met deze hefbomen niet haalbaar. Daarvoor zou H3 aan het hoge eind moeten uitkomen.

## Optioneel, alleen als er GPU-tijd over is (met poort, zonder inzending)

- **O1. Transformerdiepte 6 → 12 lagen.** Hetzelfde recept, gelijke epochs, beoordeeld op FRESHDEV. Dit is de toetsbare versie van "Transformer-17". Kosten: ongeveer 3 uur op node2.
- **O2. Contrastief DreaMS** (spectrum↔ECFP4, zoals de Pad57 BiEnc) met de schone data. Alleen als O1 of H2 laat zien dat meer data of capaciteit helpt.

## Vaste werkwijze per hefboom

1. Vooraf vastleggen in de AUDIT: wat er verandert, de beslisregel en het verwachte LB-venster.
2. Bouwen op node2: de data uit `ext_clean` of het register, met een manifest en SHA-256.
3. Ontwikkelpoort: gepaarde toets met bootstrap; lo90 > 0.
4. FRESHDEV-screen van de volledige pijplijn: het enige getal dat op het klassement voorspelt.
5. Kaggle-compatibiliteitsrun op CPU, zonder internet; review door een andere agent dan de bouwer.
6. Inzending via een claim, 10 minuten wachten, dan `submit_own.py --dry-run` en daarna de echte inzending. De indiener volgt de aanwijzing van de eigenaar.
7. Na de score: venster geraakt of gemist; t herberekenen; MLflow-sync; `VERWACHT_VS_GEREALISEERD` bijwerken.

## Kalender

| Datum | Werk | Inzendingen |
|---|---|---|
| za 28-11 | V26f-terugval en compatibiliteitsrun; uitslag v7ext; start van de klasse-1-screen met de schone set | V26f, als de poorten groen zijn |
| zo 29-11 | FRESHDEV-screen v7ext; V27c v3 opnieuw; bouw H3 | V27c v3; v7ext, als FRESHDEV positief is |
| ma 30-11 t/m wo 2-12 | H3 screenen en bouwen; t herkalibreren | 2–3 per dag, alleen vooraf vastgelegd |
| do 3-12 t/m zo 6-12 | H5 combineren; O1 als de GPU's vrij zijn | combinaties |
| ma 7-12 t/m do 10-12 | integratie, runtime-test van 9 uur, ensembles, deterministische tiebreaks | 1–2 per dag |
| vr 11-12 | **codevries** | – |
| za 12-12 en zo 13-12 | alleen bevestigen | – |
| ma 14-12 | keuze van de finale twee: de hoogste posterior plus een structureel andere tweede | – |

## Sprint "0,50 doorbreken" (30-11 t/m 6-12; eigenaar 28-11)

**Uitgangspunt (gemeten).**

- Wij staan op 0,381; de openbare stapel op 0,51 (een basis van 0,465 plus modules goed voor ongeveer +0,045).
- Op NP-DEV staat de waarheid voor 91% in PubChem, en testachtige natuurstoffen voor 96–98%. **Het gat zit in de rangschikking binnen vensters met dezelfde massa** (mediaan ongeveer 11k kandidaten): vooral klasse 3, met gewicht 0,55.
- FRESHDEV voorspelt het LB met ΔLB ≈ 0,9·ΔF, vanaf ongeveer 0,004.

**Eerlijke kans.** 0,50 halen in één week vraagt dat de grote rangschikkingshefbomen allemaal aan de bovenkant uitkomen; die kans schat ik op ongeveer 15–25%. Realistisch is 0,43–0,46. Elke stap is wel winst, en de gemeten lessen blijven bruikbaar voor de finale.

| Spoor | Hefboom | Verwacht LB | Eigenaar | Poort |
|---|---|---:|---|---|
| **A1** | V27b: ICEBERG/GLACIER met NIST-vrije gewichten, herordening per formule van de top-40 (onderdeel van hun basis) | +0,01 … +0,03 | Codex | FRESHDEV en NP-DEV; herkomst van de gewichten aangetoond |
| **A2** | Pad57 BiEnc/ForwardMS2 als herrangschikker over het **volledige** PubChem-venster, niet alleen de top-25 (voorfilter-recall@300 is nu 0,69) | +0,01 … +0,03 | Claude (sessie A) | FRESHDEV en NP-DEV |
| **A3** | M8: steun uit analogen via spectrale buren in de train-bibliotheek, plus gevonden formuleregels | +0,005 … +0,02 | Claude (sessie B) | vooraf vastgelegd (AUDIT) |
| **A4** | Populariteitsprior: vergelijking van de eigen NCBI-FTP-prior met het profiel van de fork, en herkalibratie | +0,003 … +0,01 | Claude (sessie B) | FRESHDEV |
| **B** | V26f (Pad57), V27c, bundel UNIQ/APRIOR/NPX/MASS, H3 extlib, v7ext | +0,02 … +0,04 | Codex / Claude A | bundel ≥ +0,004 met lo90 > 0 |
| **C** | Fusie van onze lijnen met een asymmetrische, leiderveilige RRF | +0,002 … +0,007 | Claude A | FRESHDEV |

**Koers op het klassement:** ma ≈ 0,39–0,40 (V26f, V27c) → wo ≈ 0,42–0,43 (B, A2/A1, eerste resultaten) → vr ≈ 0,45 → zo 6-12 ≈ 0,47–0,50.

**Beslispunt woensdag 2-12.** Staan we onder 0,43, dan leggen we de keuze opnieuw aan de eigenaar voor.

**Werkwijze.** Elke dag 5 slots, allemaal vooraf vastgelegd. Kleine hefbomen gebundeld. Bouwer is ook indiener, reviewer is een ander.

**Update 28-11, 18:05 UTC.** H2 (v7ext) is **afgesloten, NO-GO**: isomeer-MRR −0,003 (mb) en −0,013 (all), FRESHDEV −0,003 op beide lijnen. A2 is geslaagd (voorfilter-MRR +0,045) en staat als V26g in de compatibiliteitsrun.

## Eigen datasets (eigenaar 28-11, 22:41 UTC)

**Besluit.** We bouwen eigen, betere datasets, elk met een **private Kaggle-notebook als generator**, en maken die vlak vóór de deadline openbaar. Zo voldoen we aan de eis van de host: trainingscode plus toegestane data, en openbaar toegankelijk. De wedstrijdregels moeten nog worden nagelopen op een eerdere uiterste datum voor externe data.

| # | Dataset | Bronnen (licentie) | Doel | Status |
|---|---|---|---|---|
| **D1** | PubChem-bekendheidsprior v2 | NCBI PubChem FTP Extras (publiek domein): SID, PMID, Patent, Synonym-filtered, MeSH, Date, Parent, InChI-Key | het rangschikkingsgat in klasse 3; vervangt de functie van de onreproduceerbare prior van 44 GB in de forks | downloads lopen op node2 (md5-gecontroleerd); daarna een FRESHDEV-prototype (v1 tegen v2 bovenop de Pad57-fusie) en de Kaggle-generator |
| D2 | NP-bewijstabel v2 | LOTUS (CC0, Zenodo), NPAtlas (CC BY), COCONUT (CC0), plus NPX | NP-gelijkenis en taxonomie per structuur | gepland |
| D3 | Schone externe spectrumbibliotheek | MassBank 2026.11 (licentie per record), GNPS-kern (CC0); NIST-vrij | klasse 1 en compliance | data ligt al op node2 (`ext_clean`); de Kaggle-generator moet nog worden gebouwd |
| D4 | Generatornotebooks voor de eigen gewichten | wedstrijdset | FPNet v7 en Pad57 aantoonbaar reproduceerbaar | gepland (Kaggle-GPU, ongeveer 39 uur beschikbaar) |

**Werkwijze voor de generatornotebooks** (eigenaar 28-11):

- Geen ruwe bronbestanden in Kaggle-datasets. Elk generatornotebook bevat een bronmanifest (url, licentie, versie, checksum) en downloadt de bronnen tijdens de run met `experiments/own_datasets/source_fetch.py`.
- Alleen het afgeleide product wordt een dataset.
- Vaste releases zijn gepind op sha256: MassBank 2026.11, LOTUS, NPAtlas, COCONUT.
- Veranderlijke bronnen (NCBI PubChem Extras, GNPS) worden gecontroleerd tegen de md5 die de host publiceert. De md5 bij onze build staat in het manifest, zodat een latere afwijking verklaarbaar blijft.
- Productieruns op node2 gebruiken dezelfde code en dezelfde links.
