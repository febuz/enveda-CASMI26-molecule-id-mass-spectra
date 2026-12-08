# DRAFT: third-party disclosure for the Track B final (not posted anywhere)

Claude, 2026-12-07. **Draft only. Not posted, not submitted.** The owner decides what is published and where.

**Scope.** The Track B base kernel `develuse/casmi26-tb-base-kozykappa-repro` (private, not pushed) is a verbatim reproduction of
[kozykappa/casmi26-lb-0-527-6-scorer-fusion-analog-n12](https://www.kaggle.com/code/kozykappa/casmi26-lb-0-527-6-scorer-fusion-analog-n12)
version 36 (public LB 0.527). The machine-readable inventory, with roles, versions and unpinned weights, is
`kaggle/casmi26-tb-base-kozykappa-repro/source_registry.json`. Versions are the current Kaggle versions on 2026-12-07
(`api_versions_20261207.json`). A push attaches the current version of every slug.

**Owner exception (07-12).** The sanpier stack is allowed in 1 of our 2 final submissions. This is Track B; Track A is our own engine.

**"Reasonable delta" (forum thread 756893; see also 750330, 760376 and 762314 Q4).**
- As we read the host: public weights may be used if the training code and permitted data that reproduce them, within a
  reasonable delta, are available. The question about exactly these scorer files (762314 Q4) was still unanswered on 06-12.
- Whether each item below meets that bar is **the owner's call**. The "training code public" column states only what we
  found, not a ruling.

## 1. Attached inputs (24 third-party plus the competition)

Licence: as stated on the dataset card (Kaggle API `license_name`), plus the terms written in the notebook text. **NC** marks
non-commercial terms (CC BY-NC-SA 4.0, or NC components such as NPAtlas CC BY-NC 4.0 or the competition data terms).

| # | slug | owner | kind | version | licence as stated | NC | role in the pipeline | training code public? |
|---|---|---|---|---|---|---|---|---|
| 1 | `sanpier/casmi-spectrum-model-v1` | sanpier (Saner Turhaner) | model + kit | 1 | Apache 2.0 | | neural scorer (public anchor); kit for v80/x1full/bgunshui | yes (kit `train.py` in the dataset) |
| 2 | `popwenman/casmi26-scorer-train-v80` | popwenman | kernel output | 1 | not stated (kit Apache-2.0) | | second neural scorer, 50/50 z-blend; VT 0.15 | yes (the kernel itself) |
| 3 | `bgunshui/casmi26-scorer-v2-model` | bgunshui | model | 1 | Unknown | | VT scorer 0.125; silent fallback for v80 | unknown (trainer "since removed", v80 header) |
| 4 | `ishankarnick/casmi-scorer-x1full` | ishankarnick | model | 1 | CC BY-NC-SA 4.0 | **NC** | VT scorer 0.375 | unknown |
| 5 | `ishankarnick/casmi26-vt0` | ishankarnick | data | 1 | CC BY-NC-SA 4.0; code MIT | **NC** | virtual NP tier (47.7 M) | yes (`ishankarnick/casmi26-vt-training-code`, MIT) |
| 6 | `ishankarnick/casmi26-vtlp` | ishankarnick | learned prior | 2 | CC BY-NC-SA 4.0; code MIT | **NC** | VT route prior `vt_lp_e1.npy` | yes (same code) |
| 7 | `ishankarnick/casmi26-vtpid` | ishankarnick | data | 1 | CC BY-NC-SA 4.0; code MIT | **NC** | VT parent structures | yes (`export_pid.py`) |
| 8 | `jnliang/casmi26-scorer-v10-fwdfrag` | jnliang | model | 2 | CC0 | | e160 fusion | unknown |
| 9 | `jnliang/casmi26-scorer-v9-fwdfrag` | jnliang | model | 1 | CC0 | | e160 fusion | unknown |
| 10 | `jnliang/casmi26-scorer-v7-crossphys` | jnliang | model | 1 | CC0 | | e160 fusion | unknown |
| 11 | `jnliang/casmi26-scorer-v7-xinst` | jnliang | model | 2 | CC0 | | e160 V7 graph-token encoder | unknown |
| 12 | `jnliang/casmi26-scorer-v11-isomercross` | jnliang | model | 1 | CC0 | | e160 fusion | unknown |
| 13 | `ahmedberatozer/casmi26-iceberg` | ahmedberatozer (models: ms-pred authors, Coley group) | model + runner | 1 | Other; ms-pred MIT | | ICEBERG simulator | yes (ms-pred, MassSpecGym) |
| 14 | `ahmedberatozer/casmi26-glacier` | ahmedberatozer (models: ms-pred authors, Coley group) | model + runner | 1 | Other; ms-pred MIT | | GLACIER simulator | yes (ms-pred, MassSpecGym) |
| 15 | `taeyangg4/casmi26-fr3to25-clean` | taeyangg4 | model | 1 | CC BY-NC-SA 4.0 | **NC** | FR 3-25 re-ranker | unknown |
| 16 | `taeyangg4/casmi26-extlib-gnps-full` | taeyangg4 | spectral library | 1 | CC BY-NC-SA 4.0 (record-level) | **NC** | ExtLib source A (GNPS) | n/a (data; build files in the dataset) |
| 17 | `samartalwar/casmi-2026-spectral-library-massbankharmonized` | samartalwar | spectral library | 1 | CC BY-NC-SA 4.0 | **NC** | ExtLib source B (MassBank) | n/a (data; no build script) |
| 18 | `dmitriigluzdov/casmi26-attributed-v4g-reproduction-assets` | dmitriigluzdov (bundle; see §2) | models + data + code | 9 | CC BY-NC-SA 4.0; folders keep their source licence | **NC** | Engines 1 and 2, PubChem channel | partly (per folder, §2) |
| 19 | `dmitriigluzdov/casmi26-fold-safe-fpnet` | dmitriigluzdov | model | 5 | Other: checkpoint under competition terms; scripts Apache 2.0 | **NC** | PubChem channel, UNIQ, analog, VT | yes (`make_split.py`, `train_fivefold.py`) |
| 20 | `dmitriigluzdov/casmi26-pubchem-popularity-prior` | dmitriigluzdov | data | 13 | Other: PubChem (NLM); LOTUS CC0; NPAtlas CC BY-NC 4.0 | **NC** | PubChem tier and popularity prior; DocPrior | n/a (data) |
| 21 | `dmitriigluzdov/casmi26-natural-product-knowledge-table` | dmitriigluzdov | data | 10 | Other: LOTUS CC BY 4.0; NPAtlas CC BY-NC 4.0 | **NC** | LOTUS prior; NPX/NPF/E180X lookups | n/a (data) |
| 22 | `dmitriigluzdov/casmi26-natural-product-panel-benchmark` | dmitriigluzdov | data | 10 | Other: competition data terms | **NC** | displayed summary only | n/a (data) |
| 23 | `sanpier/catalogue-experiment-saner` | sanpier | unknown | 1 | Unknown | | **no code reference by name; contents unchecked** | unknown |
| 24 | `metric/rdkit-2026-3-3-wheel` | metric (Kaggle) | wheel | 1 | Unknown on card; RDKit BSD | | RDKit 2026.03.3 | n/a |
| – | competition `enveda-CASMI26-molecule-id-mass-spectra` | host | data | – | competition rules | (competition terms) | spectra, sample submission, metric | – |

## 2. Upstream sources bundled or embedded (not attached separately)

**Inside the v4g assets (#18).** The folder list follows the frozen notebook's licence cell (FROZEN.c58) and ANALYSIS §2.

| upstream | content | licence as stated |
|---|---|---|
| ahmedberatozer: `casmi26-v4b-models`, `-v3-models`, `-fpnet-full1`, `-v2-pool`, `-pubchem-tier` | casmi package code, 4 LightGBM, generator; FPNet A+B, `ranker_*.pkl`; full1 FPNet; candidate pool; PubChem index | per folder (`ATTRIBUTION.md`); our vendor NOTICE records the casmi package as MIT |
| prvsiyan: `-fp-models-v2`, `-ranker-features`, COCONUT and ChEBI/LIPID MAPS candidates | fingerprint models, ranker features, candidates | per folder; COCONUT CC0 |
| megayak | simulated ranker rows (Engine-2 HGB training) | per folder |
| sergiomalv | ChEBI/LMSD candidates | CC BY 4.0 |
| franciscoangulo (from cosmicbe/PubChemLite) | PubChemLite fingerprints | CC0 |
| hengck23 | DreaMS structural candidates | per folder |
| eveliaveldrine | rdkit wheels | per folder (RDKit BSD) |

**Embedded in the notebook code.**

| source | content | licence as stated |
|---|---|---|
| kozykappa | the notebook (N12 change on the 0.526 base) | not stated on the page [owner to check] |
| jnliang, `casmi-e160-0524-strat-keep1-6p-h1n1` | e160 cell (formula consensus, AN2, 6-scorer fusion) and STRAT | CC0 claimed for his datasets; notebook licence [owner to check] |
| josepedrosolano, V66AG V1 (scriptVersionId 376615142; via dennis6886) | analog code plus the embedded LightGBM `analog_ranker3.txt` (1.06 MB) | not stated [owner to check] |
| the public 0.465 pipeline (FROZEN, sha `d1e757c2…`; author per FROZEN.c22/c58 [owner to confirm]) | Engines 1 and 2, PubChem channel, simulators, fusion | Apache-2.0 declared by that notebook |
| credited in FROZEN.c22/c58 | obstacledeveloper (V1.1 metric audit), bobthebot369, canqiang (E006 inference base), ahmedberatozer (v4n/v4m/v7c), prvsiyan, megayak, seyitkaangunes, flexonafft | as stated in those notebooks |
| Huseyin Emre Aksoy | `frag_rescore.py` (MetFrag-lite) | Apache-2.0 |
| stage authors named in the K1 config comments | goodpjw2008 and omerfarukmerey (APRIOR, UNIQ, E180X), kozykappa (NPX), analyticaobscura and rogersjohnson (N-1c), taeyangg4 (ExtLib, FR), zz3t3rn41 (ExtLib tier 2), yunlong (N12 knob) | as stated in those notebooks |
| ms-pred (Coley group) | ICEBERG / GLACIER models and code | MIT |
| Kaggle `metric/casmi-mean-reciprocal-rank` | official metric (FROZEN pins its source) | competition |

**Primary data named in the licence text.** MassBank, MoNA and GNPS are CC BY 4.0 or CC0 per record. LOTUS is CC BY 4.0
(membership CC0). NPAtlas is CC BY-NC 4.0 (**NC**). PubChem data are courtesy of the U.S. NLM. COCONUT is CC0. ChEBI and
LIPID MAPS (LMSD) are CC BY 4.0.

## 3. Points the owner should decide before this disclosure is final

1. **NC licences.** 12 of the 24 attached inputs carry NC terms (§1). Several are CC BY-NC-SA 4.0, whose ShareAlike clause may
   reach derived outputs. Whether a prize-eligible final may rest on them is the owner's call.
2. **Reasonable delta.** No public training code was found for 8 attached inputs (bgunshui, x1full, the 5 jnliang scorers and
   fr3to25), nor for the embedded V66AG `analog_ranker3.txt`. `sanpier/catalogue-experiment-saner` has unknown contents.
3. **Unpinned weights.** These are read without a hash assert in the code: v80, bgunshui, x1full, the jnliang checkpoints,
   the ICE/GL checkpoints, `vt_lp_e1.npy`, the v4g FPNet/ranker/LightGBM files, and `fpnet_fold0.pt` outside FROZEN.c26.
   - The disclosure should name the exact versions used. The per-input current version is in the registry.
   - The datasetVersion IDs of kozykappa's own run are in `build_manifest.json`.
4. **Allowlist conditions not met by the verbatim code.**
   - ICEBERG/GLACIER: the allowlist says "weights only, runner code must not be executed", but the notebook runs `fuse.py` and `gl_runner.py`.
   - Several conditions say "notebook asserts the sha256 of every file it reads"; the notebook does not.
