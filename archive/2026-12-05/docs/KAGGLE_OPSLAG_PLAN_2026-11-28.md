# Plan: de Kaggle-opslag (214,75 GB datasets en 214,75 GB modellen) optimaal benutten

Opgesteld door Claude op 28-11-2026, op verzoek van de eigenaar.

## Uitgangspunt

**Huidig gebruik.** 50 privé-datasets, samen ongeveer 16 GB. Daarvan is het grootste deel oud werk aan numerai en jpx (2021–2024). Er staan 0 modellen op Kaggle.

**Het gemeten knelpunt.** Het juiste antwoord staat voor **96–98% in PubChem**: enveda-np 97,6%, enveda-180 95,8%. De score hangt dus af van de **rangschikking binnen vensters van ±10 ppm**, met een mediaan van 11.000 en een p90 van 49.000 kandidaten.

Het huidige PubChem-kanaal (X7, `pc_window`) maakt die vensters klein:
- het neemt per venster alleen de 30.000 best **gedocumenteerde** kandidaten;
- daarvan houdt het er na een FPNet-score maar **150** over;
- reden: de looptijd op Kaggle, omdat fingerprints daar per kandidaat met RDKit worden berekend.

**Kernidee.** Alles wat per **kandidaatstructuur** vastligt, rekenen we **vooraf** uit op node2: fingerprints, CAS9- en Pad57-embeddings, voorspelde spectra. We leveren dat als datasets die op massa gesorteerd en geshard zijn, en die je kunt memory-mappen. De notebook doet dan alleen nog per query:
- de shard van het venster lezen;
- int8-dot-products en sparse Tanimoto rekenen.

Zo kan **het volledige venster** worden gescoord in plaats van de 150 kandidaten van nu, ruim binnen 9 uur.

## Datasets (privé, budget 214,75 GB)

| # | Dataset | Inhoud | Grootte | Hefboom |
|---|---|---|---:|---|
| D1 | `casmi26-pc-index` | PubChem ≤ 1.250 Da (≈ 103M uit de L350-F-laag), geshard per 1 Da en op massa gesorteerd: SMILES (zstd), InChIKey14, exacte massa, formule-id, **Q350 lossless sparse Morgan-4096** (≈ 89 B), eigen prior voor documentatie en populariteit | ≈ 16–20 GB | **toegang tot het volledige venster** |
| D2 | `casmi26-pc-embed` | per kandidaat een **CAS9**-molecuulembedding en een **Pad57-BiEnc**-molecuulembedding, elk int8 met 256 dimensies | ≈ 53 GB | spectrum ↔ structuur over het hele venster in seconden |
| D3 | `casmi26-pc-fwdspec` | **ForwardMS2**-voorspelde top-64-pieken per kandidaat (bin uint16, intensiteit uint8) | ≈ 20 GB | het voorwaartse fragmentatiekanaal zonder het model te draaien |
| D4 | `casmi26-train-snas` | spectrale vectoren van de trainingsbibliotheek (sparse), identiteit-fingerprints en de gevonden regels (M8) | ≈ 3–5 GB | M8-analoog-steun (FRESHDEV +0,036) |
| D5 | `casmi26-np-catalog` | COCONUT, LOTUS en NPAtlas, de taxonomieprior, en de M8-analogen (alleen na de poort) | ≈ 5 GB | NP-prior, klasse 3 |
| D6 | `casmi26-clean-lib` | schone MassBank (CC BY / BY-SA / CC0) en het eenduidige deel van MULTIPLEX | ≈ 2 GB | klasse 1 (bibliotheek) |
| D7 | `casmi26-np-iceberg` | ICEBERG/GLACIER-voorspellingen (NIST-vrije gewichten) voor de NP-subset (≈ 0,7M structuren) | ≈ 1 GB | de techniek die de openbare top gebruikt |
| | **Totaal** | | **≈ 100–110 GB** | ruim 100 GB marge voor versies |

## Modellen (Kaggle Models, budget 214,75 GB)

| Model | Inhoud | Grootte |
|---|---|---:|
| `casmi26-cas9` | 30M, 110M, 314M en eventueel 1B; fp32 plus int8/bf16-export; 3 seeds van de gekozen grootte voor een ensemble | ≈ 15–25 GB |
| `casmi26-pad57` | Pad57 en eventueel Pad57-T (BiEnc, ForwardMS2) | < 1 GB |
| `casmi26-fpnet` | v7 en de fold-safe varianten | < 1 GB |
| `casmi26-reranker` | gedistilleerde cross-encoder (≤ 50M) voor de top-25 | < 1 GB |
| `casmi26-iceberg-glacier` | eigen herkomstkopie van de NIST-vrije MassSpecGym-gewichten | < 1 GB |

Kaggle Models geeft versiebeheer en metadata voor licentie en framework. Dat past bij het herkomstregister.

## Ontwerpregels

1. **Zero-trust.** Alles wordt zelf gebouwd uit primaire bronnen (PubChem-FTP, COCONUT, LOTUS, NPAtlas, MassBank-release), met per shard een manifest en SHA-256. NIST-vrij en met de licentie per bron. Elke dataset krijgt een rij in het source-registry van de notebook.
2. **Lezen in de notebook.**
   - De invoer is read-only en wordt gemmapt; er wordt niets volledig in RAM geladen (Kaggle-sessie ≈ 30 GB).
   - Per molecuul worden alleen de shards van zijn massavenster gelezen. Voor ≈ 400 testmoleculen is dat ≈ 3–4 GB aan lezingen in totaal.
3. **Looptijd.** Volledige vensters met 11.000 tot 49.000 kandidaten keer een int8-dot met 256 dimensies is verwaarloosbaar. De driver met RDKit blijft de grootste post; die moet ruim onder 9 uur blijven, en dat meten we per versie.
4. **Versies.** Datasets alleen uploaden na een poort. Oude versies opruimen, want ze kosten quotum.
5. **Volgorde.** De schatting en de inzending gaan altijd via FRESHDEV/NP-DEV, vooraf vastgelegd in de AUDIT.

## Uitvoering

| Stap | Waar | Wanneer | Duur |
|---|---|---|---|
| D1 bouwen (her-sharden van de PubChem-rijen uit `L350F/layer_sorted.arrow`, Q350-codering) | node2, CPU | 29-11 | ≈ 1–2 uur |
| D4 bouwen (M8) | node2, CPU | na de blinde M8-bevestiging | ≈ 1 uur |
| D3 ForwardMS2-inferentie over ≈ 103M kandidaten (fingerprints met RDKit op 72 cores, MLP op de GPU) | node2 | 29-11 | ≈ 2–3 uur |
| D2 embeddings | node2, GPU | na de CAS9-poort | ≈ 1–2 uur per model |
| Upload naar Kaggle (`kaggle datasets create`, vanaf node2) | node2 | per dataset na de bouw | hangt af van de uploadsnelheid (100 GB ≈ 0,5–4,5 uur) |
| V28-notebook (een volledige-vensterscorer met een geleerde fusie) gebruikt D1–D6 en de modellen | Kaggle CPU/GPU | na de schermen | commitrun ≤ 9 uur |

## Opruimen (besluit eigenaar)

De oude numerai- en jpx-datasets (≈ 15 GB) tellen mee in het quotum. Opruimen is niet nodig, want er is genoeg ruimte, maar het kan als de eigenaar dat wil.
