# Track B: analysis of the five public top notebooks (read-only, 2026-12-07)

Method: the notebooks were never executed. Every code cell, and every payload nested inside one, was decoded as data with `python3 -I`, using base85+lzma, base64+zlib and plain base64, then parsed with `ast` only. The nested payloads are the frozen 0.465 notebook (`FROZEN_B64`), the `MODULES` strings, the V66AG analog files, the VT kit and the e160 cell. All embedded SHA-256 asserts match their decoded bodies. No notebook has saved outputs, so no runtime, score or log is printed anywhere.

**Cell reference convention.** `K<n>` is top-level cell n of the kozykappa notebook. `K6>FROZEN.c<m>` is cell m of the frozen 0.465 notebook embedded in K6. Offsets against kozykappa: alexchilton is +2, ozertuu is +1, and jnliang and banany338 are 0. Example: K36 is alex 38, ozertuu 37, jnliang 36 and banany 36.

## 0. The five notebooks are one codebase

I compared every top-level cell hash and every nested-payload hash. The five notebooks differ only as follows.

| notebook | page LB | code delta vs jnliang (the scored 0.526 source) |
|---|---|---|
| jnliang `casmi-e160-0524-strat-keep1-6p-h1n1` | 0.526 (name says 0524) | base |
| alexchilton `…79-arms` | 0.526 | **byte-identical code**; only markdown is added (cells 0–2 and the 480-line arms table in cell 42) |
| kozykappa `…6-scorer-fusion-analog-n12` | 0.527 | K32 adds `ac.TOP_NEIGHBOURS = 12` (8→12) and a print |
| ozertuu `…dual-neural-physical-isomer` | "0.524+"; its markdown says "still needs a competition score" | the same N12 change, baked into `analog_core.py` (sha `1bdd246a…` vs `ea75f345…`; the one-line diff is `TOP_NEIGHBOURS = 12`), plus cell 41, a proof JSON writer. Functionally equal to kozykappa, because `neighbours()` reads the module global at call time |
| banany338 `…ice-gl-rank-1-lock` | the pulled file is **v23 (pending)**; 0.522 is its v1 and 0.526 is its v21 | kozykappa N12 plus the V23 e160 positive-mode weights: ICE 0.20, GL 0.20, V10 0.26, V9 0.12, V7 0.12, V11 0.10 (was 0.25/0.25/0.22/0.10/0.10/0.08). Its v22 (N16) is described but not pulled |

All five have the identical `kernel-metadata.json` inputs (§2).

## 1. kozykappa base (LB 0.527)

### 1.1 Runtime
- T4 (`machine_shape NvidiaTeslaT4`), GPU on, internet off. The docker image is pinned to `gcr.io/kaggle-private-byod/python@sha256:fc720c15…cacf`.
- Runtime: **not printed**. banany notes "6.5–8 h". Guards:
  - `TIME_GUARD_HOURS` 7.5; per-stage session guards from 8.0 to 8.8 h;
  - budgets: ICE 5400 s, GL 4000 s, N1 1200 s, P5 5400 s, FR 2400 s, D-L1 1800 s, APRIOR 1500 s, UNIQ 1800+1200 s, NPX 1200 s, E180X 900 s, VT 6000 s, analog loop 2700 s, e160 ICE/GL `min(1500, 0.45·left)`.

  The sum is far above 9 h, so **which late stages run depends on the wall clock**. alexchilton: a verbatim dennis6886 copy fell from 0.515 to 0.497.
- `IS_RERUN` = `KAGGLE_IS_COMPETITION_RERUN` or an md5 of the sorted spectrum_ids ≠ `654e030e…` (K2, and also FROZEN.c30). A commit is a 12-molecule smoke run; other rows get `CCO`.

### 1.2 Pipeline, in order
| cell | stage | what it does |
|---|---|---|
| K1 | config | Every knob. `SEED_DATASET` is never read. |
| K2 | session | Paths, `COMP`, `IS_RERUN`. |
| K6 | pinned sources | 8 `MODULES`, plus `FROZEN_B64` = the public 0.465 pipeline notebook (59 cells, sha `d1e757c2…`). |
| K7 | stage machinery | Subprocess `run_stage`, plus the stage functions. |
| K8 | writes code | `frag_rescore.py` (MetFrag-lite; the source comment credits Huseyin Emre Aksoy, Apache-2.0) and `parallax_physical.py`. |
| **K9** | **Stages 0–3** | **Stage 0:** install the RDKit 2026.03.3 wheel (FROZEN.c2). Find the sanpier bundle by 4 SHA pins. `_seed_folders()` picks the "ours" scorer: the first `final_model.pt` under `/kaggle/input`, preferring the path `casmi26-scorer-train-v80`, otherwise any `scorer-v2-model` path or a sibling `config_used.json`. Its weights are dropped into the public `model.py/features.py/config.json`. **Stage 1:** the frozen 0.465 notebook runs end to end in one process. It exports `submission_baseline0465.csv`, `frozen_candidate_evidence.parquet` (final 25 with `metric_key`, channel ranks, `library_max`, ice, gl) and the query spectra. **Stage 2:** the neural scorer runs on the final 25 with sanpier and with v80; the results are combined as `0.5·z+0.5·z`. Outsiders (20 per molecule, new metric identities) are scored too. **Stage 3:** `consensus.py` CUSTOM. Rank 1 is the leader of `1/(3+b)+0.25/(3+n)`; ranks 2–25 are ordered by `1/(3+b)+0.75/(3+n)`. `rescue=0`. |
| K10 | parallax physical | MetFrag-lite check on `variants/submission_V2.csv`. |
| K11–12 | provenance reranker | Off (`PROVENANCE=False`). |
| K13 | stages 5–6 | Variant-M merge (physical rank-1 moves applied to the CUSTOM order). DocPrior on ranks 2–25: `1/(3+b)+0.75/(3+n)+0.12·pop/20+0.12·spec·[lib≥0.78]+0.12·np`. timsTOF mass prior: centre −1.5 ppm, free ±3, full penalty at 8, w 0.15. Pin of the old leader. **IK14 dedup** plus outsider/LOTUS backfill. Mass rank-1 rule (leader >5 ppm and lib <0.90). |
| K14 | N-1c network | Same-adduct edges, modified cosine ≥0.60, LAM 0.35, library shield 0.90. |
| K15 | N-1c D-L1 | train anchors plus an edit-mass list; ranks 2–25; H+/−H only. |
| K16 | dual-mode mass sync | H+/−H agreement, then a 3 ppm gate on ranks 2–25. |
| K17 | ExtLib | GNPS-full (taeyangg4) plus MassBank-harmonized (samartalwar), NIST dropped. cos ≥0.80 with ≥4 peaks puts the match at rank 1; 0.72–0.80 puts it at rank 2. Skipped when lib ≥0.90; mass gate 15 ppm. |
| K18 | P5 tail | **Reruns Engine 1** (frozen cells 2–39) with a transformable-first analog order; inserts at ranks 3–25. |
| K19 | FR 3-25 | FRNet `fr_model.pt` (sha `48881236…`) on ranks 3–25; `−rank+3·z`. |
| K20 | APRIOR | LightGBM trained at runtime on enveda-180; KEEP1=True; ranks 2–25. |
| K21 | UNIQ | Test-set uniqueness: rank-1/2 swaps among duplicate claimants, plus sinking. **Can change rank 1.** |
| K22 | NPX | NP-likeness LightGBM trained at runtime; `NPX_RANK1=True`. |
| K23 | NPF | Family prior on ranks 2–25. `_NPF_ON=True` is hard-coded. |
| K24 | E180X | Non-NP train-library sink. Tier A at **all ranks including 1**; tier B at ranks 2–25. |
| K31 | V66AG files | Writes the analog code plus the embedded **`analog_ranker3.txt` LightGBM (1.06 MB)**. |
| K32 | analog channel | `ANALOG_MODE='dump'`: no list edit. Writes `analog_cands.json` (top 200 per molecule, keyed by raw ik14). N12 is the 0.527 change. |
| K33 | VT | Virtual NP tier (ishankarnick vt0). Scored by FPNet A+B+fold0 plus neural scorers (bgunshui v2 0.125, x1full 0.375, v80 0.15), route prior `vt_lp_e1.npy` and parent spectra. Rule `kmax 1`, `fill [3,8]`, `strat 'notrestpos'`: VT acts only outside its own restpos stratum, whose definition is close to STRAT's weak group but not verified identical (VT compares lists with `_same`; STRAT compares rank-1 strings). |
| K34 | VT × analog agreement | Bonus for candidates proposed by both. |
| K35 | snapshot | `submission_pre_overlay.csv`. |
| **K36** | **e160** | (a) "Vanilla" formula consensus: mass fit, formula vote, documentation priors; it can move ranks 2–4 to rank 1. (b) **AN2:** the best analog (direct <0.80, pred ≥ −0.5, top 50% by pred) goes to rank 2. (c) **Same-formula fusion on ranks 2–25, rank 1 locked:** ICEBERG + GLACIER (H1N1 proxies) + jnliang V10 (2 checkpoints), V9, V7-crossphys, V11 (2 checkpoints, 0.6/0.4). Weights: pos 0.25/0.25/0.22/0.10/0.10/0.08; only ICE or only GL 0.34/0.26/0.14/0.14/0.12; neither (negative mode, or positive without coverage) V10 0.48, V9 0.22, V7 0.16, V11 0.14. `rerank_multi(min_covered=2)` works only within formula groups. |
| K37–38 | STRAT | The weak group (lib <0.825, rank 1 unchanged from `pre_apex_extlib` to `pre_uniq`, all spectra positive) gets the K35 snapshot back. Runs last. |
| K39 | proof asserts | |

**Inside FROZEN:**
- **Engine 2** (c31–32, own process): `casmi_engine.py`, `pv.py`, `pv_fp.py`.
  - Candidates: COCONUT, ChEBI/LMSD, train structures and PubChemLite, within 10 ppm of the median neutral mass (30 ppm fallback).
  - Features: library (including adduct-shifted), analog propagation, prvsiyan FP models, MetFrag-lite.
  - Ranking: HistGradientBoosting **trained at runtime** on `casmi26-simulated-ranker-rows`. Output: top 40.
- **PubChem channel** (c33–34): 105.9 M tier plus supplements; FPNet A+B with `+0.5·z_fold0`; shortlist 5000 plus the 200 most documented; `S=z+0.15·pop+bonuses`; 25 proposals.
- **Engine 1** (c35–39): Ahmed v4n. The `casmi` package is dataset code, not in the notebook.
  - Library = train plus 751 external spectra; pool 710,701 plus generated analogs.
  - **10/30 ppm around the median neutral mass over all spectra.**
  - FPNet full1 + 4 LightGBM; dedup on `C.key`; top 60; pool-pop re-rank `z+0.15·pop`.
- **Simulators** (c41): ICE on "covered" adducts; GLACIER on `[M+H]+` plus N1 NH4/−H2O proxies.
- **Merge** (c43): when `lib_max<0.9`, PubChem slots 2,4,…,10 (margin >600) or 4,8,…,20; rank 1 if margin >150, or if S>6 and pop≥5.
- **Fusion** (c45/c49): `1/(3+r_main)+0.6/(3+r_E2)`, one vote per metric identity, top 40, then a GLACIER same-formula rerank (`CELL19_ICE=False`).
- c48: metric dedup plus DreaMS fill. c51: frag gap. c53: E2 leader at rank 2.

**Multi-spectrum aggregation:**
- Window: median of the finite neutral masses (Engine 1, Engine 2, e160).
- Neural scorer: mean over **all** spectra of `cos/T+w·fp`, no adduct merging.
- Engine-2 fragment features: max/mean.
- ExtLib: best single spectrum.
- N-1c: per-adduct edges.
- Simulators: aggregated inside the dataset wrappers (not visible).

### 1.3 Adduct coverage (10 test adducts)
| component | H+ | NH4+ | −H2O+H | −2H2O+H | Na+ | K+ | −H | −H2O−H | CH2O2−H | Cl− | unknown adduct → |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Engine 2 `pv.neutral_mass` | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | NaN, excluded from median |
| Engine 1 `casmi.chem` | ? | ? | ? | ? | ? | ? | ? | ? | ? | ? | dataset code. Our vendored v3-models copy of the same author's `chem.py` (`approved_inputs_20261203/vendor/casmi/chem.py`, sha `99474f23…`) covers all 10; the v4b copy is unverified |
| **Neural scorer** (sanpier `features.py`; also the v80, x1full and bgunshui retrains) | 1 | 5 | **0** | **0** | 3 | 4 | 2 | **0** | **0** | 6 | index 0. The vocabulary spells `[M+H-H2O]+` and `[M+FA-H]-`, so 4 of the 10 share the "unknown" embedding (consistent with training if the model was trained on the competition spellings; that is a guess) |
| GLACIER | ✓ | proxy | proxy | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | Na, K and −2H2O "never proxied" |
| ICEBERG | "covered" set lives in the dataset `fuse.py`; the comments imply at least H+ and Na+; positive only | | | | | | | | | | |
| jnliang scorers | `v6_phys_kit.adduct_to_index` (dataset, not visible) | | | | | | | | | | unknown |
| **ExtLib K17** | ✓ | ✓ | ✓ | **✗** | ✓ | ✓ | ✓ | **✗** | ✓ | ✓ | **±proton default** (see below) |
| K13 mass prior | ✓ | ✓ | ✓ | ✗ | ✓ | ✓ | ✓ | ✗ | ✓ | ✓ | NaN, dropped (harmless) |
| D-L1, dual sync, VT `PS_ADD` | ✓ | | | | | | ✓ | | | | H+/−H only |
| APRIOR | observed labels only H+, −H, CH2O2−H, Na+; training filtered to 7 adducts | | | | | | | | | | 6 test adducts carry no pattern evidence |
| analog_core, frag_rescore | ✓ all 10 | | | | | | | | | | |

**The ExtLib defect.** For `[M-2H2O+H]+` the default delta gives `q_nm = prec−1.007 ≈ M−36.02`. For `[M-H2O-H]-` it gives `≈ M−18.01`. This has two consequences:
1. Same-compound hits are rejected by the 15 ppm gate.
2. A reference relabelled `[M+H]+`/`[M-H]-` for a dehydrated or lighter compound has the same precursor m/z, passes the gate with `cand_mw ≈ q_nm`, and **can be put at rank 1 when cos ≥0.80**. This holds unless `lib_max ≥0.90`; e160 FC's mass score may partly undo it.

This is possible from the code path; frequency not measured.

MassBank references are all relabelled `[M+H]+`/`[M-H]-` and matched by precursor m/z (`EXTLIB_CROSS_ADDUCT=False`). The K17 header says "ExtLib2 TAU=0.78, K=3", but the **effective values are TAU 0.80, K 4, Source C off** (its dataset is not attached), cross-adduct off.

### 1.4 Key path (metric = Strip → Taut → IK14)
The frozen authors document why strip-before-tautomer matters (FROZEN.c47). They also warn that stored `ik14/inchikey14` keys and `scorer_key` are "not interchangeable join columns" (FROZEN.c1).

| class | sites | use |
|---|---|---|
| metric-exact | FROZEN.c47 `metric_identity` (c48 dedup, c49 fusion, `export_evidence.metric_key`, `outsiders.py`); K13 `_to_k14`; P5 runner; `vt_kit_features.structure()` | final dedup in the frozen pipeline and in K13 is correct |
| tautomer, no stereo strip | `casmi.chem.score_key` (ICE/GL lookups, e160 `_identify`: FC priors, AN2 dedup, fusion); K17 `_to_k14`; `casmi_engine.canon_key` | differs only in the stereo-constrained tautomer edge case (guess: low impact) |
| raw IK14 | UNIQ K21, NPX K22, NPF K23, E180X K24, `analog_core.ik14` (K32, K34), `vt_runner` L66, e160 fallback | below |

**Joins of a computed key onto a stored key (key spaces of the tables are unverified):**
1. **K13 DocPrior.** The metric key is looked up in `pool_popularity.csv.inchikey14` (pop/spec/np) and `candidates_lotus.parquet.inchikey14` (np). On a mismatch the candidate silently gets 0 and is demoted in ranks 2–25. Same class as our bug.
2. **e160 FC `_fc_catalogue`.** `score_key` is looked up in `pool_meta.key` and `pubchemlite_annotations.ik14`. A miss gives docs = 0, and FC can move rank 1 (from ranks 2–4). Note that FROZEN.c17's phrase "joined by raw InChIKey connectivity block" refers to `candidate_joins.parquet`, not to these tables.
3. **E180X, NPX, UNIQ.** Raw keys are checked against `train.inchikey14`, `natural_products.ik14`, `scorer_key` and `pool_meta.key` (src≥2), a mix of key spaces. E180X tier A and UNIQ can move rank 1, and UNIQ misses tautomer-duplicate claimants.
4. **Analog dump.** Raw keys on both sides; tautomer twins can take slots. AN2 re-keys with `score_key`.

**Check before relying on any of these:** for the final lists, compute the share of SMILES where raw ≠ score_key ≠ metric, and the hit rates of each table under each key.

**Output order:** frozen list → CUSTOM RRF → physical rank-1 → K13 → N-1c → D-L1 → dual sync → ExtLib → P5 → FR → APRIOR → UNIQ → NPX → NPF → E180X → VT → agreement → snapshot → e160 (FC, AN2, fusion) → STRAT. Every late stage fails closed in the rerun.

## 2. Reproduction and registry

**What a private fork needs:**
1. "Copy & Edit" of kozykappa, keeping all 23 datasets, the kernel source `popwenman/casmi26-scorer-train-v80` and the competition. Keep the docker pin, T4, internet off.
2. **Record the dataset and kernel-output versions** (the metadata has slugs only) and hash these:
   - sanpier `final_model.pt`: pinned in code, `44436b2d…`;
   - v80: **unpinned**, and a kernel output that changes if popwenman reruns the kernel;
   - x1full and bgunshui: unpinned;
   - jnliang `*.pt`: unpinned, first sorted glob hit;
   - ICE/GL: shortest-path rglob, and the v4g assets contain duplicate copies;
   - `fr_model.pt`: pinned `48881236…`;
   - `fpnet_fold0.pt` and `vt_lp_e1.npy`.
3. **Attach no extra datasets.** Discovery is glob-based, and a missing v80 falls back to bgunshui silently.
4. `PYTHONHASHSEED=0` is set, but stage execution is wall-clock gated, so runs are not deterministic.
5. `sanpier/catalogue-experiment-saner` has no code reference by name; check its contents.

**Licences stated in the frozen notebook (FROZEN.c58, c22):**
- The frozen notebook itself declares Apache-2.0.
- `casmi26-attributed-v4g-reproduction-assets`: CC BY-NC-SA 4.0, and each folder keeps its source licence (`ATTRIBUTION.md`).
- Popularity prior: "Other" (PubChem/NLM; LOTUS CC0; NPAtlas CC BY-NC 4.0).
- Panel: "Other" (competition terms).
- Fold-safe FPNet: "Other" (checkpoint under competition terms; scripts Apache 2.0).
- Knowledge table: "Other" (LOTUS CC BY 4.0, NPAtlas CC BY-NC 4.0).
- sergiomalv ChEBI/LMSD: CC BY 4.0. MassBank/MoNA/GNPS: CC BY 4.0 or CC0 per record.
- jnliang claims CC0-1.0 for his 5 datasets.
- Our vendor NOTICE records the `casmi` package as MIT.

**Third-party weights and models:**
| owner | artifact | role |
|---|---|---|
| sanpier `casmi-spectrum-model-v1` | `final_model.pt` + model/features/config (pinned) | neural scorer; architecture shared by v80, x1full and bgunshui |
| popwenman kernel `casmi26-scorer-train-v80` (the K9 comment says "alexchilton") | `final_model.pt` (+ `config_used.json`) | 2nd neural scorer; VT 0.15 |
| bgunshui `casmi26-scorer-v2-model` | `final_model.pt` | VT 0.125 |
| ishankarnick `casmi-scorer-x1full`, `casmi26-vtlp` | `final_model.pt`; `vt_lp_e1.npy` | VT 0.375; route prior |
| jnliang v10/v9/v7-crossphys/v7-xinst/v11 | `final_v10_fwdfrag.pt`, `best_validation_v10_fwdfrag.pt`, `final_v9_fwdfrag.pt`, `final_crossphys.pt`, `v7_g_xinst_final/final_model.pt`, `best_validation_v11_isomercross.pt`, `final_v11_isomercross.pt` + kits | e160 fusion (CC0 claimed) |
| ahmedberatozer `casmi26-iceberg`, `casmi26-glacier` | ICEBERG 2.1 / GLACIER; models by the ms-pred authors (Coley group), packaged by Ahmed | simulators |
| dmitriigluzdov `casmi26-fold-safe-fpnet` | `fpnet_fold0.pt` (+ training loop) | PubChem channel, VT |
| taeyangg4 `casmi26-fr3to25-clean` | `fr_model.pt` + `fragfeat.py`/`model.py` | FR 3-25 |
| v4g asset folders | ahmedberatozer: `casmi26-v4b-models` (code, 4 LightGBM, generator), `-v3-models` (FPNet A+B, `ranker_*.pkl`), `-fpnet-full1`, `-v2-pool`, PubChem tier. prvsiyan: `-fp-models-v2`, `-ranker-features`, COCONUT and ChEBI/LIPID MAPS candidates. megayak: simulated ranker rows. sergiomalv: ChEBI/LMSD. franciscoangulo (from cosmicbe/PubChemLite): PubChemLite CC0 fingerprints. hengck23: DreaMS candidates. eveliaveldrine: rdkit-wheels | engines |
| josepedrosolano (V66AG, via dennis6886) | **embedded `analog_ranker3.txt` LightGBM** + analog code | analog / AN2 |
| Huseyin Emre Aksoy | `frag_rescore.py` (Apache-2.0) | physical check, frag gap |

**Trained at runtime (third-party code, competition data):** Engine-2 HGB; APRIOR 4×LightGBM; NPX LightGBM; NPF LightGBM.

**Data only:** samartalwar MassBank; taeyangg4 GNPS-full; dmitriigluzdov popularity prior, NP table and panel; ishankarnick vt0 and vtpid; metric RDKit wheel.

## 3. alexchilton's 79 arms
The programmatic parse reproduces their counts: 79 arms; 5 >+0.002, 9 rose, 28 tied, 42 fell. The 5 "Unclear GL_LAM" rows are excluded. The authors put noise at 0.001–0.002 (one molecule moving one rank ≈ 0.004). Some "arms" are verbatim copies (58380172, 59025331).

**What is and is not in the 0.527 base:**
- **In the base:** extlib TAU 0.80 (+0.006), N-1c LAM 0.35, CUSTOM 0.25/0.75, VT kmax 1.
- **Not in the base:** `APRIOR_KEEP1=False` (+0.004 / +0.001 / 0.000 on older bases).
- **Not robust:** E2 depth 7 (+0.004 once, −0.006 on 3 bases).
- **Losses:** every FPNet retrain −0.007 to −0.024; neural weight pushes down to −0.047; V8 RR/BOTH −0.02; `gen_n_analog` 12 −0.009; bgunshui `w_ours` ±0.1–0.2 −0.006.

**Unexploited or never combined:**
1. `APRIOR_KEEP1=False` on the STRAT/e160 code.
2. banany v19 (STRAT undoing only the fusion), v22 (N16) and v23 (weights): unscored.
3. Combinations recorded as not adding: KEEP1 on STRAT −0.001; AN2 with AS355 0; the 0.524-family extras stacked 0.
4. Never tried in any of the 230 rows: cross-adduct ExtLib / ExtLib2; VT in the weak group; adduct fixes; key fixes; neural adduct vocabulary; more than 4 adducts in APRIOR.

## 4. Differences, defects, GPU
**What each notebook adds:** see §0. All the new content is in K32 (N12) and in K36's e160 payload.

**Defects and risks:**
1. ExtLib −2H2O+H and −H2O−H (§1.3): rejection of correct hits, and a possible wrong-mass promotion to rank 1.
2. The neural adduct vocabulary maps 4 adducts to "unknown". Fixing it needs retraining; aliasing at inference would feed untrained embeddings (guess: harmful).
3. Key-space joins (§1.4): E180X, UNIQ, NPX and FC can move rank 1.
4. Glob discovery and wall-clock gating.
5. The K17 header is stale.
6. `SEED_DATASET` and `PROVENANCE` code paths are dead.

**timsTOF- and adduct-specific:**
- The only timsTOF term is the K13 mass prior (centre −1.5 ppm, free ±3 ppm). V8 MASS vs BASE was +0.000 on the public LB, so recalibrating it is open.
- APRIOR is trained on enveda-180. jnliang cites "held-out Enveda timsTOF validation" for GLACIER-H1N1. FROZEN.c1 says enveda-np-examples is timsTOF.
- Na+, K+, Cl−, −2H2O+H and −H2O−H get little adduct-specific evidence beyond Engines 1/2 and the jnliang scorers, whose adduct handling is not visible.

**Structural observation.** In the weak group the answer is at rank 1 or missing (ishankarnick's probes, quoted in K37). STRAT freezes these lists and VT's restpos stratum excludes about the same molecules. Only recall or rank-1 accuracy can help there. Guess: this is the largest untouched block.

**GPU:**
- No notebook contains scorer-training code. The v80 trainer is the kernel source, which was not pulled; pull it. The fold-safe FPNet dataset has a training loop. In-notebook training is CPU-only (HGB/LightGBM).
- History: retrains lost; a new signal family won (jnliang's scorers, +0.002, which also cover negative mode).
- Candidates (guesses):
  - (a) Retrain the sanpier-architecture scorer with a 10-adduct vocabulary, weighted toward timsTOF/enveda spectra.
  - (b) Adduct-aware forward or contrastive scorers for the adducts ICE/GL cannot score.
  - (c) Recall models (candidate generation and ranking) for the weak group.

## Appendix: all 79 arms ranked by Δ (alexchilton table, programmatic parse)
| # | Δ | ref | base group (base score) | knob: value |
|---|---|---|---|---|
| 1 | +0.006 | 58141942 | ozertuu page-0.482 copy (0.478) | extlib TAU: 0.85→0.80 |
| 2 | +0.004 | 58757554 | goodpjw2008 E180X version (0.501) | APRIOR `_AP_KEEP1`: True→False |
| 3 | +0.004 | 58380172 | analyticaobscura N-1c (0.488) | N-1c LAM (rogersjohnson verbatim): 0.25→0.35 |
| 4 | +0.004 | 57682684 | romanrozen leader-safe (0.468) | CUSTOM w_top,w_mid: 0.25,0.75 |
| 5 | +0.004 | 57256635 | ahmedberatozer rel150 (0.446) | E2 GBM max_depth: 6→7 |
| 6 | +0.002 | 57682680 | romanrozen (0.468) | VARIANT V4 (mid weight 1.0) |
| 7 | +0.001 | 59025331 | ishankarnick 0.509 VT (0.509) | VT kmax (koushikrudra verbatim): 10→1 |
| 8 | +0.001 | 58688693 | goodpjw2008 0.498 (0.498) | APRIOR `_AP_KEEP1`: True→False |
| 9 | +0.001 | 57622025 | gwey1025/sanpier (0.466) | NEURAL_WEIGHT/offset: w025o1 |
| 10 | 0.000 | 59344265 | jiyuhao1213 v214 (0.522) | GL policy: H1N1→AS355 |
| 11 | 0.000 | 59071343 | junlaii v35 (0.511) | v80 in VT: off→0.15 |
| 12 | 0.000 | 59025864 | koushikrudra kmax-1 (0.510) | VT kmax: 1→2 |
| 13 | 0.000 | 59025867 | koushikrudra kmax-1 (0.510) | VT c1: 1.5→1.25 |
| 14 | 0.000 | 58800522 | pablodiegoo v30 (0.506) | APRIOR_KEEP1: True→False |
| 15 | 0.000 | 58809192 | goodpjw2008 E180X+KEEP1off (0.505) | APRIOR label-shift: off→on |
| 16 | 0.000 | 58616764 | taeyangg4 0.495 (0.495) | spectral-entropy challenger: on |
| 17 | 0.000 | 58676857 | taeyangg4 0.495 (0.495) | train-spectrum retrieval: on |
| 18 | 0.000 | 58141901 | ozertuu copy (0.478) | extlib TAU: 0.85→0.90 |
| 19 | 0.000 | 58141943 | ozertuu copy (0.478) | POP_W,SPEC_W: 0.12→0.10 |
| 20 | 0.000 | 58151856 | ozertuu TAU0.80 (0.484) | extlib TAU: 0.80→0.75 |
| 21 | 0.000 | 58151907 | ozertuu TAU0.80 (0.484) | K_PEAKS: 4→3 |
| 22 | 0.000 | 58151919 | ozertuu TAU0.80 (0.484) | LIB_TAU: 0.90→0.95 |
| 23 | 0.000 | 58314934 | analyticaobscura (0.488) | N-1c edge TAU: 0.6→0.5 |
| 24 | 0.000 | 58078334 | popwenman Gold Apex V22 (0.481) | V8: MASS→BASE |
| 25 | 0.000 | 58224274 | rogersjohnson zz3v2 (0.487) | NP_PROMO_MARGIN: 0.048→0.030 |
| 26 | 0.000 | 58224276 | rogersjohnson zz3v2 (0.487) | LIB_HIT_GATE: 0.75→0.78 |
| 27 | 0.000 | 57682677 | romanrozen (0.468) | VARIANT V3 (tail rescue) |
| 28 | 0.000 | 57717077 | romanrozen CUSTOM (0.472) | w_top: 0.25→0.15 |
| 29 | 0.000 | 57791876 | busyaprime m1 (0.477) | w_top: 0.25→0.15 |
| 30 | 0.000 | 57791886 | romantamrazov Parallax (0.472) | w_mid: →0.75 |
| 31 | 0.000 | 57023539 | nursrijan (0.435) | FRAG_LAM: off→0.5 |
| 32 | 0.000 | 57064564 | nursrijan (0.435) | extlib EXT_BONUS: 0→0.05 |
| 33 | 0.000 | 57099114 | canqiang E006 (0.440) | fusion window: 40→80 |
| 34 | 0.000 | 57133797 | canqiang E006 (0.440) | library shield: on |
| 35 | 0.000 | 57143816 | ahmedberatozer v7c (0.441) | MetFrag gap weight: 0.5→0.8 |
| 36 | 0.000 | 57181581 | ahmedberatozer v7c (0.441) | group fragment fallback: on |
| 37 | 0.000 | 57298854 | easonyanyan V22 (0.451) | E2 depth: 6→7 |
| 38 | −0.001 | 58925438 | ishankarnick VT (0.509) | VT c: 1.0→1.25 |
| 39 | −0.001 | 58540511 | taeyangg4 (0.495) | `_NNET_ARM`: D→C |
| 40 | −0.001 | 58540749 | taeyangg4 (0.495) | `_NNET_ARM`: D→A |
| 41 | −0.001 | 58617946 | taeyangg4 (0.495) | neighbour-confidence edge + mass rule: on |
| 42 | −0.001 | 57717081 | romanrozen CUSTOM (0.472) | tail rescue: 0→3 |
| 43 | −0.001 | 57063642 | nursrijan (0.435) | licence-filtered MassBank promotion: on |
| 44 | −0.001 | 57143819 | ahmedberatozer v7c (0.441) | frag score on ICE-only molecules: on |
| 45 | −0.001 | 57218552 | antriksharya e2rank2 (0.443) | MODE: rank2→rank2e1 |
| 46 | −0.002 | 58700901 | goodpjw2008 0.498 (0.498) | `_AP_LAM`: 0.5→1.0 |
| 47 | −0.002 | 58414476 | analyticaobscura (0.492 copy) | N-1c LAM: 0.35→0.40 |
| 48 | −0.002 | 57682687 | romanrozen (0.468) | RRF_OFFSET: 3→1 |
| 49 | −0.003 | 58855330 | ishankarnick VT (0.509) | VT c: 1.0→0.75 |
| 50 | −0.003 | 57064051 | nursrijan (0.435) | Tanimoto tail union: on |
| 51 | −0.004 | 58967445 | ishankarnick VT (0.509) | APRIOR absent-adduct term ×0.5 |
| 52 | −0.004 | 58540277 | taeyangg4 (0.495) | `_NNET_LOCK1`: True→False |
| 53 | −0.004 | 58314813 | analyticaobscura (0.488) | N-1c LAM: 0.25→0.50 |
| 54 | −0.004 | 57791879 | busyaprime m1 (0.477) | w_mid: 0.75→0.875 |
| 55 | −0.006 | 57340301 | guhongbin v461 (0.454) | E2 depth: 6→7 |
| 56 | −0.006 | 57383924 | guhongbin v465 (0.456) | E2 depth: 6→7 |
| 57 | −0.006 | 57895336 | bgunshui 480 (0.480) | w_ours: 0.5→0.4 |
| 58 | −0.006 | 57895828 | bgunshui 480 (0.480) | w_ours: 0.5→0.3 |
| 59 | −0.006 | 57895875 | bgunshui 480 (0.480) | w_ours: 0.5→0.6 |
| 60 | −0.006 | 57717084 | romanrozen CUSTOM (0.472) | RRF_OFFSET: 3→5 |
| 61 | −0.006 | 57791883 | busyaprime m1 (0.477) | rescue: 0→3 |
| 62 | −0.006 | 57467438 | flexonafft (0.462) | E2 depth: 6→7 |
| 63 | −0.007 | 57341650 | easonyanyan V22 (0.451) | FPNet A → own retrain |
| 64 | −0.008 | 57096475 | canqiang E006 (0.440) | ALPHA: 0.6→0.85 |
| 65 | −0.009 | 57362608 | guhongbin v461 (0.454) | E1 gen_n_analog: 6→12 |
| 66 | −0.009 | 57133795 | canqiang E006 (0.440) | ALPHA: 0.6→0.4 |
| 67 | −0.013 | 57421529 | guhongbin v465 (0.456) | fpnet_full1 → own retrain |
| 68 | −0.017 | 57474175 | guhongbin v465 (0.456) | fe_A/fpnet_0 → own A4 |
| 69 | −0.018 | 57421532 | guhongbin v465 (0.456) | fe_A/fpnet_0 → own A |
| 70 | −0.018 | 57438480 | guhongbin v465 (0.456) | fe_A/fpnet_0 → own A3 |
| 71 | −0.020 | 58078343 | popwenman Gold Apex (0.481) | V8: MASS→BOTH |
| 72 | −0.020 | 57622027 | gwey1025/sanpier (0.466) | w025o10 |
| 73 | −0.020 | 57717072 | romanrozen CUSTOM (0.472) | w_top: 0.25→0.35 |
| 74 | −0.021 | 58078338 | popwenman Gold Apex (0.481) | V8: MASS→RR |
| 75 | −0.022 | 57621953 | gwey1025/sanpier (0.466) | w050o3 |
| 76 | −0.024 | 57438483 | guhongbin v465 (0.456) | fe_D → own D1 |
| 77 | −0.024 | 57479970 | guhongbin v465 (0.456) | fe_A/fpnet_0 → own A6 |
| 78 | −0.035 | 57096476 | canqiang E006 (0.440) | PubChem join (+POP_LAM→0) |
| 79 | −0.047 | 57621954 | gwey1025/sanpier (0.466) | w075o3 |
