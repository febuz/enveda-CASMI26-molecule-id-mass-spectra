# Onderzoek: klassement, openbare notebooks en datasets (28-11-2026)

Uitgevoerd door Claude, in opdracht van de eigenaar: "leer van de inzendingen, waar zijn technieken of data die onze gaten kunnen invullen". Het onderzoek is alleen gelezen en gemeten; er is niets uit andere notebooks overgenomen (zero-trust-regel). Ruwe data staat op node2 in `/mnt/pmem1/casmi26/research_lb/`: het klassement, 1.564 notebook-metadata, 80 opgehaalde notebooks, `summary.json` en `techniques.parquet`.

## 1. Klassement (28-11, 16:20 UTC)

| | Score |
|---|---:|
| Teams | 6.209 |
| Nr. 1 | 0,562 |
| Goudlijn (22e) | ≈ 0,524 |
| Zilverlijn (≈ 300e) | ≈ 0,510 |
| 90e percentiel | 0,509 |
| Mediaan | 0,451 |
| **Wij (V26e)** | **0,381, rond plek 3.800** |

1.548 teams scoren ≥ 0,50. Het grootste deel daarvan dient de openbare fork in, die rond 0,509–0,512 scoort. Dat verklaart waarom wij onder de mediaan staan.

## 2. Hoe de openbare stapel van 0,51 is opgebouwd

Bron: de ablatie "What Moved the Board: 77 Arms". 205 inzendingen. Van 77 losse knoppen gaven er 5 meer dan +0,002 (maximaal +0,006); 42 waren negatief, met als grootste verlies −0,047.

| Stap | Inhoud | LB |
|---|---|---:|
| Basis "frozen_0465" | bibliotheekzoeken met spectrale entropie in 2,54 miljoen trainingsspectra (plus 751 publieke); analoog-propagatie met massaverschuiving; pools: train plus COCONUT (0,71 miljoen), PubChem 105,9 miljoen, LOTUS, ChEBI, LIPID MAPS; Engine 1 (FPNet en 4 LightGBM-rangschikkers, analogen, populariteit); Engine 2 (BIO/AFIX-rangschikkers); ICEBERG, GLACIER en MetFrag-lite herordenen de top-40 per formule | **0,465** |
| Neuraal scorer-ensemble en asymmetrische RRF | | +0,001 … +0,007 |
| Prior op documentatie en massa (timsTOF −1,5 ppm) | | +0,005 … +0,008 |
| Dedup op InChIKey14 en LOTUS-backfill | | ≈ +0,001 |
| **Netwerk binnen de testset (N-1c: λ 0,35, τ 0,60, ≥ 6 pieken), train-ankers en massasynchronisatie** | | **+0,014** |
| **Externe bibliotheek GNPS, zonder NIST** (≥ 0,80 naar rang 1, 0,72–0,80 naar rang 2) | | **+0,007** |
| Herrangschikker op fragmentgraaf, rang 3–25 | | +0,002 |
| APRIOR (LightGBM-voorspelling van adductpatronen, rang 2–25) | | +0,003 |
| UNIQ (unieke rang-1 binnen de testset) | | +0,002 |
| NPX (NP-gelijkenis via LightGBM, NP tegen synthetisch) | | +0,005 |
| E180X (synthetische niet-NP's omlaag) | | +0,001 |

**Les.** Het gat van ongeveer 0,13 zit vooral in de **basis**: 0,465 tegen onze 0,381, dus ongeveer 0,08. De stappen erbovenop leveren samen ongeveer +0,045 op. Het meest gebruikte gedeelde bestand in de top-notebooks is een **PubChem-populariteitsprior** (44 GB; in 69 van de 80 notebooks).

## 3. Wat wij er zelf van kunnen bouwen (zonder code of bestanden van anderen)

| Onderdeel | Ons equivalent | Status |
|---|---|---|
| Netwerk binnen de testset | **V27c v3**: dezelfde parameters, eigen code | compatibiliteitsrun loopt; indienen door de bouwer (Codex) |
| Externe bibliotheek, NIST-vrij | **H3**: eigen schone set uit de primaire bron (MassBank 2026.11 en GNPS MULTIPLEX; uitbreidbaar met MSnLib) | data klaar; overlay opnieuw te bouwen |
| Voorwaartse simulator per formule | **V26f Pad57** (eigen BiEnc, JEPA en ForwardMS2) | v2 gereviewd: GO |
| APRIOR, UNIQ, NPX | nieuw, uit `train.parquet` en de eigen NP-tabellen | snel te bouwen (elk ongeveer een halve dag), met een FRESHDEV-poort |
| Bibliotheekzoeken met entropie en analoog-propagatie | te controleren tegen onze driver (klasse 1/2) | diff-analyse nodig |
| PubChem-populariteitsprior | eigen prior bestaat; herbouwbaar uit PubChem FTP (aantallen PMID's en patenten per CID; publiek domein) | vergelijken |

## 4. Datasets (Kaggle, Hugging Face, onderzoeksinstituten)

Bruikbaar volgens het besluit van 28-11 (commercieel bruikbaar per record, NIST-vrij, primaire bron):

| Bron | Licentie | Inhoud | Gebruik |
|---|---|---|---|
| **MassSpecGym** (EPFL/IOCB; HF `roman-bushuiev/MassSpecGym`) | MIT | ≈ 231k spectra; kandidaatsets met dezelfde massa of formule uit PubChem | training plus **harde isomeer-negatieven**; licenties per record nalopen |
| **MSnLib** (Pluskal-lab, IOCB; Zenodo; HF-spiegel `structure-epflai/msnlib`) | CC BY 4.0 | MS2/MSn van ongeveer 30k stoffen, waaronder de NIH-NP-bibliotheek | extra referentiebibliotheek (NP) en training |
| **ISDB-LOTUS** (Allard-lab; Zenodo) | CC BY 4.0 | in-silico CFM-ID-spectra van LOTUS-NP's | voorwaarts kanaal voor NP-kandidaten |
| MassBank 2026.11 en GNPS MULTIPLEX | CC0 / CC BY / CC BY-SA | al ingelezen (`ext_clean`, 589k) | v7ext, H3 |
| LOTUS (CC0), COCONUT 2 (CC0), NPAtlas (CC BY 4.0), ChEBI (CC BY 4.0) | | structuren | pools en NP-priors |
| PubChem FTP (publiek domein) | | CID → PMID/patent-aantallen | eigen populariteitsprior |

**Niet bruikbaar:**
- NIST en alles wat ervan is afgeleid;
- HMDB (niet-commercieel);
- LBNL-sets (CC BY-NC);
- GEMS-3D (NC-SA);
- alle Kaggle-compilaties van derden (NC-SA of onbekende herkomst), alleen als referentie;
- GeMS (zonder labels; het DreaMS-spoor is gesloten).

**DeepMind en andere AI-labs:** geen relevante datasets. De AlphaFold-DB en AlphaFold 3 gaan over eiwitten en complexen, GNoME over materialen. Voor MS/MS van kleine moleculen zijn de relevante instituten EPFL/IOCB (MassSpecGym, MSnLib, DreaMS), UCSD (GNPS), het MassBank-consortium, Allard/Wolfender (LOTUS, ISDB) en Luxemburg (PubChemLite).

## 5. Besluit dat bij de eigenaar ligt

Met eigen bouw is de realistische eindstand ongeveer **0,40–0,42**: H1–H3 plus APRIOR, UNIQ en NPX. De openbare basis staat op 0,465–0,51. Die gebruiken mag nu niet (zero-trust, 21-11: geen forks en geen onderdelen van publieke notebooks in inzendingen). Een fork plus onze eigen hefbomen zou ongeveer 0,51–0,53 kunnen halen, met een risico op herkomstproblemen zoals NIST-afgeleide onderdelen in de stapel van derden. Dat is een afweging tussen risico en score, en die maakt alleen de eigenaar.

## 6. Audit van de openbare stapel van 0,511 (eigenaar: "eerst auditen"; alleen gelezen)

Onderwerp: `alexchilton/casmi26-0-511-what-moved-the-board-77-arms`, een byte-identieke kopie van `junlaii/casmi26-v35-kmax1`. Script: `experiments/node2_20261127/audit_public_stack.py`. Uitvoer: node2 `research_lb/audit/`.

| Toets | Uitkomst | Oordeel |
|---|---|---|
| **Licenties van de 15 bronnen** | 8 zijn **CC BY-NC-SA 4.0**: MassBank-harmonized, extlib-gnps-full, fr3to25, v4g-assets (10,7 GB), scorer-x1full, vt0, vtlp, enz. Nog eens 7 zijn "Other" of "Unknown" en hebben **geen licentietekst en geen beschrijving** in hun metadata (onder meer de PubChem-populariteitsprior van 44 GB, de fold-safe FPNet en scorer-v2). Er is 1 Apache 2.0. | **Niet toelaatbaar** onder het besluit van 28-11 (commercieel bruikbaar per record; onbeschreven records weigeren). Ook problematisch voor de licentieplicht van winnaars op Kaggle. |
| **NIST** | Het NIST-filter van de stapel zelf ("host rule 750330") werkt alleen als er een `source_library`-kolom is, en laat de rijen anders door: **fail-open**. Van de ICEBERG/GLACIER-gewichten (in de NC-SA v4g-bestanden) is de herkomst niet gedocumenteerd. De oorspronkelijke ms-pred-releases zijn op NIST20 getraind, en de NIST-vrije varianten zijn niet aantoonbaar gebruikt. | **Onopgelost NIST-risico.** |
| **Code** (912.716 tekens plus 5 base64-pakketten, waaronder de ingebedde pijplijn van 0,465) | Geen netwerkaanroepen, geen schrijfacties buiten `/kaggle/working`, geen gebruik van testlabels. De treffers op "answer" zijn vals alarm (eigen kandidaatlijsten). Het netwerk binnen de testset gebruikt voorspellingen van gekoppelde testmoleculen, niet hun labels. | Technisch schoon. |

**Conclusie.** De fork is technisch schoon, maar voldoet **niet** aan de regels voor herkomst en licentie: 15 van de 15 bronnen zijn NC-SA, ongedocumenteerd of onbekend, op één Apache-bron na, en de NIST-afkomst van de gewichten is niet aantoonbaar. Een NIST-vrije, commercieel bruikbare variant zou alle 14 bronnen opnieuw moeten bouwen, en dat komt neer op eigen bouw.

**Advies.** Fork niet gebruiken. Wel de architectuur overnemen als **eigen herbouw** met toegestane data en openbare methoden:

1. Bibliotheekzoeken met spectrale entropie in de eigen `train.parquet` (methode van Li et al., *Nature Methods* 2021) plus analoog-propagatie.
2. Herordenen per formule met een voorwaarts model: Pad57 (V26f) doet dat al.
3. Netwerk binnen de testset: V27c.
4. APRIOR, UNIQ en NPX uit `train.parquet` en de eigen NP-tabellen.
5. De externe bibliotheek uit de schone set van primaire bronnen (`ext_clean`).

## 7. Zijn de vier veelgebruikte publieke sets reproduceerbaar? (28-11, 22:35 UTC)

Aanleiding: het forumverzoek om generatiecode, en het antwoord van de host dat checkpoints en tussenproducten met code en toegestane data te reproduceren moeten zijn. Alleen gelezen, via de Kaggle-API; geen code of data overgenomen.

| Maker | Set | Genererende code openbaar? | Activiteit | Kans dat de code alsnog komt (eigen inschatting) |
|---|---|---|---|---|
| **prvsiyan** | casmi26-ranker-features (V6), casmi26-fp-models-v2 (V1) | **Ja, gedeeltelijk.** Dataset `prvsiyan/casmi26-generation-code` (Apache-2.0, 31-10), met 53 scripts: originele trainers, bouwscripts en reconstructies. | zeer actief: 172 notebooks, laatste run vandaag | volledige reproductie is **onwaarschijnlijk**: de maker schrijft zelf dat de exacte writers en historische inputs niet zijn bewaard |
| megayak | casmi26-simulated-ranker-rows (`sim_rank_rows_nofp.npz`) | **Nee.** Geen van de 25 publieke notebooks schrijft het bestand; twee lezen het alleen. | actief tot 23-11 | laag tot middel (≈ 25–35%); de set is CC0, wat op openheid wijst |
| ahmedberatozer | casmi26-pubchem-tier (`pc_mass/pc_off/pc_smiles`) | **Nee.** Twee notebooks lezen de tier, er is geen bouwscript (35 van de 72 notebooks bekeken, op relevante titels). | stil sinds 06-11 | laag (≈ 10–20%) |
| dmitriigluzdov | casmi26-natural-product-knowledge-table (751 externe spectra) | **Nee.** "The data behind spectra-to-structures" noemt de 751 spectra, maar bevat geen code die de tabel schrijft (14 van 14 notebooks bekeken). | stil sinds 07-11; zijn datasets hebben geen beschrijving | laag (≈ 10–15%) |

**Wat prvsiyan zelf over reproductie schrijft:**

- **fp-models-v2:** de originele trainers (train_fp3/fp4, commit f4b645ac) en de voorbereidingsscripts zijn er. Maar "historical input versions and the final rename/export chain are unknown", en het is "not a verified byte-exact recipe". Hertrainen binnen een marge is denkbaar, maar onbewezen.
- **ranker-features V6** (`rank_train.npz`, 31 kolommen): "exact `c2_np_recs2` and `feat_c2` writers remain unqualified". De publieke reconstructie "is not a full reproduction" en maakt `hard_feats.pkl` en de historische FP-logit-caches niet. Dit is **niet reproduceerbaar zoals gepubliceerd**.
- **chebi-lipidmaps:** "exact combined-bank builder … not retained".

**Veiligheidsscan van hun code** (statisch): geen netwerk, subprocess of base64. Er staat `exec` in, maar alleen in de synthetische demo. Wel laden 43 van de 53 scripts pickle-caches; die worden lokaal gemaakt.

**Conclusie.** Het forumbericht klopt grotendeels:

- Voor drie van de vier makers bestaat geen publieke generatiecode.
- Voor prvsiyan bestaat die wel, maar ze is naar eigen zeggen onvolledig voor de rangschikkingsfeatures.

Omdat de forks van 0,51 sterk op deze sets en op de bestanden van dmitriigluzdov (populariteitsprior, FPNet, v4g) leunen, is hun prijsrecht onzeker zolang die makers niets publiceren.

**Optionele reproductietoets.** Alleen fp-models-v2 is zinvol om te proberen. Opzet:

- hertrainen met hun eigen trainers in een geïsoleerde, private Kaggle-kernel (GPU, ongeveer 4–6 uur);
- vergelijken met hun gepubliceerde checkpoints op dezelfde maat.

De ranker-features hoeven niet getoetst te worden: de maker verklaart ze zelf onvolledig.
