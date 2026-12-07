# CASMI26 datamodel v1, met de aansluiting op de inverse peel

Claude, 7 december 2026 (15:40 UTC volgens `date -u`). Dit is een specificatie, geen productieclaim: er is geen nieuwe dataset
gemaakt en er wordt geen scorewinst geclaimd.

**Waar dit op voortbouwt**
* Codex' factory-voorbereiding: issue #120, PR #121 (`docs/MASS_RELEVANT_FACTORY_2026-12-07.rst`).
* De pilotworker op branch `research/mass-factory-worker-20261207`
  (`experiments/mass_factory_20261207/factory.py`, `DESCRIPTOR_SCHEMA`).
* De identiteitsfunctie `experiments/v30_rich_restart_20261207/identities.py`.

Dit document vervangt dat schema niet. Het voegt vier dingen toe:
1. één sleutelhiërarchie waar elke join zich aan houdt;
2. de query-kant en de labels;
3. lineage met spoortags;
4. de koppeling met de inverse peel (het per query "afpellen" naar kandidaat-SMILES).

## 0. Correcties op het concept (v0.1)

| Concept v0.1 | v1 | Waarom |
|---|---|---|
| `molecule_id` als chemische identiteit | `molecule_id` is alleen de **competitie-query** (heet hier `query_id`). Chemische identiteit gaat via `representation_key` / `structure_key` / `metric_key`. | In de competitie is `molecule_id` de test-handle, met meerdere spectra per molecule. |
| Join en inzending op `spectrum_id` met een klasse | De inzending is `molecule_id` plus maximaal 25 SMILES gescheiden door `;`, uniek per metric-key (K07 `well_formed`). Spectra aggregeren per `query_id`. | Dit is het echte inzendformaat en de echte metriek (MRR@25). |
| UUID's als primaire sleutels | **Inhoudsadressering**: sha256 van een canonieke vorm. | Alleen zo leveren twee machines byte-gelijke sleutels. Random UUID's kunnen dat per definitie niet. |
| "identification level: exact / partial / class" | `claim_level` ∈ {`metric_key`, `formula`, `compound_class`} | "Class" is in dit project al bezet door het Class 1/2/3-protocol (`experiments/v30_rich_restart_20261207/CLASS23_PROTOCOL.md`). |
| M1–M6 | **F1–F6** (featuredomeinen, §4) | M1 is al bezet (plan 23-11, H1: `m1_pubchem_coverage.py`), M4 ook (`codex/daily-m4-*`). F1–F6 zijn één-op-één de M1–M6 uit het concept. |
| 16 chemietabellen (MSIL) | Isomerie wordt **afgeleid** uit de sleutelhiërarchie (§2). Conformeren, protomeren, isotopologen en fragment-structuurkoppelingen komen pas na de freeze (§7). | Het minimum eerst. De metriek scoort alleen op het niveau van `metric_key`. |
| CSV/JSON/SQLite/HDF5 | Parquet (Arrow), via Polars/Arrow, zonder pandas. Vectoren als `FixedSizeList`, fingerprints als gepakte `Binary`. | Dit sluit aan op de factory en op de no-pandas-regel. |

## 1. Sleutelhiërarchie

Alle sleutels worden berekend met RDKit 2026.03.3, via één functie: `identities.py`. De volgorde daar
(RemoveStereochemistry → canonieke tautomeer → InChIKey) is dezelfde als die van de metriek.

| Niveau | Kolom | Type | Definitie | Gebruik |
|---|---|---|---|---|
| Bronrecord | `source_id`, `source_row_id`, `source_sha256` | String, UInt64, String | Registry-ref van de bron, rijnummer in het bronbestand, hash van dat bestand | Herkomst; geen chemische identiteit |
| Representatie | `representation_key` | String(64) | sha256 van de canonieke isomerische SMILES | Primaire sleutel van een structuur; stereo blijft behouden |
| Volledige structuur | `structure_key` | String(27) | Volledige standaard-InChIKey (met stereoblok) | Stereo-isomeren uit elkaar houden |
| Connectiviteit | `ik14_std` | String(14) | `structure_key[:14]` | Wat de meeste publieke tabellen `inchikey14` noemen |
| **Metriek** | `metric_key` | String(14) | IK14 na RemoveStereo → canonieke tautomeer | **De eenheid van rangschikking, deduplicatie, labels en inzending** |
| Samenstelling | `formula`, `exact_mass` | String, Float64 | RDKit CalcMolFormula / CalcExactMolWt van de neutrale ouder | Massavenster, formulefilter |
| Query | `query_id` | String | Het `molecule_id` van de competitie | Alleen als join-handle bij inferentie |
| Spectrum | `spectrum_row_id` | String | Test: het competitieveld `spectrum_id`. Train (heeft geen `spectrum_id`): sha256 van (precursor_mz, adduct, m/z-lijst, intensiteitenlijst) | Spectra binnen een query, ook dubbele |
| Hypothese | `hypothesis_id` | String(64) | sha256 van (query_id, adduct, precursor_mz) | Eén massavenster per adducthypothese |

**Joinregel.**
* Elke tabel verklaart in zijn manifest op welk sleutelniveau hij gesleuteld is (`key_level`).
* Een join tussen twee verschillende niveaus loopt altijd via de `structures`-tabel als brug. Ga er nooit van uit dat
  `ik14_std == metric_key`.

**Waar dit al misging of nog open staat.**
* **D1 (Track A):** de priors zijn gebouwd op de standaard-IK14 maar worden opgezocht met de metric-key. Aliaskandidaten
  krijgen daardoor prior 0.
* **Track B, K13 DocPrior (open):** `pool_popularity.inchikey14` wordt opgezocht met `metric_key` (via K07
  `identity_map`). Hoe groot het verschil is, moet nog gemeten worden: de hitratemeting is gepauzeerd, zie §8.
* **`natural_products.parquet`** heeft twee kolommen, `ik14` en `scorer_key`. De auteur onderscheidt de twee niveaus dus
  zelf. E180X (K24) gebruikt ze allebei. NPX (K22) en NPF (K23) gebruiken alleen `ik14`. UNIQ (K21) joint `pool_meta.key`
  op de `inchikey14` van train.

## 2. Isomerie, afgeleid uit de sleutels

Elke structuurrij heeft `formula`, `ik14_std`, `structure_key` en `metric_key`. Daarmee volgt de isomeerrelatie tussen twee
structuren zonder extra tabel:

| Relatie tussen twee structuren | Herkenbaar aan | Telt mee in de metriek? |
|---|---|---|
| Constitutioneel: skelet, positie, functionele groep, ring/keten | zelfde `formula`, andere `metric_key` | **Ja.** Dit is het onderscheid dat punten oplevert. |
| Tautomeer | zelfde `metric_key`, andere `ik14_std` | Nee, valt samen in de metriek |
| Stereo: enantiomeer, diastereomeer, epimeer, anomeer, E/Z | zelfde `ik14_std`, andere `structure_key` | Nee, valt samen in de metriek |
| Isotopoloog, protomeer, adduct | geen nieuwe structuur. Een analytische toestand: `isotopic_atoms`, `formal_charge`, adduct op de hypothese. | Nee |

**Gevolg voor het model.**
* Het rangschikkingsprobleem is: binnen één massavenster, en vaak binnen één formule, de juiste `metric_key` boven de
  constitutionele isomeren krijgen.
* Stereo blijft behouden voor de chemie, de publicatie en de factory (stereo-preserving). Het model hoeft er geen capaciteit
  aan te besteden. Enantiomeren zijn met gewone MS/MS toch niet te scheiden.

**Afgeleide view `isomer_pressure`** (geen nieuwe brondata). Twee getallen, berekend per massavenster van een hypothese:
* `n_metric_keys_same_formula`: hoeveel concurrerende constitutionele isomeren er zijn. Dit is een moeilijkheidsfeature en
  een verklaring voor het plafond.
* `n_representations_per_metric_key`: hoeveel stereo- en tautomeervarianten bij de export samenvallen.

**Fingerprints voor positie-isomeren.**
* Morgan radius 2 (in de factory: `morgan4096`) ziet lokale omgevingen.
* Positie-isomeren met dezelfde lokale groepen verschillen vaak pas in afstanden. Atom-pair of topological-torsion vangt dat
  wel.
* Voorstel voor F3: één extra `atompair2048`, alleen opnemen als het op gegroepeerde DEV meetbaar helpt binnen
  same-formula-groepen.

## 3. Tabellen v1 (fysiek)

Elke tabel bestaat uit Parquet-shards plus één regel in het manifest.
* Kolomnamen in `structures` zijn gelijk aan Codex' `DESCRIPTOR_SCHEMA`; hieronder staan alleen de aanvullingen.
* Type-notatie volgt Polars: `pl.String`, `pl.UInt64`, `pl.Float64`, `pl.List(...)`, `pl.Array(pl.Float16, d)`.

### T1 `structures`: de structuurregistry (F2 en F3)

**Kolommen.**
* Basis: `DESCRIPTOR_SCHEMA` uit `factory.py`:

  `source_row_id`, `source_smiles`, `mass_band`, `has_stereo_token`, `isomeric_smiles`, `representation_key`,
  `structure_key`, `metric_key`, `exact_mass`, `formula`, `formal_charge`, `isotopic_atoms`, `assigned_atom_centres`,
  `unassigned_atom_centres`, `stereo_bond_count`, `bond_stereo_annotations`, `rdkit`, `status`, `error`, `heavy_atoms`,
  `components`, `rings`, `rotatable_bonds`, `tpsa`, `logp`, `morgan4096`, `morgan4096_chiral`.
* Toevoegingen v1:
  * `source_id` (String): registry-ref, bijvoorbeeld `source:coconut`.
  * `source_sha256` (String).
  * `scaffold_key` (String): sha256 van het generieke Murcko-skelet.
  * `track_tags` (List(String)): zie §5.

**Primaire sleutel.** (`source_id`, `source_sha256`, `source_row_id`). Eén rij per bronrecord, ook als die faalt, zoals in de
factory.

**Afgeleide export `structure_index`.** Dit is wat de inverse peel gebruikt:
* alleen rijen met `status == 'ok'`, `components == 1` en `formal_charge == 0`;
* uniek op `representation_key`, met `source_ids` als lijst;
* gesorteerd op `exact_mass` (sorteren gaat vóór sharden);
* **`metric_key` verplicht niet-null.** In de ruwe catalogus mag de factory hem uitstellen (tautomeerenumeratie is duur).
  Een index die naar een inzending gaat, heeft hem nodig voor dedup en labels.
  **Uitzondering: sidecars op catalogusschaal**, zoals de M7-expansie (`experiments/m7_expand_20261207`, tientallen
  miljoenen rijen).
  * Deze dedupliceren op `ik14_std` en laten `metric_key` leeg.
  * De metric-key wordt alleen berekend voor (a) de kandidaten binnen de vensters van een meting en (b) de top-25 bij de
    export, zodat er niet twee tautomeren van dezelfde key in één lijst komen.
  * Dat volstaat, omdat de competitie de key zelf uit de ingezonden SMILES berekent.

Daarbij hoort een sidecar `structure_embeddings`:
* kolommen `representation_key` en `emb` (`pl.Array(pl.Float16, d)`), plus `model_sha256`;
* de structuurtoren van de scorer, vooraf berekend (§6, L4).

### T2 `spectra`: de query-kant (F1)

| Kolom | Type |
|---|---|
| `spectrum_row_id` | String, primaire sleutel (test: `spectrum_id`) |
| `query_id` | String |
| `split` | String: `train`, `dev` of `test_runtime` |
| `adduct` | String |
| `precursor_mz` | Float64 |
| `instrument_type` | String |
| `collision_energy` | Float64 |
| `ce_unit` | String |
| `mzs` | List(Float64) |
| `intensities` | List(Float32) |
| `clean_version` | String |

* **Train en dev** komen uit `train.parquet`.
* **De verborgen test bestaat alleen tijdens Kaggle's rerun.** Er komt dus nooit een test-`spectra`-dataset: F1, F5 en F6
  zijn voor de test altijd runtime.
* **De zichtbare `test.parquet`** is een kopie uit train en dient alleen als uitvoeringsfixture.
* **Niet in de competitiedata:** MS1-isotopenpatroon, retentietijd en CCS. Kaders die daarop steunen, zijn hier niet
  bruikbaar. Wel aanwezig: `adduct`, `ionization_mode`, `instrument_type`, `precursor_mz` en collision energy.

### T3 `query_hypotheses`: laag L0 van de peel

| Kolom | Type |
|---|---|
| `hypothesis_id` | String(64), primaire sleutel |
| `query_id` | String |
| `adduct` | String |
| `charge` | Int8 |
| `precursor_mz` | Float64 |
| `neutral_mass` | Float64 |
| `ppm_tol` | Float64 |
| `formula_hint` | String, nullable |
| `evidence` | String, bijvoorbeeld `acquisition_metadata` |

**Formule.** `neutral_mass = (precursor_mz · |charge|) − delta(adduct)`.

**Eén adducttabel voor de hele pijplijn**, met de tien competitiespellingen. Die tabel is de bron van waarheid voor
Track A, Track B en de factory.

| Adduct | Delta (Da) |
|---|---|
| [M+H]+ | +1.007276 |
| [M+NH4]+ | +18.033823 |
| [M-H2O+H]+ | −17.003289 |
| [M-2H2O+H]+ | −35.013854 |
| [M+Na]+ | +22.989218 |
| [M+K]+ | +38.963158 |
| [M-H]- | −1.007276 |
| [M-H2O-H]- | −19.017841 |
| [M+CH2O2-H]- | +44.998201 |
| [M+Cl]- | +34.969402 |

De waarden volgen de stack-conventie (K17, aangevuld door TB-fix). Ze wijken minder dan 3·10⁻⁶ Da af van een herberekening
uit atoommassa's.

**Een onbekend adduct is een fout, nooit een ±proton-fallback.** Dat is de les van de ExtLib-fix van vandaag: twee van de
tien test-adducten vielen terug op ±proton.

### T4 `query_candidates`: de kandidaatmatrix (lagen L1–L5)

**Primaire sleutel.** (`hypothesis_id`, `metric_key`). Na het samenvallen in L3 is er één rij per metric-key. De
representatie voor export staat in `export_smiles`.

**Kolommen.**
* Identiteit: `query_id`, `adduct`, `metric_key`, `representation_keys` (List), `export_smiles`, `mass_error_ppm`.
* Herkomst: `channels` (List(String), bijvoorbeeld `pubchem_tier`, `coconut`, `pool`, `library`, `outsider`) en
  `peel_layers` (UInt8-bitmasker: welke lagen de kandidaat passeerde).
* Features:
  * `f2_*` en `f3_*`: structuur;
  * `f4_*`: taxonomie, documentatieprior, NP-vlaggen;
  * `f5_*` en `f6_*`: gelijkenis tussen spectrum- en structuurembeddings;
  * `iso_*`: §2.
* Scores: `s_<model>` per model.

**Geen labels in deze tabel.**

### T5 `labels`: alleen train en dev

| Kolom | Type |
|---|---|
| `query_id` | String |
| `metric_key` | String |
| `split` | String |
| `group_id` | String: compound- of aliasgroep |
| `scaffold_stratum` | String |
| `class23` | String: Class 1/2/3 volgens het protocol |
| `label_source` | String |

* De primaire sleutel is `query_id`.
* Labels zitten nooit in een inferentiepad.
* Labels zijn nooit afgeleid van een (verborgen of zichtbare) test.
* DEV is disjunct van TRAIN per compound- en aliasgroep.

### T6 `predictions`: placeholder, twee soorten

* **`forward_spectra`** (Codex' `predictions`). Primaire sleutel: (`representation_key`, `adduct`, `ce`, `ce_unit`,
  `model_sha256`). Verder `mzs`, `intensities` en `status`. Een ontbrekende voorspelling blijft expliciet ontbrekend.
* **`rankings`**: de uitvoer van een run. Primaire sleutel: (`run_id`, `query_id`, `rank`). Verder `metric_key`,
  `export_smiles`, `score` en `claim_level`.

### T7 `manifest`: één per dataset-versie

* `dataset_ref` en `version`.
* `schema_version`, met de waarde `casmi-dm/1`.
* `table` en `key_level`.
* `shards`: lijst van {`file`, `rows`, `bytes`, `sha256`}.
* `generator`: {repo-pad, commit, notebook-slug en -versie}.
* `inputs`: lijst van {`ref`, `sha256`}.
* `software`: {rdkit, polars, torch}.
* `track_tags`.
* `registry_refs`.
* `created_utc`, uit `date -u`.

## 4. F1–F6 (de M1–M6 uit het concept)

| F | Concept-naam | Kant | Waar het leeft | Offline of runtime |
|---|---|---|---|---|
| F1 | spectra_clean | query | T2 `spectra` | Train/dev offline; **test alleen runtime** |
| F2 | molecule_registry | kandidaat | T1 `structures` / `structure_index` | Offline |
| F3 | fingerprints_sparse | kandidaat | T1-kolommen (`morgan4096`, `_chiral`, eventueel `atompair2048`) plus de kit-fingerprint van de scorer | Offline; pariteit vereist (§8) |
| F4 | taxonomy_features | kandidaat | NP-pathway/-superklasse/-klasse, documentatieprior, bronvlaggen, gejoind op `metric_key` via de brug | Offline |
| F5 | ultrams_embeddings | query (en kandidaat) | `spectrum_embeddings` (`spectrum_row_id`, `emb`, `model_sha256`) | Train/dev offline; **test runtime**. Search-uitzondering: tag `S` |
| F6 | dreamms_embeddings | query | idem | Idem; bron- en gewichtenreview nog open (§8) |

## 5. Lineage en spoortags

Elke tabel en elke afgeleide tabel krijgt `track_tags`. Een afgeleide tabel erft de **unie** van de tags van zijn inputs.

| Tag | Betekenis |
|---|---|
| `A` | Eigen bronnen plus goedgekeurde externe bronnen (`experiments/registry/third_party_allowlist.json`). Mag overal in. |
| `B` | Uitzondering van de eigenaar: de sanpier-stack, inclusief de publieke tabellen van die stack (bijvoorbeeld `dmitriigluzdov/*`) en de scorers. |
| `S` | UltraMS-Search-uitzondering. |
| `R` | Alleen onderzoek, nooit in een inzending. |

**Regels bij de finale selectie.**
* Een tabel met `B` of `S` gaat nooit Track A in.
* Van de twee finale inzendingen bevat hoogstens één `B`, en hoogstens één `S`.
* Een tabel met `R` gaat in geen enkele inzending.

**Herhaalbaarheid.**
* Elke eigen dataset heeft een generatornotebook dat zijn bronnen ophaalt via URL plus checksum.
* Er gaan geen ruwe brondatasets naar Kaggle.
* Het manifest bevat inputs, commit en softwareversies.
* Twee machines met dezelfde inputs en code moeten per shard dezelfde sha256 opleveren. Dat is de acceptatietest voor
  "beide machines exact dezelfde dataspecificatie".

## 6. Aansluiting op de inverse peel

De peel is een joinketen per query. Voor de verborgen test draait de hele keten **binnen Kaggle's rerun**, want de
spectra bestaan alleen daar. Offline wordt alleen de kandidaatkant voorbereid. Training gebruikt **dezelfde code** op
gegroepeerde TRAIN/DEV-queries, met labels die er pas na de keten bij worden gejoind.

| Laag | Wat | Tabel | Test: waar | Recall-meting (DEV, gegroepeerd) |
|---|---|---|---|---|
| L0 | adducthypothesen → neutrale massa | T3 | runtime | aandeel queries met het juiste adduct in de hypothesen |
| L1 | massavenster: searchsorted op `structure_index.exact_mass` | T1 → T4 | runtime, op een vooraf gesorteerde index | recall@ppm (5/10/15), per kanaal |
| L2 | formule-/elementfilter (optioneel, met fallbackpad) | T4 | runtime | verlies aan juiste kandidaten |
| L3 | samenvallen per `metric_key`; kies `export_smiles` | T4 | runtime | moet exact 0 verlies geven (controle) |
| L4 | kandidaatfeatures joinen (F2–F4 en de **vooraf berekende structuurembeddings**) | T1-sidecars → T4 | runtime-join, offline berekend | n.v.t. |
| L5 | query-kant scoren: spectrumtoren, F5/F6, bibliotheekmatch | T2 → T4 | runtime | recall@K na scoring (K = 25/100/1000) |
| L6 | dure evidence (voorwaartse spectra, fragmentverklaring), alleen voor de top-K | T6 → T4 | zie hieronder | ΔMRR binnen de top-K |
| L7 | export: top-25 unieke `metric_key` → SMILES-lijst; `well_formed` | T6 `rankings` | runtime | n.v.t. |

**Wat dit beslist.**
1. **Offline per test-ID afpellen kan niet.** De precursor-m/z van de verborgen test zijn vóór de rerun onbekend. "Vele
   bestanden genereren" betekent dus kandidaatkant-tabellen voor de **hele** massarelevante index (T1 plus sidecars). Het
   betekent niet: per competitie-ID.
2. **L4 is de goedkope hefboom.** De scorer is een two-tower-model:
   `score = emb(fp) · z / T + w · (fp · p) / bits`.
   * `emb(fp)` hangt alleen van de structuur af. Die kan dus offline voor de hele index worden berekend.
   * Tijdens de rerun hoeven dan alleen de spectrumtoren en een dotproduct per venster te draaien.
   * Precies dat maakt TB-retrieval mogelijk: ons model scoort het PubChem-venster van de stack. Het hangt af van de
     cut-off van de deploy-scorer (8 december 06:00 UTC) en van de fingerprintpariteit.
3. **L6 voor de test kan alleen als de voorspellingen al voor de hele index bestaan.** Er is geen per-ID-unie. Dat
   betekent 5–10 miljoen structuren × condities: Codex' scenario's komen uit op 10–125 uur op vier Ada-kaarten. Dat kan
   pas na de Ada-benchmark (#120), en is vóór de freeze niet realistisch.
4. **Het "best-fit"-model** traint op T4 (DEV/TRAIN) plus T5. Het traint nooit op de best passende kandidaat van een
   test-ID als waarheid. De acceptatiemaat is de recall-tabel per laag hierboven, plus MRR op gegroepeerde DEV. G1 blijft
   gelden: een DEV-verschil is geen LB-voorspelling.

## 7. Wat vóór de freeze (11-12) past, en wat daarna komt

**Vóór de freeze**
1. **Sleutelaudit** van de joins die nu al draaien: `pool_popularity`, `natural_products`, de `inchikey14` van train, en de
   eigen priors. Elke tabel krijgt een `key_level`; open punten staan in §8.
2. **`structure_index` voor het PubChem-venster van de stack**, met `metric_key` en vooraf berekende structuurembeddings.
   Dit valt onder TB-retrieval en heeft een eigen PREREG-addendum nodig vóór de build.
3. **Een recall-tabel L1–L3** op gegroepeerde DEV voor de bestaande pools.

**Na de freeze of optioneel**
* Voorwaartse spectra op schaal, pas na de Ada-benchmark.
* Conformeren en 3D.
* Protomeren en isotopologen als aparte entiteiten.
* Fragment-structuurkoppelingen en substructuur-atoomindices.
* Isomeerpaartabellen. Afgeleide views volstaan tot er een meting is die meer vraagt.

## 8. Open punten

| Punt | Status |
|---|---|
| DocPrior-sleutelhitrate (`pool_popularity.inchikey14` tegen een `metric_key`-lookup): registratieregel "≥ 2 procentpunt → fix" in `PREREG_TRACKB.md` | **Gepauzeerd** op verzoek van de eigenaar. De tabellen staan op node2 onder `tb_keyjoin_20261207/in/`; het meetscript is klaar, maar is niet gedraaid. |
| Fingerprintpariteit: kit `features.structure()` tegen RDKit 2026.03.3, op dezelfde SMILES-vorm | Open; nodig voor L4 en TB-retrieval |
| DreaMS: bron, gewichten, trainingsdata, registry-entry | Open; F6 pas na review |
| `natural_products`: is `ik14` het std-niveau en `scorer_key` het metric-niveau? | Waarschijnlijk, maar niet gemeten |
| Afstemming van kolomnamen met `factory.py` en de factory-PR #121 | Review door Codex gevraagd |
