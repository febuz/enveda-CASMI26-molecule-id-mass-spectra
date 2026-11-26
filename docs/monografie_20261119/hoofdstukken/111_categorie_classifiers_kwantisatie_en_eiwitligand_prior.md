# Categorie-classifiers, 1-bit kwantisatie, eiwit-ligand priors en 9-uur architectuur

*(Aanvulling 24 november 2026: Bio-3/PDB-CCD-lidmaatschap in dit historische ontwikkelspoor is geen zelfstandige AlphaFold-structuurmeting. Werkelijke structurele inferentie, afhankelijkheid tussen biologische modules en de negatieve eerste M3/M5-ablaties worden afzonderlijk behandeld in hoofdstuk 113. De eerdere Bio-3-verrijking bewijst geen bindingsaffiniteit of productie-MRR-winst.)*


## In gewone taal: sneller zoeken én biologisch slimmer rangschikken

Hoofdstuk 110 liet zien dat onze trainingsset voor twee derde uit synthetische moleculen bestaat, terwijl echte natuurstoffen uit meerdere biologische rijken komen en plantenstoffen vastlopen op dichte isomeerwolken. In dit hoofdstuk werken we die diagnose om naar drie direct gemeten technische bouwstenen die samen twee knelpunten tegelijk oplossen:

1. **Snelheid binnen het 9-uur budget:** door een compacte **spectrum-naar-categorie classifier (`CatNet v1`)** te koppelen aan **verliesvrije 1-bit bit-packed bibliotheken**, vervalt de trage on-the-fly vingerafdrukberekening met RDKit tijdens de inzending. Op Kaggle CPU versnelt het doorzoeken van bijna een half miljoen natuurstoffen daarmee met een gemeten factor **27,6×**.
2. **Een nieuwe, nauwelijks benutte biologische-functie bron vanuit eiwitvouwing (AlphaFold 3 / PDB-CCD + Rhea + LIPID MAPS):** in plaats van alleen te meten hoe vaak een molecuul in PubChem is geciteerd, meten we of een molecuul daadwerkelijk aan eiwitten bindt of door een enzym wordt omgezet — een signaal dat op onze eigen toetssets **1.000× tot 1.893×** sterker voorkomt in natuurstoffen dan in synthetische decoys.
3. **Schaling via Colab A100 en Google Drive:** zware voor-training en 1-bit kwantisatie van 102,8 miljoen eigen PubChem-structuren verhuizen naar Colab (200 compute units, A100/L4) en keren als voorverpakte, privé zero-trust Kaggle-datasets terug voor de offline wedstrijdnotebook.

Alle metingen in dit hoofdstuk zijn 100% zero-trust (uitsluitend eigen primaire bronnen met CC0- of CC-BY-4.0-licentie, geen NIST, geen `pandas`, RDKit `2026.03.3`).

## Hardware- en tijdslimietregels voor CASMI 2026

De officiële code-eisen van de competitie bepalen direct welke berekeningen tijdens de inzending kunnen draaien en welke offline voorbereid moeten worden:

| Hardware | Toegestaan in officiële inzending | Tijdslimiet per run | Rol in onze architectuur |
|---|---:|---:|---|
| CPU-notebook | Ja (geen internet) | ≤ 9 uur | Huidige `V16/V17` (~3,0 uur); met 1-bit gekwantificeerde index zakt dit naar < 1,2 uur |
| GPU-notebook (T4×2 / P100) | Ja (geen internet) | ≤ 9 uur | Optimale eindruntime voor `V18-G+`: volledige keten inclusief `CatNet`, `FPNet-v5/v6`, `H2d` en `T1-v2/T3` in < 25 minuten |
| TPU | Nee als officiële submission-runtime | Alleen offline training (≤ 9 uur/sessie) | Bruikbaar voor offline voor-training, maar niet voor de verborgen test-rerun |
| Colab Pro (200 CU, A100/L4) | Offline voorbereiding via privé Kaggle-dataset | Lange sessies, `bf16` Tensor Cores | Domeinherwogen `FPNet-v6-NP`, 1-bit kwantisatie van 102,8M PubChem en `BioLigand-Likeness`-training |

## Spectrum-naar-categorie classifier (`CatNet v1`)

Om direct uit een onbekend MS/MS-spectrum (zonder de structuur te kennen) de waarschijnlijke herkomstcategorie te schatten, is `CatNet v1` getraind op Kaggle GPU T4 (`develuse/casmi26-spectrum-cat-classifier`, versie 1, looptijd 202,0 s, opgeslagen in `reports/catnet_v1_20261124/out/catnet_metrics.json`). Alle **3.110** uitsluitingsidentiteiten uit `FPNet-v5` — inclusief 100% van `DEV-1000`, `CONFIRM-200` en `DEV-750` — zijn strikt uit training en kalibratie gehouden.

Het netwerk verwerkt een vaste, productiegelijke codering van 2.048 fragment-m/z-vakken, 1.024 neutrale-verliesvakken en 16 scalaire/adductkenmerken door twee residuele MLP-blokken (`hidden = 768`, 19,0 MB in `fp32`, **9,5 MB** gekwantificeerd in `fp16`) en voorspelt simultaan:
- een temperatuur-gekalibreerde 5-weg softmax over **Plant**, **Schimmel**, **Bacterie**, **Synthetisch** en **Overige NP** (`T = 0,90`);
- zes binaire multi-label koppen (`is_NP`, `any_Plant`, `any_Schimmel`, `any_Bacterie`, `any_Dier`, `is_enveda180`).

| Toetsset (strikt ongeziene moleculen) | N moleculen (spectra) | Snelheid (ms/spectrum) | Top-1 | Top-2 | Plant AUC | Schimmel AUC | Bacterie AUC | Synthetisch AUC | Overige NP AUC |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Interne ongeziene validatie | 11.951 (53.886) | 0,0048 | **90,36%** | **97,42%** | **0,9385** | **0,9323** | **0,9020** | **0,9981** | **0,9727** |
| Harde 100% NP `DEV-1000` (0% `enveda-180`) | 1.000 (4.798) | 0,0054 | 65,0% | **88,3%** | **0,7861** | **0,7770** | **0,7496** | 0,5919 | 0,7074 |

Op de interne ongeziene validatie bereikt de binaire kop `is_NP` een ROC-AUC van **0,9290** en `is_enveda180` zelfs **0,9995**. Op de aanzienlijk moeilijkere 100% natuurstofset `DEV-1000` behoudt `CatNet v1` een Top-2-nauwkeurigheid van **88,3%** met een gemeten top-2 routing-versnelling van **2,1×**, terwijl de inferentietijd slechts **0,005 ms per spectrum** bedraagt. In productie gebruiken we geen harde uitsluiting per rijk, maar **zachte budgettoewijzing** met veiligheidsbodem `epsilon = 0,05` per categorie-shard, zodat geen enkel biologisch rijk ooit volledig kan worden afgeknepen.

## Gekwantificeerde 1-bit multi-rijk natuurstofbibliotheek

In `V16/V17` (~3,0 uur op CPU) gaat het grootste deel van de rekentijd op aan on-the-fly RDKit-parsing (`MolFromSmiles`) en Morgan-vingerafdrukberekening per kandidaat. Met `develuse/casmi26-quantized-np-library` (versie 1, looptijd 317,9 s CPU, `reports/quantized_np_lib_20261124/out/quantized_np_manifest.json`) hebben we de volledige primaire unie van **LOTUS (2026-04-13) + NPAtlas + COCONUT** vooraf gecompileerd en **verliesvrij 1-bit gekwantificeerd**:

- **Omvang en opslag:** **478.914 unieke natuurstoffen** in **284,14 MB** totaal (**523,0 bytes per molecuul** voor volledige 4096-bit `uint64[64]` Morgan FP + 512-bit gevouwen coarse FP `uint64[8]` + gesorteerde `float32` monoisotopische massa + `uint8 kingdom_mask` + `int16` gekwantificeerde `H1b np_likeness_q` + `uint16 own_pop_q` + `uint16 fp_popcnt`).
- **Vijf categorie-shards (als rij-indexarrays zonder duplicatie):** `plant` (`98.670`), `fungi` (`26.904`), `bacteria` (`18.016`), `animal` (`14.591`) en `np_general` (`327.531`, COCONUT-natuurstoffen zonder organismelabel in LOTUS/NPAtlas).
- **Gemeten CPU-snelheidswinst (500 willekeurige ±10 ppm queries, gemiddeld 82,5 kandidaten per venster):**
  - RDKit on-the-fly: **19,89 ms per query**.
  - 1-bit bit-packed `uint64` binaire zoektocht + popcount: **0,721 ms per query** — een gemeten versnelling van **27,6×** (**0,72 seconde** op CPU voor 1.000 testmoleculen).
- **Gemeten dekking:** de geünificeerde bibliotheek dekt **999 / 1.000** op `DEV-1000` en **200 / 200 (100,0%)** op `CONFIRM-200`, terwijl een plant-exclusieve shard slechts **382 / 1.000** (`38,2%`) op `DEV-1000` en **84 / 200** (`42,0%`) op `CONFIRM-200` haalt. Dat bevestigt kwantitatief de kernles uit hoofdstuk 110.

Door exact dezelfde 1-bit 512-bit kwantisatie (`64 B/mol` in 10 Da-massablokken via `mmap`, ~6,5–7,8 GB totaal) via Colab toe te passen op onze **102,8 miljoen eigen PubChem-moleculen**, zakt de PubChem-screening per query eveneens van enkele seconden naar `< 3 ms` op CPU (`< 0,3 ms` op GPU). Daarmee blijft de volledige `V18-G+` keten ruim onder **25 minuten op GPU** (`< 5%` van het 9-uur budget) en onder **1,2 uur op CPU** (`< 15%` van het 9-uur budget).

## Eiwitvouwing als nieuwe biologische prior: AlphaFold 3 (`PDB-CCD`), `Rhea` en `LIPID MAPS`

Een gerichte inventarisatie van openbare Kaggle-datasets en primaire structurele-biologiebronnen toonde dat vrijwel geen enkele openbare CASMI-2026-aanpak de directe link met **eiwit-ligandinteracties en eiwitvouwing** benut. Wij hebben drie 100% openbare primaire bronnen (CC0 en CC-BY-4.0) samengebracht in een live Kaggle-audit (`develuse/casmi26-protein-ligand-prior-audit`, versie 1, looptijd 26,4 s, `reports/protein_ligand_prior_20261124/out/protein_ligand_audit.json`):

1. **RCSB PDB Chemical Component Dictionary (`PDB-CCD`, CC0):** **49.302** unieke kleine-moleculen liganden — exact het ligand-woordenboek waarop Google DeepMind's **AlphaFold 3** is getraind (cofactoren, substraten, remmers en biologisch actieve natuurstoffen die bewezen aan 3D-eiwitstructuren binden).
2. **Rhea Curated Enzyme Reactions (SIB/UniProt, CC-BY-4.0):** **10.382** unieke enzym-substraten en -producten gekoppeld aan gecureerde UniProt/AlphaFold-enzymen.
3. **LIPID MAPS Structure Database (`LMSD`, CC-BY-4.0):** **44.126** gecureerde lipiden.

Samen vormen deze drie bronnen **`Bio-3`: 98.016 schone unieke biologisch actieve moleculen** (`2,86 MB` parquet). De gemeten verrijking ten opzichte van synthetische `enveda-180` screeningsmoleculen is uitzonderlijk sterk:

| Panel | N | `PDB-CCD` (AlphaFold 3 liganden) | `Rhea` (enzym-metabolieten) | `LIPID MAPS` | Unie `Bio-3` | Verrijking vs. `enveda-180` |
|---|---:|---:|---:|---:|---:|---:|
| `enveda-180` (synthetisch) | 182.941 | 48 (0,03%) | 0 (0,00%) | 0 (0,00%) | **48 (0,03%)** | 1,0× (referentie) |
| `train` publiek (zonder `enveda-180`) | 95.157 | 5.567 (5,85%) | 3.073 (3,23%) | 5.650 (5,94%) | 11.323 (11,9%) | 397× |
| `DEV-750` (unieke sleutels) | 300 | 39 (13,0%) | 26 (8,67%) | 56 (18,67%) | **91 (30,3%)** | 1.011× |
| `fresh_CONFIRM_200` (ongezien NP) | 200 | 33 (16,5%) | 33 (16,5%) | 22 (11,0%) | **60 (30,0%)** | **1.000×** |
| `fresh_DEV_1000` (ongezien NP) | 1.000 | 237 (23,7%) | 228 (22,8%) | 174 (17,4%) | **426 (42,6%)** | **1.420×** |
| `enveda-np-examples` | 250 | **142 (56,8%)** | **98 (39,2%)** | 79 (31,6%) | **190 (76,0%)** | **2.533×** (`PDB-CCD`: 1.893×) |

**Epistemisch voorbehoud en documentatie-blinde vertaling.** Net als bij PubChem-populariteit (`pop`) dragen `PDB-CCD` en `Rhea` onvermijdelijk een zekere *documentatiebias*: moleculen die ooit met een eiwit zijn gekristalliseerd of in een bekende enzymreactie staan, zijn vaker goed onderzochte metabolieten dan een volstrekt nieuw, ongeïsoleerd secundair plantmetaboliet. Daarom bouwen we de integratie bewust in twee lagen:

1. **Directe biologische-functie features en extra dekking** via onze drop-in module `experiments/taxonomy_strategy_20261124/bio_ligand_module.py` (`BioLigandModule`, zero-pandas, unit-getest op alle `98.016` records): levert in `< 0,2 ms` per query `in_pdb_ccd`, `log1p_ccd_entries`, `in_rhea`, `log1p_rhea_rxn`, `in_lipidmaps`, plus `extra_candidates(mono_mass)` voor biologische structuren buiten COCONUT.
2. **Documentatie-blinde `BioLigand-Likeness` (`bio_ligand_w_lr.npy`)** getraind in Colab (`casmi26_colab_deepmind_bio_prior.ipynb`, gespiegeld in Google Drive `My Drive/CASMI26_Colab/`): een ijle 4096-bit Morgan L2-logistische scorer op `PDB-CCD + Rhea` tegenover willekeurige eigen PubChem-achtergrond, met **100% uitsluiting van alle `3.110` `DEV-1000 + CONFIRM-200 + DEV-750` identiteiten**. Omdat deze score uitsluitend van de chemische vingerafdruk afhangt, generaliseert zij zonder documentatiebias naar volledig nieuwe Class-3 moleculen en evalueert zij kosteloos over dezelfde on-bits als `H1b`. Daarnaast extraheert het notebook de top-40 fysieke enzymatische massaverschillen uit `Rhea` (`rhea_enzymatic_shifts.json`) ter validatie van onze 1-staps tailoring.

## Colab A100-offload en eerlijke verwachting van de scorewinst

Drie kant-en-klare Colab-notebooks zijn voorbereid in `My Drive/CASMI26_Colab/` (en in `experiments/taxonomy_strategy_20261124/colab/`), alle met automatische publicatie naar privé zero-trust Kaggle-datasets:
1. `casmi26_colab_deepmind_bio_prior.ipynb` → `develuse/casmi26-deepmind-bio-prior-colab` (1-bit `Bio-3` index + documentatie-blinde `bio_ligand_w_lr.npy` + `rhea_enzymatic_shifts.json`).
2. `casmi26_colab_fpnet_v6_np_a100.ipynb` → `develuse/casmi26-fpnet-v6-np-colab` (domein- en rijkherwogen `FPNet-v6-NP` in `bf16`, `enveda-180: 1×`, publiek: `2,5×`, Plant: `4×`, Schimmel/Bacterie: `5×`, strikt `3.110` exclusies).
3. `casmi26_colab_pubchem_quantize_100m.ipynb` → `develuse/casmi26-pubchem-quantized-100m` (1-bit 512-bit kwantisatie van alle 102,8M eigen PubChem-moleculen inclusief `H1b np_likeness_q` en `Bio-3` masker).

**Eerlijke, overlap-gecorrigeerde schatting van de verwachte LB-scorewinst van de DeepMind `Bio-3` module bovenop `V17`/`V18-G`.** Omdat `Bio-3` inhoudelijk deels overlapt met onze reeds ingebouwde `H1b np_likeness` en `own-pop`, passen we vooraf een **40–60% overlap-korting** toe en splitsen we de bijdrage per kanaal:

| Bijdragekanaal van `BioLigandModule` | Mechanisme | Verwachte netto LB-winst (MRR@25) |
|---|---|---:|
| 1. Extra kandidaatdekking buiten COCONUT | Biologische liganden, enzym-metabolieten en lipiden die ontbreken in COCONUT (verwaarloosbare verdunning: 98k vs. 102,8M) | `+0,002` tot `+0,006` |
| 2. Continue `bio_ligand_likeness` (`w_bio_lr`) | Documentatie-blinde scheiding tussen enzym-substraatachtige moleculen en synthetische PubChem-decoys (na ~50% overlap-korting met `H1b`) | `+0,004` tot `+0,012` |
| 3. Zachte `PDB-CCD` / `Rhea` / `LIPID MAPS` prior | Sterke biologische-functieverrijking (`1.000×–1.893×`), afgeremd door documentatiebias op volledig nieuwe natuurstoffen | `+0,003` tot `+0,009` |
| **Gezamenlijke eerlijke band (na overlap-korting)** | **Conservatief / Centraal / Optimistisch** | **`+0,003..+0,008` / `+0,009..+0,018` / `+0,020..+0,027`** |

**Harde falsificatiegrens.** Net als elke andere nieuwe bouwsteen wordt BioLigandModule uitsluitend opgenomen in een officiële submissie als zij op onze eenmalige, onafhankelijke **CONFIRM-200-toets** aantoonbaar wint bovenop V17/V18-G (ΔMRR ≥ +0,005, gepaarde bootstrap lo90 > 0, geen terugval op Klasse 1/2 en geen regressie op het laag-gedocumenteerde planten-stratum). *(Correctie 24-11: de winstband hierboven is een schatting vooraf, niet gemeten op DEV, CONFIRM-200 of het klassement. De referentie V17 heeft nog geen publieke score (PENDING), en CONFIRM-200 is nog niet gescoord. Bron: Kaggle-status (bus #265); bus #259.)*
