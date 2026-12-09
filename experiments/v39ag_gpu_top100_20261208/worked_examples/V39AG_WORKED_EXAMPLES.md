# V39ag worked examples: 15 per class and per outcome rubric

Owner request (08-12-2026): *"werk 15 voorbeelden met veel stappen uit per klasse en per rubricatie"*. Builder: Claude. Script: `worked_examples.py` (data), `render_worked_examples.py` (this file). Data: `worked_examples.json`.

## What this shows
* **Out-of-fold.** Every R3 group (R3TRAIN + R3DEV, 1,500 identities, 3,837 groups) is scored by the V39ag fold models that never saw its identity. The folds, the top-100 cut, the `fx.py` expansion, the 211 kept columns, the per-group z ensemble (XGBoost, CatBoost, LightGBM) and the fusion are those of the research run on the node2 A5000 (`spec.json`, notebook sha 4a5ccff7).
* **Reproduction check.** Rebuilt from the saved model files through the submission notebook's loading path, the OOF reads match `report.json` exactly (absolute difference 0.0000 for the incumbent, each ranker, the ensemble and the fused order). The examples therefore show what the submitted models do.
* **Inference only.** Nothing was trained for this report.
* **Panels, not production.** In the panels the incumbent is `baseline` (`_e5` + M1-only BIO5). In the submission the lock and the RRF use `prod`, while the cut uses `baseline`. The visible test cannot show the hidden-test behaviour.

**Rubrics** (fixed before any example was read; "truth" = the labelled candidate):

| | Rubric | Definition |
|---|---|---|
| A | improved | truth inside the top-100 cut; fused rank < incumbent rank |
| B | unchanged | truth inside the cut; fused rank = incumbent rank (incumbent rank 1 is locked, so it always lands here) |
| C | worsened | truth inside the cut; fused rank > incumbent rank |
| D | beyond the top-100 cut | truth in the pool, incumbent rank > 100: the reranker never sees it |
| E | not in the pool | no truth row in the pool: a recall miss upstream of all ranking |

**Selection.** Within each class × rubric: the first 15 groups in `sha256('v39ag-worked|' + qgroup)` order (all of them when fewer exist). Identities and candidates are pseudonymised (`Q…`, `C…`). ★ marks the truth.

**The nine steps of each example**
1. Query and pool: pool rows, `n_cand`, spectra, candidates per channel (catalogue / expansion / PubChem), and the channel the truth uses at test time.
2. Incumbent order (`baseline`): the truth's rank and score, the gap to rank 1, and the top 3.
3. Top-100 cut: rows kept, whether the truth is inside, and the score at the cut.
4. Raw evidence, truth | incumbent rank 1. In brackets: the truth's rank inside the cut, which is 1 + the number of rows with a strictly larger value (ties share the best rank).
5. Expanded features (the 10 strongest kept `fx` columns by shadow gain), truth | rank 1. For a column that is constant or tied within the group, the `rank__` block falls back to the incumbent order (stable sort). So `rank__log_candidate_count` is the incumbent position.
6. Rankers: the per-group z of the truth | rank 1, and the truth's rank under each ranker and under the ensemble.
7. XGBoost drivers: SHAP contributions of the fold's `xgb_fx` model, truth minus rank 1. These are the 6 largest differences in the model margin, with the feature values truth | rank 1.
8. Fusion: rank 1 of the incumbent is locked. Below it comes the ensemble order (w = None, chosen on OOF). The final top 3 is listed with each candidate's incumbent rank.
9. Outcome: the incumbent rank → the fused rank, and the reciprocal rank @25 before → after.

## Overview (all R3 groups, out-of-fold)

| Class | Groups | Rubric | Groups | Share | Mean RR@25 before → after | Σ ΔRR | Δ class MRR |
|---|---|---|---|---|---|---|---|
| class1 | 837 | A improved | 41 | 4.9% | 0.15 → 0.265 | +4.709 | +0.006 |
|  |  | B unchanged | 655 | 78.3% | 0.962 → 0.962 | 0 | 0 |
|  |  | C worsened | 47 | 5.6% | 0.282 → 0.172 | -5.16 | -0.006 |
|  |  | D beyond the top-100 cut | 1 | 0.1% | 0 → 0 | 0 | 0 |
|  |  | E not in the pool | 93 | 11.1% | 0 → 0 | 0 | 0 |
| class2 | 1500 | A improved | 192 | 12.8% | 0.147 → 0.271 | +23.638 | +0.016 |
|  |  | B unchanged | 1040 | 69.3% | 0.872 → 0.872 | 0 | 0 |
|  |  | C worsened | 150 | 10.0% | 0.247 → 0.152 | -14.188 | -0.009 |
|  |  | D beyond the top-100 cut | 7 | 0.5% | 0 → 0 | 0 | 0 |
|  |  | E not in the pool | 111 | 7.4% | 0 → 0 | 0 | 0 |
| class3 | 1500 | A improved | 554 | 36.9% | 0.121 → 0.294 | +95.87 | +0.064 |
|  |  | B unchanged | 538 | 35.9% | 0.782 → 0.782 | 0 | 0 |
|  |  | C worsened | 68 | 4.5% | 0.219 → 0.146 | -4.933 | -0.003 |
|  |  | D beyond the top-100 cut | 48 | 3.2% | 0 → 0 | 0 | 0 |
|  |  | E not in the pool | 292 | 19.5% | 0 → 0 | 0 | 0 |

Weighted OOF MRR@25 (class weights 0.25 / 0.20 / 0.55): incumbent 0.5078 → fused 0.5423 (ensemble without lock 0.5809). Per class, incumbent → fused: class1 0.7757 → 0.7751, class2 0.6483 → 0.6546, class3 0.335 → 0.3957.

**What the overview says**
* **Class 3 carries the gain.** 554 of 1,500 groups improve (36.9%) against 68 that worsen. Net Σ ΔRR is +90.9, i.e. +0.0606 class MRR.
* **Class 2 gains a little.** 192 improve and 150 worsen, net +0.0063.
* **Class 1 is flat** (41 up, 47 down, net -0.0005). Its incumbent rank 1 is already right in most groups, and the lock keeps it.
* **The ceiling is recall, not ranking.** The truth is missing from the pool (E) in 11.1% / 7.4% / 19.5% of class 1 / 2 / 3 groups, and lies beyond the cut (D) in 0.1% / 0.5% / 3.2%. No reranker can reach these groups. For classes 1 and 2 the truth is a catalogue compound, so an E there points at the pool or key path (compare defects D1–D6), not at the model.
* **The class-3 recall misses in the examples have no channel at all.** In 15 of the 15 class-3 E examples, truth_pc_rank is 0 (the truth is outside the PubChem window) and there is no expansion parent. In 2 of them the pool has no PubChem rows at all.

## class1

### class1 · A improved (15 of 41 groups)

#### Qe525e9ef · class1 · A improved · R3TRAIN · fold 3
1. **Query and pool**: 355 pool rows (`n_cand` 540), 1 spectrum; catalogue 59 · expansion 94 · PubChem 202. The truth enters through **catalogue** at test time.
2. **Incumbent order**: truth at rank **10** (score 3.25, gap to rank 1 -2.969). Top 3: Cf0af1a15 (catalogue, 6.218) · C41c4f4b8 (catalogue, 4.902) · Cd64deef6 (catalogue, 4.722).
3. **Top-100 cut**: 100 of 355 rows kept; truth inside: **yes**; score at the cut 1.374.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 3.25 | 6.044 (10) · `_sP` 0.254 | -0.25 (6) · `_sB` -4.081 | 0.485 (15) · `_sS` -4.515 | 0.802 (49) · `_sR4b` 0.174 | 2.869 (21) · `dmax` 0.943 | 0 (1) · `emax` 0.812 | 0 (1) · `top1cnt` 1 | 0 (1) · `n_hit07` 1 | 0 (1) · `fp_mlp` 0.146 | 0.312 (98) · `analog` 0.26 | 0.308 (4) · `pop_e1` 7.281 | 18.147 (36) · `mass_error_ppm` 0.347 | 0.347 (1) · `v2_int12w` 0 | 1 (87) · `cut_match_precision` 0 | 0.062 (72) · `logp` 1.081 | 1.351 (65) · `tpsa` 56.25 | 49.33 (21).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 10 | 1 · `rank__top1cnt` 1 | 2 · `rank__cut_spectrum_count` 10 | 1 · `rank___e5` 10 | 1 · `gapmax___e5` -2.794 | 0 · `gaptop1___e5` -2.794 | 0 · `lag1__coconut` 1 | 0 · `rank___sP` 6 | 7 · `gaptop1___sS` -5.318 | 0 · `rank__n_hit07` 3 | 4.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +1.646 | +4.511 (9) · CatBoost +0.996 | +6.069 (11) · LightGBM +1.799 | +5.045 (5) · ensemble +1.48 | +5.208 (9).
7. **XGBoost drivers** (fold-3 model; margin truth − rank 1 -4.335): -0.49 `rank___sS` (49 | 1) · -0.433 `within__coconut` (0.75 | -0.25) · -0.411 `rank__log_candidate_count` (10 | 1) · -0.369 `gaptop1___e5` (-2.794 | 0) · -0.335 `gapmax___sS` (-5.318 | 0) · -0.293 `gapmax___e5` (-2.794 | 0).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: Cf0af1a15 (catalogue, incumbent rank 1) · C0a01d02b (expansion, incumbent rank 4) · C666f9e54 (catalogue, incumbent rank 6).
9. **Outcome**: rank 10 → **9**; RR@25 0.1 → **0.111**.

#### Q8ff06230 · class1 · A improved · R3TRAIN · fold 4
1. **Query and pool**: 1106 pool rows (`n_cand` 1316), 1 spectrum; catalogue 141 · expansion 741 · PubChem 224. The truth enters through **catalogue** at test time.
2. **Incumbent order**: truth at rank **8** (score 2.609, gap to rank 1 -0.388). Top 3: C582ef57f (catalogue, 2.996) · C750f2394 (catalogue, 2.865) · C168c42db (catalogue, 2.778).
3. **Top-100 cut**: 100 of 1106 rows kept; truth inside: **yes**; score at the cut 1.555.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 2.609 | 2.786 (3) · `_sP` 3.261 | 1.564 (1) · `_sB` -2.993 | -1.802 (38) · `_sS` -2.96 | -2.685 (47) · `_sR4b` 1.269 | 0.892 (8) · `dmax` 0.539 | 0 (2) · `emax` 0.64 | 0 (1) · `top1cnt` 0 | 0 (1) · `n_hit07` 0 | 0 (1) · `fp_mlp` 0.217 | 0.227 (52) · `analog` 0.196 | 0.176 (7) · `pop_e1` 2.485 | 5.024 (58) · `mass_error_ppm` 1.858 | 1.858 (1) · `v2_int12w` 0.662 | 0.677 (55) · `cut_match_precision` 0.188 | 0.25 (86) · `logp` 2.096 | 2.08 (3) · `tpsa` 106.2 | 109.36 (89).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 8 | 1 · `rank__top1cnt` 8 | 1 · `rank__cut_spectrum_count` 8 | 1 · `rank___e5` 3 | 1 · `gapmax___e5` -0.177 | 0 · `gaptop1___e5` -0.177 | 0 · `lag1__coconut` 0 | 0 · `rank___sP` 1 | 8 · `gaptop1___sS` -0.275 | 0 · `rank__n_hit07` 8 | 1.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +2.738 | +2.67 (1) · CatBoost +2.212 | +3.282 (6) · LightGBM +3.193 | +2.192 (1) · ensemble +2.714 | +2.715 (2).
7. **XGBoost drivers** (fold-4 model; margin truth − rank 1 +0.066): +0.882 `rank___sP` (1 | 8) · -0.418 `rank__log_candidate_count` (8 | 1) · -0.357 `rank__top1cnt` (8 | 1) · -0.244 `raw__pop_e1` (2.485 | 5.024) · +0.24 `gapmax___sP` (0 | -1.697) · +0.223 `gapmax___zP` (0 | -0.639).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: C582ef57f (catalogue, incumbent rank 1) · ★C47f1df31 (catalogue, incumbent rank 8) · C79edead7 (expansion, incumbent rank 21).
9. **Outcome**: rank 8 → **2**; RR@25 0.125 → **0.5**.

#### Q824d8893 · class1 · A improved · R3TRAIN · fold 2
1. **Query and pool**: 839 pool rows (`n_cand` 839), 3 spectra; catalogue 53 · expansion 541 · PubChem 245. The truth enters through **catalogue** at test time.
2. **Incumbent order**: truth at rank **5** (score 2.843, gap to rank 1 -0.889). Top 3: C5118d338 (catalogue, 3.732) · Cbb604310 (catalogue, 2.928) · Cf7dfeef5 (catalogue, 2.878).
3. **Top-100 cut**: 100 of 839 rows kept; truth inside: **yes**; score at the cut 1.398.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 2.633 | 3.522 (5) · `_sP` -1.017 | -0.774 (13) · `_sB` -0.584 | -1.632 (9) · `_sS` -2.542 | -3.878 (56) · `_sR4b` 0.872 | 0.911 (12) · `dmax` 0 | 0 (1) · `emax` 0 | 0 (1) · `top1cnt` 0 | 0 (1) · `n_hit07` 0 | 0 (1) · `fp_mlp` 0.311 | 0.313 (79) · `analog` 0.176 | 0.172 (84) · `pop_e1` 4.605 | 11.146 (14) · `mass_error_ppm` 1.298 | 1.298 (1) · `v2_int12w` 0.204 | 0.204 (1) · `cut_match_precision` 0 | 0 (1) · `logp` 0.532 | 0.629 (97) · `tpsa` 277.91 | 266.91 (1).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 5 | 1 · `rank__top1cnt` 5 | 1 · `rank__cut_spectrum_count` 5 | 1 · `rank___e5` 5 | 1 · `gapmax___e5` -0.889 | 0 · `gaptop1___e5` -0.889 | 0 · `lag1__coconut` 0 | 0 · `rank___sP` 13 | 8 · `gaptop1___sS` 1.337 | 0 · `rank__n_hit07` 5 | 1.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +2.422 | +3.238 (4) · CatBoost +2.454 | +3.983 (5) · LightGBM +2.274 | +3.273 (5) · ensemble +2.383 | +3.498 (4).
7. **XGBoost drivers** (fold-2 model; margin truth − rank 1 -1.092): -0.312 `rank__pop_e1` (14 | 1) · -0.216 `rank__log_candidate_count` (5 | 1) · -0.178 `rank__loss_intensity_coverage` (5 | 1) · -0.17 `gaptop1__pop_e1` (-6.541 | 0) · +0.135 `lag1__pop_e1` (1.427 | 0) · +0.127 `gapmax___sS` (-1.26 | -2.596).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: C5118d338 (catalogue, incumbent rank 1) · C8930793c (expansion, incumbent rank 15) · C523c6f0e (expansion, incumbent rank 12).
9. **Outcome**: rank 5 → **4**; RR@25 0.2 → **0.25**.

#### Qba34bbeb · class1 · A improved · R3DEV · fold 0
1. **Query and pool**: 1937 pool rows (`n_cand` 2144), 4 spectra; catalogue 803 · expansion 899 · PubChem 235. The truth enters through **catalogue** at test time.
2. **Incumbent order**: truth at rank **11** (score 3.1, gap to rank 1 -1.387). Top 3: Cbef5538e (catalogue, 4.487) · Cccfcdecf (catalogue, 3.826) · Ce1472c36 (catalogue, 3.769).
3. **Top-100 cut**: 100 of 1937 rows kept; truth inside: **yes**; score at the cut 2.149.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 2.94 | 4.456 (14) · `_sP` -3.985 | -2.664 (96) · `_sB` -3.298 | -1.938 (72) · `_sS` -4.269 | -3.275 (64) · `_sR4b` -1.357 | -0.964 (91) · `dmax` 0 | 0 (1) · `emax` 0 | 0 (1) · `top1cnt` 0 | 0 (1) · `n_hit07` 0 | 0 (1) · `fp_mlp` 0.122 | 0.129 (86) · `analog` 0.101 | 0.102 (65) · `pop_e1` 9.364 | 15.556 (3) · `mass_error_ppm` 0.345 | 0.345 (1) · `v2_int12w` 0 | 0 (1) · `cut_match_precision` 0 | 0 (1) · `logp` 1.058 | 1.027 (79) · `tpsa` 93.06 | 104.06 (37).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 11 | 1 · `rank__top1cnt` 11 | 1 · `rank__cut_spectrum_count` 11 | 1 · `rank___e5` 14 | 1 · `gapmax___e5` -1.516 | 0 · `gaptop1___e5` -1.516 | 0 · `lag1__coconut` 1 | 0 · `rank___sP` 96 | 23 · `gaptop1___sS` -0.994 | 0 · `rank__n_hit07` 11 | 1.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +1.899 | +3.645 (9) · CatBoost +1.02 | +4.774 (12) · LightGBM +1.893 | +3.534 (6) · ensemble +1.604 | +3.984 (9).
7. **XGBoost drivers** (fold-0 model; margin truth − rank 1 -1.591): -0.654 `rank__log_candidate_count` (11 | 1) · -0.243 `rank__top1cnt` (11 | 1) · -0.135 `gaptop1__pop_e1` (-6.192 | 0) · -0.128 `rank___e5` (14 | 1) · -0.108 `rank__cut_spectrum_count` (11 | 1) · -0.108 `gaptop1___e5` (-1.516 | 0).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: Cbef5538e (catalogue, incumbent rank 1) · Ce56d1e2c (PubChem, incumbent rank 10) · Cccfcdecf (catalogue, incumbent rank 2).
9. **Outcome**: rank 11 → **9**; RR@25 0.091 → **0.111**.

#### Q2a6f5262 · class1 · A improved · R3TRAIN · fold 1
1. **Query and pool**: 661 pool rows (`n_cand` 661), 2 spectra; catalogue 172 · expansion 489 · PubChem 0. The truth enters through **catalogue** at test time.
2. **Incumbent order**: truth at rank **5** (score 3.025, gap to rank 1 -0.662). Top 3: Ceab1811d (catalogue, 3.688) · Cca79797b (catalogue, 3.591) · C7958f2e8 (expansion, 3.178).
3. **Top-100 cut**: 100 of 661 rows kept; truth inside: **yes**; score at the cut 1.273.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 3.025 | 3.688 (5) · `_sP` -2.433 | -1.879 (3) · `_sB` -3.063 | -0.652 (15) · `_sS` -3.655 | -2.46 (20) · `_sR4b` -0.973 | 0.376 (61) · `dmax` 0 | 0 (1) · `emax` 0 | 0 (1) · `top1cnt` 0 | 0 (1) · `n_hit07` 0 | 0 (1) · `fp_mlp` 0 | 0 (1) · `analog` 0.062 | 0.076 (93) · `pop_e1` 4.625 | 2.197 (12) · `mass_error_ppm` 8.143 | 1.706 (18) · `v2_int12w` 0 | 0 (1) · `cut_match_precision` 0 | 0 (1) · `logp` 3.627 | -0.884 (47) · `tpsa` 81.37 | 136.63 (84).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 5 | 1 · `rank__top1cnt` 5 | 1 · `rank__cut_spectrum_count` 5 | 1 · `rank___e5` 5 | 1 · `gapmax___e5` -0.662 | 0 · `gaptop1___e5` -0.662 | 0 · `lag1__coconut` 0 | 0 · `rank___sP` 3 | 2 · `gaptop1___sS` -1.195 | 0 · `rank__n_hit07` 5 | 1.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +2.11 | +1.425 (4) · CatBoost +2.691 | +3.31 (5) · LightGBM +1.817 | +1.217 (4) · ensemble +2.206 | +1.984 (2).
7. **XGBoost drivers** (fold-1 model; margin truth − rank 1 +0.817): -0.562 `rank__log_candidate_count` (5 | 1) · +0.367 `raw__pop_e1` (4.625 | 2.197) · +0.153 `within__pop_e1` (1.48 | -0.948) · +0.148 `rank__pop_e1` (12 | 75) · +0.13 `within__rk` (-0.259 | 1.398) · -0.12 `rank__fp_density` (77 | 53).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: Ceab1811d (catalogue, incumbent rank 1) · C7958f2e8 (expansion, incumbent rank 3) · ★Ccff1b7a9 (catalogue, incumbent rank 5).
9. **Outcome**: rank 5 → **3**; RR@25 0.2 → **0.333**.

#### Q0aac9c99 · class1 · A improved · R3TRAIN · fold 1
1. **Query and pool**: 684 pool rows (`n_cand` 930), 1 spectrum; catalogue 164 · expansion 338 · PubChem 182. The truth enters through **catalogue** at test time.
2. **Incumbent order**: truth at rank **60** (score 1.988, gap to rank 1 -1.961). Top 3: Ca6307c66 (catalogue, 3.949) · C6b2d8ff6 (catalogue, 3.736) · C9520038d (catalogue, 3.514).
3. **Top-100 cut**: 100 of 684 rows kept; truth inside: **yes**; score at the cut 1.701.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 1.988 | 3.949 (59) · `_sP` 1.402 | 1.08 (1) · `_sB` -4.643 | -0.994 (54) · `_sS` -6.295 | -1.766 (96) · `_sR4b` -1.115 | 0.846 (77) · `dmax` 0 | 0 (3) · `emax` 0 | 0 (2) · `top1cnt` 0 | 0 (2) · `n_hit07` 0 | 0 (2) · `fp_mlp` 0.192 | 0.26 (51) · `analog` 0.174 | 0.18 (81) · `pop_e1` 3.296 | 7.532 (95) · `mass_error_ppm` 0.443 | 0.443 (1) · `v2_int12w` 0.607 | 0.681 (68) · `cut_match_precision` 0.1 | 0.125 (69) · `logp` 1.13 | 1.712 (91) · `tpsa` 57.53 | 46.53 (1).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 60 | 1 · `rank__top1cnt` 60 | 2 · `rank__cut_spectrum_count` 60 | 1 · `rank___e5` 59 | 1 · `gapmax___e5` -1.961 | 0 · `gaptop1___e5` -1.961 | 0 · `lag1__coconut` 1 | 0 · `rank___sP` 1 | 7 · `gaptop1___sS` -4.529 | 0 · `rank__n_hit07` 60 | 2.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +1.838 | +3.259 (5) · CatBoost +2.066 | +4.483 (5) · LightGBM +1.861 | +3.153 (5) · ensemble +1.922 | +3.632 (5).
7. **XGBoost drivers** (fold-1 model; margin truth − rank 1 -1.68): -1.411 `rank__log_candidate_count` (60 | 1) · +1.292 `rank___sP` (1 | 7) · -0.243 `gaptop1___sS` (-4.529 | 0) · -0.232 `gaptop1__st_v2_precision_z` (-2.174 | 0) · -0.218 `gapmax___sS` (-4.529 | 0) · +0.207 `gapmax___sP` (0 | -0.322).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: Ca6307c66 (catalogue, incumbent rank 1) · C9520038d (catalogue, incumbent rank 3) · C4acf7e89 (catalogue, incumbent rank 19).
9. **Outcome**: rank 60 → **5**; RR@25 0 → **0.2**.

#### Qa6492783 · class1 · A improved · R3DEV · fold 0
1. **Query and pool**: 513 pool rows (`n_cand` 739), 4 spectra; catalogue 89 · expansion 156 · PubChem 268. The truth enters through **catalogue** at test time.
2. **Incumbent order**: truth at rank **9** (score 3.066, gap to rank 1 -0.569). Top 3: Ca8ef9889 (catalogue, 3.635) · C732823e3 (catalogue, 3.469) · Ce9cd42e6 (catalogue, 3.37).
3. **Top-100 cut**: 100 of 513 rows kept; truth inside: **yes**; score at the cut 0.924.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 3.066 | 3.536 (8) · `_sP` -4.496 | -3.89 (48) · `_sB` -6.61 | -7.367 (46) · `_sS` -7.695 | -8.71 (91) · `_sR4b` -1.198 | -1.242 (40) · `dmax` 0 | 0 (1) · `emax` 0 | 0 (1) · `top1cnt` 0 | 0 (1) · `n_hit07` 0 | 0 (1) · `fp_mlp` 0.111 | 0.11 (85) · `analog` 0.066 | 0.068 (59) · `pop_e1` 13.507 | 16.597 (3) · `mass_error_ppm` 7.583 | 7.583 (3) · `v2_int12w` 0 | 0 (5) · `cut_match_precision` 0 | 0 (1) · `logp` 6.081 | 6.549 (25) · `tpsa` 26.3 | 37.3 (76).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 9 | 1 · `rank__top1cnt` 9 | 1 · `rank__cut_spectrum_count` 9 | 1 · `rank___e5` 8 | 1 · `gapmax___e5` -0.47 | 0 · `gaptop1___e5` -0.47 | 0 · `lag1__coconut` 0 | 0 · `rank___sP` 48 | 33 · `gaptop1___sS` 1.015 | 0 · `rank__n_hit07` 9 | 1.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +1.999 | +2.556 (5) · CatBoost +1.781 | +3.364 (9) · LightGBM +1.508 | +2.516 (9) · ensemble +1.763 | +2.812 (7).
7. **XGBoost drivers** (fold-0 model; margin truth − rank 1 -0.624): -0.62 `rank__log_candidate_count` (9 | 1) · -0.233 `rank__top1cnt` (9 | 1) · -0.155 `gaptop1__pop_e1` (-3.091 | 0) · +0.099 `gapmax___e5` (-0.47 | 0) · +0.087 `lag1___zB` (-1.65 | 0) · -0.084 `rank__cut_spectrum_count` (9 | 1).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: Ca8ef9889 (catalogue, incumbent rank 1) · C732823e3 (catalogue, incumbent rank 2) · C309fe8ae (expansion, incumbent rank 32).
9. **Outcome**: rank 9 → **7**; RR@25 0.111 → **0.143**.

#### Q3a05e8dd · class1 · A improved · R3TRAIN · fold 3
1. **Query and pool**: 1381 pool rows (`n_cand` 1600), 2 spectra; catalogue 692 · expansion 554 · PubChem 135. The truth enters through **catalogue** at test time.
2. **Incumbent order**: truth at rank **3** (score 3.296, gap to rank 1 -0.328). Top 3: C3f3ad496 (catalogue, 3.625) · C27fefb91 (catalogue, 3.389) · ★C65795ec7 (catalogue, 3.296).
3. **Top-100 cut**: 100 of 1381 rows kept; truth inside: **yes**; score at the cut 1.775.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 3.132 | 3.552 (4) · `_sP` -2.72 | -2.68 (44) · `_sB` -2.395 | -3.274 (10) · `_sS` -4.057 | -4.866 (15) · `_sR4b` -0.012 | -0.897 (9) · `dmax` 0 | 0 (3) · `emax` 0 | 0 (2) · `top1cnt` 0 | 0 (1) · `n_hit07` 0 | 0 (1) · `fp_mlp` 0.167 | 0.178 (68) · `analog` 0.172 | 0.142 (9) · `pop_e1` 7.264 | 11.954 (8) · `mass_error_ppm` 0.1 | 0.1 (1) · `v2_int12w` 0.012 | 0.025 (37) · `cut_match_precision` 0 | 0 (1) · `logp` 3.5 | 4.316 (58) · `tpsa` 77.76 | 77.76 (2).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 3 | 1 · `rank__top1cnt` 3 | 1 · `rank__cut_spectrum_count` 3 | 1 · `rank___e5` 4 | 1 · `gapmax___e5` -0.42 | 0 · `gaptop1___e5` -0.42 | 0 · `lag1__coconut` 0 | 0 · `rank___sP` 44 | 38 · `gaptop1___sS` 0.809 | 0 · `rank__n_hit07` 3 | 1.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +2.001 | +2.271 (4) · CatBoost +3.124 | +3.438 (2) · LightGBM +2.276 | +2.557 (2) · ensemble +2.467 | +2.755 (2).
7. **XGBoost drivers** (fold-3 model; margin truth − rank 1 -0.349): -0.17 `gaptop1__pop_e1` (-4.69 | 0) · +0.131 `rank___sP` (44 | 38) · +0.118 `raw__fp_mlp_gap` (-0.042 | -0.031) · -0.118 `rank__log_candidate_count` (3 | 1) · -0.08 `gapmax___sR4b` (-0.793 | -1.678) · +0.079 `rank__fp_density` (63 | 88).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: C3f3ad496 (catalogue, incumbent rank 1) · ★C65795ec7 (catalogue, incumbent rank 3) · C487a3441 (catalogue, incumbent rank 5).
9. **Outcome**: rank 3 → **2**; RR@25 0.333 → **0.5**.

#### Q596e7782 · class1 · A improved · R3TRAIN · fold 4
1. **Query and pool**: 1395 pool rows (`n_cand` 1589), 4 spectra; catalogue 325 · expansion 951 · PubChem 119. The truth enters through **catalogue** at test time.
2. **Incumbent order**: truth at rank **4** (score 4.808, gap to rank 1 -0.848). Top 3: C2c73263a (catalogue, 5.656) · C1b62e09b (catalogue, 5.538) · C5e205993 (catalogue, 4.894).
3. **Top-100 cut**: 100 of 1395 rows kept; truth inside: **yes**; score at the cut 1.949.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 4.598 | 5.541 (4) · `_sP` -3.565 | -3.823 (1) · `_sB` -4.681 | -2.218 (34) · `_sS` -4.899 | -2.345 (12) · `_sR4b` -1.687 | -0.276 (71) · `dmax` 0 | 0 (1) · `emax` 0 | 0 (1) · `top1cnt` 0 | 0 (1) · `n_hit07` 0 | 0 (1) · `fp_mlp` 0.189 | 0.285 (55) · `analog` 0.1 | 0.128 (92) · `pop_e1` 11.12 | 10.733 (2) · `mass_error_ppm` 8.339 | 8.339 (1) · `v2_int12w` 0.056 | 0.065 (92) · `cut_match_precision` 0 | 0.01 (95) · `logp` 1.615 | 2.813 (96) · `tpsa` 90.15 | 75.99 (2).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 4 | 1 · `rank__top1cnt` 4 | 1 · `rank__cut_spectrum_count` 4 | 1 · `rank___e5` 4 | 1 · `gapmax___e5` -0.943 | 0 · `gaptop1___e5` -0.943 | 0 · `lag1__coconut` 0 | 0 · `rank___sP` 1 | 2 · `gaptop1___sS` -2.554 | 0 · `rank__n_hit07` 4 | 1.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +3.717 | +3.404 (1) · CatBoost +5.049 | +4.915 (1) · LightGBM +4.481 | +3.772 (1) · ensemble +4.416 | +4.03 (1).
7. **XGBoost drivers** (fold-4 model; margin truth − rank 1 +0.423): -0.491 `gaptop1__hbd` (2 | 0) · +0.426 `rank___sP` (1 | 2) · -0.282 `rank__log_candidate_count` (4 | 1) · -0.187 `rank___sS` (12 | 1) · -0.166 `gapmax___zS` (-1.828 | 0) · +0.16 `gapmax__fp_mlp` (-0.096 | 0).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: C2c73263a (catalogue, incumbent rank 1) · ★C63a4d0da (catalogue, incumbent rank 4) · C1b62e09b (catalogue, incumbent rank 2).
9. **Outcome**: rank 4 → **2**; RR@25 0.25 → **0.5**.

#### Q4da240a2 · class1 · A improved · R3DEV · fold 1
1. **Query and pool**: 676 pool rows (`n_cand` 876), 1 spectrum; catalogue 41 · expansion 366 · PubChem 269. The truth enters through **catalogue** at test time.
2. **Incumbent order**: truth at rank **5** (score 3.556, gap to rank 1 -0.235). Top 3: C3a86abad (catalogue, 3.792) · Cdb109a64 (catalogue, 3.689) · Cda047212 (catalogue, 3.614).
3. **Top-100 cut**: 100 of 676 rows kept; truth inside: **yes**; score at the cut 1.238.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 3.346 | 3.582 (5) · `_sP` -3.439 | -2.289 (13) · `_sB` -3.637 | -2.792 (11) · `_sS` -5.569 | -4.801 (64) · `_sR4b` -1.539 | -0.672 (15) · `dmax` 0 | 0 (1) · `emax` 0 | 0 (1) · `top1cnt` 0 | 0 (1) · `n_hit07` 0 | 0 (1) · `fp_mlp` 0.188 | 0.21 (61) · `analog` 0.084 | 0.126 (95) · `pop_e1` 5.919 | 2.398 (3) · `mass_error_ppm` 8.711 | 8.711 (10) · `v2_int12w` 0 | 0 (2) · `cut_match_precision` 0 | 0 (1) · `logp` 3.941 | 1.368 (11) · `tpsa` 178.04 | 225.06 (89).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 5 | 1 · `rank__top1cnt` 5 | 1 · `rank__cut_spectrum_count` 5 | 1 · `rank___e5` 5 | 1 · `gapmax___e5` -0.235 | 0 · `gaptop1___e5` -0.235 | 0 · `lag1__coconut` 0 | 0 · `rank___sP` 13 | 1 · `gaptop1___sS` -0.767 | 0 · `rank__n_hit07` 5 | 1.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +3.433 | +2.419 (1) · CatBoost +3.641 | +4.016 (2) · LightGBM +3.626 | +2.737 (1) · ensemble +3.567 | +3.057 (1).
7. **XGBoost drivers** (fold-1 model; margin truth − rank 1 +1.319): -0.518 `rank___sP` (13 | 1) · +0.409 `raw__pop_e1` (5.919 | 2.398) · +0.391 `rank__pop_e1` (3 | 28) · -0.374 `rank__log_candidate_count` (5 | 1) · +0.171 `lag1__pop_e1` (2.518 | 0) · +0.142 `pair___sS*_zR4b` (-0.165 | 1.635).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: C3a86abad (catalogue, incumbent rank 1) · ★C4cc3317c (catalogue, incumbent rank 5) · C9a22e9d0 (catalogue, incumbent rank 4).
9. **Outcome**: rank 5 → **2**; RR@25 0.2 → **0.5**.

#### Qd7b7bd9c · class1 · A improved · R3TRAIN · fold 3
1. **Query and pool**: 1586 pool rows (`n_cand` 1846), 4 spectra; catalogue 234 · expansion 1071 · PubChem 281. The truth enters through **catalogue** at test time.
2. **Incumbent order**: truth at rank **5** (score 4.015, gap to rank 1 -0.515). Top 3: C1fb8a372 (catalogue, 4.53) · C5a14ad69 (catalogue, 4.183) · Cb44d42eb (catalogue, 4.083).
3. **Top-100 cut**: 100 of 1586 rows kept; truth inside: **yes**; score at the cut 1.86.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 4.015 | 4.334 (4) · `_sP` -1.456 | -0.893 (6) · `_sB` -3.23 | -0.797 (26) · `_sS` -4.601 | -2.42 (54) · `_sR4b` -0.128 | 0.075 (32) · `dmax` 0 | 0 (1) · `emax` 0 | 0 (1) · `top1cnt` 0 | 0 (1) · `n_hit07` 0 | 0 (1) · `fp_mlp` 0.169 | 0.195 (39) · `analog` 0.105 | 0.103 (84) · `pop_e1` 8.625 | 6.377 (10) · `mass_error_ppm` 0.255 | 0.255 (1) · `v2_int12w` 0.186 | 0.119 (20) · `cut_match_precision` 0.013 | 0.021 (13) · `logp` 3.266 | 2.338 (54) · `tpsa` 66.76 | 63.6 (30).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 5 | 1 · `rank__top1cnt` 5 | 1 · `rank__cut_spectrum_count` 5 | 1 · `rank___e5` 4 | 1 · `gapmax___e5` -0.319 | 0 · `gaptop1___e5` -0.319 | 0 · `lag1__coconut` 0 | 0 · `rank___sP` 6 | 2 · `gaptop1___sS` -2.181 | 0 · `rank__n_hit07` 5 | 1.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +2.555 | +2.758 (3) · CatBoost +3.225 | +3.517 (2) · LightGBM +2.658 | +2.644 (2) · ensemble +2.813 | +2.973 (2).
7. **XGBoost drivers** (fold-3 model; margin truth − rank 1 -0.299): -0.225 `gapmax___sS` (-3.631 | -1.45) · -0.2 `rank__log_candidate_count` (5 | 1) · -0.122 `gaptop1___sS` (-2.181 | 0) · +0.113 `lag1___sR4b` (-1.147 | 0) · -0.097 `pow2__v2_precision` (0 | 0) · +0.092 `raw__fp_mlp_gap` (-0.038 | -0.013).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: C1fb8a372 (catalogue, incumbent rank 1) · ★C0737e277 (catalogue, incumbent rank 5) · Cbe5c2895 (catalogue, incumbent rank 6).
9. **Outcome**: rank 5 → **2**; RR@25 0.2 → **0.5**.

#### Qedbe96b0 · class1 · A improved · R3TRAIN · fold 0
1. **Query and pool**: 1255 pool rows (`n_cand` 1558), 1 spectrum; catalogue 250 · expansion 709 · PubChem 296. The truth enters through **catalogue** at test time.
2. **Incumbent order**: truth at rank **5** (score 3.88, gap to rank 1 -1.172). Top 3: C43ed6207 (catalogue, 5.052) · Cefcea33c (catalogue, 4.118) · Ce18c5eec (catalogue, 4.018).
3. **Top-100 cut**: 100 of 1255 rows kept; truth inside: **yes**; score at the cut 2.109.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 3.809 | 5.052 (5) · `_sP` -5.196 | -3.106 (37) · `_sB` -3.449 | -2.3 (27) · `_sS` -5.503 | -3.021 (47) · `_sR4b` -1.225 | -1.052 (72) · `dmax` 0 | 0 (1) · `emax` 0 | 0 (1) · `top1cnt` 0 | 0 (1) · `n_hit07` 0 | 0 (1) · `fp_mlp` 0.171 | 0.075 (61) · `analog` 0.12 | 0.076 (15) · `pop_e1` 12.373 | 11.351 (1) · `mass_error_ppm` 27.114 | 1.868 (1) · `v2_int12w` 0 | 0 (1) · `cut_match_precision` 0 | 0 (1) · `logp` 2.88 | -2.671 (23) · `tpsa` 79.9 | 98.82 (23).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 5 | 1 · `rank__top1cnt` 5 | 1 · `rank__cut_spectrum_count` 5 | 1 · `rank___e5` 5 | 1 · `gapmax___e5` -1.242 | 0 · `gaptop1___e5` -1.242 | 0 · `lag1__coconut` 0 | 0 · `rank___sP` 37 | 1 · `gaptop1___sS` -2.482 | 0 · `rank__n_hit07` 5 | 1.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +2.309 | +4.525 (2) · CatBoost +2.152 | +5.579 (5) · LightGBM +2.371 | +4.336 (3) · ensemble +2.277 | +4.813 (3).
7. **XGBoost drivers** (fold-0 model; margin truth − rank 1 -2.181): -0.465 `rank___sP` (37 | 1) · -0.382 `rank__log_candidate_count` (5 | 1) · -0.187 `gaptop1___e5` (-1.242 | 0) · +0.177 `rank__pop_e1` (1 | 6) · -0.176 `gapmax___sP` (-2.09 | 0) · -0.109 `rank__logp` (24 | 100).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: C43ed6207 (catalogue, incumbent rank 1) · Cefcea33c (catalogue, incumbent rank 2) · ★C6ead7ba3 (catalogue, incumbent rank 5).
9. **Outcome**: rank 5 → **3**; RR@25 0.2 → **0.333**.

#### Q3c3b83af · class1 · A improved · R3TRAIN · fold 1
1. **Query and pool**: 657 pool rows (`n_cand` 840), 4 spectra; catalogue 37 · expansion 350 · PubChem 270. The truth enters through **catalogue** at test time.
2. **Incumbent order**: truth at rank **3** (score 4.27, gap to rank 1 -1.445). Top 3: C49a44c3f (catalogue, 5.714) · C84642f92 (catalogue, 4.571) · ★Ca4f6e8bb (catalogue, 4.27).
3. **Top-100 cut**: 100 of 657 rows kept; truth inside: **yes**; score at the cut 1.057.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 4.06 | 5.504 (3) · `_sP` -1.497 | -2.057 (1) · `_sB` -1.804 | -1.258 (6) · `_sS` -3.304 | -2.76 (16) · `_sR4b` -0.727 | -0.611 (7) · `dmax` 0 | 0 (1) · `emax` 0 | 0 (1) · `top1cnt` 0 | 0 (1) · `n_hit07` 0 | 0 (1) · `fp_mlp` 0.291 | 0.312 (17) · `analog` 0.059 | 0.059 (76) · `pop_e1` 4.29 | 13.881 (10) · `mass_error_ppm` 5.258 | 5.258 (1) · `v2_int12w` 0 | 0 (14) · `cut_match_precision` 0 | 0 (2) · `logp` 0.724 | 0.724 (60) · `tpsa` 228.22 | 228.22 (31).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 3 | 1 · `rank__top1cnt` 3 | 1 · `rank__cut_spectrum_count` 3 | 1 · `rank___e5` 3 | 1 · `gapmax___e5` -1.445 | 0 · `gaptop1___e5` -1.445 | 0 · `lag1__coconut` 0 | 0 · `rank___sP` 1 | 9 · `gaptop1___sS` -0.544 | 0 · `rank__n_hit07` 3 | 1.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +3.37 | +4.278 (2) · CatBoost +3.803 | +5.306 (2) · LightGBM +3.498 | +4.487 (3) · ensemble +3.557 | +4.69 (2).
7. **XGBoost drivers** (fold-1 model; margin truth − rank 1 -1.251): +0.698 `rank___sP` (1 | 9) · -0.554 `rank__log_candidate_count` (3 | 1) · -0.261 `rank__pop_e1` (10 | 1) · +0.167 `lag1___e5` (-0.301 | 0) · -0.142 `gaptop1__pop_e1` (-9.59 | 0) · +0.134 `gapmax___sP` (0 | -0.56).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: C49a44c3f (catalogue, incumbent rank 1) · ★Ca4f6e8bb (catalogue, incumbent rank 3) · C84642f92 (catalogue, incumbent rank 2).
9. **Outcome**: rank 3 → **2**; RR@25 0.333 → **0.5**.

#### Q205dbd44 · class1 · A improved · R3DEV · fold 0
1. **Query and pool**: 863 pool rows (`n_cand` 891), 3 spectra; catalogue 78 · expansion 545 · PubChem 240. The truth enters through **catalogue** at test time.
2. **Incumbent order**: truth at rank **9** (score 2.791, gap to rank 1 -0.379). Top 3: Cc5648419 (catalogue, 3.17) · C1ec51e03 (catalogue, 3.053) · C3b1bbe0d (catalogue, 2.997).
3. **Top-100 cut**: 100 of 863 rows kept; truth inside: **yes**; score at the cut 1.318.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 2.581 | 2.959 (9) · `_sP` -2.149 | -0.836 (35) · `_sB` -2.153 | -0.659 (33) · `_sS` -4.212 | -3.099 (58) · `_sR4b` 0.186 | 1.125 (34) · `dmax` 0 | 0 (1) · `emax` 0 | 0 (1) · `top1cnt` 0 | 0 (1) · `n_hit07` 0 | 0 (1) · `fp_mlp` 0.39 | 0.42 (56) · `analog` 0.097 | 0.095 (32) · `pop_e1` 4.554 | 2.89 (13) · `mass_error_ppm` 2.941 | 2.941 (1) · `v2_int12w` 0 | 0.2 (11) · `cut_match_precision` 0 | 0 (1) · `logp` -2.425 | -2.425 (61) · `tpsa` 374.13 | 374.13 (4).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 9 | 1 · `rank__top1cnt` 9 | 1 · `rank__cut_spectrum_count` 9 | 1 · `rank___e5` 9 | 2 · `gapmax___e5` -0.396 | -0.018 · `gaptop1___e5` -0.379 | 0 · `lag1__coconut` 0 | 0 · `rank___sP` 35 | 1 · `gaptop1___sS` -1.113 | 0 · `rank__n_hit07` 9 | 1.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +1.608 | +3.644 (6) · CatBoost +1.191 | +3.643 (13) · LightGBM +1.656 | +3.099 (7) · ensemble +1.485 | +3.462 (7).
7. **XGBoost drivers** (fold-0 model; margin truth − rank 1 -1.913): -0.732 `rank__log_candidate_count` (9 | 1) · -0.681 `rank___sP` (35 | 1) · -0.275 `rank__top1cnt` (9 | 1) · -0.144 `pow4___zR4s` (0 | 1.207) · -0.138 `gapmax___zS` (-0.471 | -0.062) · +0.129 `gapmax___e5` (-0.396 | -0.018).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: Cc5648419 (catalogue, incumbent rank 1) · C6a237707 (expansion, incumbent rank 5) · C1ec51e03 (catalogue, incumbent rank 2).
9. **Outcome**: rank 9 → **7**; RR@25 0.111 → **0.143**.

#### Q15ea2dd9 · class1 · A improved · R3TRAIN · fold 3
1. **Query and pool**: 1049 pool rows (`n_cand` 1261), 2 spectra; catalogue 46 · expansion 736 · PubChem 267. The truth enters through **catalogue** at test time.
2. **Incumbent order**: truth at rank **3** (score 3.368, gap to rank 1 -0.047). Top 3: Cf3885630 (expansion, 3.415) · C65de0396 (expansion, 3.381) · ★C9a302684 (catalogue, 3.368).
3. **Top-100 cut**: 100 of 1049 rows kept; truth inside: **yes**; score at the cut 1.681.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 3.158 | 3.415 (3) · `_sP` 2.021 | -0.68 (1) · `_sB` 0.054 | -5.052 (4) · `_sS` -0.501 | -2.993 (6) · `_sR4b` 2.607 | 0.204 (1) · `dmax` 0.887 | 0 (1) · `emax` 0.616 | 0 (1) · `top1cnt` 2 | 0 (1) · `n_hit07` 2 | 0 (1) · `fp_mlp` 0.426 | 0.419 (74) · `analog` 0.397 | 0.314 (3) · `pop_e1` 3.296 | 11.944 (35) · `mass_error_ppm` 0.561 | 0.561 (1) · `v2_int12w` 0.876 | 0.906 (40) · `cut_match_precision` 0.042 | 0.042 (1) · `logp` -1.546 | -0.813 (50) · `tpsa` 264.5 | 264.5 (2).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 3 | 1 · `rank__top1cnt` 1 | 2 · `rank__cut_spectrum_count` 3 | 1 · `rank___e5` 3 | 1 · `gapmax___e5` -0.257 | 0 · `gaptop1___e5` -0.257 | 0 · `lag1__coconut` 1 | 0 · `rank___sP` 1 | 65 · `gaptop1___sS` 2.492 | 0 · `rank__n_hit07` 1 | 2.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +2.695 | +1.943 (1) · CatBoost +3.117 | +3.583 (3) · LightGBM +2.537 | +2.663 (3) · ensemble +2.783 | +2.729 (1).
7. **XGBoost drivers** (fold-3 model; margin truth − rank 1 +0.852): +0.621 `rank___sP` (1 | 65) · +0.298 `gapmax___sS` (-0.94 | -3.432) · +0.297 `gapmax___sP` (0 | -2.702) · -0.21 `rank__log_candidate_count` (3 | 1) · -0.205 `within__coconut` (0.91 | -0.09) · -0.18 `lag1__fp_mlp` (0.017 | 0).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: Cf3885630 (expansion, incumbent rank 1) · ★C9a302684 (catalogue, incumbent rank 3) · C2aee2386 (expansion, incumbent rank 6).
9. **Outcome**: rank 3 → **2**; RR@25 0.333 → **0.5**.

### class1 · B unchanged (15 of 655 groups)

#### Qf9d46482 · class1 · B unchanged · R3DEV · fold 3
1. **Query and pool**: 311 pool rows (`n_cand` 606), 2 spectra; catalogue 18 · expansion 4 · PubChem 289. The truth enters through **catalogue** at test time.
2. **Incumbent order**: truth at rank **1** (score 11.034, gap to rank 1 0). Top 3: ★C606ce420 (catalogue, 11.034) · Cca9f0ca9 (PubChem, 3.583) · C8a79d7e2 (PubChem, 3.541).
3. **Top-100 cut**: 100 of 311 rows kept; truth inside: **yes**; score at the cut 0.678.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 11.034 | 11.034 (1) · `_sP` 3.964 | 3.964 (1) · `_sB` -0.131 | -0.131 (1) · `_sS` -0.681 | -0.681 (1) · `_sR4b` 2.695 | 2.695 (1) · `dmax` 0.997 | 0.997 (1) · `emax` 1 | 1 (1) · `top1cnt` 2 | 2 (1) · `n_hit07` 2 | 2 (1) · `fp_mlp` 0.19 | 0.19 (43) · `analog` 0.487 | 0.487 (1) · `pop_e1` 12.291 | 12.291 (2) · `mass_error_ppm` 1.772 | 1.772 (1) · `v2_int12w` 0.488 | 0.488 (15) · `cut_match_precision` 0.417 | 0.417 (3) · `logp` 2.856 | 2.856 (66) · `tpsa` 28.68 | 28.68 (23).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 1 | 1 · `rank__top1cnt` 1 | 1 · `rank__cut_spectrum_count` 1 | 1 · `rank___e5` 1 | 1 · `gapmax___e5` 0 | 0 · `gaptop1___e5` 0 | 0 · `lag1__coconut` 0 | 0 · `rank___sP` 1 | 1 · `gaptop1___sS` 0 | 0 · `rank__n_hit07` 1 | 1.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +7.149 | +7.149 (1) · CatBoost +8.034 | +8.034 (1) · LightGBM +6.611 | +6.611 (1) · ensemble +7.265 | +7.265 (1).
7. **XGBoost drivers** (fold-3 model; margin truth − rank 1 0): 0 `raw__analog` (0.487 | 0.487) · 0 `raw__coconut` (1 | 1) · 0 `raw__mass_error_ppm` (1.772 | 1.772) · 0 `raw__logp` (2.856 | 2.856) · 0 `raw__tpsa` (28.68 | 28.68) · 0 `raw__hbd` (1 | 1).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: ★C606ce420 (catalogue, incumbent rank 1) · C061f4394 (catalogue, incumbent rank 7) · Cca9f0ca9 (PubChem, incumbent rank 2).
9. **Outcome**: rank 1 → **1**; RR@25 1 → **1**.

#### Q50d2ad94 · class1 · B unchanged · R3TRAIN · fold 2
1. **Query and pool**: 1150 pool rows (`n_cand` 1306), 1 spectrum; catalogue 293 · expansion 724 · PubChem 133. The truth enters through **catalogue** at test time.
2. **Incumbent order**: truth at rank **1** (score 6.02, gap to rank 1 0). Top 3: ★C7a670bc6 (catalogue, 6.02) · C4c8a2481 (catalogue, 5.959) · Ce893975b (catalogue, 4.375).
3. **Top-100 cut**: 100 of 1150 rows kept; truth inside: **yes**; score at the cut 1.803.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 5.81 | 5.81 (2) · `_sP` 2.433 | 2.433 (1) · `_sB` 1.501 | 1.501 (1) · `_sS` 0.928 | 0.928 (1) · `_sR4b` 1.989 | 1.989 (1) · `dmax` 1 | 1 (1) · `emax` 1 | 1 (1) · `top1cnt` 1 | 1 (1) · `n_hit07` 1 | 1 (1) · `fp_mlp` 0.37 | 0.37 (6) · `analog` 0.298 | 0.298 (1) · `pop_e1` 5.694 | 5.694 (22) · `mass_error_ppm` 2.296 | 2.296 (1) · `v2_int12w` 0.605 | 0.605 (40) · `cut_match_precision` 0.125 | 0.125 (2) · `logp` 2.216 | 2.216 (5) · `tpsa` 107.22 | 107.22 (27).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 1 | 1 · `rank__top1cnt` 1 | 1 · `rank__cut_spectrum_count` 1 | 1 · `rank___e5` 2 | 2 · `gapmax___e5` -0.03 | -0.03 · `gaptop1___e5` 0 | 0 · `lag1__coconut` 0 | 0 · `rank___sP` 1 | 1 · `gaptop1___sS` 0 | 0 · `rank__n_hit07` 1 | 1.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +5.318 | +5.318 (1) · CatBoost +6.569 | +6.569 (1) · LightGBM +5.738 | +5.738 (1) · ensemble +5.875 | +5.875 (1).
7. **XGBoost drivers** (fold-2 model; margin truth − rank 1 0): 0 `raw__analog` (0.298 | 0.298) · 0 `raw__coconut` (1 | 1) · 0 `raw__mass_error_ppm` (2.296 | 2.296) · 0 `raw__logp` (2.216 | 2.216) · 0 `raw__tpsa` (107.22 | 107.22) · 0 `raw__hbd` (4 | 4).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: ★C7a670bc6 (catalogue, incumbent rank 1) · C4c8a2481 (catalogue, incumbent rank 2) · Ce893975b (catalogue, incumbent rank 3).
9. **Outcome**: rank 1 → **1**; RR@25 1 → **1**.

#### Qdccb3ee9 · class1 · B unchanged · R3TRAIN · fold 2
1. **Query and pool**: 939 pool rows (`n_cand` 1166), 2 spectra; catalogue 352 · expansion 321 · PubChem 266. The truth enters through **catalogue** at test time.
2. **Incumbent order**: truth at rank **2** (score 4.194, gap to rank 1 -0.331). Top 3: C066513ca (catalogue, 4.525) · ★C5f450076 (catalogue, 4.194) · Cbaa2b625 (catalogue, 3.579).
3. **Top-100 cut**: 100 of 939 rows kept; truth inside: **yes**; score at the cut 1.627.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 4.057 | 4.525 (2) · `_sP` 1.543 | 1.325 (1) · `_sB` -1.084 | -0.492 (2) · `_sS` -1.966 | -0.538 (2) · `_sR4b` 0.012 | 2.396 (10) · `dmax` 0 | 0.888 (2) · `emax` 0 | 0.755 (2) · `top1cnt` 0 | 2 (2) · `n_hit07` 0 | 1 (2) · `fp_mlp` 0.178 | 0.152 (1) · `analog` 0.124 | 0.286 (62) · `pop_e1` 4.867 | 4.007 (15) · `mass_error_ppm` 0.158 | 0.158 (2) · `v2_int12w` 0.531 | 0.343 (62) · `cut_match_precision` 0.125 | 0.042 (1) · `logp` 3.165 | 3.22 (76) · `tpsa` 63.6 | 63.6 (62).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 2 | 1 · `rank__top1cnt` 2 | 1 · `rank__cut_spectrum_count` 2 | 1 · `rank___e5` 2 | 1 · `gapmax___e5` -0.468 | 0 · `gaptop1___e5` -0.468 | 0 · `lag1__coconut` 0 | 0 · `rank___sP` 1 | 2 · `gaptop1___sS` -1.427 | 0 · `rank__n_hit07` 2 | 1.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +4.008 | +3.261 (1) · CatBoost +5.853 | +5.476 (1) · LightGBM +4.331 | +3.719 (1) · ensemble +4.73 | +4.152 (1).
7. **XGBoost drivers** (fold-2 model; margin truth − rank 1 +1.057): +0.491 `rank___sP` (1 | 2) · +0.205 `raw__dmax` (0 | 0.888) · -0.193 `rank___sS` (2 | 1) · +0.161 `pow2__st_dmax_z` (0.095 | 928.156) · +0.117 `lag1___e5` (-0.468 | 0) · +0.111 `pow2__library` (0 | 0.474).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: C066513ca (catalogue, incumbent rank 1) · ★C5f450076 (catalogue, incumbent rank 2) · C60eb8e89 (expansion, incumbent rank 7).
9. **Outcome**: rank 2 → **2**; RR@25 0.5 → **0.5**.

#### Qd8aa96d8 · class1 · B unchanged · R3TRAIN · fold 1
1. **Query and pool**: 934 pool rows (`n_cand` 1161), 4 spectra; catalogue 194 · expansion 456 · PubChem 284. The truth enters through **catalogue** at test time.
2. **Incumbent order**: truth at rank **1** (score 7.108, gap to rank 1 0). Top 3: ★Cd006e9ad (catalogue, 7.108) · C994d5fa7 (catalogue, 3.318) · C83ff8adf (expansion, 3.121).
3. **Top-100 cut**: 100 of 934 rows kept; truth inside: **yes**; score at the cut 1.408.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 6.898 | 6.898 (1) · `_sP` 1.724 | 1.724 (1) · `_sB` 1.918 | 1.918 (1) · `_sS` 1.28 | 1.28 (1) · `_sR4b` 2.235 | 2.235 (1) · `dmax` 1 | 1 (1) · `emax` 1 | 1 (1) · `top1cnt` 1 | 1 (1) · `n_hit07` 1 | 1 (1) · `fp_mlp` 0.155 | 0.155 (24) · `analog` 0.222 | 0.222 (1) · `pop_e1` 4.7 | 4.7 (26) · `mass_error_ppm` 1.792 | 1.792 (4) · `v2_int12w` 0.684 | 0.684 (76) · `cut_match_precision` 0 | 0 (67) · `logp` 1.617 | 1.617 (16) · `tpsa` 107.22 | 107.22 (11).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 1 | 1 · `rank__top1cnt` 1 | 1 · `rank__cut_spectrum_count` 1 | 1 · `rank___e5` 1 | 1 · `gapmax___e5` 0 | 0 · `gaptop1___e5` 0 | 0 · `lag1__coconut` 0 | 0 · `rank___sP` 1 | 1 · `gaptop1___sS` 0 | 0 · `rank__n_hit07` 1 | 1.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +7.525 | +7.525 (1) · CatBoost +7.785 | +7.785 (1) · LightGBM +7.249 | +7.249 (1) · ensemble +7.519 | +7.519 (1).
7. **XGBoost drivers** (fold-1 model; margin truth − rank 1 0): 0 `raw__analog` (0.222 | 0.222) · 0 `raw__coconut` (1 | 1) · 0 `raw__mass_error_ppm` (1.792 | 1.792) · 0 `raw__logp` (1.617 | 1.617) · 0 `raw__tpsa` (107.22 | 107.22) · 0 `raw__hbd` (4 | 4).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: ★Cd006e9ad (catalogue, incumbent rank 1) · C83ff8adf (expansion, incumbent rank 3) · C994d5fa7 (catalogue, incumbent rank 2).
9. **Outcome**: rank 1 → **1**; RR@25 1 → **1**.

#### Q6e103db7 · class1 · B unchanged · R3TRAIN · fold 1
1. **Query and pool**: 1120 pool rows (`n_cand` 1421), 1 spectrum; catalogue 343 · expansion 488 · PubChem 289. The truth enters through **catalogue** at test time.
2. **Incumbent order**: truth at rank **2** (score 3.549, gap to rank 1 -0.12). Top 3: C9ba66f85 (catalogue, 3.669) · ★Ce1d9d299 (catalogue, 3.549) · C5e9c9879 (catalogue, 3.238).
3. **Top-100 cut**: 100 of 1120 rows kept; truth inside: **yes**; score at the cut 1.634.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 3.549 | 3.459 (1) · `_sP` -3.05 | -2.191 (51) · `_sB` -4.892 | -4.791 (33) · `_sS` -6.037 | -4.957 (59) · `_sR4b` -1.583 | -1.24 (37) · `dmax` 0 | 0 (2) · `emax` 0 | 0 (1) · `top1cnt` 0 | 0 (2) · `n_hit07` 0 | 0 (1) · `fp_mlp` 0.126 | 0.124 (21) · `analog` 0.12 | 0.098 (45) · `pop_e1` 10.642 | 7.444 (6) · `mass_error_ppm` 2.842 | 2.842 (3) · `v2_int12w` 0 | 0 (4) · `cut_match_precision` 0 | 0 (2) · `logp` 4.024 | 3.649 (28) · `tpsa` 75.63 | 40.16 (15).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 2 | 1 · `rank__top1cnt` 3 | 2 · `rank__cut_spectrum_count` 2 | 1 · `rank___e5` 1 | 2 · `gapmax___e5` 0 | -0.09 · `gaptop1___e5` 0.09 | 0 · `lag1__coconut` 0 | 0 · `rank___sP` 51 | 9 · `gaptop1___sS` -1.08 | 0 · `rank__n_hit07` 2 | 1.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +1.416 | +2.836 (7) · CatBoost +3.016 | +3.746 (2) · LightGBM +1.602 | +2.873 (6) · ensemble +2.011 | +3.151 (2).
7. **XGBoost drivers** (fold-1 model; margin truth − rank 1 -1.437): -0.258 `rank__log_candidate_count` (2 | 1) · -0.195 `gapmax__st_v2_loghyp_z` (-1.895 | -0.834) · -0.144 `gaptop1__tpsa` (35.47 | 0) · +0.137 `pair___sS*_zR4b` (-0.058 | 0.602) · -0.133 `gaptop1__st_v2_loghyp_z` (-1.061 | 0) · +0.113 `lag1__pop_e1` (3.198 | 0).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: C9ba66f85 (catalogue, incumbent rank 1) · ★Ce1d9d299 (catalogue, incumbent rank 2) · C8f3cc800 (catalogue, incumbent rank 6).
9. **Outcome**: rank 2 → **2**; RR@25 0.5 → **0.5**.

#### Q1cf726cb · class1 · B unchanged · R3DEV · fold 4
1. **Query and pool**: 321 pool rows (`n_cand` 514), 3 spectra; catalogue 50 · expansion 15 · PubChem 256. The truth enters through **catalogue** at test time.
2. **Incumbent order**: truth at rank **1** (score 4.268, gap to rank 1 0). Top 3: ★C66f63450 (catalogue, 4.268) · C246c8e21 (catalogue, 3.742) · Cee269417 (catalogue, 2.921).
3. **Top-100 cut**: 100 of 321 rows kept; truth inside: **yes**; score at the cut 0.486.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 4.237 | 4.237 (1) · `_sP` -3.18 | -3.18 (5) · `_sB` -3.885 | -3.885 (16) · `_sS` -4.949 | -4.949 (62) · `_sR4b` -0.654 | -0.654 (26) · `dmax` 0 | 0 (1) · `emax` 0 | 0 (1) · `top1cnt` 0 | 0 (1) · `n_hit07` 0 | 0 (1) · `fp_mlp` 0.105 | 0.105 (42) · `analog` 0.097 | 0.097 (68) · `pop_e1` 15.922 | 15.922 (1) · `mass_error_ppm` 3.977 | 3.977 (1) · `v2_int12w` 0 | 0 (22) · `cut_match_precision` 0 | 0 (7) · `logp` 7.331 | 7.331 (84) · `tpsa` 20.23 | 20.23 (2).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 1 | 1 · `rank__top1cnt` 1 | 1 · `rank__cut_spectrum_count` 1 | 1 · `rank___e5` 1 | 1 · `gapmax___e5` 0 | 0 · `gaptop1___e5` 0 | 0 · `lag1__coconut` 0 | 0 · `rank___sP` 5 | 5 · `gaptop1___sS` 0 | 0 · `rank__n_hit07` 1 | 1.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +3.255 | +3.255 (1) · CatBoost +5.075 | +5.075 (1) · LightGBM +3.396 | +3.396 (1) · ensemble +3.909 | +3.909 (1).
7. **XGBoost drivers** (fold-4 model; margin truth − rank 1 0): 0 `raw__analog` (0.097 | 0.097) · 0 `raw__coconut` (1 | 1) · 0 `raw__mass_error_ppm` (3.977 | 3.977) · 0 `raw__logp` (7.331 | 7.331) · 0 `raw__tpsa` (20.23 | 20.23) · 0 `raw__hbd` (1 | 1).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: ★C66f63450 (catalogue, incumbent rank 1) · C246c8e21 (catalogue, incumbent rank 2) · C92ebb02e (catalogue, incumbent rank 5).
9. **Outcome**: rank 1 → **1**; RR@25 1 → **1**.

#### Qba5f5f51 · class1 · B unchanged · R3TRAIN · fold 0
1. **Query and pool**: 1303 pool rows (`n_cand` 1523), 2 spectra; catalogue 75 · expansion 1000 · PubChem 228. The truth enters through **catalogue** at test time.
2. **Incumbent order**: truth at rank **1** (score 5.139, gap to rank 1 0). Top 3: ★C76cce16a (catalogue, 5.139) · Cff5cb1be (catalogue, 5.078) · C62adf166 (catalogue, 4.031).
3. **Top-100 cut**: 100 of 1303 rows kept; truth inside: **yes**; score at the cut 1.965.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 4.929 | 4.929 (1) · `_sP` 0.413 | 0.413 (1) · `_sB` 0.191 | 0.191 (2) · `_sS` -0.771 | -0.771 (2) · `_sR4b` 2.35 | 2.35 (1) · `dmax` 0.904 | 0.904 (1) · `emax` 0.838 | 0.838 (1) · `top1cnt` 1 | 1 (1) · `n_hit07` 1 | 1 (1) · `fp_mlp` 0.44 | 0.44 (5) · `analog` 0.289 | 0.289 (2) · `pop_e1` 2.565 | 2.565 (47) · `mass_error_ppm` 0.756 | 0.756 (1) · `v2_int12w` 0.398 | 0.398 (5) · `cut_match_precision` 0.009 | 0.009 (84) · `logp` -0.879 | -0.879 (80) · `tpsa` 206.97 | 206.97 (47).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 1 | 1 · `rank__top1cnt` 1 | 1 · `rank__cut_spectrum_count` 1 | 1 · `rank___e5` 1 | 1 · `gapmax___e5` 0 | 0 · `gaptop1___e5` 0 | 0 · `lag1__coconut` 0 | 0 · `rank___sP` 1 | 1 · `gaptop1___sS` 0 | 0 · `rank__n_hit07` 1 | 1.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +4.285 | +4.285 (1) · CatBoost +5.563 | +5.563 (1) · LightGBM +4.16 | +4.16 (1) · ensemble +4.669 | +4.669 (1).
7. **XGBoost drivers** (fold-0 model; margin truth − rank 1 0): 0 `raw__analog` (0.289 | 0.289) · 0 `raw__coconut` (1 | 1) · 0 `raw__mass_error_ppm` (0.756 | 0.756) · 0 `raw__logp` (-0.879 | -0.879) · 0 `raw__tpsa` (206.97 | 206.97) · 0 `raw__hbd` (6 | 6).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: ★C76cce16a (catalogue, incumbent rank 1) · Cff5cb1be (catalogue, incumbent rank 2) · C62adf166 (catalogue, incumbent rank 3).
9. **Outcome**: rank 1 → **1**; RR@25 1 → **1**.

#### Q2b08d5c8 · class1 · B unchanged · R3TRAIN · fold 2
1. **Query and pool**: 322 pool rows (`n_cand` 538), 6 spectra; catalogue 11 · expansion 31 · PubChem 280. The truth enters through **catalogue** at test time.
2. **Incumbent order**: truth at rank **2** (score 5.561, gap to rank 1 -2.523). Top 3: C28ad505b (catalogue, 8.084) · ★Cfe4ff0b8 (catalogue, 5.561) · Cbcb2e69e (catalogue, 4.638).
3. **Top-100 cut**: 100 of 322 rows kept; truth inside: **yes**; score at the cut 0.387.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 5.425 | 7.874 (2) · `_sP` -3.729 | -1.655 (3) · `_sB` -3.927 | -1.972 (3) · `_sS` -4.527 | -1.997 (4) · `_sR4b` -1.201 | 0.896 (4) · `dmax` 0 | 0.495 (2) · `emax` 0 | 0.503 (2) · `top1cnt` 0 | 0 (1) · `n_hit07` 0 | 0 (1) · `fp_mlp` 0.328 | 0.43 (6) · `analog` 0.121 | 0.134 (53) · `pop_e1` 9.405 | 9.662 (8) · `mass_error_ppm` 5.505 | 5.505 (27) · `v2_int12w` 0.063 | 0.063 (44) · `cut_match_precision` 0 | 0 (26) · `logp` 2.245 | 2.245 (19) · `tpsa` 63.58 | 63.58 (46).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 2 | 1 · `rank__top1cnt` 2 | 1 · `rank__cut_spectrum_count` 2 | 1 · `rank___e5` 2 | 1 · `gapmax___e5` -2.45 | 0 · `gaptop1___e5` -2.45 | 0 · `lag1__coconut` 0 | 0 · `rank___sP` 3 | 1 · `gaptop1___sS` -2.53 | 0 · `rank__n_hit07` 2 | 1.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +4.323 | +4.295 (1) · CatBoost +3.641 | +7.16 (2) · LightGBM +4.291 | +4.949 (2) · ensemble +4.085 | +5.468 (2).
7. **XGBoost drivers** (fold-2 model; margin truth − rank 1 +0.044): -0.488 `rank___sP` (3 | 1) · -0.379 `rank___sS` (4 | 1) · -0.353 `gapmax___e5` (-2.45 | 0) · +0.259 `pow2__st_dmax_z` (0.032 | 316.575) · -0.234 `gaptop1___e5` (-2.45 | 0) · +0.225 `lag1___e5` (-2.45 | 0).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: C28ad505b (catalogue, incumbent rank 1) · ★Cfe4ff0b8 (catalogue, incumbent rank 2) · C96ffbc4c (expansion, incumbent rank 5).
9. **Outcome**: rank 2 → **2**; RR@25 0.5 → **0.5**.

#### Qc80eb3cd · class1 · B unchanged · R3TRAIN · fold 2
1. **Query and pool**: 345 pool rows (`n_cand` 565), 4 spectra; catalogue 30 · expansion 22 · PubChem 293. The truth enters through **catalogue** at test time.
2. **Incumbent order**: truth at rank **1** (score 4.875, gap to rank 1 0). Top 3: ★C5b569419 (catalogue, 4.875) · C59d13055 (PubChem, 2.132) · C8965ed82 (PubChem, 2.002).
3. **Top-100 cut**: 100 of 345 rows kept; truth inside: **yes**; score at the cut 0.891.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 4.875 | 4.875 (1) · `_sP` 2.711 | 2.711 (1) · `_sB` 1.18 | 1.18 (1) · `_sS` 0.807 | 0.807 (1) · `_sR4b` 2.436 | 2.436 (1) · `dmax` 0.998 | 0.998 (1) · `emax` 1 | 1 (1) · `top1cnt` 4 | 4 (1) · `n_hit07` 3 | 3 (1) · `fp_mlp` 0.218 | 0.218 (95) · `analog` 0.364 | 0.364 (1) · `pop_e1` 11.441 | 11.441 (1) · `mass_error_ppm` 0.197 | 0.197 (1) · `v2_int12w` 0.791 | 0.791 (76) · `cut_match_precision` 0.052 | 0.052 (39) · `logp` 1.418 | 1.418 (39) · `tpsa` 67.16 | 67.16 (58).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 1 | 1 · `rank__top1cnt` 1 | 1 · `rank__cut_spectrum_count` 1 | 1 · `rank___e5` 1 | 1 · `gapmax___e5` 0 | 0 · `gaptop1___e5` 0 | 0 · `lag1__coconut` 0 | 0 · `rank___sP` 1 | 1 · `gaptop1___sS` 0 | 0 · `rank__n_hit07` 1 | 1.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +6.607 | +6.607 (1) · CatBoost +8.101 | +8.101 (1) · LightGBM +7.226 | +7.226 (1) · ensemble +7.311 | +7.311 (1).
7. **XGBoost drivers** (fold-2 model; margin truth − rank 1 0): 0 `raw__analog` (0.364 | 0.364) · 0 `raw__coconut` (1 | 1) · 0 `raw__mass_error_ppm` (0.197 | 0.197) · 0 `raw__logp` (1.418 | 1.418) · 0 `raw__tpsa` (67.16 | 67.16) · 0 `raw__hbd` (2 | 2).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: ★C5b569419 (catalogue, incumbent rank 1) · C59d13055 (PubChem, incumbent rank 2) · C8965ed82 (PubChem, incumbent rank 3).
9. **Outcome**: rank 1 → **1**; RR@25 1 → **1**.

#### Qdbe376fc · class1 · B unchanged · R3TRAIN · fold 4
1. **Query and pool**: 1747 pool rows (`n_cand` 1955), 2 spectra; catalogue 361 · expansion 1087 · PubChem 299. The truth enters through **catalogue** at test time.
2. **Incumbent order**: truth at rank **1** (score 8.222, gap to rank 1 0). Top 3: ★C4be5319b (catalogue, 8.222) · C291d09a9 (catalogue, 4.169) · C5fab8ac7 (catalogue, 3.97).
3. **Top-100 cut**: 100 of 1747 rows kept; truth inside: **yes**; score at the cut 2.163.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 8.222 | 8.222 (1) · `_sP` 1.614 | 1.614 (1) · `_sB` -1.123 | -1.123 (1) · `_sS` -1.669 | -1.669 (1) · `_sR4b` 1.775 | 1.775 (1) · `dmax` 1 | 1 (1) · `emax` 1 | 1 (1) · `top1cnt` 1 | 1 (1) · `n_hit07` 1 | 1 (1) · `fp_mlp` 0.134 | 0.134 (88) · `analog` 0.263 | 0.263 (1) · `pop_e1` 9.206 | 9.206 (6) · `mass_error_ppm` 0.104 | 0.104 (75) · `v2_int12w` 0.022 | 0.022 (99) · `cut_match_precision` 0 | 0 (82) · `logp` 2.058 | 2.058 (73) · `tpsa` 61.83 | 61.83 (95).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 1 | 1 · `rank__top1cnt` 1 | 1 · `rank__cut_spectrum_count` 1 | 1 · `rank___e5` 1 | 1 · `gapmax___e5` 0 | 0 · `gaptop1___e5` 0 | 0 · `lag1__coconut` 0 | 0 · `rank___sP` 1 | 1 · `gaptop1___sS` 0 | 0 · `rank__n_hit07` 1 | 1.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +7.397 | +7.397 (1) · CatBoost +7.933 | +7.933 (1) · LightGBM +7.155 | +7.155 (1) · ensemble +7.495 | +7.495 (1).
7. **XGBoost drivers** (fold-4 model; margin truth − rank 1 0): 0 `raw__analog` (0.263 | 0.263) · 0 `raw__coconut` (1 | 1) · 0 `raw__mass_error_ppm` (0.104 | 0.104) · 0 `raw__logp` (2.058 | 2.058) · 0 `raw__tpsa` (61.83 | 61.83) · 0 `raw__hbd` (0 | 0).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: ★C4be5319b (catalogue, incumbent rank 1) · C291d09a9 (catalogue, incumbent rank 2) · C5fab8ac7 (catalogue, incumbent rank 3).
9. **Outcome**: rank 1 → **1**; RR@25 1 → **1**.

#### Qd11327f5 · class1 · B unchanged · R3TRAIN · fold 0
1. **Query and pool**: 378 pool rows (`n_cand` 601), 2 spectra; catalogue 50 · expansion 57 · PubChem 271. The truth enters through **catalogue** at test time.
2. **Incumbent order**: truth at rank **1** (score 7.846, gap to rank 1 0). Top 3: ★C26e58597 (catalogue, 7.846) · Cd6db1a7f (PubChem, 4.408) · C6a643bdf (PubChem, 3.137).
3. **Top-100 cut**: 100 of 378 rows kept; truth inside: **yes**; score at the cut 0.704.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 7.846 | 7.846 (1) · `_sP` 2.691 | 2.691 (1) · `_sB` -0.815 | -0.815 (1) · `_sS` -1.139 | -1.139 (1) · `_sR4b` 2.309 | 2.309 (1) · `dmax` 1 | 1 (1) · `emax` 1 | 1 (1) · `top1cnt` 2 | 2 (1) · `n_hit07` 2 | 2 (1) · `fp_mlp` 0.427 | 0.427 (2) · `analog` 0.491 | 0.491 (1) · `pop_e1` 5.438 | 5.438 (7) · `mass_error_ppm` 0.019 | 0.019 (1) · `v2_int12w` 0.292 | 0.292 (46) · `cut_match_precision` 0.031 | 0.031 (87) · `logp` 3.833 | 3.833 (56) · `tpsa` 26.3 | 26.3 (55).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 1 | 1 · `rank__top1cnt` 1 | 1 · `rank__cut_spectrum_count` 1 | 1 · `rank___e5` 1 | 1 · `gapmax___e5` 0 | 0 · `gaptop1___e5` 0 | 0 · `lag1__coconut` 0 | 0 · `rank___sP` 1 | 1 · `gaptop1___sS` 0 | 0 · `rank__n_hit07` 1 | 1.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +7.18 | +7.18 (1) · CatBoost +7.419 | +7.419 (1) · LightGBM +5.617 | +5.617 (1) · ensemble +6.739 | +6.739 (1).
7. **XGBoost drivers** (fold-0 model; margin truth − rank 1 0): 0 `raw__analog` (0.491 | 0.491) · 0 `raw__coconut` (1 | 1) · 0 `raw__mass_error_ppm` (0.019 | 0.019) · 0 `raw__logp` (3.833 | 3.833) · 0 `raw__tpsa` (26.3 | 26.3) · 0 `raw__hbd` (0 | 0).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: ★C26e58597 (catalogue, incumbent rank 1) · Cd6db1a7f (PubChem, incumbent rank 2) · C18f2014c (catalogue, incumbent rank 8).
9. **Outcome**: rank 1 → **1**; RR@25 1 → **1**.

#### Qf1d58001 · class1 · B unchanged · R3TRAIN · fold 4
1. **Query and pool**: 490 pool rows (`n_cand` 705), 4 spectra; catalogue 58 · expansion 148 · PubChem 284. The truth enters through **catalogue** at test time.
2. **Incumbent order**: truth at rank **1** (score 9.961, gap to rank 1 0). Top 3: ★C559ede96 (catalogue, 9.961) · Cac03ea40 (PubChem, 5.31) · C591c8c15 (PubChem, 4.402).
3. **Top-100 cut**: 100 of 490 rows kept; truth inside: **yes**; score at the cut 0.608.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 9.961 | 9.961 (1) · `_sP` 3.46 | 3.46 (1) · `_sB` 1.983 | 1.983 (1) · `_sS` 1.358 | 1.358 (1) · `_sR4b` 3.227 | 3.227 (1) · `dmax` 1 | 1 (1) · `emax` 1 | 1 (1) · `top1cnt` 4 | 4 (1) · `n_hit07` 4 | 4 (1) · `fp_mlp` 0.299 | 0.299 (1) · `analog` 0.679 | 0.679 (1) · `pop_e1` 11.95 | 11.95 (1) · `mass_error_ppm` 1.002 | 1.002 (22) · `v2_int12w` 0.335 | 0.335 (9) · `cut_match_precision` 0.188 | 0.188 (2) · `logp` 5.687 | 5.687 (31) · `tpsa` 63.68 | 63.68 (72).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 1 | 1 · `rank__top1cnt` 1 | 1 · `rank__cut_spectrum_count` 1 | 1 · `rank___e5` 1 | 1 · `gapmax___e5` 0 | 0 · `gaptop1___e5` 0 | 0 · `lag1__coconut` 0 | 0 · `rank___sP` 1 | 1 · `gaptop1___sS` 0 | 0 · `rank__n_hit07` 1 | 1.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +7.784 | +7.784 (1) · CatBoost +8.57 | +8.57 (1) · LightGBM +8.016 | +8.016 (1) · ensemble +8.123 | +8.123 (1).
7. **XGBoost drivers** (fold-4 model; margin truth − rank 1 0): 0 `raw__analog` (0.679 | 0.679) · 0 `raw__coconut` (1 | 1) · 0 `raw__mass_error_ppm` (1.002 | 1.002) · 0 `raw__logp` (5.687 | 5.687) · 0 `raw__tpsa` (63.68 | 63.68) · 0 `raw__hbd` (0 | 0).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: ★C559ede96 (catalogue, incumbent rank 1) · Cac03ea40 (PubChem, incumbent rank 2) · C591c8c15 (PubChem, incumbent rank 3).
9. **Outcome**: rank 1 → **1**; RR@25 1 → **1**.

#### Q1d92c82c · class1 · B unchanged · R3TRAIN · fold 1
1. **Query and pool**: 1088 pool rows (`n_cand` 1330), 1 spectrum; catalogue 418 · expansion 583 · PubChem 87. The truth enters through **catalogue** at test time.
2. **Incumbent order**: truth at rank **1** (score 8.076, gap to rank 1 0). Top 3: ★Ce4afc5c9 (catalogue, 8.076) · C9984f70b (catalogue, 5.587) · C42088e56 (catalogue, 4.646).
3. **Top-100 cut**: 100 of 1088 rows kept; truth inside: **yes**; score at the cut 1.806.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 7.952 | 7.952 (1) · `_sP` 4.192 | 4.192 (1) · `_sB` 1.655 | 1.655 (1) · `_sS` 1.339 | 1.339 (1) · `_sR4b` 2.553 | 2.553 (1) · `dmax` 1 | 1 (1) · `emax` 1 | 1 (1) · `top1cnt` 1 | 1 (1) · `n_hit07` 1 | 1 (1) · `fp_mlp` 0.237 | 0.237 (21) · `analog` 0.486 | 0.486 (1) · `pop_e1` 5.176 | 5.176 (19) · `mass_error_ppm` 4.615 | 4.615 (1) · `v2_int12w` 0.257 | 0.257 (32) · `cut_match_precision` 0.083 | 0.083 (75) · `logp` 1.392 | 1.392 (60) · `tpsa` 63.6 | 63.6 (15).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 1 | 1 · `rank__top1cnt` 1 | 1 · `rank__cut_spectrum_count` 1 | 1 · `rank___e5` 1 | 1 · `gapmax___e5` 0 | 0 · `gaptop1___e5` 0 | 0 · `lag1__coconut` 0 | 0 · `rank___sP` 1 | 1 · `gaptop1___sS` 0 | 0 · `rank__n_hit07` 1 | 1.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +7.764 | +7.764 (1) · CatBoost +7.978 | +7.978 (1) · LightGBM +7.736 | +7.736 (1) · ensemble +7.826 | +7.826 (1).
7. **XGBoost drivers** (fold-1 model; margin truth − rank 1 0): 0 `raw__analog` (0.486 | 0.486) · 0 `raw__coconut` (1 | 1) · 0 `raw__mass_error_ppm` (4.615 | 4.615) · 0 `raw__logp` (1.392 | 1.392) · 0 `raw__tpsa` (63.6 | 63.6) · 0 `raw__hbd` (1 | 1).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: ★Ce4afc5c9 (catalogue, incumbent rank 1) · C9984f70b (catalogue, incumbent rank 2) · C5354b705 (catalogue, incumbent rank 6).
9. **Outcome**: rank 1 → **1**; RR@25 1 → **1**.

#### Qc1008751 · class1 · B unchanged · R3TRAIN · fold 0
1. **Query and pool**: 293 pool rows (`n_cand` 489), 3 spectra; catalogue 13 · expansion 6 · PubChem 274. The truth enters through **catalogue** at test time.
2. **Incumbent order**: truth at rank **2** (score 4.956, gap to rank 1 -3.335). Top 3: Cff81774f (catalogue, 8.291) · ★C31df03bd (catalogue, 4.956) · C8f59f3c3 (catalogue, 3.196).
3. **Top-100 cut**: 100 of 293 rows kept; truth inside: **yes**; score at the cut 0.47.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 4.924 | 8.26 (2) · `_sP` -3.96 | -1.424 (2) · `_sB` -3.755 | -1.378 (7) · `_sS` -4.906 | -2.608 (42) · `_sR4b` -0.921 | 0.295 (2) · `dmax` 0 | 0 (1) · `emax` 0 | 0 (1) · `top1cnt` 0 | 0 (1) · `n_hit07` 0 | 0 (1) · `fp_mlp` 0.165 | 0.265 (27) · `analog` 0.074 | 0.073 (81) · `pop_e1` 14.874 | 21.445 (2) · `mass_error_ppm` 3.81 | 3.81 (32) · `v2_int12w` 0.234 | 0.233 (12) · `cut_match_precision` 0.021 | 0 (2) · `logp` -1.393 | -1.248 (71) · `tpsa` 132.13 | 132.13 (5).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 2 | 1 · `rank__top1cnt` 2 | 1 · `rank__cut_spectrum_count` 2 | 1 · `rank___e5` 2 | 1 · `gapmax___e5` -3.335 | 0 · `gaptop1___e5` -3.335 | 0 · `lag1__coconut` 0 | 0 · `rank___sP` 2 | 1 · `gaptop1___sS` -2.299 | 0 · `rank__n_hit07` 2 | 1.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +3.573 | +6.055 (2) · CatBoost +3.166 | +7.201 (2) · LightGBM +3.663 | +5.676 (2) · ensemble +3.467 | +6.31 (2).
7. **XGBoost drivers** (fold-0 model; margin truth − rank 1 -2.373): -0.476 `gapmax___e5` (-3.335 | 0) · -0.437 `gaptop1___e5` (-3.335 | 0) · -0.272 `rank___sP` (2 | 1) · -0.232 `gapmax___sP` (-2.536 | 0) · -0.213 `rank__log_candidate_count` (2 | 1) · -0.189 `gaptop1__pop_e1` (-6.57 | 0).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: Cff81774f (catalogue, incumbent rank 1) · ★C31df03bd (catalogue, incumbent rank 2) · C8f59f3c3 (catalogue, incumbent rank 3).
9. **Outcome**: rank 2 → **2**; RR@25 0.5 → **0.5**.

#### Q45eb17c3 · class1 · B unchanged · R3TRAIN · fold 0
1. **Query and pool**: 534 pool rows (`n_cand` 534), 2 spectra; catalogue 9 · expansion 379 · PubChem 146. The truth enters through **catalogue** at test time.
2. **Incumbent order**: truth at rank **1** (score 6.456, gap to rank 1 0). Top 3: ★Cc54f8db3 (catalogue, 6.456) · Ceb87c127 (expansion, 4.073) · Cc3345735 (expansion, 4.055).
3. **Top-100 cut**: 100 of 534 rows kept; truth inside: **yes**; score at the cut 1.216.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 6.456 | 6.456 (1) · `_sP` 2.253 | 2.253 (1) · `_sB` 1.762 | 1.762 (1) · `_sS` 0.766 | 0.766 (1) · `_sR4b` 2.609 | 2.609 (1) · `dmax` 1 | 1 (1) · `emax` 1 | 1 (1) · `top1cnt` 2 | 2 (1) · `n_hit07` 2 | 2 (1) · `fp_mlp` 0.341 | 0.341 (77) · `analog` 0.691 | 0.691 (1) · `pop_e1` 3.401 | 3.401 (49) · `mass_error_ppm` 2.294 | 2.294 (23) · `v2_int12w` 0.169 | 0.169 (45) · `cut_match_precision` 0.011 | 0.011 (31) · `logp` -2.455 | -2.455 (30) · `tpsa` 453.03 | 453.03 (55).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 1 | 1 · `rank__top1cnt` 1 | 1 · `rank__cut_spectrum_count` 1 | 1 · `rank___e5` 1 | 1 · `gapmax___e5` 0 | 0 · `gaptop1___e5` 0 | 0 · `lag1__coconut` 0 | 0 · `rank___sP` 1 | 1 · `gaptop1___sS` 0 | 0 · `rank__n_hit07` 1 | 1.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +7.228 | +7.228 (1) · CatBoost +7.097 | +7.097 (1) · LightGBM +7.469 | +7.469 (1) · ensemble +7.264 | +7.264 (1).
7. **XGBoost drivers** (fold-0 model; margin truth − rank 1 0): 0 `raw__analog` (0.691 | 0.691) · 0 `raw__coconut` (1 | 1) · 0 `raw__mass_error_ppm` (2.294 | 2.294) · 0 `raw__logp` (-2.455 | -2.455) · 0 `raw__tpsa` (453.03 | 453.03) · 0 `raw__hbd` (14 | 14).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: ★Cc54f8db3 (catalogue, incumbent rank 1) · Ceb87c127 (expansion, incumbent rank 2) · C7a7aec93 (expansion, incumbent rank 4).
9. **Outcome**: rank 1 → **1**; RR@25 1 → **1**.

### class1 · C worsened (15 of 47 groups)

#### Qf28a5378 · class1 · C worsened · R3TRAIN · fold 4
1. **Query and pool**: 491 pool rows (`n_cand` 703), 2 spectra; catalogue 69 · expansion 129 · PubChem 293. The truth enters through **catalogue** at test time.
2. **Incumbent order**: truth at rank **2** (score 5.963, gap to rank 1 -1.123). Top 3: Ce19b7f8b (catalogue, 7.086) · ★Cb03c3a86 (catalogue, 5.963) · C3512c563 (PubChem, 5.075).
3. **Top-100 cut**: 100 of 491 rows kept; truth inside: **yes**; score at the cut 0.634.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 5.963 | 7.086 (2) · `_sP` -0.243 | 2.876 (2) · `_sB` -1.393 | 2.374 (6) · `_sS` -1.687 | 1.829 (8) · `_sR4b` 0.838 | 3.264 (9) · `dmax` 0.724 | 0.889 (2) · `emax` 0.691 | 0.83 (2) · `top1cnt` 0 | 2 (2) · `n_hit07` 1 | 2 (2) · `fp_mlp` 0.506 | 0.821 (6) · `analog` 0.343 | 0.417 (2) · `pop_e1` 13.465 | 9.884 (1) · `mass_error_ppm` 0.095 | 0.095 (4) · `v2_int12w` 0.77 | 0.77 (9) · `cut_match_precision` 0.125 | 0.125 (2) · `logp` 1.674 | 1.674 (15) · `tpsa` 98.22 | 98.22 (11).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 2 | 1 · `rank__top1cnt` 2 | 1 · `rank__cut_spectrum_count` 2 | 1 · `rank___e5` 2 | 1 · `gapmax___e5` -1.123 | 0 · `gaptop1___e5` -1.123 | 0 · `lag1__coconut` 0 | 0 · `rank___sP` 2 | 1 · `gaptop1___sS` -3.516 | 0 · `rank__n_hit07` 2 | 1.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +3.921 | +5.319 (3) · CatBoost +4.313 | +6.48 (2) · LightGBM +3.871 | +5.398 (3) · ensemble +4.035 | +5.732 (3).
7. **XGBoost drivers** (fold-4 model; margin truth − rank 1 -2.29): -0.527 `rank___sP` (2 | 1) · -0.341 `gapmax___sP` (-3.12 | 0) · -0.288 `gapmax___zS` (-1.564 | 0) · -0.236 `rank___sS` (8 | 1) · -0.193 `gapmax___zP` (-1.583 | 0) · +0.184 `lag1___e5` (-1.123 | 0).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: Ce19b7f8b (catalogue, incumbent rank 1) · C3512c563 (PubChem, incumbent rank 3) · ★Cb03c3a86 (catalogue, incumbent rank 2).
9. **Outcome**: rank 2 → **3**; RR@25 0.5 → **0.333**.

#### Q1d21e643 · class1 · C worsened · R3TRAIN · fold 3
1. **Query and pool**: 1086 pool rows (`n_cand` 1329), 1 spectrum; catalogue 67 · expansion 749 · PubChem 270. The truth enters through **catalogue** at test time.
2. **Incumbent order**: truth at rank **2** (score 5.6, gap to rank 1 -0.082). Top 3: C3869fee3 (catalogue, 5.682) · ★C5c8bdb73 (catalogue, 5.6) · C545d1e9f (catalogue, 5.21).
3. **Top-100 cut**: 100 of 1086 rows kept; truth inside: **yes**; score at the cut 1.587.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 5.6 | 5.472 (1) · `_sP` 0.942 | 1.564 (3) · `_sB` 0.104 | 1.424 (3) · `_sS` 0.421 | 0.22 (2) · `_sR4b` 2.802 | 2.006 (1) · `dmax` 0.917 | 0 (1) · `emax` 0.82 | 0 (1) · `top1cnt` 1 | 0 (1) · `n_hit07` 1 | 0 (1) · `fp_mlp` 0.233 | 0.235 (11) · `analog` 0.447 | 0.418 (1) · `pop_e1` 3.664 | 2.639 (18) · `mass_error_ppm` 0.908 | 0.908 (1) · `v2_int12w` 0.792 | 0.821 (67) · `cut_match_precision` 0 | 0 (45) · `logp` 3.345 | 3.345 (10) · `tpsa` 119.73 | 119.73 (82).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 2 | 1 · `rank__top1cnt` 1 | 2 · `rank__cut_spectrum_count` 2 | 1 · `rank___e5` 1 | 2 · `gapmax___e5` 0 | -0.128 · `gaptop1___e5` 0.128 | 0 · `lag1__coconut` 0 | 0 · `rank___sP` 3 | 2 · `gaptop1___sS` 0.202 | 0 · `rank__n_hit07` 1 | 2.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +2.768 | +3.54 (5) · CatBoost +4.267 | +4.887 (3) · LightGBM +2.51 | +3.893 (5) · ensemble +3.182 | +4.107 (4).
7. **XGBoost drivers** (fold-3 model; margin truth − rank 1 -1.173): -0.261 `raw__dmax` (0.917 | 0) · -0.22 `pow2__library` (0.824 | 1.00e-04) · -0.117 `pow2__dmax` (0.824 | 1.00e-04) · -0.107 `pow2__st_dmax_z` (1065.37 | 0.109) · -0.099 `gapmax___zP` (-0.484 | -0.129) · +0.077 `within__pop_e1` (1.222 | 0.198).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: C3869fee3 (catalogue, incumbent rank 1) · C95406a39 (PubChem, incumbent rank 5) · C545d1e9f (catalogue, incumbent rank 3).
9. **Outcome**: rank 2 → **4**; RR@25 0.5 → **0.25**.

#### Qb2454c2a · class1 · C worsened · R3TRAIN · fold 2
1. **Query and pool**: 897 pool rows (`n_cand` 1061), 2 spectra; catalogue 513 · expansion 290 · PubChem 94. The truth enters through **catalogue** at test time.
2. **Incumbent order**: truth at rank **10** (score 2.742, gap to rank 1 -2.647). Top 3: C036fb07b (catalogue, 5.389) · C3a177549 (catalogue, 3.53) · Ce0bf7b7c (catalogue, 3.426).
3. **Top-100 cut**: 100 of 897 rows kept; truth inside: **yes**; score at the cut 1.565.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 2.675 | 5.389 (8) · `_sP` -4.018 | -2.552 (21) · `_sB` -5.837 | -0.309 (68) · `_sS` -8.05 | -0.589 (95) · `_sR4b` -1.583 | 1.487 (12) · `dmax` 0.357 | 0.535 (3) · `emax` 0 | 0.483 (3) · `top1cnt` 0 | 0 (1) · `n_hit07` 0 | 0 (1) · `fp_mlp` 0.285 | 0.292 (7) · `analog` 0.129 | 0.237 (81) · `pop_e1` 6.633 | 4.977 (8) · `mass_error_ppm` 0.012 | 0.012 (1) · `v2_int12w` 0.021 | 0.04 (60) · `cut_match_precision` 0 | 0.014 (14) · `logp` 4.567 | 4.855 (30) · `tpsa` 57.53 | 54.37 (6).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 10 | 1 · `rank__top1cnt` 10 | 1 · `rank__cut_spectrum_count` 10 | 1 · `rank___e5` 8 | 1 · `gapmax___e5` -2.713 | 0 · `gaptop1___e5` -2.713 | 0 · `lag1__coconut` 0 | 0 · `rank___sP` 21 | 1 · `gaptop1___sS` -7.461 | 0 · `rank__n_hit07` 10 | 1.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +1.267 | +4.137 (11) · CatBoost +0.934 | +7.241 (10) · LightGBM +0.863 | +5.216 (16) · ensemble +1.021 | +5.531 (12).
7. **XGBoost drivers** (fold-2 model; margin truth − rank 1 -3.771): -0.597 `rank___sP` (21 | 1) · -0.48 `rank__loss_intensity_coverage` (10 | 1) · -0.424 `rank___sS` (95 | 1) · -0.407 `gapmax___e5` (-2.713 | 0) · -0.35 `rank___e5` (8 | 1) · -0.322 `gapmax___sS` (-7.461 | 0).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: C036fb07b (catalogue, incumbent rank 1) · C3a177549 (catalogue, incumbent rank 2) · C14607d64 (catalogue, incumbent rank 4).
9. **Outcome**: rank 10 → **12**; RR@25 0.1 → **0.083**.

#### Q7765b80d · class1 · C worsened · R3TRAIN · fold 0
1. **Query and pool**: 1302 pool rows (`n_cand` 1543), 1 spectrum; catalogue 619 · expansion 453 · PubChem 230. The truth enters through **catalogue** at test time.
2. **Incumbent order**: truth at rank **25** (score 2.483, gap to rank 1 -0.941). Top 3: C9b914dbf (catalogue, 3.425) · Cac9fad38 (catalogue, 3.157) · C594448fb (catalogue, 3.151).
3. **Top-100 cut**: 100 of 1302 rows kept; truth inside: **yes**; score at the cut 2.021.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 2.483 | 3.215 (15) · `_sP` -1.576 | -0.084 (43) · `_sB` -3.632 | -0.949 (55) · `_sS` -5.317 | -2.097 (83) · `_sR4b` -0.495 | 0.412 (37) · `dmax` 0 | 0 (2) · `emax` 0 | 0 (1) · `top1cnt` 0 | 0 (1) · `n_hit07` 0 | 0 (1) · `fp_mlp` 0.148 | 0.163 (64) · `analog` 0.115 | 0.132 (75) · `pop_e1` 5.247 | 3.258 (14) · `mass_error_ppm` 1.139 | 1.139 (1) · `v2_int12w` 0.035 | 0.58 (26) · `cut_match_precision` 0.042 | 0.033 (22) · `logp` 3.58 | 3.904 (51) · `tpsa` 74.6 | 66.76 (15).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 25 | 1 · `rank__top1cnt` 25 | 1 · `rank__cut_spectrum_count` 25 | 1 · `rank___e5` 15 | 1 · `gapmax___e5` -0.731 | 0 · `gaptop1___e5` -0.731 | 0 · `lag1__coconut` 0 | 0 · `rank___sP` 43 | 1 · `gaptop1___sS` -3.22 | 0 · `rank__n_hit07` 25 | 1.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +0.442 | +2.943 (26) · CatBoost +0.567 | +4.531 (23) · LightGBM -0.147 | +4.258 (50) · ensemble +0.287 | +3.91 (32).
7. **XGBoost drivers** (fold-0 model; margin truth − rank 1 -2.359): -1.047 `rank__log_candidate_count` (25 | 1) · -0.475 `rank___sP` (43 | 1) · -0.322 `rank__top1cnt` (25 | 1) · -0.23 `rank___e5` (15 | 1) · -0.208 `rank__cut_spectrum_count` (25 | 1) · -0.146 `pow4___zR4s` (0 | 5.289).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: C9b914dbf (catalogue, incumbent rank 1) · Cac9fad38 (catalogue, incumbent rank 2) · C3dcd82e7 (catalogue, incumbent rank 8).
9. **Outcome**: rank 25 → **32**; RR@25 0.04 → **0**.

#### Q0548832c · class1 · C worsened · R3DEV · fold 3
1. **Query and pool**: 783 pool rows (`n_cand` 1022), 3 spectra; catalogue 181 · expansion 460 · PubChem 142. The truth enters through **catalogue** at test time.
2. **Incumbent order**: truth at rank **2** (score 5.434, gap to rank 1 -0.004). Top 3: Ceea01a16 (catalogue, 5.438) · ★Cf04c55f1 (catalogue, 5.434) · Cb29e6df8 (catalogue, 4.546).
3. **Top-100 cut**: 100 of 783 rows kept; truth inside: **yes**; score at the cut 1.738.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 5.262 | 5.371 (2) · `_sP` 0.216 | 0.495 (2) · `_sB` -0.758 | -1.665 (1) · `_sS` -0.893 | -2.48 (1) · `_sR4b` 2.161 | 0.827 (1) · `dmax` 0.922 | 0.838 (1) · `emax` 0.693 | 0.741 (2) · `top1cnt` 2 | 0 (1) · `n_hit07` 3 | 1 (1) · `fp_mlp` 0.375 | 0.363 (1) · `analog` 0.335 | 0.236 (1) · `pop_e1` 7.293 | 11.679 (25) · `mass_error_ppm` 1.46 | 1.46 (1) · `v2_int12w` 0.345 | 0.388 (76) · `cut_match_precision` 0.056 | 0.021 (21) · `logp` 1.577 | 1.612 (33) · `tpsa` 55.76 | 55.76 (48).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 2 | 1 · `rank__top1cnt` 1 | 2 · `rank__cut_spectrum_count` 2 | 1 · `rank___e5` 2 | 1 · `gapmax___e5` -0.109 | 0 · `gaptop1___e5` -0.109 | 0 · `lag1__coconut` 0 | 0 · `rank___sP` 2 | 1 · `gaptop1___sS` 1.587 | 0 · `rank__n_hit07` 1 | 2.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +1.432 | +2.99 (8) · CatBoost +3.493 | +5.11 (3) · LightGBM +2.333 | +2.919 (4) · ensemble +2.419 | +3.673 (4).
7. **XGBoost drivers** (fold-3 model; margin truth − rank 1 -1.9): -0.468 `gaptop1__v2_loghyp` (0.175 | 0) · -0.376 `rank___sP` (2 | 1) · +0.294 `rank___sS` (1 | 3) · -0.217 `gaptop1__pop_e1` (-4.386 | 0) · -0.145 `rank__log_candidate_count` (2 | 1) · -0.119 `rank__loss_intensity_coverage` (2 | 1).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: Ceea01a16 (catalogue, incumbent rank 1) · Cb29e6df8 (catalogue, incumbent rank 3) · C7a4c015a (expansion, incumbent rank 4).
9. **Outcome**: rank 2 → **4**; RR@25 0.5 → **0.25**.

#### Q2c85ca14 · class1 · C worsened · R3TRAIN · fold 2
1. **Query and pool**: 353 pool rows (`n_cand` 575), 2 spectra; catalogue 48 · expansion 53 · PubChem 252. The truth enters through **catalogue** at test time.
2. **Incumbent order**: truth at rank **15** (score 2.236, gap to rank 1 -1.196). Top 3: C8eceb350 (catalogue, 3.432) · C2cc936ba (catalogue, 3.418) · C4383873b (catalogue, 3.362).
3. **Top-100 cut**: 100 of 353 rows kept; truth inside: **yes**; score at the cut 1.204.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 2.139 | 3.344 (15) · `_sP` -1.067 | -0.656 (12) · `_sB` -2.558 | -3.23 (7) · `_sS` -3.433 | -3.1 (74) · `_sR4b` -0.157 | 0.264 (70) · `dmax` 0 | 0 (2) · `emax` 0 | 0 (1) · `top1cnt` 0 | 0 (1) · `n_hit07` 0 | 0 (2) · `fp_mlp` 0.155 | 0.17 (48) · `analog` 0.072 | 0.037 (11) · `pop_e1` 3.951 | 11.088 (50) · `mass_error_ppm` 0.082 | 0.082 (1) · `v2_int12w` 0.6 | 0.6 (65) · `cut_match_precision` 0 | 0 (64) · `logp` 2.615 | 2.765 (73) · `tpsa` 30.21 | 40.46 (53).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 15 | 1 · `rank__top1cnt` 15 | 1 · `rank__cut_spectrum_count` 15 | 1 · `rank___e5` 15 | 3 · `gapmax___e5` -1.279 | -0.074 · `gaptop1___e5` -1.205 | 0 · `lag1__coconut` 1 | 0 · `rank___sP` 12 | 10 · `gaptop1___sS` -0.333 | 0 · `rank__n_hit07` 16 | 2.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +0.378 | +2.297 (34) · CatBoost -0.281 | +3.394 (47) · LightGBM +0.052 | +2.419 (39) · ensemble +0.05 | +2.703 (40).
7. **XGBoost drivers** (fold-2 model; margin truth − rank 1 -2.713): -0.822 `rank__loss_intensity_coverage` (15 | 1) · -0.306 `rank__log_candidate_count` (15 | 1) · -0.295 `rank___e5` (15 | 3) · -0.171 `rank__pop_e1` (50 | 5) · +0.12 `rank___sP` (12 | 10) · -0.118 `triple__pop_e1*_sP*_zP` (-1.693 | 22.813).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: C8eceb350 (catalogue, incumbent rank 1) · C45c0e02c (catalogue, incumbent rank 4) · C4383873b (catalogue, incumbent rank 3).
9. **Outcome**: rank 15 → **40**; RR@25 0.067 → **0**.

#### Qf44f1fd8 · class1 · C worsened · R3DEV · fold 1
1. **Query and pool**: 658 pool rows (`n_cand` 669), 3 spectra; catalogue 66 · expansion 340 · PubChem 252. The truth enters through **catalogue** at test time.
2. **Incumbent order**: truth at rank **12** (score 2.779, gap to rank 1 -0.641). Top 3: C04b670d5 (catalogue, 3.42) · Cfc705f7d (catalogue, 3.355) · C29722ccf (catalogue, 3.298).
3. **Top-100 cut**: 100 of 658 rows kept; truth inside: **yes**; score at the cut 1.268.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 2.779 | 3.21 (7) · `_sP` -2.308 | -2.212 (11) · `_sB` -2.924 | -1.94 (21) · `_sS` -5.099 | -4.048 (50) · `_sR4b` -0.277 | 0.072 (19) · `dmax` 0 | 0 (1) · `emax` 0 | 0 (1) · `top1cnt` 0 | 0 (1) · `n_hit07` 0 | 0 (1) · `fp_mlp` 0.32 | 0.337 (53) · `analog` 0.1 | 0.101 (14) · `pop_e1` 4.828 | 6.131 (15) · `mass_error_ppm` 4.431 | 4.431 (1) · `v2_int12w` 0 | 0 (1) · `cut_match_precision` 0 | 0 (1) · `logp` -1.056 | -1.056 (43) · `tpsa` 318.37 | 318.37 (1).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 12 | 1 · `rank__top1cnt` 12 | 1 · `rank__cut_spectrum_count` 12 | 1 · `rank___e5` 7 | 1 · `gapmax___e5` -0.431 | 0 · `gaptop1___e5` -0.431 | 0 · `lag1__coconut` 0 | 0 · `rank___sP` 11 | 8 · `gaptop1___sS` -1.051 | 0 · `rank__n_hit07` 12 | 1.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +1.464 | +1.969 (15) · CatBoost +1.179 | +2.901 (14) · LightGBM +1.755 | +2.655 (9) · ensemble +1.466 | +2.508 (13).
7. **XGBoost drivers** (fold-1 model; margin truth − rank 1 -0.753): -1.309 `rank__log_candidate_count` (12 | 1) · +0.229 `pow2__v2_int1` (0 | 0) · +0.205 `pow2__v2_precision` (0 | 0) · -0.182 `rank__cut_spectrum_count` (12 | 1) · +0.177 `lag1__pop_e1` (1.273 | 0) · +0.128 `gapmax___e5` (-0.431 | 0).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: C04b670d5 (catalogue, incumbent rank 1) · Ccb6c07fc (expansion, incumbent rank 20) · C82157e23 (expansion, incumbent rank 7).
9. **Outcome**: rank 12 → **13**; RR@25 0.083 → **0.077**.

#### Q395d6399 · class1 · C worsened · R3TRAIN · fold 1
1. **Query and pool**: 341 pool rows (`n_cand` 693), 4 spectra; catalogue 52 · expansion 28 · PubChem 261. The truth enters through **catalogue** at test time.
2. **Incumbent order**: truth at rank **6** (score 2.956, gap to rank 1 -0.498). Top 3: Cdd85f9f3 (catalogue, 3.454) · C0d5fcb82 (catalogue, 3.448) · C123dd862 (catalogue, 3.197).
3. **Top-100 cut**: 100 of 341 rows kept; truth inside: **yes**; score at the cut 0.746.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 2.956 | 3.454 (5) · `_sP` -4.173 | -4.152 (18) · `_sB` -3.776 | -3.155 (4) · `_sS` -4.584 | -3.828 (24) · `_sR4b` -1.13 | -1.152 (10) · `dmax` 0 | 0 (1) · `emax` 0 | 0 (1) · `top1cnt` 0 | 0 (1) · `n_hit07` 0 | 0 (1) · `fp_mlp` 0.112 | 0.116 (18) · `analog` 0.098 | 0.087 (61) · `pop_e1` 5.778 | 7.539 (40) · `mass_error_ppm` 20.152 | 20.152 (1) · `v2_int12w` 0.011 | 0.011 (1) · `cut_match_precision` 0.014 | 0.021 (2) · `logp` 0.602 | 0.603 (30) · `tpsa` 49.33 | 49.33 (33).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 6 | 1 · `rank__top1cnt` 6 | 1 · `rank__cut_spectrum_count` 6 | 1 · `rank___e5` 5 | 1 · `gapmax___e5` -0.498 | 0 · `gaptop1___e5` -0.498 | 0 · `lag1__coconut` 0 | 0 · `rank___sP` 18 | 16 · `gaptop1___sS` -0.756 | 0 · `rank__n_hit07` 6 | 1.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +1.028 | +2.208 (16) · CatBoost +1.245 | +3.582 (12) · LightGBM +0.86 | +2.067 (20) · ensemble +1.044 | +2.619 (15).
7. **XGBoost drivers** (fold-1 model; margin truth − rank 1 -1.735): -0.546 `rank__log_candidate_count` (6 | 1) · -0.158 `pair___e5*pop_e1` (0.83 | 4.364) · -0.119 `triple__pop_e1*_sS*_zS` (0.177 | 3.853) · -0.111 `within__pop_e1` (0.623 | 2.385) · -0.097 `lag1__pop_e1` (-0.891 | 0) · -0.085 `gaptop1__pop_e1` (-1.761 | 0).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: Cdd85f9f3 (catalogue, incumbent rank 1) · C0d5fcb82 (catalogue, incumbent rank 2) · Cb703903d (catalogue, incumbent rank 18).
9. **Outcome**: rank 6 → **15**; RR@25 0.167 → **0.067**.

#### Q93309fe9 · class1 · C worsened · R3TRAIN · fold 3
1. **Query and pool**: 2544 pool rows (`n_cand` 2777), 3 spectra; catalogue 483 · expansion 1764 · PubChem 297. The truth enters through **catalogue** at test time.
2. **Incumbent order**: truth at rank **4** (score 4.057, gap to rank 1 -0.628). Top 3: C14907e68 (catalogue, 4.686) · C4f401396 (catalogue, 4.395) · C53f1133c (catalogue, 4.066).
3. **Top-100 cut**: 100 of 2544 rows kept; truth inside: **yes**; score at the cut 2.132.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 3.847 | 4.686 (8) · `_sP` -3.698 | -4.41 (3) · `_sB` -2.499 | -4.74 (2) · `_sS` -5.255 | -5.582 (50) · `_sR4b` -0.845 | -0.976 (30) · `dmax` 0 | 0 (1) · `emax` 0 | 0 (1) · `top1cnt` 0 | 0 (1) · `n_hit07` 0 | 0 (1) · `fp_mlp` 0.124 | 0.114 (15) · `analog` 0.132 | 0.144 (39) · `pop_e1` 6.813 | 15.777 (10) · `mass_error_ppm` 13.131 | 21.265 (4) · `v2_int12w` 0.147 | 0 (39) · `cut_match_precision` 0.012 | 0 (52) · `logp` 2.3 | 3.069 (59) · `tpsa` 110.13 | 65.56 (16).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 4 | 1 · `rank__top1cnt` 4 | 1 · `rank__cut_spectrum_count` 4 | 1 · `rank___e5` 8 | 1 · `gapmax___e5` -0.839 | 0 · `gaptop1___e5` -0.839 | 0 · `lag1__coconut` 0 | 0 · `rank___sP` 3 | 20 · `gaptop1___sS` 0.327 | 0 · `rank__n_hit07` 4 | 1.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +1.467 | +0.985 (10) · CatBoost +2.391 | +3.323 (6) · LightGBM +1.077 | +1.047 (15) · ensemble +1.645 | +1.785 (9).
7. **XGBoost drivers** (fold-3 model; margin truth − rank 1 +0.615): +0.245 `lag1___e5` (-0.219 | 0) · +0.231 `rank___sP` (3 | 20) · +0.214 `rank__cut_applicable` (3 | 95) · +0.205 `raw__pop_e1` (6.813 | 15.777) · -0.179 `gaptop1__pop_e1` (-8.964 | 0) · +0.125 `rank__loss_intensity_coverage` (52 | 51).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: C14907e68 (catalogue, incumbent rank 1) · C53f1133c (catalogue, incumbent rank 3) · C1e84aefa (expansion, incumbent rank 6).
9. **Outcome**: rank 4 → **9**; RR@25 0.25 → **0.111**.

#### Q754b2512 · class1 · C worsened · R3TRAIN · fold 0
1. **Query and pool**: 692 pool rows (`n_cand` 890), 4 spectra; catalogue 143 · expansion 258 · PubChem 291. The truth enters through **catalogue** at test time.
2. **Incumbent order**: truth at rank **3** (score 3.604, gap to rank 1 -0.155). Top 3: Cb966b908 (catalogue, 3.759) · Cca902a60 (catalogue, 3.647) · ★Cccc4fe0c (catalogue, 3.604).
3. **Top-100 cut**: 100 of 692 rows kept; truth inside: **yes**; score at the cut 1.42.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 3.394 | 3.549 (3) · `_sP` -2.814 | -2.187 (12) · `_sB` -4.461 | -3.725 (22) · `_sS` -6.531 | -4.729 (36) · `_sR4b` -1.388 | -1.176 (21) · `dmax` 0 | 0 (1) · `emax` 0 | 0 (1) · `top1cnt` 0 | 0 (1) · `n_hit07` 0 | 0 (1) · `fp_mlp` 0.178 | 0.186 (14) · `analog` 0.08 | 0.078 (65) · `pop_e1` 8.748 | 6.397 (3) · `mass_error_ppm` 10.268 | 10.268 (1) · `v2_int12w` 0 | 0 (7) · `cut_match_precision` 0 | 0 (1) · `logp` 4.795 | 4.054 (55) · `tpsa` 97.99 | 101.15 (20).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 3 | 1 · `rank__top1cnt` 3 | 1 · `rank__cut_spectrum_count` 3 | 1 · `rank___e5` 3 | 1 · `gapmax___e5` -0.155 | 0 · `gaptop1___e5` -0.155 | 0 · `lag1__coconut` 0 | 0 · `rank___sP` 12 | 5 · `gaptop1___sS` -1.802 | 0 · `rank__n_hit07` 3 | 1.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +2.536 | +3.614 (6) · CatBoost +2.862 | +4.523 (5) · LightGBM +2.286 | +3.524 (5) · ensemble +2.561 | +3.887 (5).
7. **XGBoost drivers** (fold-0 model; margin truth − rank 1 -1.132): -0.346 `rank__log_candidate_count` (3 | 1) · +0.16 `rank__pop_e1` (3 | 4) · -0.157 `rank___sP` (12 | 5) · -0.126 `gaptop1___sS` (-1.802 | 0) · -0.113 `pair__pop_e1*_sS` (0.784 | 7.059) · -0.094 `pair__pop_e1*_zS` (0.45 | 4.051).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: Cb966b908 (catalogue, incumbent rank 1) · Cca902a60 (catalogue, incumbent rank 2) · Cd4c910e5 (catalogue, incumbent rank 4).
9. **Outcome**: rank 3 → **5**; RR@25 0.333 → **0.2**.

#### Q24bee043 · class1 · C worsened · R3TRAIN · fold 4
1. **Query and pool**: 469 pool rows (`n_cand` 706), 2 spectra; catalogue 122 · expansion 76 · PubChem 271. The truth enters through **catalogue** at test time.
2. **Incumbent order**: truth at rank **2** (score 4.699, gap to rank 1 -0.996). Top 3: C4c15887e (catalogue, 5.695) · ★Cc820d81c (catalogue, 4.699) · C240ee884 (catalogue, 4.096).
3. **Top-100 cut**: 100 of 469 rows kept; truth inside: **yes**; score at the cut 0.988.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 4.489 | 5.695 (2) · `_sP` 0.623 | 1.368 (5) · `_sB` -0.914 | -0.276 (2) · `_sS` -1.212 | -0.773 (3) · `_sR4b` 0.856 | 0.657 (1) · `dmax` 0 | 0.682 (2) · `emax` 0 | 0 (1) · `top1cnt` 0 | 0 (1) · `n_hit07` 0 | 0 (1) · `fp_mlp` 0.179 | 0.203 (16) · `analog` 0.091 | 0.096 (88) · `pop_e1` 7.535 | 14.196 (9) · `mass_error_ppm` 0.428 | 0.428 (1) · `v2_int12w` 0.498 | 0.507 (7) · `cut_match_precision` 0.1 | 0.25 (16) · `logp` 3.272 | 2.656 (55) · `tpsa` 39.26 | 23.55 (6).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 2 | 1 · `rank__top1cnt` 2 | 1 · `rank__cut_spectrum_count` 2 | 1 · `rank___e5` 2 | 1 · `gapmax___e5` -1.206 | 0 · `gaptop1___e5` -1.206 | 0 · `lag1__coconut` 0 | 0 · `rank___sP` 5 | 1 · `gaptop1___sS` -0.439 | 0 · `rank__n_hit07` 2 | 1.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +2.744 | +3.987 (3) · CatBoost +3.658 | +5.925 (3) · LightGBM +2.546 | +4.919 (3) · ensemble +2.982 | +4.944 (3).
7. **XGBoost drivers** (fold-4 model; margin truth − rank 1 -1.724): -0.277 `rank___sP` (5 | 1) · -0.267 `gaptop1__pop_e1` (-6.662 | 0) · +0.264 `raw__pop_e1` (7.535 | 14.196) · -0.206 `gaptop1__hbd` (2 | 0) · -0.161 `rank__logp` (55 | 94) · -0.158 `gapmax___e5` (-1.206 | 0).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: C4c15887e (catalogue, incumbent rank 1) · C240ee884 (catalogue, incumbent rank 3) · ★Cc820d81c (catalogue, incumbent rank 2).
9. **Outcome**: rank 2 → **3**; RR@25 0.5 → **0.333**.

#### Q28611c4f · class1 · C worsened · R3DEV · fold 2
1. **Query and pool**: 522 pool rows (`n_cand` 522), 2 spectra; catalogue 28 · expansion 233 · PubChem 261. The truth enters through **catalogue** at test time.
2. **Incumbent order**: truth at rank **2** (score 4.746, gap to rank 1 -0.237). Top 3: C445a8bb8 (expansion, 4.983) · ★C65e6ea0a (catalogue, 4.746) · C267f94a9 (catalogue, 4.584).
3. **Top-100 cut**: 100 of 522 rows kept; truth inside: **yes**; score at the cut 0.482.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 4.536 | 4.983 (2) · `_sP` -2.287 | -1.157 (9) · `_sB` -3.077 | -2.357 (7) · `_sS` -4.186 | -0.966 (8) · `_sR4b` 0.751 | 1.233 (6) · `dmax` 0.557 | 0 (1) · `emax` 0 | 0 (1) · `top1cnt` 0 | 0 (1) · `n_hit07` 0 | 0 (1) · `fp_mlp` 0.353 | 0.404 (17) · `analog` 0.252 | 0.285 (9) · `pop_e1` 5.438 | 2.912 (4) · `mass_error_ppm` 0.348 | 0.348 (51) · `v2_int12w` 0.022 | 0.199 (72) · `cut_match_precision` 0 | 0 (6) · `logp` -1.602 | -1.602 (68) · `tpsa` 388.04 | 388.04 (2).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 2 | 1 · `rank__top1cnt` 2 | 1 · `rank__cut_spectrum_count` 2 | 1 · `rank___e5` 2 | 1 · `gapmax___e5` -0.447 | 0 · `gaptop1___e5` -0.447 | 0 · `lag1__coconut` 1 | 0 · `rank___sP` 9 | 1 · `gaptop1___sS` -3.22 | 0 · `rank__n_hit07` 2 | 1.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +2.356 | +3.686 (4) · CatBoost +2.992 | +5.008 (3) · LightGBM +2.619 | +3.969 (4) · ensemble +2.655 | +4.221 (4).
7. **XGBoost drivers** (fold-2 model; margin truth − rank 1 -2.607): -0.62 `rank___sP` (9 | 1) · -0.497 `rank___sS` (8 | 1) · -0.261 `within__coconut` (0.89 | -0.11) · -0.2 `gaptop1__st_v2_precision_z` (-1.328 | 0) · -0.166 `gapmax___sS` (-3.22 | 0) · +0.152 `lag1___e5` (-0.447 | 0).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: C445a8bb8 (expansion, incumbent rank 1) · Ca7abe836 (expansion, incumbent rank 5) · C26c318fb (expansion, incumbent rank 10).
9. **Outcome**: rank 2 → **4**; RR@25 0.5 → **0.25**.

#### Q82cde968 · class1 · C worsened · R3DEV · fold 3
1. **Query and pool**: 849 pool rows (`n_cand` 1097), 4 spectra; catalogue 244 · expansion 326 · PubChem 279. The truth enters through **catalogue** at test time.
2. **Incumbent order**: truth at rank **2** (score 7.354, gap to rank 1 -0.012). Top 3: Ccfe75705 (catalogue, 7.367) · ★C707e3273 (catalogue, 7.354) · C98ab9f8a (catalogue, 6.247).
3. **Top-100 cut**: 100 of 849 rows kept; truth inside: **yes**; score at the cut 1.61.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 7.294 | 7.335 (2) · `_sP` -1.066 | -0.849 (3) · `_sB` -1.827 | -1.616 (3) · `_sS` -2.589 | -2.715 (2) · `_sR4b` 1.227 | 0.227 (1) · `dmax` 0.807 | 0 (1) · `emax` 0 | 0 (1) · `top1cnt` 1 | 0 (1) · `n_hit07` 1 | 0 (1) · `fp_mlp` 0.249 | 0.293 (21) · `analog` 0.124 | 0.107 (1) · `pop_e1` 14.881 | 16.808 (3) · `mass_error_ppm` 0.088 | 0.088 (3) · `v2_int12w` 0.371 | 0.127 (8) · `cut_match_precision` 0.047 | 0 (4) · `logp` -2.364 | -2.687 (37) · `tpsa` 159.25 | 159.51 (42).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 2 | 1 · `rank__top1cnt` 1 | 2 · `rank__cut_spectrum_count` 2 | 1 · `rank___e5` 2 | 1 · `gapmax___e5` -0.041 | 0 · `gaptop1___e5` -0.041 | 0 · `lag1__coconut` 0 | 0 · `rank___sP` 3 | 2 · `gaptop1___sS` 0.125 | 0 · `rank__n_hit07` 1 | 2.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +3.175 | +3.03 (1) · CatBoost +4.039 | +4.863 (3) · LightGBM +3.226 | +3.08 (2) · ensemble +3.48 | +3.658 (3).
7. **XGBoost drivers** (fold-3 model; margin truth − rank 1 +0.243): -0.256 `raw__dmax` (0.807 | 0) · +0.233 `raw__fp_mlp_gap` (-0.052 | -0.007) · +0.207 `gapmax__st_fp_mlp_z` (-1.078 | -0.155) · -0.155 `gaptop1__pop_e1` (-1.927 | 0) · +0.127 `gapmax__fp_mlp` (-0.052 | -0.007) · +0.083 `triple__pop_e1*_sP*_zP` (167.82 | 215.385).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: Ccfe75705 (catalogue, incumbent rank 1) · C98ab9f8a (catalogue, incumbent rank 3) · ★C707e3273 (catalogue, incumbent rank 2).
9. **Outcome**: rank 2 → **3**; RR@25 0.5 → **0.333**.

#### Q6c56d20a · class1 · C worsened · R3DEV · fold 4
1. **Query and pool**: 822 pool rows (`n_cand` 1134), 2 spectra; catalogue 153 · expansion 387 · PubChem 282. The truth enters through **catalogue** at test time.
2. **Incumbent order**: truth at rank **10** (score 2.962, gap to rank 1 -1.132). Top 3: C3de3bc05 (catalogue, 4.093) · C606ff18e (catalogue, 3.385) · C4ad725b0 (catalogue, 3.208).
3. **Top-100 cut**: 100 of 822 rows kept; truth inside: **yes**; score at the cut 1.255.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 2.962 | 4.027 (5) · `_sP` -1.303 | -1.7 (8) · `_sB` -2.555 | -3.303 (10) · `_sS` -4.402 | -4.345 (32) · `_sR4b` 0.405 | -0.534 (10) · `dmax` 0 | 0 (2) · `emax` 0 | 0 (1) · `top1cnt` 0 | 0 (1) · `n_hit07` 0 | 0 (1) · `fp_mlp` 0.172 | 0.139 (16) · `analog` 0.101 | 0.077 (47) · `pop_e1` 4.585 | 14.576 (17) · `mass_error_ppm` 0.95 | 0.95 (1) · `v2_int12w` 0.404 | 0.402 (46) · `cut_match_precision` 0.025 | 0.042 (34) · `logp` 2.649 | 2.486 (44) · `tpsa` 66.76 | 66.76 (29).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 10 | 1 · `rank__top1cnt` 10 | 1 · `rank__cut_spectrum_count` 10 | 1 · `rank___e5` 5 | 1 · `gapmax___e5` -1.065 | 0 · `gaptop1___e5` -1.065 | 0 · `lag1__coconut` 0 | 0 · `rank___sP` 8 | 17 · `gaptop1___sS` -0.057 | 0 · `rank__n_hit07` 10 | 1.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +1.113 | +2.968 (16) · CatBoost +1.16 | +4.72 (13) · LightGBM +0.716 | +2.961 (24) · ensemble +0.996 | +3.55 (16).
7. **XGBoost drivers** (fold-4 model; margin truth − rank 1 -2.348): -0.558 `rank__log_candidate_count` (10 | 1) · -0.501 `rank__top1cnt` (10 | 1) · +0.258 `raw__st_fp_mlp_z` (1.564 | -0.113) · -0.212 `gaptop1__pop_e1` (-9.991 | 0) · +0.207 `raw__pop_e1` (4.585 | 14.576) · -0.191 `rank__pop_e1` (17 | 1).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: C3de3bc05 (catalogue, incumbent rank 1) · C4ad725b0 (catalogue, incumbent rank 3) · C6f6e9536 (PubChem, incumbent rank 45).
9. **Outcome**: rank 10 → **16**; RR@25 0.1 → **0.062**.

#### Q07a36d3f · class1 · C worsened · R3TRAIN · fold 4
1. **Query and pool**: 1416 pool rows (`n_cand` 1597), 3 spectra; catalogue 328 · expansion 973 · PubChem 115. The truth enters through **catalogue** at test time.
2. **Incumbent order**: truth at rank **3** (score 4.566, gap to rank 1 -0.209). Top 3: C1b62e09b (catalogue, 4.775) · Cc8e43c23 (catalogue, 4.637) · ★C9e296b9a (catalogue, 4.566).
3. **Top-100 cut**: 100 of 1416 rows kept; truth inside: **yes**; score at the cut 1.96.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 4.356 | 4.565 (3) · `_sP` 2.582 | 2.248 (2) · `_sB` 0.905 | 1.111 (4) · `_sS` 0.591 | 0.45 (3) · `_sR4b` 2.713 | 1.93 (1) · `dmax` 0.738 | 0 (1) · `emax` 0.626 | 0 (1) · `top1cnt` 1 | 0 (1) · `n_hit07` 1 | 0 (1) · `fp_mlp` 0.344 | 0.348 (2) · `analog` 0.331 | 0.272 (1) · `pop_e1` 7.125 | 9.72 (30) · `mass_error_ppm` 0.488 | 0.488 (1) · `v2_int12w` 0.459 | 0.477 (31) · `cut_match_precision` 0.153 | 0.083 (9) · `logp` 2.708 | 2.813 (47) · `tpsa` 86.99 | 75.99 (6).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 3 | 1 · `rank__top1cnt` 1 | 2 · `rank__cut_spectrum_count` 3 | 1 · `rank___e5` 3 | 1 · `gapmax___e5` -0.209 | 0 · `gaptop1___e5` -0.209 | 0 · `lag1__coconut` 0 | 0 · `rank___sP` 2 | 5 · `gaptop1___sS` 0.14 | 0 · `rank__n_hit07` 1 | 2.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +2.126 | +3.27 (7) · CatBoost +2.934 | +4.276 (5) · LightGBM +2.23 | +3.59 (6) · ensemble +2.43 | +3.712 (5).
7. **XGBoost drivers** (fold-4 model; margin truth − rank 1 -1.597): -0.244 `rank__log_candidate_count` (3 | 1) · -0.178 `gapmax___sR4b` (0 | -0.783) · -0.16 `gaptop1__pop_e1` (-2.595 | 0) · -0.146 `raw__dmax` (0.738 | 0) · -0.132 `gaptop1__hbd` (1 | 0) · +0.12 `rank___sP` (2 | 5).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: C1b62e09b (catalogue, incumbent rank 1) · C84091759 (catalogue, incumbent rank 4) · Cc8e43c23 (catalogue, incumbent rank 2).
9. **Outcome**: rank 3 → **5**; RR@25 0.333 → **0.2**.

### class1 · D beyond the top-100 cut (1 of 1 groups)

#### Qe2b12119 · class1 · D beyond the top-100 cut · R3DEV · fold 0
1. **Query and pool**: 1141 pool rows (`n_cand` 1347), 2 spectra; catalogue 678 · expansion 375 · PubChem 88. The truth enters through **catalogue** at test time.
2. **Incumbent order**: truth at rank **113** (score 1.802, gap to rank 1 -1.875). Top 3: Cf8736994 (catalogue, 3.677) · Cdaf34cd4 (catalogue, 3.606) · Cf210697d (catalogue, 3.385).
3. **Top-100 cut**: 100 of 1141 rows kept; truth inside: **no**; score at the cut 1.925.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 1.802 | 3.467 (98) · `_sP` -1.025 | 0.375 (91) · `_sB` -1.895 | -1.568 (72) · `_sS` -3.828 | -1.713 (89) · `_sR4b` 0.161 | 1.46 (92) · `dmax` 0 | 0 (7) · `emax` 0 | 0 (3) · `top1cnt` 0 | 0 (1) · `n_hit07` 0 | 0 (1) · `fp_mlp` 0.168 | 0.188 (87) · `analog` 0.136 | 0.158 (91) · `pop_e1` 4.19 | 10.743 (29) · `mass_error_ppm` 2.329 | 2.329 (1) · `v2_int12w` 0.484 | 0.43 (7) · `cut_match_precision` 0.098 | 0.25 (92) · `logp` 5.23 | 4.443 (3) · `tpsa` 54.37 | 54.37 (56).
9. **Outcome**: RR@25 0 → 0. incumbent rank 113 > 100: outside the rerank depth; the reranker cannot move it

### class1 · E not in the pool (15 of 93 groups)

#### Q00dd4e50 · class1 · E not in the pool · R3TRAIN · fold 0
1. **Query and pool**: 393 pool rows (`n_cand` 600), 2 spectra; catalogue 35 · expansion 59 · PubChem 299. The truth enters through **catalogue** at test time.
2. **Incumbent order**: no truth row in the pool. Top 3: Ca62a12f0 (PubChem, 5.48) · C13ee5567 (PubChem, 3.97) · Cd9c5c3b5 (PubChem, 3.578).
3. **Top-100 cut**: 100 of 393 rows kept; truth inside: **no**; score at the cut 0.606.
9. **Outcome**: RR@25 0 → 0. no truth row in the pool: no ranking stage can recover it

#### Q802e02fc · class1 · E not in the pool · R3TRAIN · fold 2
1. **Query and pool**: 282 pool rows (`n_cand` 282), 3 spectra; catalogue 98 · expansion 3 · PubChem 181. The truth enters through **catalogue** at test time.
2. **Incumbent order**: no truth row in the pool. Top 3: Cf04e7cea (catalogue, 4.301) · C1c4f3f83 (catalogue, 3.31) · Ca434dd37 (catalogue, 2.617).
3. **Top-100 cut**: 100 of 282 rows kept; truth inside: **no**; score at the cut 0.439.
9. **Outcome**: RR@25 0 → 0. no truth row in the pool: no ranking stage can recover it

#### Qdbc3ca24 · class1 · E not in the pool · R3TRAIN · fold 1
1. **Query and pool**: 426 pool rows (`n_cand` 636), 2 spectra; catalogue 31 · expansion 100 · PubChem 295. The truth enters through **catalogue** at test time.
2. **Incumbent order**: no truth row in the pool. Top 3: C7fe76f2d (PubChem, 6.5) · C158b9bec (expansion, 3.88) · C95b25008 (expansion, 3.755).
3. **Top-100 cut**: 100 of 426 rows kept; truth inside: **no**; score at the cut 0.684.
9. **Outcome**: RR@25 0 → 0. no truth row in the pool: no ranking stage can recover it

#### Q0961106a · class1 · E not in the pool · R3TRAIN · fold 1
1. **Query and pool**: 632 pool rows (`n_cand` 833), 2 spectra; catalogue 202 · expansion 134 · PubChem 296. The truth enters through **catalogue** at test time.
2. **Incumbent order**: no truth row in the pool. Top 3: Cdd972e8c (catalogue, 4.614) · C5d9d28e4 (catalogue, 3.215) · C9a5e3a55 (PubChem, 2.481).
3. **Top-100 cut**: 100 of 632 rows kept; truth inside: **no**; score at the cut 1.294.
9. **Outcome**: RR@25 0 → 0. no truth row in the pool: no ranking stage can recover it

#### Qa8a1f03a · class1 · E not in the pool · R3DEV · fold 1
1. **Query and pool**: 338 pool rows (`n_cand` 582), 1 spectrum; catalogue 11 · expansion 32 · PubChem 295. The truth enters through **catalogue** at test time.
2. **Incumbent order**: no truth row in the pool. Top 3: Ce034de87 (catalogue, 4.743) · C9139fb89 (catalogue, 3.622) · Ca0a8dae2 (catalogue, 3.536).
3. **Top-100 cut**: 100 of 338 rows kept; truth inside: **no**; score at the cut 0.695.
9. **Outcome**: RR@25 0 → 0. no truth row in the pool: no ranking stage can recover it

#### Q72e31d73 · class1 · E not in the pool · R3TRAIN · fold 3
1. **Query and pool**: 139 pool rows (`n_cand` 139), 2 spectra; catalogue 94 · expansion 1 · PubChem 44. The truth enters through **catalogue** at test time.
2. **Incumbent order**: no truth row in the pool. Top 3: Cdd7e24e8 (catalogue, 4.588) · Caaf435de (catalogue, 4.408) · Cbd9aaf62 (catalogue, 4.384).
3. **Top-100 cut**: 100 of 139 rows kept; truth inside: **no**; score at the cut -0.271.
9. **Outcome**: RR@25 0 → 0. no truth row in the pool: no ranking stage can recover it

#### Q85e3cf1d · class1 · E not in the pool · R3TRAIN · fold 4
1. **Query and pool**: 946 pool rows (`n_cand` 1184), 2 spectra; catalogue 46 · expansion 615 · PubChem 285. The truth enters through **catalogue** at test time.
2. **Incumbent order**: no truth row in the pool. Top 3: C7a277bbc (catalogue, 3.668) · Cfcdb156c (catalogue, 3.564) · C25d7c7e9 (catalogue, 2.94).
3. **Top-100 cut**: 100 of 946 rows kept; truth inside: **no**; score at the cut 1.203.
9. **Outcome**: RR@25 0 → 0. no truth row in the pool: no ranking stage can recover it

#### Qec83da7d · class1 · E not in the pool · R3TRAIN · fold 3
1. **Query and pool**: 1062 pool rows (`n_cand` 1281), 2 spectra; catalogue 461 · expansion 309 · PubChem 292. The truth enters through **catalogue** at test time.
2. **Incumbent order**: no truth row in the pool. Top 3: Ceb72fdf1 (catalogue, 3.907) · C02b5cf4f (catalogue, 3.644) · C889e385a (catalogue, 3.171).
3. **Top-100 cut**: 100 of 1062 rows kept; truth inside: **no**; score at the cut 1.869.
9. **Outcome**: RR@25 0 → 0. no truth row in the pool: no ranking stage can recover it

#### Q3f2252da · class1 · E not in the pool · R3TRAIN · fold 3
1. **Query and pool**: 391 pool rows (`n_cand` 591), 1 spectrum; catalogue 76 · expansion 15 · PubChem 300. The truth enters through **catalogue** at test time.
2. **Incumbent order**: no truth row in the pool. Top 3: C11a779ff (catalogue, 3.015) · C9047590a (PubChem, 2.66) · Ca3b766e2 (PubChem, 2.228).
3. **Top-100 cut**: 100 of 391 rows kept; truth inside: **no**; score at the cut 0.956.
9. **Outcome**: RR@25 0 → 0. no truth row in the pool: no ranking stage can recover it

#### Q02b05345 · class1 · E not in the pool · R3DEV · fold 2
1. **Query and pool**: 399 pool rows (`n_cand` 683), 3 spectra; catalogue 18 · expansion 83 · PubChem 298. The truth enters through **catalogue** at test time.
2. **Incumbent order**: no truth row in the pool. Top 3: C04dd3a65 (PubChem, 3.707) · C557972e2 (PubChem, 3.653) · C86c2ddd9 (PubChem, 3.564).
3. **Top-100 cut**: 100 of 399 rows kept; truth inside: **no**; score at the cut 0.681.
9. **Outcome**: RR@25 0 → 0. no truth row in the pool: no ranking stage can recover it

#### Q920f231e · class1 · E not in the pool · R3DEV · fold 1
1. **Query and pool**: 420 pool rows (`n_cand` 620), 2 spectra; catalogue 59 · expansion 61 · PubChem 300. The truth enters through **catalogue** at test time.
2. **Incumbent order**: no truth row in the pool. Top 3: Cdd1a0d38 (catalogue, 3.11) · C62c33bbd (PubChem, 3.089) · Cc7da409a (catalogue, 2.82).
3. **Top-100 cut**: 100 of 420 rows kept; truth inside: **no**; score at the cut 0.877.
9. **Outcome**: RR@25 0 → 0. no truth row in the pool: no ranking stage can recover it

#### Qa47f89b6 · class1 · E not in the pool · R3DEV · fold 4
1. **Query and pool**: 242 pool rows (`n_cand` 242), 4 spectra; catalogue 2 · expansion 7 · PubChem 233. The truth enters through **catalogue** at test time.
2. **Incumbent order**: no truth row in the pool. Top 3: C09df0cfb (PubChem, 3.543) · C40e39676 (PubChem, 3.51) · Ce45d7b15 (catalogue, 2.767).
3. **Top-100 cut**: 100 of 242 rows kept; truth inside: **no**; score at the cut 0.258.
9. **Outcome**: RR@25 0 → 0. no truth row in the pool: no ranking stage can recover it

#### Q8cea86ad · class1 · E not in the pool · R3TRAIN · fold 3
1. **Query and pool**: 92 pool rows (`n_cand` 92), 3 spectra; catalogue 92 · expansion 0 · PubChem 0. The truth enters through **catalogue** at test time.
2. **Incumbent order**: no truth row in the pool. Top 3: C182d5afa (catalogue, 3.641) · Cb5b98839 (catalogue, 2.9) · Cec1bc46e (catalogue, 2.747).
3. **Top-100 cut**: 92 of 92 rows kept; truth inside: **no**; score at the cut -1.459.
9. **Outcome**: RR@25 0 → 0. no truth row in the pool: no ranking stage can recover it

#### Q436e68af · class1 · E not in the pool · R3TRAIN · fold 0
1. **Query and pool**: 650 pool rows (`n_cand` 939), 2 spectra; catalogue 74 · expansion 285 · PubChem 291. The truth enters through **catalogue** at test time.
2. **Incumbent order**: no truth row in the pool. Top 3: C819722b7 (catalogue, 3.533) · C884b733b (PubChem, 3.148) · C97d3fb2d (catalogue, 3.06).
3. **Top-100 cut**: 100 of 650 rows kept; truth inside: **no**; score at the cut 1.451.
9. **Outcome**: RR@25 0 → 0. no truth row in the pool: no ranking stage can recover it

#### Qb8e8578f · class1 · E not in the pool · R3TRAIN · fold 3
1. **Query and pool**: 1017 pool rows (`n_cand` 1263), 2 spectra; catalogue 86 · expansion 658 · PubChem 273. The truth enters through **catalogue** at test time.
2. **Incumbent order**: no truth row in the pool. Top 3: C6a711fed (catalogue, 3.72) · Cff600711 (catalogue, 3.314) · C903a9b05 (catalogue, 3.274).
3. **Top-100 cut**: 100 of 1017 rows kept; truth inside: **no**; score at the cut 1.392.
9. **Outcome**: RR@25 0 → 0. no truth row in the pool: no ranking stage can recover it

## class2

### class2 · A improved (15 of 192 groups)

#### Q01fdfc21 · class2 · A improved · R3TRAIN · fold 1
1. **Query and pool**: 342 pool rows (`n_cand` 544), 1 spectrum; catalogue 31 · expansion 29 · PubChem 282. The truth enters through **catalogue** at test time.
2. **Incumbent order**: truth at rank **20** (score 1.761, gap to rank 1 -1.787). Top 3: C00cb5247 (catalogue, 3.548) · Ca665dd3c (catalogue, 3.241) · C2f249d91 (catalogue, 3.066).
3. **Top-100 cut**: 100 of 342 rows kept; truth inside: **yes**; score at the cut 0.663.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 1.761 | 3.338 (20) · `_sP` -0.354 | 0.37 (11) · `_sB` -5.816 | -3.947 (55) · `_sS` -6.762 | -4.852 (97) · `_sR4b` -1.72 | -0.413 (83) · `dmax` 0 | 0 (1) · `emax` 0 | 0 (1) · `top1cnt` 0 | 0 (1) · `n_hit07` 0 | 0 (1) · `fp_mlp` 0.177 | 0.214 (76) · `analog` 0.21 | 0.23 (99) · `pop_e1` 2.708 | 7.752 (17) · `mass_error_ppm` 1.209 | 1.209 (1) · `v2_int12w` 0.029 | 0.083 (39) · `cut_match_precision` 0 | 0 (3) · `logp` 3.494 | 3.495 (70) · `tpsa` 77.76 | 77.76 (2).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 20 | 1 · `rank__top1cnt` 20 | 1 · `rank__cut_spectrum_count` 20 | 1 · `rank___e5` 20 | 1 · `gapmax___e5` -1.577 | 0 · `gaptop1___e5` -1.577 | 0 · `lag1__coconut` 0 | 0 · `rank___sP` 11 | 2 · `gaptop1___sS` -1.911 | 0 · `rank__n_hit07` 20 | 1.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +1.312 | +3.267 (15) · CatBoost +0.563 | +4.486 (16) · LightGBM +1.215 | +3.235 (15) · ensemble +1.03 | +3.662 (14).
7. **XGBoost drivers** (fold-1 model; margin truth − rank 1 -3.368): -1.435 `rank__log_candidate_count` (20 | 1) · -0.304 `rank__pop_e1` (17 | 3) · -0.273 `rank___sP` (11 | 2) · -0.203 `gaptop1__st_v2_precision_z` (-1.494 | 0) · -0.192 `rank__cut_spectrum_count` (20 | 1) · +0.16 `lag1__pop_e1` (2.015 | 0).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: C00cb5247 (catalogue, incumbent rank 1) · C2f249d91 (catalogue, incumbent rank 3) · Ca665dd3c (catalogue, incumbent rank 2).
9. **Outcome**: rank 20 → **14**; RR@25 0.05 → **0.071**.

#### Q53a46c34 · class2 · A improved · R3TRAIN · fold 1
1. **Query and pool**: 731 pool rows (`n_cand` 928), 1 spectrum; catalogue 144 · expansion 368 · PubChem 219. The truth enters through **catalogue** at test time.
2. **Incumbent order**: truth at rank **4** (score 3.152, gap to rank 1 -0.828). Top 3: C88ea2c8b (expansion, 3.98) · Cda5427d8 (expansion, 3.457) · C7c757790 (catalogue, 3.239).
3. **Top-100 cut**: 100 of 731 rows kept; truth inside: **yes**; score at the cut 1.505.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 2.98 | 3.98 (4) · `_sP` 1.896 | -3.707 (1) · `_sB` -3.382 | -2.084 (12) · `_sS` -4.58 | -2.401 (40) · `_sR4b` -0.832 | 1.547 (64) · `dmax` 0 | 0 (1) · `emax` 0 | 0 (1) · `top1cnt` 0 | 0 (1) · `n_hit07` 0 | 0 (1) · `fp_mlp` 0.206 | 0.284 (86) · `analog` 0.124 | 0.176 (72) · `pop_e1` 5.557 | 13.879 (39) · `mass_error_ppm` 4.07 | 4.07 (1) · `v2_int12w` 0.557 | 0.632 (89) · `cut_match_precision` 0.25 | 0.15 (1) · `logp` 2.655 | 3.091 (82) · `tpsa` 91.67 | 76.74 (1).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 4 | 1 · `rank__top1cnt` 4 | 1 · `rank__cut_spectrum_count` 4 | 1 · `rank___e5` 4 | 1 · `gapmax___e5` -1 | 0 · `gaptop1___e5` -1 | 0 · `lag1__coconut` 0 | 0 · `rank___sP` 1 | 50 · `gaptop1___sS` -2.179 | 0 · `rank__n_hit07` 4 | 1.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +3.1 | +2.194 (1) · CatBoost +3.639 | +4.199 (3) · LightGBM +3.599 | +2.371 (1) · ensemble +3.446 | +2.922 (1).
7. **XGBoost drivers** (fold-1 model; margin truth − rank 1 +1.152): +1.002 `rank___sP` (1 | 50) · +0.604 `gapmax___sP` (0 | -5.604) · -0.438 `rank__pop_e1` (39 | 1) · -0.353 `rank__log_candidate_count` (4 | 1) · -0.264 `within__coconut` (0.67 | -0.33) · +0.188 `lag1___e5` (-0.157 | 0).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: C88ea2c8b (expansion, incumbent rank 1) · ★Caee9a6f8 (catalogue, incumbent rank 4) · Cda5427d8 (expansion, incumbent rank 2).
9. **Outcome**: rank 4 → **2**; RR@25 0.25 → **0.5**.

#### Qf5a35d2e · class2 · A improved · R3TRAIN · fold 0
1. **Query and pool**: 634 pool rows (`n_cand` 938), 1 spectrum; catalogue 218 · expansion 145 · PubChem 271. The truth enters through **catalogue** at test time.
2. **Incumbent order**: truth at rank **5** (score 3.851, gap to rank 1 -0.157). Top 3: C0d7cfa59 (catalogue, 4.008) · C5410cfe3 (catalogue, 3.949) · C2f823b91 (catalogue, 3.943).
3. **Top-100 cut**: 100 of 634 rows kept; truth inside: **yes**; score at the cut 1.259.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 3.641 | 3.798 (5) · `_sP` -0.087 | -0.311 (6) · `_sB` -2.2 | -3.054 (2) · `_sS` -1.19 | -2.648 (2) · `_sR4b` -2.489 | 1.673 (89) · `dmax` 0 | 0.686 (7) · `emax` 0 | 0.546 (5) · `top1cnt` 0 | 1 (2) · `n_hit07` 0 | 0 (1) · `fp_mlp` 0.16 | 0.229 (92) · `analog` 0.174 | 0.343 (77) · `pop_e1` 8.284 | 5.124 (3) · `mass_error_ppm` 1.719 | 1.719 (1) · `v2_int12w` 0.035 | 0.074 (57) · `cut_match_precision` 0.125 | 0 (7) · `logp` 4.329 | 3.421 (2) · `tpsa` 34.03 | 36.1 (60).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 5 | 1 · `rank__top1cnt` 5 | 1 · `rank__cut_spectrum_count` 5 | 1 · `rank___e5` 5 | 2 · `gapmax___e5` -0.172 | -0.015 · `gaptop1___e5` -0.157 | 0 · `lag1__coconut` 0 | 0 · `rank___sP` 6 | 11 · `gaptop1___sS` 1.458 | 0 · `rank__n_hit07` 5 | 1.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +2.85 | +2.572 (1) · CatBoost +3.806 | +2.779 (1) · LightGBM +2.874 | +2.249 (2) · ensemble +3.177 | +2.533 (1).
7. **XGBoost drivers** (fold-0 model; margin truth − rank 1 +0.337): -0.399 `rank__log_candidate_count` (5 | 1) · +0.124 `rank___sP` (6 | 11) · +0.098 `rank___sS` (2 | 6) · +0.096 `lag1__fp_mlp` (-0.084 | 0) · +0.094 `lag1___sS` (1.734 | 0) · +0.08 `rank__pop_e1` (3 | 12).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: C0d7cfa59 (catalogue, incumbent rank 1) · ★C96a2c703 (catalogue, incumbent rank 5) · Cd2d5223a (PubChem, incumbent rank 12).
9. **Outcome**: rank 5 → **2**; RR@25 0.2 → **0.5**.

#### Qe4c7a8b8 · class2 · A improved · R3TRAIN · fold 1
1. **Query and pool**: 657 pool rows (`n_cand` 840), 4 spectra; catalogue 37 · expansion 350 · PubChem 270. The truth enters through **catalogue** at test time.
2. **Incumbent order**: truth at rank **3** (score 4.27, gap to rank 1 -1.445). Top 3: C49a44c3f (catalogue, 5.714) · C84642f92 (catalogue, 4.571) · ★Ca4f6e8bb (catalogue, 4.27).
3. **Top-100 cut**: 100 of 657 rows kept; truth inside: **yes**; score at the cut 1.057.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 4.06 | 5.504 (3) · `_sP` -1.497 | -2.057 (1) · `_sB` -1.804 | -1.258 (6) · `_sS` -3.304 | -2.76 (16) · `_sR4b` -0.727 | -0.611 (7) · `dmax` 0 | 0 (1) · `emax` 0 | 0 (1) · `top1cnt` 0 | 0 (1) · `n_hit07` 0 | 0 (1) · `fp_mlp` 0.291 | 0.312 (17) · `analog` 0.059 | 0.059 (76) · `pop_e1` 4.29 | 13.881 (10) · `mass_error_ppm` 5.258 | 5.258 (1) · `v2_int12w` 0 | 0 (14) · `cut_match_precision` 0 | 0 (2) · `logp` 0.724 | 0.724 (60) · `tpsa` 228.22 | 228.22 (31).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 3 | 1 · `rank__top1cnt` 3 | 1 · `rank__cut_spectrum_count` 3 | 1 · `rank___e5` 3 | 1 · `gapmax___e5` -1.445 | 0 · `gaptop1___e5` -1.445 | 0 · `lag1__coconut` 0 | 0 · `rank___sP` 1 | 9 · `gaptop1___sS` -0.544 | 0 · `rank__n_hit07` 3 | 1.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +3.37 | +4.278 (2) · CatBoost +3.803 | +5.306 (2) · LightGBM +3.498 | +4.487 (3) · ensemble +3.557 | +4.69 (2).
7. **XGBoost drivers** (fold-1 model; margin truth − rank 1 -1.251): +0.698 `rank___sP` (1 | 9) · -0.554 `rank__log_candidate_count` (3 | 1) · -0.261 `rank__pop_e1` (10 | 1) · +0.167 `lag1___e5` (-0.301 | 0) · -0.142 `gaptop1__pop_e1` (-9.59 | 0) · +0.134 `gapmax___sP` (0 | -0.56).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: C49a44c3f (catalogue, incumbent rank 1) · ★Ca4f6e8bb (catalogue, incumbent rank 3) · C84642f92 (catalogue, incumbent rank 2).
9. **Outcome**: rank 3 → **2**; RR@25 0.333 → **0.5**.

#### Q47c4d471 · class2 · A improved · R3TRAIN · fold 3
1. **Query and pool**: 102 pool rows (`n_cand` 102), 2 spectra; catalogue 87 · expansion 0 · PubChem 15. The truth enters through **catalogue** at test time.
2. **Incumbent order**: truth at rank **4** (score 4.293, gap to rank 1 -0.706). Top 3: C69288355 (catalogue, 4.999) · Cbe0989ab (catalogue, 4.534) · C765bd1ae (catalogue, 4.494).
3. **Top-100 cut**: 100 of 102 rows kept; truth inside: **yes**; score at the cut -1.281.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 4.194 | 4.948 (4) · `_sP` -2.37 | -2.005 (13) · `_sB` -5.118 | -3.944 (11) · `_sS` -5.529 | -5.015 (12) · `_sR4b` -1.06 | -0.593 (3) · `dmax` 0 | 0 (3) · `emax` 0 | 0 (1) · `top1cnt` 0 | 0 (1) · `n_hit07` 0 | 0 (1) · `fp_mlp` 0.062 | 0.057 (31) · `analog` 0.123 | 0.164 (5) · `pop_e1` 18.582 | 19.979 (5) · `mass_error_ppm` 700.297 | 11281.946 (79) · `v2_int12w` 0 | 0 (5) · `cut_match_precision` 0 | 0 (1) · `logp` 1.269 | 1.392 (28) · `tpsa` 26.02 | 20.23 (43).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 4 | 1 · `rank__top1cnt` 4 | 1 · `rank__cut_spectrum_count` 4 | 1 · `rank___e5` 4 | 1 · `gapmax___e5` -0.754 | 0 · `gaptop1___e5` -0.754 | 0 · `lag1__coconut` 0 | 0 · `rank___sP` 13 | 2 · `gaptop1___sS` -0.513 | 0 · `rank__n_hit07` 4 | 1.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +2.073 | +2.517 (3) · CatBoost +2.741 | +4.164 (4) · LightGBM +2.16 | +2.852 (3) · ensemble +2.324 | +3.178 (2).
7. **XGBoost drivers** (fold-3 model; margin truth − rank 1 -0.577): +0.159 `lag1___e5` (-0.249 | 0) · -0.142 `rank__log_candidate_count` (4 | 1) · -0.134 `raw__fp_mlp_gap` (-0.033 | -0.038) · -0.109 `pair__pop_e1*_sP` (9.402 | 14.795) · -0.101 `gaptop1__pop_e1` (-1.397 | 0) · -0.071 `gapmax___zP` (-0.415 | -0.034).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: C69288355 (catalogue, incumbent rank 1) · ★C187cf030 (catalogue, incumbent rank 4) · C765bd1ae (catalogue, incumbent rank 3).
9. **Outcome**: rank 4 → **2**; RR@25 0.25 → **0.5**.

#### Qee54916b · class2 · A improved · R3TRAIN · fold 2
1. **Query and pool**: 699 pool rows (`n_cand` 896), 1 spectrum; catalogue 325 · expansion 296 · PubChem 78. The truth enters through **catalogue** at test time.
2. **Incumbent order**: truth at rank **6** (score 2.414, gap to rank 1 -1.421). Top 3: C72457794 (catalogue, 3.835) · C4ce2d47d (catalogue, 2.787) · C752fa41f (catalogue, 2.77).
3. **Top-100 cut**: 100 of 699 rows kept; truth inside: **yes**; score at the cut 1.405.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 2.414 | 3.835 (6) · `_sP` 4.32 | -0.989 (1) · `_sB` -2.418 | -1.972 (32) · `_sS` -3.755 | -2.32 (25) · `_sR4b` -0.28 | 1.49 (71) · `dmax` 0 | 0.531 (5) · `emax` 0 | 0 (2) · `top1cnt` 0 | 0 (1) · `n_hit07` 0 | 0 (1) · `fp_mlp` 0.18 | 0.191 (86) · `analog` 0.175 | 0.325 (99) · `pop_e1` 3.807 | 15.947 (48) · `mass_error_ppm` 0.264 | 0.264 (1) · `v2_int12w` 0.267 | 0.122 (1) · `cut_match_precision` 0.333 | 0.167 (1) · `logp` 5.952 | 6.557 (84) · `tpsa` 74.6 | 74.6 (15).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 6 | 1 · `rank__top1cnt` 6 | 1 · `rank__cut_spectrum_count` 6 | 1 · `rank___e5` 6 | 1 · `gapmax___e5` -1.421 | 0 · `gaptop1___e5` -1.421 | 0 · `lag1__coconut` 0 | 0 · `rank___sP` 1 | 84 · `gaptop1___sS` -1.435 | 0 · `rank__n_hit07` 6 | 1.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +3.266 | +1.676 (1) · CatBoost +2.862 | +4.856 (4) · LightGBM +3.861 | +2.071 (1) · ensemble +3.329 | +2.868 (1).
7. **XGBoost drivers** (fold-2 model; margin truth − rank 1 +1.517): +0.894 `rank___sP` (1 | 84) · +0.676 `gapmax___sP` (0 | -5.309) · -0.313 `rank__pop_e1` (48 | 1) · -0.221 `rank__log_candidate_count` (6 | 1) · -0.219 `rank__loss_intensity_coverage` (6 | 1) · +0.171 `pow2__library` (5.00e-04 | 0.26).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: C72457794 (catalogue, incumbent rank 1) · ★C0ce1d346 (catalogue, incumbent rank 6) · C4ce2d47d (catalogue, incumbent rank 2).
9. **Outcome**: rank 6 → **2**; RR@25 0.167 → **0.5**.

#### Q4df9d38a · class2 · A improved · R3TRAIN · fold 3
1. **Query and pool**: 1223 pool rows (`n_cand` 1476), 1 spectrum; catalogue 171 · expansion 797 · PubChem 255. The truth enters through **catalogue** at test time.
2. **Incumbent order**: truth at rank **48** (score 2.621, gap to rank 1 -2.374). Top 3: C01f5ec31 (catalogue, 4.995) · C83a14c34 (expansion, 4.677) · C0d61af03 (expansion, 4.531).
3. **Top-100 cut**: 100 of 1223 rows kept; truth inside: **yes**; score at the cut 1.667.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 2.411 | 4.785 (53) · `_sP` 0.809 | 2.443 (4) · `_sB` -6.364 | -0.181 (61) · `_sS` -7.531 | -0.682 (84) · `_sR4b` -1.909 | 1.014 (70) · `dmax` 0 | 0 (2) · `emax` 0 | 0 (1) · `top1cnt` 0 | 0 (1) · `n_hit07` 0 | 0 (1) · `fp_mlp` 0.269 | 0.413 (69) · `analog` 0.293 | 0.472 (67) · `pop_e1` 1.609 | 5.513 (63) · `mass_error_ppm` 2.093 | 2.093 (2) · `v2_int12w` 0.46 | 0.476 (70) · `cut_match_precision` 0.071 | 0.083 (57) · `logp` 1.947 | 2.647 (84) · `tpsa` 142.75 | 150.59 (38).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 48 | 1 · `rank__top1cnt` 48 | 1 · `rank__cut_spectrum_count` 48 | 1 · `rank___e5` 53 | 1 · `gapmax___e5` -2.374 | 0 · `gaptop1___e5` -2.374 | 0 · `lag1__coconut` 0 | 0 · `rank___sP` 4 | 1 · `gaptop1___sS` -6.849 | 0 · `rank__n_hit07` 48 | 1.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +1.189 | +2.882 (18) · CatBoost -0.192 | +4.463 (38) · LightGBM +0.92 | +2.927 (18) · ensemble +0.639 | +3.424 (21).
7. **XGBoost drivers** (fold-3 model; margin truth − rank 1 -2.942): -1.115 `raw__pop_e1` (1.609 | 5.513) · -0.665 `rank__loss_intensity_coverage` (48 | 1) · -0.438 `rank__top1cnt` (48 | 1) · -0.401 `rank__log_candidate_count` (48 | 1) · -0.24 `gapmax___e5` (-2.374 | 0) · -0.225 `gaptop1___e5` (-2.374 | 0).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: C01f5ec31 (catalogue, incumbent rank 1) · C83a14c34 (expansion, incumbent rank 2) · C0d61af03 (expansion, incumbent rank 3).
9. **Outcome**: rank 48 → **21**; RR@25 0 → **0.048**.

#### Q28f7dfe1 · class2 · A improved · R3TRAIN · fold 2
1. **Query and pool**: 375 pool rows (`n_cand` 632), 1 spectrum; catalogue 38 · expansion 44 · PubChem 293. The truth enters through **catalogue** at test time.
2. **Incumbent order**: truth at rank **4** (score 2.994, gap to rank 1 -0.141). Top 3: Cb4a87754 (PubChem, 3.136) · Ce162ae7a (catalogue, 3.065) · C7e485301 (PubChem, 3.064).
3. **Top-100 cut**: 100 of 375 rows kept; truth inside: **yes**; score at the cut 1.017.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 2.994 | 3.136 (4) · `_sP` 0.683 | -1.239 (2) · `_sB` -4.734 | -1.397 (17) · `_sS` -5.824 | -0.499 (79) · `_sR4b` -1.484 | 1.246 (78) · `dmax` 0 | 0 (1) · `emax` 0 | 0 (1) · `top1cnt` 0 | 0 (1) · `n_hit07` 0 | 0 (1) · `fp_mlp` 0.154 | 0.159 (84) · `analog` 0.112 | 0.281 (72) · `pop_e1` 8.111 | 3.466 (3) · `mass_error_ppm` 2.062 | 2.062 (2) · `v2_int12w` 0.303 | 0.31 (73) · `cut_match_precision` 0.25 | 0.15 (1) · `logp` 2.317 | 2.322 (90) · `tpsa` 58.69 | 65.25 (62).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 4 | 1 · `rank__top1cnt` 4 | 1 · `rank__cut_spectrum_count` 4 | 1 · `rank___e5` 4 | 1 · `gapmax___e5` -0.141 | 0 · `gaptop1___e5` -0.141 | 0 · `lag1__coconut` 1 | 0 · `rank___sP` 2 | 8 · `gaptop1___sS` -5.325 | 0 · `rank__n_hit07` 4 | 1.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +2.785 | +3.049 (2) · CatBoost +3.175 | +3.608 (2) · LightGBM +2.641 | +2.821 (3) · ensemble +2.867 | +3.159 (3).
7. **XGBoost drivers** (fold-2 model; margin truth − rank 1 -0.416): -0.477 `rank___sS` (79 | 1) · -0.262 `gapmax___sS` (-5.325 | 0) · -0.243 `within__coconut` (0.91 | -0.09) · -0.237 `gaptop1___sS` (-5.325 | 0) · -0.235 `rank__loss_intensity_coverage` (4 | 1) · -0.215 `rank__log_candidate_count` (4 | 1).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: Cb4a87754 (PubChem, incumbent rank 1) · Ce162ae7a (catalogue, incumbent rank 2) · ★Ceb6cb7ff (catalogue, incumbent rank 4).
9. **Outcome**: rank 4 → **3**; RR@25 0.25 → **0.333**.

#### Q3c0e353f · class2 · A improved · R3TRAIN · fold 3
1. **Query and pool**: 1732 pool rows (`n_cand` 1973), 2 spectra; catalogue 187 · expansion 1253 · PubChem 292. The truth enters through **catalogue** at test time.
2. **Incumbent order**: truth at rank **29** (score 2.83, gap to rank 1 -1.571). Top 3: C8b96edc7 (catalogue, 4.402) · Cd2be1926 (PubChem, 4.128) · Cce66cdcb (catalogue, 4.058).
3. **Top-100 cut**: 100 of 1732 rows kept; truth inside: **yes**; score at the cut 2.134.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 2.626 | 4.277 (35) · `_sP` -6.056 | -6.423 (42) · `_sB` -8.13 | -5.152 (81) · `_sS` -9.417 | -7.559 (96) · `_sR4b` -2.454 | -1.579 (74) · `dmax` 0 | 0 (1) · `emax` 0 | 0 (1) · `top1cnt` 0 | 0 (1) · `n_hit07` 0 | 0 (1) · `fp_mlp` 0.245 | 0.291 (69) · `analog` 0.092 | 0.088 (62) · `pop_e1` 7.576 | 12.465 (15) · `mass_error_ppm` 17.478 | 17.478 (2) · `v2_int12w` 0 | 0.247 (36) · `cut_match_precision` 0 | 0 (2) · `logp` 0.489 | -0.244 (18) · `tpsa` 190.28 | 190.28 (24).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 29 | 1 · `rank__top1cnt` 29 | 1 · `rank__cut_spectrum_count` 29 | 1 · `rank___e5` 35 | 1 · `gapmax___e5` -1.651 | 0 · `gaptop1___e5` -1.651 | 0 · `lag1__coconut` 0 | 0 · `rank___sP` 42 | 79 · `gaptop1___sS` -1.857 | 0 · `rank__n_hit07` 29 | 1.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +1.506 | +1.837 (8) · CatBoost +0.486 | +3.488 (24) · LightGBM +1.336 | +2.064 (9) · ensemble +1.109 | +2.463 (13).
7. **XGBoost drivers** (fold-3 model; margin truth − rank 1 -0.42): -0.648 `rank__loss_intensity_coverage` (29 | 1) · -0.368 `rank__log_candidate_count` (29 | 1) · -0.289 `rank__top1cnt` (29 | 1) · -0.176 `gaptop1__st_v2_precision_z` (-1.694 | 0) · +0.166 `rank___sS` (96 | 19) · +0.162 `gapmax__st_fp_mlp_z` (-0.833 | -0.082).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: C8b96edc7 (catalogue, incumbent rank 1) · C08c51f24 (catalogue, incumbent rank 5) · Cce66cdcb (catalogue, incumbent rank 3).
9. **Outcome**: rank 29 → **13**; RR@25 0 → **0.077**.

#### Qfb279c5c · class2 · A improved · R3DEV · fold 0
1. **Query and pool**: 301 pool rows (`n_cand` 327), 1 spectrum; catalogue 34 · expansion 18 · PubChem 249. The truth enters through **catalogue** at test time.
2. **Incumbent order**: truth at rank **6** (score 2.319, gap to rank 1 -0.794). Top 3: Cd2a179c2 (catalogue, 3.113) · C235afb3c (catalogue, 3.058) · C18dbbeb9 (catalogue, 3.027).
3. **Top-100 cut**: 100 of 301 rows kept; truth inside: **yes**; score at the cut 0.571.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 2.319 | 3.113 (6) · `_sP` -3.503 | -3.477 (16) · `_sB` -3.837 | -3.713 (10) · `_sS` -4.411 | -4.047 (37) · `_sR4b` 0.871 | 1.732 (10) · `dmax` 0 | 0.916 (5) · `emax` 0 | 0.822 (5) · `top1cnt` 0 | 0 (2) · `n_hit07` 0 | 1 (5) · `fp_mlp` 0.903 | 0.909 (35) · `analog` 0.877 | 0.878 (20) · `pop_e1` 4.543 | 8.765 (2) · `mass_error_ppm` 0.344 | 0.344 (1) · `v2_int12w` 0.948 | 0.948 (1) · `cut_match_precision` 0 | 0 (1) · `logp` 12.056 | 12.056 (1) · `tpsa` 111.19 | 111.19 (2).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 6 | 1 · `rank__top1cnt` 6 | 2 · `rank__cut_spectrum_count` 6 | 1 · `rank___e5` 6 | 1 · `gapmax___e5` -0.794 | 0 · `gaptop1___e5` -0.794 | 0 · `lag1__coconut` 0 | 0 · `rank___sP` 16 | 15 · `gaptop1___sS` -0.364 | 0 · `rank__n_hit07` 7 | 1.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +2.138 | +2.019 (5) · CatBoost +2.031 | +3.042 (5) · LightGBM +2.174 | +2.146 (4) · ensemble +2.114 | +2.402 (5).
7. **XGBoost drivers** (fold-0 model; margin truth − rank 1 +0.142): +0.261 `pow2__st_dmax_z` (0.132 | 67.906) · -0.228 `rank__log_candidate_count` (6 | 1) · +0.116 `lag1__pop_e1` (1.365 | 0) · -0.102 `gaptop1___sS` (-0.364 | 0) · -0.087 `gaptop1__pop_e1` (-4.222 | 0) · -0.08 `pair__pop_e1*_sS` (1.875 | 7.216).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: Cd2a179c2 (catalogue, incumbent rank 1) · C235afb3c (catalogue, incumbent rank 2) · C18dbbeb9 (catalogue, incumbent rank 3).
9. **Outcome**: rank 6 → **5**; RR@25 0.167 → **0.2**.

#### Q62f0c0f7 · class2 · A improved · R3TRAIN · fold 0
1. **Query and pool**: 360 pool rows (`n_cand` 582), 1 spectrum; catalogue 71 · expansion 106 · PubChem 183. The truth enters through **catalogue** at test time.
2. **Incumbent order**: truth at rank **39** (score 1.974, gap to rank 1 -1.72). Top 3: C1567f7a7 (catalogue, 3.695) · Ca9eeb8ea (catalogue, 3.461) · C64c14808 (catalogue, 3.367).
3. **Top-100 cut**: 100 of 360 rows kept; truth inside: **yes**; score at the cut 0.997.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 1.974 | 3.558 (35) · `_sP` -0.775 | -2.295 (1) · `_sB` -7.263 | -3.932 (76) · `_sS` -7.761 | -5.159 (99) · `_sR4b` -1.806 | -1.006 (59) · `dmax` 0 | 0 (1) · `emax` 0 | 0 (1) · `top1cnt` 0 | 0 (1) · `n_hit07` 0 | 0 (1) · `fp_mlp` 0.091 | 0.137 (98) · `analog` 0.094 | 0.091 (46) · `pop_e1` 4.522 | 10.639 (68) · `mass_error_ppm` 6.585 | 6.585 (1) · `v2_int12w` 0.138 | 0.142 (48) · `cut_match_precision` 0.125 | 0.125 (26) · `logp` 1.824 | 1.963 (60) · `tpsa` 26.3 | 29.46 (89).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 39 | 1 · `rank__top1cnt` 39 | 1 · `rank__cut_spectrum_count` 39 | 1 · `rank___e5` 35 | 1 · `gapmax___e5` -1.584 | 0 · `gaptop1___e5` -1.584 | 0 · `lag1__coconut` 0 | 0 · `rank___sP` 1 | 8 · `gaptop1___sS` -2.603 | 0 · `rank__n_hit07` 39 | 1.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +1.789 | +2.286 (7) · CatBoost +1.741 | +3.179 (8) · LightGBM +2.394 | +2.345 (3) · ensemble +1.974 | +2.603 (6).
7. **XGBoost drivers** (fold-0 model; margin truth − rank 1 -0.552): -0.974 `rank__log_candidate_count` (39 | 1) · +0.86 `rank___sP` (1 | 8) · -0.435 `rank___e5` (35 | 1) · -0.288 `rank__top1cnt` (39 | 1) · +0.27 `gapmax___sP` (0 | -1.52) · -0.164 `rank__cut_spectrum_count` (39 | 1).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: C1567f7a7 (catalogue, incumbent rank 1) · C9359f32a (expansion, incumbent rank 22) · C96756729 (expansion, incumbent rank 26).
9. **Outcome**: rank 39 → **6**; RR@25 0 → **0.167**.

#### Q2cf1b6ce · class2 · A improved · R3TRAIN · fold 1
1. **Query and pool**: 650 pool rows (`n_cand` 763), 1 spectrum; catalogue 42 · expansion 337 · PubChem 271. The truth enters through **catalogue** at test time.
2. **Incumbent order**: truth at rank **9** (score 4.101, gap to rank 1 -0.554). Top 3: C24b41327 (expansion, 4.655) · C88068bdc (expansion, 4.595) · C238a1ae1 (catalogue, 4.483).
3. **Top-100 cut**: 100 of 650 rows kept; truth inside: **yes**; score at the cut 0.826.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 4.101 | 4.655 (9) · `_sP` -0.355 | -3.765 (1) · `_sB` -4.021 | -7.899 (4) · `_sS` -5.723 | -5.933 (5) · `_sR4b` 0.384 | -1.525 (3) · `dmax` 0 | 0 (1) · `emax` 0 | 0 (1) · `top1cnt` 0 | 0 (1) · `n_hit07` 0 | 0 (1) · `fp_mlp` 0.349 | 0.338 (8) · `analog` 0.483 | 0.349 (8) · `pop_e1` 0 | 13.422 (92) · `mass_error_ppm` 0.067 | 0.067 (16) · `v2_int12w` 0.029 | 0.057 (30) · `cut_match_precision` 0.05 | 0.075 (20) · `logp` 9.318 | 10.417 (68) · `tpsa` 54.37 | 57.53 (37).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 9 | 1 · `rank__top1cnt` 9 | 1 · `rank__cut_spectrum_count` 9 | 1 · `rank___e5` 9 | 1 · `gapmax___e5` -0.554 | 0 · `gaptop1___e5` -0.554 | 0 · `lag1__coconut` 1 | 0 · `rank___sP` 1 | 17 · `gaptop1___sS` 0.21 | 0 · `rank__n_hit07` 9 | 1.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +2.046 | +2.233 (3) · CatBoost +1.839 | +3.193 (8) · LightGBM +1.858 | +2.423 (4) · ensemble +1.914 | +2.616 (5).
7. **XGBoost drivers** (fold-1 model; margin truth − rank 1 -0.301): -1.051 `rank__log_candidate_count` (9 | 1) · +0.733 `rank___sP` (1 | 17) · -0.228 `gapmax__pop_e1` (-14.21 | -0.788) · +0.227 `gapmax___sP` (0 | -3.41) · -0.227 `within__coconut` (0.82 | -0.18) · +0.17 `gapmax___zP` (0 | -1.75).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: C24b41327 (expansion, incumbent rank 1) · C88068bdc (expansion, incumbent rank 2) · C0ade15c9 (catalogue, incumbent rank 4).
9. **Outcome**: rank 9 → **5**; RR@25 0.111 → **0.2**.

#### Q51202741 · class2 · A improved · R3TRAIN · fold 2
1. **Query and pool**: 303 pool rows (`n_cand` 571), 2 spectra; catalogue 18 · expansion 2 · PubChem 283. The truth enters through **catalogue** at test time.
2. **Incumbent order**: truth at rank **13** (score 2.653, gap to rank 1 -2.818). Top 3: Cddf92d53 (catalogue, 5.471) · C1b7248bd (catalogue, 4.337) · Ce517d933 (catalogue, 3.533).
3. **Top-100 cut**: 100 of 303 rows kept; truth inside: **yes**; score at the cut 0.606.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 2.443 | 5.261 (14) · `_sP` -1.517 | 0.274 (7) · `_sB` -4.796 | -0.214 (36) · `_sS` -5.322 | -0.841 (85) · `_sR4b` -1.368 | 1.101 (69) · `dmax` 0 | 0 (1) · `emax` 0 | 0 (1) · `top1cnt` 0 | 0 (1) · `n_hit07` 0 | 0 (1) · `fp_mlp` 0.135 | 0.214 (83) · `analog` 0.131 | 0.154 (76) · `pop_e1` 8.196 | 11.96 (3) · `mass_error_ppm` 0.165 | 0.165 (1) · `v2_int12w` 0.284 | 0.357 (97) · `cut_match_precision` 0 | 0 (76) · `logp` 2.326 | 1.814 (32) · `tpsa` 15.6 | 27.82 (97).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 13 | 1 · `rank__top1cnt` 13 | 1 · `rank__cut_spectrum_count` 13 | 1 · `rank___e5` 14 | 1 · `gapmax___e5` -2.818 | 0 · `gaptop1___e5` -2.818 | 0 · `lag1__coconut` 1 | 0 · `rank___sP` 7 | 2 · `gaptop1___sS` -4.481 | 0 · `rank__n_hit07` 13 | 1.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +1.634 | +3.338 (9) · CatBoost +0.994 | +5.66 (11) · LightGBM +1.498 | +3.613 (11) · ensemble +1.375 | +4.204 (11).
7. **XGBoost drivers** (fold-2 model; margin truth − rank 1 -2.704): -0.859 `rank__loss_intensity_coverage` (13 | 1) · -0.44 `gapmax___e5` (-2.818 | 0) · -0.35 `rank___e5` (14 | 1) · -0.337 `rank__log_candidate_count` (13 | 1) · -0.336 `gaptop1___e5` (-2.818 | 0) · -0.241 `gapmax___sS` (-4.658 | -0.177).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: Cddf92d53 (catalogue, incumbent rank 1) · C1b7248bd (catalogue, incumbent rank 2) · C914551ec (expansion, incumbent rank 4).
9. **Outcome**: rank 13 → **11**; RR@25 0.077 → **0.091**.

#### Q597aa3a6 · class2 · A improved · R3TRAIN · fold 4
1. **Query and pool**: 1747 pool rows (`n_cand` 1955), 2 spectra; catalogue 361 · expansion 1087 · PubChem 299. The truth enters through **catalogue** at test time.
2. **Incumbent order**: truth at rank **31** (score 2.941, gap to rank 1 -1.543). Top 3: C5fab8ac7 (catalogue, 4.484) · C40d29c03 (catalogue, 4.17) · C1b62e09b (catalogue, 3.987).
3. **Top-100 cut**: 100 of 1747 rows kept; truth inside: **yes**; score at the cut 2.183.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 2.941 | 4.484 (28) · `_sP` -3.87 | -0.807 (35) · `_sB` -6.673 | -2.026 (88) · `_sS` -7.456 | -4.921 (90) · `_sR4b` -2.228 | -0.009 (89) · `dmax` 0 | 0 (1) · `emax` 0 | 0 (1) · `top1cnt` 0 | 0 (1) · `n_hit07` 0 | 0 (1) · `fp_mlp` 0.134 | 0.115 (85) · `analog` 0.107 | 0.107 (96) · `pop_e1` 9.206 | 5.835 (7) · `mass_error_ppm` 0.104 | 4.59 (78) · `v2_int12w` 0.022 | 0.582 (99) · `cut_match_precision` 0 | 0.104 (76) · `logp` 2.058 | 2.832 (77) · `tpsa` 61.83 | 63.69 (91).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 31 | 1 · `rank__top1cnt` 31 | 1 · `rank__cut_spectrum_count` 31 | 1 · `rank___e5` 28 | 1 · `gapmax___e5` -1.543 | 0 · `gaptop1___e5` -1.543 | 0 · `lag1__coconut` 0 | 0 · `rank___sP` 35 | 1 · `gaptop1___sS` -2.536 | 0 · `rank__n_hit07` 31 | 1.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +0.343 | +3.637 (29) · CatBoost +0.411 | +4.913 (27) · LightGBM +0.921 | +4.192 (19) · ensemble +0.558 | +4.247 (22).
7. **XGBoost drivers** (fold-4 model; margin truth − rank 1 -3.723): -1.05 `rank__log_candidate_count` (31 | 1) · -0.738 `rank__top1cnt` (31 | 1) · -0.543 `rank___sP` (35 | 1) · -0.299 `gaptop1__st_v2_precision_z` (-3.99 | 0) · -0.24 `gapmax___zP` (-2.315 | 0) · -0.196 `rank__cut_spectrum_count` (31 | 1).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: C5fab8ac7 (catalogue, incumbent rank 1) · C40d29c03 (catalogue, incumbent rank 2) · C1b62e09b (catalogue, incumbent rank 3).
9. **Outcome**: rank 31 → **22**; RR@25 0 → **0.045**.

#### Q4e718905 · class2 · A improved · R3TRAIN · fold 3
1. **Query and pool**: 810 pool rows (`n_cand` 979), 3 spectra; catalogue 95 · expansion 497 · PubChem 218. The truth enters through **catalogue** at test time.
2. **Incumbent order**: truth at rank **56** (score 2.104, gap to rank 1 -1.594). Top 3: C780a87b8 (catalogue, 3.697) · Cb7bcf8d6 (catalogue, 3.634) · Cffd35e2d (catalogue, 3.571).
3. **Top-100 cut**: 100 of 810 rows kept; truth inside: **yes**; score at the cut 1.583.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 2.104 | 3.561 (54) · `_sP` 0.381 | -0.124 (3) · `_sB` -2.253 | -1.643 (11) · `_sS` -3.562 | -3.094 (17) · `_sR4b` -1.856 | 2.162 (93) · `dmax` 0 | 0.346 (4) · `emax` 0 | 0.328 (3) · `top1cnt` 0 | 0 (2) · `n_hit07` 0 | 0 (1) · `fp_mlp` 0.31 | 0.411 (95) · `analog` 0.211 | 0.347 (95) · `pop_e1` 1.792 | 7.65 (57) · `mass_error_ppm` 0.679 | 0.679 (1) · `v2_int12w` 0.125 | 0.196 (97) · `cut_match_precision` 0.047 | 0.064 (86) · `logp` 1.577 | 2.494 (100) · `tpsa` 215.83 | 215.83 (3).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 56 | 1 · `rank__top1cnt` 56 | 2 · `rank__cut_spectrum_count` 56 | 1 · `rank___e5` 54 | 1 · `gapmax___e5` -1.457 | 0 · `gaptop1___e5` -1.457 | 0 · `lag1__coconut` 1 | 0 · `rank___sP` 3 | 20 · `gaptop1___sS` -0.468 | 0 · `rank__n_hit07` 56 | 1.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +1.632 | +1.761 (7) · CatBoost +0.648 | +3.257 (21) · LightGBM +1.4 | +1.68 (12) · ensemble +1.227 | +2.233 (15).
7. **XGBoost drivers** (fold-3 model; margin truth − rank 1 -0.174): -1.15 `raw__pop_e1` (1.792 | 7.65) · -0.618 `rank__loss_intensity_coverage` (56 | 1) · +0.542 `rank___sP` (3 | 20) · -0.367 `rank__log_candidate_count` (56 | 1) · -0.305 `rank__top1cnt` (56 | 2) · +0.215 `gapmax___sP` (-0.288 | -0.793).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: C780a87b8 (catalogue, incumbent rank 1) · C67281ea7 (catalogue, incumbent rank 4) · C5d4ba5f3 (catalogue, incumbent rank 5).
9. **Outcome**: rank 56 → **15**; RR@25 0 → **0.067**.

### class2 · B unchanged (15 of 1040 groups)

#### Qb0b13235 · class2 · B unchanged · R3TRAIN · fold 2
1. **Query and pool**: 848 pool rows (`n_cand` 1086), 2 spectra; catalogue 558 · expansion 51 · PubChem 239. The truth enters through **catalogue** at test time.
2. **Incumbent order**: truth at rank **1** (score 8.706, gap to rank 1 0). Top 3: ★C70182435 (catalogue, 8.706) · C6e91cc89 (catalogue, 6.966) · C8b0c2f62 (catalogue, 4.504).
3. **Top-100 cut**: 100 of 848 rows kept; truth inside: **yes**; score at the cut 1.122.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 8.706 | 8.706 (1) · `_sP` 1.557 | 1.557 (1) · `_sB` 3.216 | 3.216 (1) · `_sS` 2.668 | 2.668 (1) · `_sR4b` 2.962 | 2.962 (1) · `dmax` 0 | 0 (1) · `emax` 0 | 0 (1) · `top1cnt` 0 | 0 (1) · `n_hit07` 0 | 0 (1) · `fp_mlp` 0.194 | 0.194 (1) · `analog` 0.174 | 0.174 (1) · `pop_e1` 14.07 | 14.07 (3) · `mass_error_ppm` 0.307 | 0.307 (1) · `v2_int12w` 0.649 | 0.649 (1) · `cut_match_precision` 0.05 | 0.05 (19) · `logp` 4.685 | 4.685 (4) · `tpsa` 20.23 | 20.23 (1).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 1 | 1 · `rank__top1cnt` 1 | 1 · `rank__cut_spectrum_count` 1 | 1 · `rank___e5` 1 | 1 · `gapmax___e5` 0 | 0 · `gaptop1___e5` 0 | 0 · `lag1__coconut` 0 | 0 · `rank___sP` 1 | 1 · `gaptop1___sS` 0 | 0 · `rank__n_hit07` 1 | 1.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +5.331 | +5.331 (1) · CatBoost +7.249 | +7.249 (1) · LightGBM +6.025 | +6.025 (1) · ensemble +6.202 | +6.202 (1).
7. **XGBoost drivers** (fold-2 model; margin truth − rank 1 0): 0 `raw__analog` (0.174 | 0.174) · 0 `raw__coconut` (1 | 1) · 0 `raw__mass_error_ppm` (0.307 | 0.307) · 0 `raw__logp` (4.685 | 4.685) · 0 `raw__tpsa` (20.23 | 20.23) · 0 `raw__hbd` (1 | 1).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: ★C70182435 (catalogue, incumbent rank 1) · C6e91cc89 (catalogue, incumbent rank 2) · C8b0c2f62 (catalogue, incumbent rank 3).
9. **Outcome**: rank 1 → **1**; RR@25 1 → **1**.

#### Qbb3dbeca · class2 · B unchanged · R3TRAIN · fold 2
1. **Query and pool**: 1409 pool rows (`n_cand` 1628), 1 spectrum; catalogue 274 · expansion 847 · PubChem 288. The truth enters through **catalogue** at test time.
2. **Incumbent order**: truth at rank **1** (score 8.624, gap to rank 1 0). Top 3: ★C73da8179 (catalogue, 8.624) · C839b48f1 (PubChem, 5) · Cbd176440 (PubChem, 4.864).
3. **Top-100 cut**: 100 of 1409 rows kept; truth inside: **yes**; score at the cut 1.812.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 8.624 | 8.624 (1) · `_sP` 1.367 | 1.367 (1) · `_sB` 1.686 | 1.686 (1) · `_sS` 1.353 | 1.353 (3) · `_sR4b` 1.279 | 1.279 (2) · `dmax` 0 | 0 (1) · `emax` 0 | 0 (1) · `top1cnt` 0 | 0 (1) · `n_hit07` 0 | 0 (1) · `fp_mlp` 0.127 | 0.127 (35) · `analog` 0.09 | 0.09 (93) · `pop_e1` 13.482 | 13.482 (1) · `mass_error_ppm` 1.254 | 1.254 (72) · `v2_int12w` 0.374 | 0.374 (1) · `cut_match_precision` 0.375 | 0.375 (3) · `logp` 5.961 | 5.961 (10) · `tpsa` 60.69 | 60.69 (76).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 1 | 1 · `rank__top1cnt` 1 | 1 · `rank__cut_spectrum_count` 1 | 1 · `rank___e5` 1 | 1 · `gapmax___e5` 0 | 0 · `gaptop1___e5` 0 | 0 · `lag1__coconut` 0 | 0 · `rank___sP` 1 | 1 · `gaptop1___sS` 0 | 0 · `rank__n_hit07` 1 | 1.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +6.659 | +6.659 (1) · CatBoost +8.119 | +8.119 (1) · LightGBM +7.25 | +7.25 (1) · ensemble +7.343 | +7.343 (1).
7. **XGBoost drivers** (fold-2 model; margin truth − rank 1 0): 0 `raw__analog` (0.09 | 0.09) · 0 `raw__coconut` (1 | 1) · 0 `raw__mass_error_ppm` (1.254 | 1.254) · 0 `raw__logp` (5.961 | 5.961) · 0 `raw__tpsa` (60.69 | 60.69) · 0 `raw__hbd` (3 | 3).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: ★C73da8179 (catalogue, incumbent rank 1) · C839b48f1 (PubChem, incumbent rank 2) · Cbd176440 (PubChem, incumbent rank 3).
9. **Outcome**: rank 1 → **1**; RR@25 1 → **1**.

#### Q0a9fb8e4 · class2 · B unchanged · R3TRAIN · fold 1
1. **Query and pool**: 1706 pool rows (`n_cand` 1908), 1 spectrum; catalogue 463 · expansion 1098 · PubChem 145. The truth enters through **catalogue** at test time.
2. **Incumbent order**: truth at rank **3** (score 5.764, gap to rank 1 -0.285). Top 3: C960ca874 (catalogue, 6.05) · C0bb2e030 (catalogue, 5.883) · ★Cccd0f4b4 (catalogue, 5.764).
3. **Top-100 cut**: 100 of 1706 rows kept; truth inside: **yes**; score at the cut 2.009.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 5.554 | 5.929 (3) · `_sP` 0.438 | -0.122 (1) · `_sB` -2.328 | -3.848 (3) · `_sS` -3.339 | -3.839 (4) · `_sR4b` -0.405 | 1.847 (11) · `dmax` 0 | 0.717 (4) · `emax` 0 | 0.718 (4) · `top1cnt` 0 | 1 (2) · `n_hit07` 0 | 1 (2) · `fp_mlp` 0.319 | 0.418 (62) · `analog` 0.3 | 0.519 (55) · `pop_e1` 6.199 | 6.654 (14) · `mass_error_ppm` 3.204 | 3.204 (2) · `v2_int12w` 0.173 | 0.108 (14) · `cut_match_precision` 0.125 | 0 (4) · `logp` 3.011 | 3.116 (65) · `tpsa` 75.99 | 64.99 (16).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 3 | 1 · `rank__top1cnt` 3 | 1 · `rank__cut_spectrum_count` 3 | 1 · `rank___e5` 3 | 1 · `gapmax___e5` -0.375 | 0 · `gaptop1___e5` -0.375 | 0 · `lag1__coconut` 0 | 0 · `rank___sP` 1 | 4 · `gaptop1___sS` 0.501 | 0 · `rank__n_hit07` 3 | 1.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +3.002 | +2.359 (2) · CatBoost +4.254 | +3.328 (2) · LightGBM +3.197 | +2.753 (2) · ensemble +3.484 | +2.813 (2).
7. **XGBoost drivers** (fold-1 model; margin truth − rank 1 +1.152): +0.559 `rank___sP` (1 | 4) · -0.364 `rank__log_candidate_count` (3 | 1) · -0.165 `gaptop1__st_v2_precision_z` (0.735 | 0) · +0.139 `pow2__library` (4.00e-04 | 0.487) · +0.12 `gapmax___sP` (0 | -0.56) · -0.118 `raw__st_analog_gap` (-0.219 | 0).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: C960ca874 (catalogue, incumbent rank 1) · C0bb2e030 (catalogue, incumbent rank 2) · ★Cccd0f4b4 (catalogue, incumbent rank 3).
9. **Outcome**: rank 3 → **3**; RR@25 0.333 → **0.333**.

#### Qad5058bb · class2 · B unchanged · R3TRAIN · fold 0
1. **Query and pool**: 1071 pool rows (`n_cand` 1290), 1 spectrum; catalogue 285 · expansion 521 · PubChem 265. The truth enters through **catalogue** at test time.
2. **Incumbent order**: truth at rank **2** (score 5.038, gap to rank 1 -1.883). Top 3: Ca638f52a (catalogue, 6.92) · ★C54562525 (catalogue, 5.038) · Cbe46064b (catalogue, 4.273).
3. **Top-100 cut**: 100 of 1071 rows kept; truth inside: **yes**; score at the cut 1.635.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 5.038 | 6.71 (2) · `_sP` 0.289 | 0.442 (2) · `_sB` 0.348 | -2.774 (1) · `_sS` -0.272 | -3.551 (1) · `_sR4b` 1.123 | 2.159 (5) · `dmax` 0 | 0.831 (2) · `emax` 0 | 0.739 (2) · `top1cnt` 0 | 1 (2) · `n_hit07` 0 | 1 (2) · `fp_mlp` 0.313 | 0.487 (42) · `analog` 0.263 | 0.312 (20) · `pop_e1` 4.787 | 17.492 (15) · `mass_error_ppm` 1.094 | 1.094 (1) · `v2_int12w` 0.847 | 0.499 (8) · `cut_match_precision` 0.125 | 0 (11) · `logp` 3.124 | 2.647 (54) · `tpsa` 54.56 | 65.56 (87).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 2 | 1 · `rank__top1cnt` 2 | 1 · `rank__cut_spectrum_count` 2 | 1 · `rank___e5` 2 | 1 · `gapmax___e5` -1.673 | 0 · `gaptop1___e5` -1.673 | 0 · `lag1__coconut` 0 | 0 · `rank___sP` 2 | 1 · `gaptop1___sS` 3.279 | 0 · `rank__n_hit07` 2 | 1.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +4.627 | +4.432 (1) · CatBoost +4.895 | +5.421 (2) · LightGBM +3.891 | +3.76 (1) · ensemble +4.471 | +4.538 (2).
7. **XGBoost drivers** (fold-0 model; margin truth − rank 1 +0.211): -0.314 `rank___sP` (2 | 1) · -0.231 `gaptop1__pop_e1` (-12.705 | 0) · -0.218 `rank__pop_e1` (15 | 1) · +0.202 `rank___sS` (1 | 25) · +0.179 `pow2__st_dmax_z` (0.108 | 1054.588) · -0.175 `gaptop1___e5` (-1.673 | 0).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: Ca638f52a (catalogue, incumbent rank 1) · ★C54562525 (catalogue, incumbent rank 2) · C8393609c (PubChem, incumbent rank 4).
9. **Outcome**: rank 2 → **2**; RR@25 0.5 → **0.5**.

#### Qb7440c4d · class2 · B unchanged · R3TRAIN · fold 2
1. **Query and pool**: 512 pool rows (`n_cand` 718), 2 spectra; catalogue 103 · expansion 191 · PubChem 218. The truth enters through **catalogue** at test time.
2. **Incumbent order**: truth at rank **3** (score 4.433, gap to rank 1 -0.474). Top 3: C3c77e3fc (catalogue, 4.908) · C50b54f72 (catalogue, 4.68) · ★Cff5fda0c (catalogue, 4.433).
3. **Top-100 cut**: 100 of 512 rows kept; truth inside: **yes**; score at the cut 1.087.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 4.343 | 4.908 (3) · `_sP` -2.225 | -2.077 (3) · `_sB` -5.104 | -2.709 (8) · `_sS` -5.748 | -3.782 (28) · `_sR4b` -0.379 | 0.963 (6) · `dmax` 0 | 0.705 (4) · `emax` 0 | 0.313 (3) · `top1cnt` 0 | 1 (2) · `n_hit07` 0 | 1 (2) · `fp_mlp` 0.545 | 0.499 (7) · `analog` 0.201 | 0.27 (25) · `pop_e1` 9.689 | 8.121 (1) · `mass_error_ppm` 0.02 | 0.02 (1) · `v2_int12w` 0.134 | 0 (20) · `cut_match_precision` 0 | 0 (12) · `logp` 5.064 | 5.064 (13) · `tpsa` 54.37 | 54.37 (38).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 3 | 1 · `rank__top1cnt` 3 | 1 · `rank__cut_spectrum_count` 3 | 1 · `rank___e5` 3 | 1 · `gapmax___e5` -0.565 | 0 · `gaptop1___e5` -0.565 | 0 · `lag1__coconut` 0 | 0 · `rank___sP` 3 | 2 · `gaptop1___sS` -1.966 | 0 · `rank__n_hit07` 3 | 1.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +3.227 | +2.745 (2) · CatBoost +3.92 | +4.656 (3) · LightGBM +3.509 | +3.219 (2) · ensemble +3.552 | +3.54 (2).
7. **XGBoost drivers** (fold-2 model; margin truth − rank 1 +0.763): +0.254 `pow2__st_dmax_z` (0.124 | 315.357) · +0.221 `rank__pop_e1` (1 | 3) · +0.19 `pow2__library` (0 | 0.119) · -0.18 `gaptop1__st_v2_precision_z` (1.299 | 0) · -0.172 `rank__log_candidate_count` (3 | 1) · +0.161 `raw__dmax` (0 | 0.705).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: C3c77e3fc (catalogue, incumbent rank 1) · C50b54f72 (catalogue, incumbent rank 2) · ★Cff5fda0c (catalogue, incumbent rank 3).
9. **Outcome**: rank 3 → **3**; RR@25 0.333 → **0.333**.

#### Q7c06b06d · class2 · B unchanged · R3TRAIN · fold 3
1. **Query and pool**: 616 pool rows (`n_cand` 899), 1 spectrum; catalogue 189 · expansion 153 · PubChem 274. The truth enters through **catalogue** at test time.
2. **Incumbent order**: truth at rank **1** (score 4.988, gap to rank 1 0). Top 3: ★Ce41e3101 (catalogue, 4.988) · Ca397aeb7 (expansion, 3.555) · Ce795f994 (catalogue, 3.52).
3. **Top-100 cut**: 100 of 616 rows kept; truth inside: **yes**; score at the cut 1.331.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 4.778 | 4.778 (1) · `_sP` 1.603 | 1.603 (1) · `_sB` -0.811 | -0.811 (1) · `_sS` -0.85 | -0.85 (1) · `_sR4b` 1.315 | 1.315 (3) · `dmax` 0 | 0 (5) · `emax` 0 | 0 (2) · `top1cnt` 0 | 0 (1) · `n_hit07` 0 | 0 (1) · `fp_mlp` 0.251 | 0.251 (1) · `analog` 0.334 | 0.334 (1) · `pop_e1` 7.345 | 7.345 (5) · `mass_error_ppm` 0.552 | 0.552 (1) · `v2_int12w` 0.098 | 0.098 (58) · `cut_match_precision` 0 | 0 (69) · `logp` 3.231 | 3.231 (72) · `tpsa` 36.1 | 36.1 (35).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 1 | 1 · `rank__top1cnt` 1 | 1 · `rank__cut_spectrum_count` 1 | 1 · `rank___e5` 1 | 1 · `gapmax___e5` 0 | 0 · `gaptop1___e5` 0 | 0 · `lag1__coconut` 0 | 0 · `rank___sP` 1 | 1 · `gaptop1___sS` 0 | 0 · `rank__n_hit07` 1 | 1.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +4.351 | +4.351 (1) · CatBoost +5.758 | +5.758 (1) · LightGBM +4.172 | +4.172 (1) · ensemble +4.76 | +4.76 (1).
7. **XGBoost drivers** (fold-3 model; margin truth − rank 1 0): 0 `raw__analog` (0.334 | 0.334) · 0 `raw__coconut` (1 | 1) · 0 `raw__mass_error_ppm` (0.552 | 0.552) · 0 `raw__logp` (3.231 | 3.231) · 0 `raw__tpsa` (36.1 | 36.1) · 0 `raw__hbd` (1 | 1).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: ★Ce41e3101 (catalogue, incumbent rank 1) · Ca397aeb7 (expansion, incumbent rank 2) · C8e73e545 (expansion, incumbent rank 4).
9. **Outcome**: rank 1 → **1**; RR@25 1 → **1**.

#### Q8c3d0645 · class2 · B unchanged · R3TRAIN · fold 1
1. **Query and pool**: 339 pool rows (`n_cand` 544), 2 spectra; catalogue 12 · expansion 33 · PubChem 294. The truth enters through **catalogue** at test time.
2. **Incumbent order**: truth at rank **1** (score 6.835, gap to rank 1 0). Top 3: ★C3b09b939 (catalogue, 6.835) · Cb0f9dfc4 (expansion, 6.334) · Caead36f0 (catalogue, 5.047).
3. **Top-100 cut**: 100 of 339 rows kept; truth inside: **yes**; score at the cut 0.458.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 6.835 | 6.835 (1) · `_sP` 1.993 | 1.993 (1) · `_sB` 2.247 | 2.247 (1) · `_sS` 1.518 | 1.518 (1) · `_sR4b` 2.921 | 2.921 (1) · `dmax` 0 | 0 (2) · `emax` 0 | 0 (2) · `top1cnt` 0 | 0 (2) · `n_hit07` 0 | 0 (2) · `fp_mlp` 0.263 | 0.263 (1) · `analog` 0.268 | 0.268 (2) · `pop_e1` 2.303 | 2.303 (39) · `mass_error_ppm` 0.01 | 0.01 (79) · `v2_int12w` 0.424 | 0.424 (1) · `cut_match_precision` 0.071 | 0.071 (10) · `logp` -0.317 | -0.317 (97) · `tpsa` 130 | 130 (11).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 1 | 1 · `rank__top1cnt` 2 | 2 · `rank__cut_spectrum_count` 1 | 1 · `rank___e5` 1 | 1 · `gapmax___e5` 0 | 0 · `gaptop1___e5` 0 | 0 · `lag1__coconut` 0 | 0 · `rank___sP` 1 | 1 · `gaptop1___sS` 0 | 0 · `rank__n_hit07` 2 | 2.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +4.751 | +4.751 (2) · CatBoost +5.766 | +5.766 (2) · LightGBM +5.006 | +5.006 (2) · ensemble +5.174 | +5.174 (2).
7. **XGBoost drivers** (fold-1 model; margin truth − rank 1 0): 0 `raw__analog` (0.268 | 0.268) · 0 `raw__coconut` (1 | 1) · 0 `raw__mass_error_ppm` (0.01 | 0.01) · 0 `raw__logp` (-0.317 | -0.317) · 0 `raw__tpsa` (130 | 130) · 0 `raw__hbd` (3 | 3).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: ★C3b09b939 (catalogue, incumbent rank 1) · Cb0f9dfc4 (expansion, incumbent rank 2) · C87e14dfe (expansion, incumbent rank 4).
9. **Outcome**: rank 1 → **1**; RR@25 1 → **1**.

#### Q4b9d49e3 · class2 · B unchanged · R3DEV · fold 3
1. **Query and pool**: 2468 pool rows (`n_cand` 2735), 2 spectra; catalogue 374 · expansion 1799 · PubChem 295. The truth enters through **catalogue** at test time.
2. **Incumbent order**: truth at rank **4** (score 11.18, gap to rank 1 -0.396). Top 3: Cf629bd6b (expansion, 11.576) · C616dfb85 (expansion, 11.541) · Cfd45eed8 (expansion, 11.261).
3. **Top-100 cut**: 100 of 2468 rows kept; truth inside: **yes**; score at the cut 1.411.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 11.043 | 11.576 (4) · `_sP` -0.76 | 0.23 (6) · `_sB` -0.448 | 1.114 (10) · `_sS` 0.871 | 2.344 (7) · `_sR4b` 2.079 | 2.952 (10) · `dmax` 0 | 0 (1) · `emax` 0 | 0 (1) · `top1cnt` 0 | 0 (1) · `n_hit07` 0 | 0 (1) · `fp_mlp` 0.318 | 0.382 (15) · `analog` 0.376 | 0.392 (9) · `pop_e1` 17.863 | 14.547 (1) · `mass_error_ppm` 1.221 | 1.221 (70) · `v2_int12w` 0.582 | 0.566 (1) · `cut_match_precision` 0.119 | 0.068 (2) · `logp` -3.257 | -1.349 (90) · `tpsa` 185.46 | 171.63 (9).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 4 | 1 · `rank__top1cnt` 4 | 1 · `rank__cut_spectrum_count` 4 | 1 · `rank___e5` 4 | 1 · `gapmax___e5` -0.533 | 0 · `gaptop1___e5` -0.533 | 0 · `lag1__coconut` 0 | 0 · `rank___sP` 6 | 1 · `gaptop1___sS` -1.473 | 0 · `rank__n_hit07` 4 | 1.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +2.536 | +3.578 (5) · CatBoost +3.685 | +4.906 (4) · LightGBM +2.718 | +4.024 (4) · ensemble +2.98 | +4.169 (4).
7. **XGBoost drivers** (fold-3 model; margin truth − rank 1 -1.946): -0.294 `rank___sP` (6 | 1) · +0.205 `lag1___e5` (-0.217 | 0) · -0.189 `rank__log_candidate_count` (4 | 1) · -0.174 `gapmax___zS` (-1.212 | -0.113) · -0.147 `gaptop1__tpsa` (13.83 | 0) · -0.121 `gaptop1___sS` (-1.473 | 0).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: Cf629bd6b (expansion, incumbent rank 1) · C616dfb85 (expansion, incumbent rank 2) · Cfd45eed8 (expansion, incumbent rank 3).
9. **Outcome**: rank 4 → **4**; RR@25 0.25 → **0.25**.

#### Qf77d9a85 · class2 · B unchanged · R3DEV · fold 2
1. **Query and pool**: 952 pool rows (`n_cand` 1176), 4 spectra; catalogue 142 · expansion 513 · PubChem 297. The truth enters through **catalogue** at test time.
2. **Incumbent order**: truth at rank **1** (score 6.313, gap to rank 1 0). Top 3: ★C3625944f (catalogue, 6.313) · C6ec54168 (catalogue, 3.747) · C8cc2e5b1 (catalogue, 3.517).
3. **Top-100 cut**: 100 of 952 rows kept; truth inside: **yes**; score at the cut 1.552.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 6.313 | 6.313 (1) · `_sP` -0.314 | -0.314 (1) · `_sB` -3.962 | -3.962 (1) · `_sS` -3.909 | -3.909 (6) · `_sR4b` 0.017 | 0.017 (1) · `dmax` 0 | 0 (1) · `emax` 0 | 0 (1) · `top1cnt` 0 | 0 (1) · `n_hit07` 0 | 0 (1) · `fp_mlp` 0.078 | 0.078 (100) · `analog` 0.179 | 0.179 (1) · `pop_e1` 6.799 | 6.799 (5) · `mass_error_ppm` 0.027 | 0.027 (100) · `v2_int12w` 0 | 0 (18) · `cut_match_precision` 0 | 0 (4) · `logp` -0.896 | -0.896 (96) · `tpsa` 114.3 | 114.3 (9).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 1 | 1 · `rank__top1cnt` 1 | 1 · `rank__cut_spectrum_count` 1 | 1 · `rank___e5` 1 | 1 · `gapmax___e5` 0 | 0 · `gaptop1___e5` 0 | 0 · `lag1__coconut` 0 | 0 · `rank___sP` 1 | 1 · `gaptop1___sS` 0 | 0 · `rank__n_hit07` 1 | 1.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +5.503 | +5.503 (1) · CatBoost +7.227 | +7.227 (1) · LightGBM +6.064 | +6.064 (1) · ensemble +6.265 | +6.265 (1).
7. **XGBoost drivers** (fold-2 model; margin truth − rank 1 0): 0 `raw__analog` (0.179 | 0.179) · 0 `raw__coconut` (1 | 1) · 0 `raw__mass_error_ppm` (0.027 | 0.027) · 0 `raw__logp` (-0.896 | -0.896) · 0 `raw__tpsa` (114.3 | 114.3) · 0 `raw__hbd` (2 | 2).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: ★C3625944f (catalogue, incumbent rank 1) · C6ec54168 (catalogue, incumbent rank 2) · C97012e28 (catalogue, incumbent rank 4).
9. **Outcome**: rank 1 → **1**; RR@25 1 → **1**.

#### Q75b82770 · class2 · B unchanged · R3TRAIN · fold 4
1. **Query and pool**: 742 pool rows (`n_cand` 945), 1 spectrum; catalogue 23 · expansion 430 · PubChem 289. The truth enters through **catalogue** at test time.
2. **Incumbent order**: truth at rank **1** (score 4.574, gap to rank 1 0). Top 3: ★C2fbd6927 (catalogue, 4.574) · C45c5e33f (expansion, 4.009) · C75546171 (expansion, 3.861).
3. **Top-100 cut**: 100 of 742 rows kept; truth inside: **yes**; score at the cut 1.751.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 4.364 | 4.364 (1) · `_sP` -0.47 | -0.47 (1) · `_sB` -0.946 | -0.946 (1) · `_sS` -3.333 | -3.333 (9) · `_sR4b` 1.569 | 1.569 (1) · `dmax` 0 | 0 (1) · `emax` 0 | 0 (1) · `top1cnt` 0 | 0 (1) · `n_hit07` 0 | 0 (1) · `fp_mlp` 0.599 | 0.599 (1) · `analog` 0.395 | 0.395 (7) · `pop_e1` 5.455 | 5.455 (3) · `mass_error_ppm` 0.138 | 0.138 (18) · `v2_int12w` 0.005 | 0.005 (77) · `cut_match_precision` 0 | 0 (36) · `logp` 1.562 | 1.562 (53) · `tpsa` 259.2 | 259.2 (4).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 1 | 1 · `rank__top1cnt` 1 | 1 · `rank__cut_spectrum_count` 1 | 1 · `rank___e5` 1 | 1 · `gapmax___e5` 0 | 0 · `gaptop1___e5` 0 | 0 · `lag1__coconut` 0 | 0 · `rank___sP` 1 | 1 · `gaptop1___sS` 0 | 0 · `rank__n_hit07` 1 | 1.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +3.373 | +3.373 (2) · CatBoost +4.528 | +4.528 (2) · LightGBM +3.908 | +3.908 (2) · ensemble +3.936 | +3.936 (2).
7. **XGBoost drivers** (fold-4 model; margin truth − rank 1 0): 0 `raw__analog` (0.395 | 0.395) · 0 `raw__coconut` (1 | 1) · 0 `raw__mass_error_ppm` (0.138 | 0.138) · 0 `raw__logp` (1.562 | 1.562) · 0 `raw__tpsa` (259.2 | 259.2) · 0 `raw__hbd` (8 | 8).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: ★C2fbd6927 (catalogue, incumbent rank 1) · C45c5e33f (expansion, incumbent rank 2) · C1057e981 (expansion, incumbent rank 4).
9. **Outcome**: rank 1 → **1**; RR@25 1 → **1**.

#### Q8873dcba · class2 · B unchanged · R3TRAIN · fold 0
1. **Query and pool**: 367 pool rows (`n_cand` 477), 1 spectrum; catalogue 16 · expansion 56 · PubChem 295. The truth enters through **catalogue** at test time.
2. **Incumbent order**: truth at rank **1** (score 8.217, gap to rank 1 0). Top 3: ★Cb81f7af4 (catalogue, 8.217) · C2dce352a (catalogue, 8.168) · C7f822e89 (expansion, 6.468).
3. **Top-100 cut**: 100 of 367 rows kept; truth inside: **yes**; score at the cut 0.471.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 8.075 | 8.075 (1) · `_sP` -1.057 | -1.057 (1) · `_sB` 0.574 | 0.574 (1) · `_sS` -0.387 | -0.387 (1) · `_sR4b` 0.361 | 0.361 (2) · `dmax` 0 | 0 (2) · `emax` 0 | 0 (2) · `top1cnt` 0 | 0 (2) · `n_hit07` 0 | 0 (1) · `fp_mlp` 0.481 | 0.481 (1) · `analog` 0.615 | 0.615 (2) · `pop_e1` 2.773 | 2.773 (9) · `mass_error_ppm` 12.348 | 12.348 (8) · `v2_int12w` 0.276 | 0.276 (8) · `cut_match_precision` 0 | 0 (12) · `logp` 2.468 | 2.468 (78) · `tpsa` 157.41 | 157.41 (21).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 1 | 1 · `rank__top1cnt` 2 | 2 · `rank__cut_spectrum_count` 1 | 1 · `rank___e5` 1 | 1 · `gapmax___e5` 0 | 0 · `gaptop1___e5` 0 | 0 · `lag1__coconut` 0 | 0 · `rank___sP` 1 | 1 · `gaptop1___sS` 0 | 0 · `rank__n_hit07` 1 | 1.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +5.671 | +5.671 (1) · CatBoost +6.265 | +6.265 (1) · LightGBM +5.155 | +5.155 (1) · ensemble +5.697 | +5.697 (1).
7. **XGBoost drivers** (fold-0 model; margin truth − rank 1 0): 0 `raw__analog` (0.615 | 0.615) · 0 `raw__coconut` (1 | 1) · 0 `raw__mass_error_ppm` (12.348 | 12.348) · 0 `raw__logp` (2.468 | 2.468) · 0 `raw__tpsa` (157.41 | 157.41) · 0 `raw__hbd` (2 | 2).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: ★Cb81f7af4 (catalogue, incumbent rank 1) · C7f822e89 (expansion, incumbent rank 3) · C2dce352a (catalogue, incumbent rank 2).
9. **Outcome**: rank 1 → **1**; RR@25 1 → **1**.

#### Q2c5f4dd6 · class2 · B unchanged · R3TRAIN · fold 4
1. **Query and pool**: 760 pool rows (`n_cand` 989), 1 spectrum; catalogue 26 · expansion 444 · PubChem 290. The truth enters through **catalogue** at test time.
2. **Incumbent order**: truth at rank **1** (score 6.16, gap to rank 1 0). Top 3: ★C9253133c (catalogue, 6.16) · Ca7226aee (PubChem, 5.145) · C3d308f79 (expansion, 4.223).
3. **Top-100 cut**: 100 of 760 rows kept; truth inside: **yes**; score at the cut 1.024.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 6.16 | 6.16 (1) · `_sP` 1.57 | 1.57 (1) · `_sB` 1.957 | 1.957 (1) · `_sS` 1.331 | 1.331 (2) · `_sR4b` 2.867 | 2.867 (1) · `dmax` 0 | 0 (1) · `emax` 0 | 0 (1) · `top1cnt` 0 | 0 (1) · `n_hit07` 0 | 0 (1) · `fp_mlp` 0.396 | 0.396 (2) · `analog` 0.534 | 0.534 (2) · `pop_e1` 3.664 | 3.664 (3) · `mass_error_ppm` 0.338 | 0.338 (43) · `v2_int12w` 0.204 | 0.204 (17) · `cut_match_precision` 0.139 | 0.139 (1) · `logp` 6.283 | 6.283 (18) · `tpsa` 83.42 | 83.42 (92).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 1 | 1 · `rank__top1cnt` 1 | 1 · `rank__cut_spectrum_count` 1 | 1 · `rank___e5` 1 | 1 · `gapmax___e5` 0 | 0 · `gaptop1___e5` 0 | 0 · `lag1__coconut` 0 | 0 · `rank___sP` 1 | 1 · `gaptop1___sS` 0 | 0 · `rank__n_hit07` 1 | 1.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +4.451 | +4.451 (1) · CatBoost +7.1 | +7.1 (1) · LightGBM +5.635 | +5.635 (1) · ensemble +5.729 | +5.729 (1).
7. **XGBoost drivers** (fold-4 model; margin truth − rank 1 0): 0 `raw__analog` (0.534 | 0.534) · 0 `raw__coconut` (1 | 1) · 0 `raw__mass_error_ppm` (0.338 | 0.338) · 0 `raw__logp` (6.283 | 6.283) · 0 `raw__tpsa` (83.42 | 83.42) · 0 `raw__hbd` (0 | 0).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: ★C9253133c (catalogue, incumbent rank 1) · Ca7226aee (PubChem, incumbent rank 2) · C3d308f79 (expansion, incumbent rank 3).
9. **Outcome**: rank 1 → **1**; RR@25 1 → **1**.

#### Q367f1ec7 · class2 · B unchanged · R3TRAIN · fold 4
1. **Query and pool**: 1955 pool rows (`n_cand` 2167), 1 spectrum; catalogue 247 · expansion 1451 · PubChem 257. The truth enters through **catalogue** at test time.
2. **Incumbent order**: truth at rank **2** (score 7.004, gap to rank 1 -0.335). Top 3: Ce1e14725 (catalogue, 7.34) · ★Cf1aa01be (catalogue, 7.004) · C6ae33cf2 (expansion, 4.751).
3. **Top-100 cut**: 100 of 1955 rows kept; truth inside: **yes**; score at the cut 1.972.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 7.004 | 7.34 (2) · `_sP` 1.932 | 1.249 (1) · `_sB` 1.189 | 0.117 (1) · `_sS` 0.268 | -0.35 (1) · `_sR4b` 1.202 | 2.945 (2) · `dmax` 0 | 0.938 (2) · `emax` 0 | 0.901 (2) · `top1cnt` 0 | 1 (2) · `n_hit07` 0 | 1 (2) · `fp_mlp` 0.267 | 0.27 (42) · `analog` 0.603 | 0.674 (2) · `pop_e1` 1.792 | 2.565 (49) · `mass_error_ppm` 0.481 | 0.481 (1) · `v2_int12w` 0.427 | 0.419 (40) · `cut_match_precision` 0.031 | 0.031 (37) · `logp` 3.164 | 3.164 (46) · `tpsa` 130.36 | 130.36 (16).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 2 | 1 · `rank__top1cnt` 2 | 1 · `rank__cut_spectrum_count` 2 | 1 · `rank___e5` 2 | 1 · `gapmax___e5` -0.335 | 0 · `gaptop1___e5` -0.335 | 0 · `lag1__coconut` 0 | 0 · `rank___sP` 1 | 2 · `gaptop1___sS` 0.618 | 0 · `rank__n_hit07` 2 | 1.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +5.214 | +3.674 (1) · CatBoost +6.795 | +5.132 (1) · LightGBM +5.799 | +4.202 (1) · ensemble +5.936 | +4.336 (1).
7. **XGBoost drivers** (fold-4 model; margin truth − rank 1 +2.103): +0.592 `rank___sP` (1 | 2) · -0.491 `raw__pop_e1` (1.792 | 2.565) · +0.392 `gapmax___zS` (0 | -0.368) · +0.183 `gapmax___sR4b` (-1.743 | 0) · +0.174 `lag1___e5` (-0.335 | 0) · +0.147 `rank___sS` (1 | 2).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: Ce1e14725 (catalogue, incumbent rank 1) · ★Cf1aa01be (catalogue, incumbent rank 2) · C6ae33cf2 (expansion, incumbent rank 3).
9. **Outcome**: rank 2 → **2**; RR@25 0.5 → **0.5**.

#### Q332032ce · class2 · B unchanged · R3TRAIN · fold 3
1. **Query and pool**: 1110 pool rows (`n_cand` 1372), 1 spectrum; catalogue 581 · expansion 252 · PubChem 277. The truth enters through **catalogue** at test time.
2. **Incumbent order**: truth at rank **1** (score 8.917, gap to rank 1 0). Top 3: ★Ca5027f70 (catalogue, 8.917) · Cc761ec66 (catalogue, 4.537) · Ca412a7be (PubChem, 3.567).
3. **Top-100 cut**: 100 of 1110 rows kept; truth inside: **yes**; score at the cut 1.749.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 8.917 | 8.917 (1) · `_sP` 4.228 | 4.228 (1) · `_sB` 3.68 | 3.68 (1) · `_sS` 3.264 | 3.264 (1) · `_sR4b` 3.061 | 3.061 (1) · `dmax` 0 | 0 (1) · `emax` 0 | 0 (1) · `top1cnt` 0 | 0 (1) · `n_hit07` 0 | 0 (1) · `fp_mlp` 0.212 | 0.212 (1) · `analog` 0.403 | 0.403 (1) · `pop_e1` 5.958 | 5.958 (6) · `mass_error_ppm` 0.713 | 0.713 (2) · `v2_int12w` 0.182 | 0.182 (5) · `cut_match_precision` 0.167 | 0.167 (1) · `logp` 3.53 | 3.53 (6) · `tpsa` 69.68 | 69.68 (67).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 1 | 1 · `rank__top1cnt` 1 | 1 · `rank__cut_spectrum_count` 1 | 1 · `rank___e5` 1 | 1 · `gapmax___e5` 0 | 0 · `gaptop1___e5` 0 | 0 · `lag1__coconut` 0 | 0 · `rank___sP` 1 | 1 · `gaptop1___sS` 0 | 0 · `rank__n_hit07` 1 | 1.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +7.831 | +7.831 (1) · CatBoost +8.145 | +8.145 (1) · LightGBM +7.435 | +7.435 (1) · ensemble +7.804 | +7.804 (1).
7. **XGBoost drivers** (fold-3 model; margin truth − rank 1 0): 0 `raw__analog` (0.403 | 0.403) · 0 `raw__coconut` (1 | 1) · 0 `raw__mass_error_ppm` (0.713 | 0.713) · 0 `raw__logp` (3.53 | 3.53) · 0 `raw__tpsa` (69.68 | 69.68) · 0 `raw__hbd` (1 | 1).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: ★Ca5027f70 (catalogue, incumbent rank 1) · Cc761ec66 (catalogue, incumbent rank 2) · Ca412a7be (PubChem, incumbent rank 3).
9. **Outcome**: rank 1 → **1**; RR@25 1 → **1**.

#### Q29026337 · class2 · B unchanged · R3TRAIN · fold 4
1. **Query and pool**: 647 pool rows (`n_cand` 846), 2 spectra; catalogue 89 · expansion 322 · PubChem 236. The truth enters through **catalogue** at test time.
2. **Incumbent order**: truth at rank **1** (score 5.583, gap to rank 1 0). Top 3: ★C625c39d3 (catalogue, 5.583) · Ce7609bf8 (catalogue, 4.567) · C3937380f (catalogue, 4.162).
3. **Top-100 cut**: 100 of 647 rows kept; truth inside: **yes**; score at the cut 1.117.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 5.583 | 5.583 (1) · `_sP` 1.533 | 1.533 (1) · `_sB` 1.375 | 1.375 (1) · `_sS` 0.399 | 0.399 (1) · `_sR4b` 2.182 | 2.182 (1) · `dmax` 0 | 0 (1) · `emax` 0 | 0 (1) · `top1cnt` 0 | 0 (1) · `n_hit07` 0 | 0 (1) · `fp_mlp` 0.173 | 0.173 (9) · `analog` 0.356 | 0.356 (1) · `pop_e1` 6.244 | 6.244 (6) · `mass_error_ppm` 0.082 | 0.082 (3) · `v2_int12w` 0.067 | 0.067 (27) · `cut_match_precision` 0.125 | 0.125 (3) · `logp` 4.38 | 4.38 (72) · `tpsa` 76.13 | 76.13 (54).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 1 | 1 · `rank__top1cnt` 1 | 1 · `rank__cut_spectrum_count` 1 | 1 · `rank___e5` 1 | 1 · `gapmax___e5` 0 | 0 · `gaptop1___e5` 0 | 0 · `lag1__coconut` 0 | 0 · `rank___sP` 1 | 1 · `gaptop1___sS` 0 | 0 · `rank__n_hit07` 1 | 1.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +4.619 | +4.619 (1) · CatBoost +7.244 | +7.244 (1) · LightGBM +5.828 | +5.828 (1) · ensemble +5.897 | +5.897 (1).
7. **XGBoost drivers** (fold-4 model; margin truth − rank 1 0): 0 `raw__analog` (0.356 | 0.356) · 0 `raw__coconut` (1 | 1) · 0 `raw__mass_error_ppm` (0.082 | 0.082) · 0 `raw__logp` (4.38 | 4.38) · 0 `raw__tpsa` (76.13 | 76.13) · 0 `raw__hbd` (1 | 1).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: ★C625c39d3 (catalogue, incumbent rank 1) · Ce7609bf8 (catalogue, incumbent rank 2) · C3937380f (catalogue, incumbent rank 3).
9. **Outcome**: rank 1 → **1**; RR@25 1 → **1**.

### class2 · C worsened (15 of 150 groups)

#### Qbad2baaf · class2 · C worsened · R3DEV · fold 4
1. **Query and pool**: 822 pool rows (`n_cand` 1134), 2 spectra; catalogue 153 · expansion 387 · PubChem 282. The truth enters through **catalogue** at test time.
2. **Incumbent order**: truth at rank **10** (score 2.962, gap to rank 1 -1.132). Top 3: C3de3bc05 (catalogue, 4.093) · C606ff18e (catalogue, 3.385) · C4ad725b0 (catalogue, 3.208).
3. **Top-100 cut**: 100 of 822 rows kept; truth inside: **yes**; score at the cut 1.255.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 2.962 | 4.027 (5) · `_sP` -1.303 | -1.7 (8) · `_sB` -2.555 | -3.303 (10) · `_sS` -4.402 | -4.345 (32) · `_sR4b` 0.405 | -0.534 (10) · `dmax` 0 | 0 (2) · `emax` 0 | 0 (1) · `top1cnt` 0 | 0 (1) · `n_hit07` 0 | 0 (1) · `fp_mlp` 0.172 | 0.139 (16) · `analog` 0.101 | 0.077 (47) · `pop_e1` 4.585 | 14.576 (17) · `mass_error_ppm` 0.95 | 0.95 (1) · `v2_int12w` 0.404 | 0.402 (46) · `cut_match_precision` 0.025 | 0.042 (34) · `logp` 2.649 | 2.486 (44) · `tpsa` 66.76 | 66.76 (29).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 10 | 1 · `rank__top1cnt` 10 | 1 · `rank__cut_spectrum_count` 10 | 1 · `rank___e5` 5 | 1 · `gapmax___e5` -1.065 | 0 · `gaptop1___e5` -1.065 | 0 · `lag1__coconut` 0 | 0 · `rank___sP` 8 | 17 · `gaptop1___sS` -0.057 | 0 · `rank__n_hit07` 10 | 1.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +1.113 | +2.968 (16) · CatBoost +1.16 | +4.72 (13) · LightGBM +0.716 | +2.961 (24) · ensemble +0.996 | +3.55 (16).
7. **XGBoost drivers** (fold-4 model; margin truth − rank 1 -2.348): -0.558 `rank__log_candidate_count` (10 | 1) · -0.501 `rank__top1cnt` (10 | 1) · +0.258 `raw__st_fp_mlp_z` (1.564 | -0.113) · -0.212 `gaptop1__pop_e1` (-9.991 | 0) · +0.207 `raw__pop_e1` (4.585 | 14.576) · -0.191 `rank__pop_e1` (17 | 1).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: C3de3bc05 (catalogue, incumbent rank 1) · C4ad725b0 (catalogue, incumbent rank 3) · C6f6e9536 (PubChem, incumbent rank 45).
9. **Outcome**: rank 10 → **16**; RR@25 0.1 → **0.062**.

#### Qb8ce86b6 · class2 · C worsened · R3TRAIN · fold 0
1. **Query and pool**: 857 pool rows (`n_cand` 1114), 1 spectrum; catalogue 99 · expansion 481 · PubChem 277. The truth enters through **catalogue** at test time.
2. **Incumbent order**: truth at rank **6** (score 5.564, gap to rank 1 -0.275). Top 3: C7c35d4a7 (catalogue, 5.839) · C4d96f839 (catalogue, 5.773) · Cc05d30b4 (catalogue, 5.728).
3. **Top-100 cut**: 100 of 857 rows kept; truth inside: **yes**; score at the cut 1.028.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 5.564 | 5.839 (6) · `_sP` 1.566 | 1.482 (3) · `_sB` 1.502 | 1.478 (5) · `_sS` -0.266 | 0.117 (10) · `_sR4b` 2.369 | 2.317 (3) · `dmax` 0 | 0 (1) · `emax` 0 | 0 (1) · `top1cnt` 0 | 0 (1) · `n_hit07` 0 | 0 (1) · `fp_mlp` 0.185 | 0.181 (5) · `analog` 0.141 | 0.145 (42) · `pop_e1` 3.401 | 5.278 (26) · `mass_error_ppm` 0.039 | 0.039 (47) · `v2_int12w` 0.363 | 0.358 (22) · `cut_match_precision` 0.062 | 0.042 (1) · `logp` 3.551 | 3.6 (59) · `tpsa` 116.84 | 105.84 (8).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 6 | 1 · `rank__top1cnt` 6 | 1 · `rank__cut_spectrum_count` 6 | 1 · `rank___e5` 6 | 1 · `gapmax___e5` -0.275 | 0 · `gaptop1___e5` -0.275 | 0 · `lag1__coconut` 0 | 0 · `rank___sP` 3 | 5 · `gaptop1___sS` -0.383 | 0 · `rank__n_hit07` 6 | 1.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +1.978 | +3.581 (8) · CatBoost +2.2 | +4.487 (6) · LightGBM +2.102 | +3.403 (7) · ensemble +2.093 | +3.824 (7).
7. **XGBoost drivers** (fold-0 model; margin truth − rank 1 -2.345): -0.455 `rank__log_candidate_count` (6 | 1) · -0.162 `gapmax___zS` (-0.317 | -0.117) · -0.132 `pair__pop_e1*_sS` (1.011 | 10.387) · -0.128 `pair___e5*pop_e1` (0.723 | 7.434) · -0.118 `gaptop1___sS` (-0.383 | 0) · -0.116 `triple__pop_e1*_sS*_zS` (2.41 | 26.846).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: C7c35d4a7 (catalogue, incumbent rank 1) · C4d96f839 (catalogue, incumbent rank 2) · Cc05d30b4 (catalogue, incumbent rank 3).
9. **Outcome**: rank 6 → **7**; RR@25 0.167 → **0.143**.

#### Qa3ae6c80 · class2 · C worsened · R3TRAIN · fold 4
1. **Query and pool**: 1405 pool rows (`n_cand` 1650), 3 spectra; catalogue 186 · expansion 922 · PubChem 297. The truth enters through **catalogue** at test time.
2. **Incumbent order**: truth at rank **3** (score 4.011, gap to rank 1 -0.199). Top 3: Cc2a97e50 (catalogue, 4.21) · C59f70f33 (catalogue, 4.049) · ★C1320db66 (catalogue, 4.011).
3. **Top-100 cut**: 100 of 1405 rows kept; truth inside: **yes**; score at the cut 1.837.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 3.925 | 4.21 (3) · `_sP` -3.265 | -2.803 (4) · `_sB` -2.817 | -2.988 (1) · `_sS` -4.524 | -3.334 (17) · `_sR4b` 0.037 | -0.501 (4) · `dmax` 0 | 0 (1) · `emax` 0 | 0 (1) · `top1cnt` 0 | 0 (1) · `n_hit07` 0 | 0 (1) · `fp_mlp` 0.107 | 0.106 (59) · `analog` 0.096 | 0.112 (83) · `pop_e1` 3.807 | 3.664 (24) · `mass_error_ppm` 3.044 | 10.562 (88) · `v2_int12w` 0.071 | 0.132 (56) · `cut_match_precision` 0.065 | 0.111 (3) · `logp` 6.218 | 5.122 (2) · `tpsa` 40.38 | 53.99 (99).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 3 | 1 · `rank__top1cnt` 3 | 1 · `rank__cut_spectrum_count` 3 | 1 · `rank___e5` 3 | 1 · `gapmax___e5` -0.285 | 0 · `gaptop1___e5` -0.285 | 0 · `lag1__coconut` 0 | 0 · `rank___sP` 4 | 2 · `gaptop1___sS` -1.19 | 0 · `rank__n_hit07` 3 | 1.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +1.438 | +3.097 (7) · CatBoost +2.173 | +3.541 (7) · LightGBM +1.089 | +2.962 (10) · ensemble +1.567 | +3.2 (6).
7. **XGBoost drivers** (fold-4 model; margin truth − rank 1 -1.79): -0.38 `gaptop1__st_v2_precision_z` (-2.577 | 0) · -0.239 `rank__log_candidate_count` (3 | 1) · -0.222 `gaptop1__hbd` (2 | 0) · +0.124 `rank__fp_density` (28 | 99) · -0.104 `lag1__mass_error_ppm` (2.475 | 0) · +0.096 `rank___sP` (4 | 2).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: Cc2a97e50 (catalogue, incumbent rank 1) · C7a96a302 (catalogue, incumbent rank 4) · C59f70f33 (catalogue, incumbent rank 2).
9. **Outcome**: rank 3 → **6**; RR@25 0.333 → **0.167**.

#### Q6a045297 · class2 · C worsened · R3TRAIN · fold 0
1. **Query and pool**: 264 pool rows (`n_cand` 265), 2 spectra; catalogue 58 · expansion 73 · PubChem 133. The truth enters through **catalogue** at test time.
2. **Incumbent order**: truth at rank **2** (score 2.575, gap to rank 1 -0.809). Top 3: C5d9b3cb4 (catalogue, 3.384) · ★Cafce35c2 (catalogue, 2.575) · C84e07342 (catalogue, 2.498).
3. **Top-100 cut**: 100 of 264 rows kept; truth inside: **yes**; score at the cut 0.354.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 2.575 | 3.384 (2) · `_sP` -3.008 | -1.623 (7) · `_sB` -2.155 | -1.072 (4) · `_sS` -3.059 | -1.859 (12) · `_sR4b` 1.482 | 1.661 (5) · `dmax` 0 | 0 (2) · `emax` 0 | 0 (2) · `top1cnt` 0 | 0 (2) · `n_hit07` 0 | 0 (1) · `fp_mlp` 0.596 | 0.596 (1) · `analog` 0.479 | 0.479 (1) · `pop_e1` 3.091 | 5.024 (3) · `mass_error_ppm` 0.408 | 0.408 (1) · `v2_int12w` 0.092 | 0.095 (47) · `cut_match_precision` 0.01 | 0.024 (40) · `logp` 13.517 | 13.517 (23) · `tpsa` 72.83 | 72.83 (1).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 2 | 1 · `rank__top1cnt` 3 | 2 · `rank__cut_spectrum_count` 2 | 1 · `rank___e5` 2 | 1 · `gapmax___e5` -0.809 | 0 · `gaptop1___e5` -0.809 | 0 · `lag1__coconut` 0 | 0 · `rank___sP` 7 | 1 · `gaptop1___sS` -1.2 | 0 · `rank__n_hit07` 2 | 1.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +3.121 | +4.64 (3) · CatBoost +3.07 | +5.804 (2) · LightGBM +2.055 | +4.395 (5) · ensemble +2.749 | +4.946 (4).
7. **XGBoost drivers** (fold-0 model; margin truth − rank 1 -1.804): -0.458 `rank___sP` (7 | 1) · -0.216 `rank___sS` (12 | 1) · -0.133 `gaptop1__pop_e1` (-1.933 | 0) · -0.108 `rank__log_candidate_count` (2 | 1) · -0.099 `gapmax___sP` (-1.384 | 0) · -0.093 `gapmax___zS` (-0.564 | 0).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: C5d9b3cb4 (catalogue, incumbent rank 1) · C6f4ecfdb (catalogue, incumbent rank 8) · C2e2c3335 (PubChem, incumbent rank 11).
9. **Outcome**: rank 2 → **4**; RR@25 0.5 → **0.25**.

#### Q1a72c880 · class2 · C worsened · R3TRAIN · fold 1
1. **Query and pool**: 513 pool rows (`n_cand` 844), 4 spectra; catalogue 70 · expansion 196 · PubChem 247. The truth enters through **catalogue** at test time.
2. **Incumbent order**: truth at rank **27** (score 2.241, gap to rank 1 -4.113). Top 3: C46a86b8a (catalogue, 6.354) · Cc28a396b (catalogue, 4.749) · C2b3d1841 (catalogue, 4.733).
3. **Top-100 cut**: 100 of 513 rows kept; truth inside: **yes**; score at the cut 1.137.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 2.241 | 6.323 (27) · `_sP` -3.697 | -2.466 (16) · `_sB` -4.341 | -1.779 (31) · `_sS` -5.278 | -2.653 (86) · `_sR4b` -1.544 | -0.646 (40) · `dmax` 0 | 0 (1) · `emax` 0 | 0 (1) · `top1cnt` 0 | 0 (1) · `n_hit07` 0 | 0 (1) · `fp_mlp` 0.107 | 0.151 (98) · `analog` 0.109 | 0.097 (23) · `pop_e1` 4.718 | 20.352 (62) · `mass_error_ppm` 6.488 | 6.488 (3) · `v2_int12w` 0 | 0 (32) · `cut_match_precision` 0 | 0 (1) · `logp` 1.567 | 0.347 (7) · `tpsa` 59.42 | 83.55 (78).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 27 | 1 · `rank__top1cnt` 27 | 1 · `rank__cut_spectrum_count` 27 | 1 · `rank___e5` 27 | 1 · `gapmax___e5` -4.082 | 0 · `gaptop1___e5` -4.082 | 0 · `lag1__coconut` 0 | 0 · `rank___sP` 16 | 1 · `gaptop1___sS` -2.625 | 0 · `rank__n_hit07` 27 | 1.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +0.116 | +4.988 (33) · CatBoost -0.369 | +6.234 (57) · LightGBM +0.236 | +5.113 (32) · ensemble -0.005 | +5.445 (34).
7. **XGBoost drivers** (fold-1 model; margin truth − rank 1 -6.492): -1.75 `rank__log_candidate_count` (27 | 1) · -0.907 `gapmax___e5` (-4.082 | 0) · -0.53 `rank___sP` (16 | 1) · -0.507 `rank__pop_e1` (62 | 1) · -0.412 `gaptop1___e5` (-4.082 | 0) · -0.236 `rank__cut_spectrum_count` (27 | 1).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: C46a86b8a (catalogue, incumbent rank 1) · Cc28a396b (catalogue, incumbent rank 2) · C2b3d1841 (catalogue, incumbent rank 3).
9. **Outcome**: rank 27 → **34**; RR@25 0 → **0**.

#### Qc674b4f2 · class2 · C worsened · R3TRAIN · fold 2
1. **Query and pool**: 118 pool rows (`n_cand` 118), 1 spectrum; catalogue 82 · expansion 0 · PubChem 36. The truth enters through **catalogue** at test time.
2. **Incumbent order**: truth at rank **6** (score 4.122, gap to rank 1 -0.796). Top 3: C65fae964 (catalogue, 4.918) · Ce47cba43 (catalogue, 4.86) · Cf8706cc1 (catalogue, 4.703).
3. **Top-100 cut**: 100 of 118 rows kept; truth inside: **yes**; score at the cut -0.395.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 4.122 | 4.918 (5) · `_sP` -1.271 | -0.488 (3) · `_sB` -3.189 | -2.538 (5) · `_sS` -3.456 | -2.717 (12) · `_sR4b` -1.164 | -1.017 (5) · `dmax` 0 | 0 (2) · `emax` 0 | 0 (1) · `top1cnt` 0 | 0 (1) · `n_hit07` 0 | 0 (1) · `fp_mlp` 0.153 | 0.17 (4) · `analog` 0.05 | 0.052 (64) · `pop_e1` 13.252 | 15.164 (21) · `mass_error_ppm` 703.982 | 703.982 (38) · `v2_int12w` 0 | 0 (1) · `cut_match_precision` 0 | 0 (1) · `logp` 0.851 | 0.851 (64) · `tpsa` 52.04 | 52.04 (9).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 6 | 1 · `rank__top1cnt` 6 | 1 · `rank__cut_spectrum_count` 6 | 1 · `rank___e5` 5 | 1 · `gapmax___e5` -0.796 | 0 · `gaptop1___e5` -0.796 | 0 · `lag1__coconut` 0 | 0 · `rank___sP` 3 | 1 · `gaptop1___sS` -0.739 | 0 · `rank__n_hit07` 6 | 1.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +1.765 | +2.57 (6) · CatBoost +2.014 | +4.432 (6) · LightGBM +1.815 | +3.128 (7) · ensemble +1.865 | +3.377 (7).
7. **XGBoost drivers** (fold-2 model; margin truth − rank 1 -1.421): -0.334 `rank___sP` (3 | 1) · -0.317 `rank__log_candidate_count` (6 | 1) · -0.209 `rank__loss_intensity_coverage` (6 | 1) · -0.129 `rank___e5` (5 | 1) · -0.118 `rank__pop_e1` (21 | 14) · +0.101 `lag1__mass_error_ppm` (-7807.906 | 0).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: C65fae964 (catalogue, incumbent rank 1) · Ce47cba43 (catalogue, incumbent rank 2) · C1fb5e245 (catalogue, incumbent rank 5).
9. **Outcome**: rank 6 → **7**; RR@25 0.167 → **0.143**.

#### Qfe3ed1e3 · class2 · C worsened · R3TRAIN · fold 1
1. **Query and pool**: 1187 pool rows (`n_cand` 1449), 2 spectra; catalogue 387 · expansion 602 · PubChem 198. The truth enters through **catalogue** at test time.
2. **Incumbent order**: truth at rank **6** (score 4.893, gap to rank 1 -1.756). Top 3: C5eb0d2f4 (catalogue, 6.649) · C4b392839 (catalogue, 6.253) · C95746698 (catalogue, 5.728).
3. **Top-100 cut**: 100 of 1187 rows kept; truth inside: **yes**; score at the cut 1.825.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 4.683 | 6.439 (6) · `_sP` -0.829 | -0.2 (3) · `_sB` -3.536 | 0.326 (14) · `_sS` -4.802 | -0.886 (25) · `_sR4b` -0.162 | 2.085 (16) · `dmax` 0 | 0 (5) · `emax` 0 | 0 (5) · `top1cnt` 0 | 0 (3) · `n_hit07` 0 | 0 (1) · `fp_mlp` 0.307 | 0.401 (26) · `analog` 0.192 | 0.283 (49) · `pop_e1` 6.516 | 9.3 (32) · `mass_error_ppm` 2.065 | 2.065 (2) · `v2_int12w` 0.258 | 0.166 (9) · `cut_match_precision` 0.107 | 0.05 (5) · `logp` 4.208 | 4.313 (59) · `tpsa` 77.76 | 66.76 (1).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 6 | 1 · `rank__top1cnt` 6 | 3 · `rank__cut_spectrum_count` 6 | 1 · `rank___e5` 6 | 1 · `gapmax___e5` -1.756 | 0 · `gaptop1___e5` -1.756 | 0 · `lag1__coconut` 0 | 0 · `rank___sP` 3 | 1 · `gaptop1___sS` -3.916 | 0 · `rank__n_hit07` 6 | 1.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +1.765 | +3.17 (11) · CatBoost +1.362 | +5.235 (10) · LightGBM +1.653 | +3.308 (10) · ensemble +1.593 | +3.904 (9).
7. **XGBoost drivers** (fold-1 model; margin truth − rank 1 -2.606): -0.58 `rank__log_candidate_count` (6 | 1) · -0.256 `gaptop1___sS` (-3.916 | 0) · +0.226 `lag1___e5` (-0.216 | 0) · -0.203 `gaptop1___e5` (-1.756 | 0) · -0.201 `gapmax___e5` (-1.756 | 0) · -0.181 `rank___sP` (3 | 1).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: C5eb0d2f4 (catalogue, incumbent rank 1) · C95746698 (catalogue, incumbent rank 3) · C4b392839 (catalogue, incumbent rank 2).
9. **Outcome**: rank 6 → **9**; RR@25 0.167 → **0.111**.

#### Q8686ee01 · class2 · C worsened · R3TRAIN · fold 4
1. **Query and pool**: 1146 pool rows (`n_cand` 1378), 5 spectra; catalogue 148 · expansion 702 · PubChem 296. The truth enters through **catalogue** at test time.
2. **Incumbent order**: truth at rank **3** (score 3.639, gap to rank 1 -0.426). Top 3: Cfc84baa0 (catalogue, 4.065) · C41e38f25 (catalogue, 3.839) · ★Cea8f51f6 (catalogue, 3.639).
3. **Top-100 cut**: 100 of 1146 rows kept; truth inside: **yes**; score at the cut 1.625.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 3.639 | 4.065 (3) · `_sP` -4.072 | -4.024 (4) · `_sB` -5.659 | -5.269 (23) · `_sS` -5.857 | -6.557 (37) · `_sR4b` -1.874 | -1.494 (52) · `dmax` 0 | 0 (1) · `emax` 0 | 0 (1) · `top1cnt` 0 | 0 (1) · `n_hit07` 0 | 0 (1) · `fp_mlp` 0.122 | 0.138 (60) · `analog` 0.07 | 0.1 (100) · `pop_e1` 4.654 | 6.962 (14) · `mass_error_ppm` 12.86 | 12.86 (21) · `v2_int12w` 0.036 | 0 (20) · `cut_match_precision` 0 | 0 (8) · `logp` 4.412 | 4.938 (42) · `tpsa` 53.99 | 69.67 (89).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 3 | 1 · `rank__top1cnt` 3 | 1 · `rank__cut_spectrum_count` 3 | 1 · `rank___e5` 3 | 1 · `gapmax___e5` -0.426 | 0 · `gaptop1___e5` -0.426 | 0 · `lag1__coconut` 0 | 0 · `rank___sP` 4 | 3 · `gaptop1___sS` 0.7 | 0 · `rank__n_hit07` 3 | 1.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +1.896 | +2.765 (5) · CatBoost +2.422 | +3.482 (5) · LightGBM +2.142 | +2.684 (5) · ensemble +2.153 | +2.977 (5).
7. **XGBoost drivers** (fold-4 model; margin truth − rank 1 -1.345): -0.212 `rank__log_candidate_count` (3 | 1) · -0.144 `gaptop1__pop_e1` (-2.308 | 0) · -0.141 `rank__pop_e1` (14 | 5) · -0.122 `raw__st_fp_mlp_z` (0.266 | 1.453) · -0.097 `gapmax__st_v2_loghyp_z` (-1.597 | -1.34) · -0.094 `pow2__fp_density` (0 | 0).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: Cfc84baa0 (catalogue, incumbent rank 1) · C827c1177 (expansion, incumbent rank 11) · C2ddd242c (expansion, incumbent rank 13).
9. **Outcome**: rank 3 → **5**; RR@25 0.333 → **0.2**.

#### Q7f3b2b2c · class2 · C worsened · R3TRAIN · fold 3
1. **Query and pool**: 1022 pool rows (`n_cand` 1219), 1 spectrum; catalogue 39 · expansion 692 · PubChem 291. The truth enters through **catalogue** at test time.
2. **Incumbent order**: truth at rank **2** (score 5.403, gap to rank 1 -0.297). Top 3: Cf78aa126 (catalogue, 5.7) · ★Ca44f87a6 (catalogue, 5.403) · Ca8be4aa0 (PubChem, 4.499).
3. **Top-100 cut**: 100 of 1022 rows kept; truth inside: **yes**; score at the cut 1.565.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 5.193 | 5.49 (2) · `_sP` 1.113 | 1.125 (2) · `_sB` 1.395 | 1.155 (1) · `_sS` 0.107 | 0.901 (3) · `_sR4b` 1.247 | 2.082 (5) · `dmax` 0 | 0 (1) · `emax` 0 | 0 (1) · `top1cnt` 0 | 0 (1) · `n_hit07` 0 | 0 (1) · `fp_mlp` 0.171 | 0.177 (3) · `analog` 0.208 | 0.258 (9) · `pop_e1` 0 | 0 (84) · `mass_error_ppm` 0.397 | 0.397 (30) · `v2_int12w` 0.072 | 0.07 (75) · `cut_match_precision` 0.139 | 0.139 (25) · `logp` 2.705 | 2.705 (55) · `tpsa` 186.49 | 186.49 (62).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 2 | 1 · `rank__top1cnt` 2 | 1 · `rank__cut_spectrum_count` 2 | 1 · `rank___e5` 2 | 1 · `gapmax___e5` -0.297 | 0 · `gaptop1___e5` -0.297 | 0 · `lag1__coconut` 0 | 0 · `rank___sP` 2 | 1 · `gaptop1___sS` -0.794 | 0 · `rank__n_hit07` 2 | 1.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +2.899 | +3.887 (3) · CatBoost +3.971 | +5.656 (3) · LightGBM +3.031 | +4.32 (3) · ensemble +3.3 | +4.621 (3).
7. **XGBoost drivers** (fold-3 model; margin truth − rank 1 -1.535): -0.56 `rank___sP` (2 | 1) · -0.188 `raw__pop_e1` (0 | 0) · -0.138 `gaptop1___sS` (-0.794 | 0) · +0.126 `lag1___e5` (-0.297 | 0) · -0.087 `rank__loss_intensity_coverage` (2 | 1) · +0.086 `gapmax__st_fp_mlp_z` (-0.355 | 0).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: Cf78aa126 (catalogue, incumbent rank 1) · Ca8be4aa0 (PubChem, incumbent rank 3) · ★Ca44f87a6 (catalogue, incumbent rank 2).
9. **Outcome**: rank 2 → **3**; RR@25 0.5 → **0.333**.

#### Q05a9c3b3 · class2 · C worsened · R3TRAIN · fold 3
1. **Query and pool**: 1099 pool rows (`n_cand` 1299), 4 spectra; catalogue 59 · expansion 784 · PubChem 256. The truth enters through **catalogue** at test time.
2. **Incumbent order**: truth at rank **40** (score 2.328, gap to rank 1 -1.358). Top 3: Caf3b02a6 (catalogue, 3.686) · C46a89001 (catalogue, 3.358) · C572d9ba8 (catalogue, 3.078).
3. **Top-100 cut**: 100 of 1099 rows kept; truth inside: **yes**; score at the cut 1.873.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 2.328 | 3.476 (39) · `_sP` -2.197 | -1.234 (36) · `_sB` -2.493 | -0.721 (4) · `_sS` -3.967 | -2.624 (51) · `_sR4b` -0.307 | 0.634 (26) · `dmax` 0 | 0 (1) · `emax` 0 | 0 (1) · `top1cnt` 0 | 0 (1) · `n_hit07` 0 | 0 (1) · `fp_mlp` 0.144 | 0.201 (84) · `analog` 0.09 | 0.085 (17) · `pop_e1` 0 | 2.89 (85) · `mass_error_ppm` 0.038 | 0.038 (1) · `v2_int12w` 0.209 | 0.25 (87) · `cut_match_precision` 0.018 | 0 (35) · `logp` 1.035 | 2.037 (86) · `tpsa` 220.26 | 214.81 (21).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 40 | 1 · `rank__top1cnt` 40 | 1 · `rank__cut_spectrum_count` 40 | 1 · `rank___e5` 39 | 1 · `gapmax___e5` -1.148 | 0 · `gaptop1___e5` -1.148 | 0 · `lag1__coconut` 0 | 0 · `rank___sP` 36 | 3 · `gaptop1___sS` -1.343 | 0 · `rank__n_hit07` 40 | 1.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost -0.795 | +2.39 (73) · CatBoost -0.769 | +3.441 (66) · LightGBM -0.689 | +3.009 (67) · ensemble -0.751 | +2.947 (68).
7. **XGBoost drivers** (fold-3 model; margin truth − rank 1 -4.197): -0.763 `rank__loss_intensity_coverage` (40 | 1) · -0.595 `raw__pop_e1` (0 | 2.89) · -0.491 `rank__log_candidate_count` (40 | 1) · -0.4 `rank__top1cnt` (40 | 1) · -0.143 `rank__cut_applicable` (40 | 1) · +0.138 `raw__fp_mlp_gap` (-0.072 | -0.015).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: Caf3b02a6 (catalogue, incumbent rank 1) · Cd58ff27c (expansion, incumbent rank 41) · C572d9ba8 (catalogue, incumbent rank 3).
9. **Outcome**: rank 40 → **68**; RR@25 0 → **0**.

#### Q87f2ecef · class2 · C worsened · R3TRAIN · fold 0
1. **Query and pool**: 199 pool rows (`n_cand` 199), 1 spectrum; catalogue 39 · expansion 160 · PubChem 0. The truth enters through **catalogue** at test time.
2. **Incumbent order**: truth at rank **3** (score 3.236, gap to rank 1 -0.903). Top 3: C2ad34b7c (catalogue, 4.139) · C592923e7 (catalogue, 3.239) · ★Cf0741f07 (catalogue, 3.236).
3. **Top-100 cut**: 100 of 199 rows kept; truth inside: **yes**; score at the cut 0.164.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 3.026 | 4.139 (3) · `_sP` -3.415 | -1.761 (10) · `_sB` -2.707 | -1.016 (5) · `_sS` -4.228 | -2.697 (20) · `_sR4b` -1.326 | 0.815 (15) · `dmax` 0 | 0 (1) · `emax` 0 | 0 (1) · `top1cnt` 0 | 0 (1) · `n_hit07` 0 | 0 (1) · `fp_mlp` 0 | 0 (1) · `analog` 0.106 | 0.163 (61) · `pop_e1` 8.556 | 1.946 (5) · `mass_error_ppm` 11.933 | 5.309 (14) · `v2_int12w` 0 | 0 (1) · `cut_match_precision` 0 | 0 (1) · `logp` 0.271 | 4.654 (77) · `tpsa` 100.85 | 55.84 (32).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 3 | 1 · `rank__top1cnt` 3 | 1 · `rank__cut_spectrum_count` 3 | 1 · `rank___e5` 3 | 1 · `gapmax___e5` -1.113 | 0 · `gaptop1___e5` -1.113 | 0 · `lag1__coconut` 0 | 0 · `rank___sP` 10 | 1 · `gaptop1___sS` -1.531 | 0 · `rank__n_hit07` 3 | 1.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +2.452 | +2.962 (5) · CatBoost +2.518 | +3.915 (6) · LightGBM +2.249 | +2.794 (4) · ensemble +2.406 | +3.223 (5).
7. **XGBoost drivers** (fold-0 model; margin truth − rank 1 -0.593): -0.689 `rank___sP` (10 | 1) · +0.597 `raw__pop_e1` (8.556 | 1.946) · -0.353 `rank__log_candidate_count` (3 | 1) · -0.153 `gaptop1___e5` (-1.113 | 0) · +0.138 `rank__pop_e1` (5 | 52) · +0.106 `pair___e5*pop_e1` (12.049 | -2.328).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: C2ad34b7c (catalogue, incumbent rank 1) · C3402f5c4 (expansion, incumbent rank 12) · C9c3e61f1 (expansion, incumbent rank 8).
9. **Outcome**: rank 3 → **5**; RR@25 0.333 → **0.2**.

#### Qcdfe6103 · class2 · C worsened · R3TRAIN · fold 0
1. **Query and pool**: 1507 pool rows (`n_cand` 1741), 3 spectra; catalogue 120 · expansion 1108 · PubChem 279. The truth enters through **catalogue** at test time.
2. **Incumbent order**: truth at rank **5** (score 4.074, gap to rank 1 -2.236). Top 3: Ccc0b98fb (catalogue, 6.309) · C63cec971 (catalogue, 5.265) · Ca6216223 (catalogue, 4.818).
3. **Top-100 cut**: 100 of 1507 rows kept; truth inside: **yes**; score at the cut 2.385.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 3.864 | 6.099 (5) · `_sP` -3.121 | 0.133 (13) · `_sB` -4.096 | 1.773 (10) · `_sS` -5.782 | 1.18 (65) · `_sR4b` -0.056 | 2.851 (19) · `dmax` 0 | 0.757 (2) · `emax` 0 | 0.735 (2) · `top1cnt` 0 | 1 (2) · `n_hit07` 0 | 1 (2) · `fp_mlp` 0.336 | 0.46 (85) · `analog` 0.264 | 0.335 (44) · `pop_e1` 5.541 | 4.867 (2) · `mass_error_ppm` 0.082 | 0.082 (1) · `v2_int12w` 0.292 | 0.325 (18) · `cut_match_precision` 0.025 | 0.021 (8) · `logp` -2.691 | -2.266 (47) · `tpsa` 198.76 | 176.76 (2).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 5 | 1 · `rank__top1cnt` 5 | 1 · `rank__cut_spectrum_count` 5 | 1 · `rank___e5` 5 | 1 · `gapmax___e5` -2.236 | 0 · `gaptop1___e5` -2.236 | 0 · `lag1__coconut` 0 | 0 · `rank___sP` 13 | 1 · `gaptop1___sS` -6.962 | 0 · `rank__n_hit07` 5 | 1.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +1.765 | +5.171 (7) · CatBoost +2.179 | +6.342 (5) · LightGBM +1.557 | +4.286 (8) · ensemble +1.834 | +5.266 (6).
7. **XGBoost drivers** (fold-0 model; margin truth − rank 1 -3.504): -0.643 `rank___sP` (13 | 1) · -0.402 `rank__log_candidate_count` (5 | 1) · -0.289 `gapmax___sP` (-3.254 | 0) · -0.269 `gaptop1___sS` (-6.962 | 0) · -0.263 `gaptop1___e5` (-2.236 | 0) · -0.229 `gapmax___sS` (-6.962 | 0).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: Ccc0b98fb (catalogue, incumbent rank 1) · Ca6216223 (catalogue, incumbent rank 3) · C63cec971 (catalogue, incumbent rank 2).
9. **Outcome**: rank 5 → **6**; RR@25 0.2 → **0.167**.

#### Qd4fd72a8 · class2 · C worsened · R3TRAIN · fold 4
1. **Query and pool**: 421 pool rows (`n_cand` 637), 2 spectra; catalogue 39 · expansion 100 · PubChem 282. The truth enters through **catalogue** at test time.
2. **Incumbent order**: truth at rank **6** (score 3.162, gap to rank 1 -2.845). Top 3: Cca9b1ea7 (catalogue, 6.007) · C288ad537 (catalogue, 4.049) · Cf2d84551 (catalogue, 3.679).
3. **Top-100 cut**: 100 of 421 rows kept; truth inside: **yes**; score at the cut 0.644.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 3.162 | 5.905 (6) · `_sP` -1.527 | -0.439 (2) · `_sB` -4.475 | 0.191 (10) · `_sS` -5.997 | -0.3 (74) · `_sR4b` -0.161 | 1.459 (4) · `dmax` 0 | 0 (1) · `emax` 0 | 0 (1) · `top1cnt` 0 | 0 (1) · `n_hit07` 0 | 0 (1) · `fp_mlp` 0.177 | 0.238 (34) · `analog` 0.152 | 0.171 (13) · `pop_e1` 2.639 | 5.598 (29) · `mass_error_ppm` 0.949 | 0.949 (1) · `v2_int12w` 0.068 | 0.083 (48) · `cut_match_precision` 0.026 | 0.03 (45) · `logp` 0.852 | 1.416 (82) · `tpsa` 66.76 | 66.76 (19).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 6 | 1 · `rank__top1cnt` 6 | 1 · `rank__cut_spectrum_count` 6 | 1 · `rank___e5` 6 | 1 · `gapmax___e5` -2.743 | 0 · `gaptop1___e5` -2.743 | 0 · `lag1__coconut` 0 | 0 · `rank___sP` 2 | 1 · `gaptop1___sS` -5.697 | 0 · `rank__n_hit07` 6 | 1.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +1.939 | +3.534 (7) · CatBoost +1.051 | +6.171 (13) · LightGBM +2.033 | +4.056 (5) · ensemble +1.674 | +4.587 (8).
7. **XGBoost drivers** (fold-4 model; margin truth − rank 1 -2.781): -0.38 `rank__log_candidate_count` (6 | 1) · -0.319 `gapmax___e5` (-2.743 | 0) · -0.307 `rank___sP` (2 | 1) · -0.28 `raw__pop_e1` (2.639 | 5.598) · -0.239 `rank___sS` (74 | 1) · +0.225 `gapmax___sR4b` (-1.621 | 0).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: Cca9b1ea7 (catalogue, incumbent rank 1) · Cf2d84551 (catalogue, incumbent rank 3) · C288ad537 (catalogue, incumbent rank 2).
9. **Outcome**: rank 6 → **8**; RR@25 0.167 → **0.125**.

#### Q67587d6f · class2 · C worsened · R3TRAIN · fold 3
1. **Query and pool**: 482 pool rows (`n_cand` 701), 1 spectrum; catalogue 95 · expansion 116 · PubChem 271. The truth enters through **catalogue** at test time.
2. **Incumbent order**: truth at rank **3** (score 4.002, gap to rank 1 -1.165). Top 3: C2d68412d (catalogue, 5.167) · Ca3e0a573 (catalogue, 5.128) · ★C450ea630 (catalogue, 4.002).
3. **Top-100 cut**: 100 of 482 rows kept; truth inside: **yes**; score at the cut 1.073.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 4.002 | 4.957 (3) · `_sP` 0.755 | 1.721 (3) · `_sB` -1.883 | 1.885 (7) · `_sS` -3.035 | 0.177 (7) · `_sR4b` 0.429 | 1.986 (9) · `dmax` 0 | 0 (1) · `emax` 0 | 0 (1) · `top1cnt` 0 | 0 (1) · `n_hit07` 0 | 0 (1) · `fp_mlp` 0.335 | 0.331 (6) · `analog` 0.211 | 0.286 (17) · `pop_e1` 8.109 | 6.659 (4) · `mass_error_ppm` 1.805 | 1.805 (2) · `v2_int12w` 0.264 | 0.794 (17) · `cut_match_precision` 0.1 | 0.083 (59) · `logp` 2.908 | 2.653 (13) · `tpsa` 37.3 | 26.3 (3).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 3 | 1 · `rank__top1cnt` 3 | 1 · `rank__cut_spectrum_count` 3 | 1 · `rank___e5` 3 | 1 · `gapmax___e5` -0.955 | 0 · `gaptop1___e5` -0.955 | 0 · `lag1__coconut` 0 | 0 · `rank___sP` 3 | 2 · `gaptop1___sS` -3.212 | 0 · `rank__n_hit07` 3 | 1.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +2.958 | +3.825 (3) · CatBoost +3.775 | +5.14 (4) · LightGBM +2.685 | +4.126 (4) · ensemble +3.139 | +4.364 (4).
7. **XGBoost drivers** (fold-3 model; margin truth − rank 1 -1.42): +0.229 `lag1___e5` (-0.916 | 0) · -0.215 `gapmax___sS` (-3.729 | -0.518) · -0.193 `rank__log_candidate_count` (3 | 1) · -0.148 `gaptop1___sS` (-3.212 | 0) · +0.142 `lag1___sR4b` (-1.79 | 0) · -0.118 `gaptop1__tpsa` (11 | 0).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: C2d68412d (catalogue, incumbent rank 1) · Ca3e0a573 (catalogue, incumbent rank 2) · Cce460408 (PubChem, incumbent rank 4).
9. **Outcome**: rank 3 → **4**; RR@25 0.333 → **0.25**.

#### Qf2a83ec2 · class2 · C worsened · R3DEV · fold 1
1. **Query and pool**: 372 pool rows (`n_cand` 614), 2 spectra; catalogue 71 · expansion 103 · PubChem 198. The truth enters through **catalogue** at test time.
2. **Incumbent order**: truth at rank **13** (score 2.413, gap to rank 1 -1.254). Top 3: C86f066c0 (catalogue, 3.667) · C8fd9fc19 (catalogue, 3.279) · Cd9d1e237 (catalogue, 2.991).
3. **Top-100 cut**: 100 of 372 rows kept; truth inside: **yes**; score at the cut 1.055.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 2.413 | 3.457 (13) · `_sP` -1.774 | -0.793 (14) · `_sB` -4.232 | -3.805 (14) · `_sS` -5.322 | -4.011 (63) · `_sR4b` -0.832 | -0.166 (37) · `dmax` 0 | 0 (1) · `emax` 0 | 0 (1) · `top1cnt` 0 | 0 (1) · `n_hit07` 0 | 0 (1) · `fp_mlp` 0.222 | 0.221 (12) · `analog` 0.135 | 0.101 (38) · `pop_e1` 5.927 | 7.535 (44) · `mass_error_ppm` 2.949 | 2.949 (1) · `v2_int12w` 0.425 | 0.731 (89) · `cut_match_precision` 0 | 0.031 (55) · `logp` 2.05 | 1.317 (30) · `tpsa` 40.46 | 40.46 (1).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 13 | 1 · `rank__top1cnt` 13 | 1 · `rank__cut_spectrum_count` 13 | 1 · `rank___e5` 13 | 1 · `gapmax___e5` -1.044 | 0 · `gaptop1___e5` -1.044 | 0 · `lag1__coconut` 0 | 0 · `rank___sP` 14 | 1 · `gaptop1___sS` -1.311 | 0 · `rank__n_hit07` 13 | 1.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +1.217 | +2.699 (14) · CatBoost +0.459 | +4.396 (25) · LightGBM +0.749 | +2.615 (24) · ensemble +0.808 | +3.237 (22).
7. **XGBoost drivers** (fold-1 model; margin truth − rank 1 -2.044): -1.369 `rank__log_candidate_count` (13 | 1) · -0.591 `rank___sP` (14 | 1) · -0.207 `rank__cut_spectrum_count` (13 | 1) · +0.202 `within__v2_peak12w` (-0.173 | 0.127) · +0.163 `lag1__pop_e1` (2.316 | 0) · +0.151 `within__rk` (-1.508 | 0.064).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: C86f066c0 (catalogue, incumbent rank 1) · C8fd9fc19 (catalogue, incumbent rank 2) · C9ffae650 (expansion, incumbent rank 23).
9. **Outcome**: rank 13 → **22**; RR@25 0.077 → **0.045**.

### class2 · D beyond the top-100 cut (7 of 7 groups)

#### Q981c0b6b · class2 · D beyond the top-100 cut · R3DEV · fold 2
1. **Query and pool**: 907 pool rows (`n_cand` 1202), 3 spectra; catalogue 165 · expansion 528 · PubChem 214. The truth enters through **catalogue** at test time.
2. **Incumbent order**: truth at rank **440** (score 0.404, gap to rank 1 -5.236). Top 3: C57c94bb8 (catalogue, 5.64) · Ce8ddddd7 (catalogue, 4.514) · Ccfcf5a30 (catalogue, 4.412).
3. **Top-100 cut**: 100 of 907 rows kept; truth inside: **no**; score at the cut 1.499.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 0.404 | 5.64 (101) · `_sP` -4.951 | 0.133 (89) · `_sB` -8.393 | -0.592 (101) · `_sS` -8.996 | 0.673 (101) · `_sR4b` -2.715 | 2.02 (100) · `dmax` 0 | 0.592 (2) · `emax` 0 | 0.492 (2) · `top1cnt` 0 | 1 (2) · `n_hit07` 0 | 0 (1) · `fp_mlp` 0.118 | 0.219 (100) · `analog` 0.122 | 0.194 (90) · `pop_e1` 4.06 | 5.817 (43) · `mass_error_ppm` 2.016 | 2.016 (2) · `v2_int12w` 0.158 | 0.219 (91) · `cut_match_precision` 0.028 | 0.067 (97) · `logp` 0.505 | 2.032 (98) · `tpsa` 66.76 | 77.76 (32).
9. **Outcome**: RR@25 0 → 0. incumbent rank 440 > 100: outside the rerank depth; the reranker cannot move it

#### Qdd8a5259 · class2 · D beyond the top-100 cut · R3DEV · fold 1
1. **Query and pool**: 1534 pool rows (`n_cand` 1742), 2 spectra; catalogue 328 · expansion 1023 · PubChem 183. The truth enters through **catalogue** at test time.
2. **Incumbent order**: truth at rank **141** (score 1.839, gap to rank 1 -2.02). Top 3: Cacb75cd1 (catalogue, 3.859) · C099d2df4 (catalogue, 3.243) · Caf09b2b1 (catalogue, 3.209).
3. **Top-100 cut**: 100 of 1534 rows kept; truth inside: **no**; score at the cut 2.115.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 1.839 | 3.649 (101) · `_sP` -5.13 | -4.072 (99) · `_sB` -3.398 | -3.686 (93) · `_sS` -4.479 | -4.308 (83) · `_sR4b` -0.966 | -1.439 (75) · `dmax` 0 | 0 (1) · `emax` 0 | 0 (1) · `top1cnt` 0 | 0 (1) · `n_hit07` 0 | 0 (1) · `fp_mlp` 0.137 | 0.129 (83) · `analog` 0.149 | 0.1 (8) · `pop_e1` 2.639 | 13.82 (64) · `mass_error_ppm` 3.531 | 3.531 (1) · `v2_int12w` 0 | 0 (1) · `cut_match_precision` 0 | 0 (1) · `logp` 2.349 | 2.12 (61) · `tpsa` 76.74 | 94.83 (57).
9. **Outcome**: RR@25 0 → 0. incumbent rank 141 > 100: outside the rerank depth; the reranker cannot move it

#### Q3ebb1def · class2 · D beyond the top-100 cut · R3TRAIN · fold 1
1. **Query and pool**: 2361 pool rows (`n_cand` 2627), 5 spectra; catalogue 451 · expansion 1614 · PubChem 296. The truth enters through **catalogue** at test time.
2. **Incumbent order**: truth at rank **220** (score 1.66, gap to rank 1 -5.142). Top 3: C14907e68 (catalogue, 6.802) · C15cdede9 (catalogue, 3.676) · C08447799 (catalogue, 3.646).
3. **Top-100 cut**: 100 of 2361 rows kept; truth inside: **no**; score at the cut 2.242.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 1.66 | 6.802 (101) · `_sP` -4.479 | -2.334 (18) · `_sB` -8.627 | -1.881 (101) · `_sS` -9.534 | -2.353 (101) · `_sR4b` -2.186 | -0.121 (101) · `dmax` 0 | 0 (1) · `emax` 0 | 0 (1) · `top1cnt` 0 | 0 (1) · `n_hit07` 0 | 0 (1) · `fp_mlp` 0.092 | 0.116 (101) · `analog` 0.11 | 0.138 (79) · `pop_e1` 2.565 | 15.777 (37) · `mass_error_ppm` 9.058 | 4.365 (31) · `v2_int12w` 0.018 | 0 (36) · `cut_match_precision` 0 | 0 (1) · `logp` 2.381 | 3.069 (78) · `tpsa` 103.09 | 65.56 (11).
9. **Outcome**: RR@25 0 → 0. incumbent rank 220 > 100: outside the rerank depth; the reranker cannot move it

#### Q305dd36a · class2 · D beyond the top-100 cut · R3DEV · fold 0
1. **Query and pool**: 1141 pool rows (`n_cand` 1347), 2 spectra; catalogue 678 · expansion 375 · PubChem 88. The truth enters through **catalogue** at test time.
2. **Incumbent order**: truth at rank **113** (score 1.802, gap to rank 1 -1.875). Top 3: Cf8736994 (catalogue, 3.677) · Cdaf34cd4 (catalogue, 3.606) · Cf210697d (catalogue, 3.385).
3. **Top-100 cut**: 100 of 1141 rows kept; truth inside: **no**; score at the cut 1.925.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 1.802 | 3.467 (98) · `_sP` -1.025 | 0.375 (91) · `_sB` -1.895 | -1.568 (72) · `_sS` -3.828 | -1.713 (89) · `_sR4b` 0.161 | 1.46 (92) · `dmax` 0 | 0 (7) · `emax` 0 | 0 (3) · `top1cnt` 0 | 0 (1) · `n_hit07` 0 | 0 (1) · `fp_mlp` 0.168 | 0.188 (87) · `analog` 0.136 | 0.158 (91) · `pop_e1` 4.19 | 10.743 (29) · `mass_error_ppm` 2.329 | 2.329 (1) · `v2_int12w` 0.484 | 0.43 (7) · `cut_match_precision` 0.098 | 0.25 (92) · `logp` 5.23 | 4.443 (3) · `tpsa` 54.37 | 54.37 (56).
9. **Outcome**: RR@25 0 → 0. incumbent rank 113 > 100: outside the rerank depth; the reranker cannot move it

#### Q9330a145 · class2 · D beyond the top-100 cut · R3TRAIN · fold 2
1. **Query and pool**: 312 pool rows (`n_cand` 559), 2 spectra; catalogue 7 · expansion 7 · PubChem 298. The truth enters through **catalogue** at test time.
2. **Incumbent order**: truth at rank **130** (score 0.386, gap to rank 1 -2.179). Top 3: C37053fbb (PubChem, 2.565) · C0e961fe6 (PubChem, 2.103) · C72edaaae (PubChem, 2.054).
3. **Top-100 cut**: 100 of 312 rows kept; truth inside: **no**; score at the cut 1.174.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 0.386 | 2.565 (101) · `_sP` -2.653 | -0.279 (101) · `_sB` -6.204 | -0.184 (101) · `_sS` -6.642 | 0.802 (101) · `_sR4b` -2.575 | 2.577 (101) · `dmax` 0 | 0 (1) · `emax` 0 | 0 (1) · `top1cnt` 0 | 0 (1) · `n_hit07` 0 | 0 (1) · `fp_mlp` 0.103 | 0.172 (101) · `analog` 0.094 | 0.228 (101) · `pop_e1` 4.234 | 3.829 (5) · `mass_error_ppm` 0.833 | 0.216 (2) · `v2_int12w` 0 | 0.988 (101) · `cut_match_precision` 0 | 0.071 (101) · `logp` -0.928 | 2.958 (101) · `tpsa` 97.98 | 38.33 (1).
9. **Outcome**: RR@25 0 → 0. incumbent rank 130 > 100: outside the rerank depth; the reranker cannot move it

#### Qc7eab30b · class2 · D beyond the top-100 cut · R3TRAIN · fold 3
1. **Query and pool**: 355 pool rows (`n_cand` 540), 1 spectrum; catalogue 59 · expansion 94 · PubChem 202. The truth enters through **catalogue** at test time.
2. **Incumbent order**: truth at rank **151** (score 0.902, gap to rank 1 -5.25). Top 3: Cf0af1a15 (catalogue, 6.153) · C41c4f4b8 (catalogue, 5.166) · Cd64deef6 (catalogue, 4.689).
3. **Top-100 cut**: 100 of 355 rows kept; truth inside: **no**; score at the cut 1.375.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 0.902 | 6 (101) · `_sP` -2.916 | -0.208 (72) · `_sB` -9.027 | 0.581 (101) · `_sS` -8.971 | 0.967 (101) · `_sR4b` -3.681 | 2.889 (101) · `dmax` 0 | 0 (3) · `emax` 0 | 0 (3) · `top1cnt` 0 | 0 (2) · `n_hit07` 0 | 0 (3) · `fp_mlp` 0.146 | 0.312 (99) · `analog` 0.11 | 0.319 (101) · `pop_e1` 7.281 | 18.147 (35) · `mass_error_ppm` 0.347 | 0.347 (1) · `v2_int12w` 0 | 1 (88) · `cut_match_precision` 0 | 0.062 (73) · `logp` 1.081 | 1.351 (69) · `tpsa` 56.25 | 49.33 (20).
9. **Outcome**: RR@25 0 → 0. incumbent rank 151 > 100: outside the rerank depth; the reranker cannot move it

#### Qaf7a22e5 · class2 · D beyond the top-100 cut · R3TRAIN · fold 3
1. **Query and pool**: 2177 pool rows (`n_cand` 2422), 4 spectra; catalogue 337 · expansion 1574 · PubChem 266. The truth enters through **catalogue** at test time.
2. **Incumbent order**: truth at rank **122** (score 1.925, gap to rank 1 -2.757). Top 3: C4d7eaf0a (catalogue, 4.681) · Cf44398b6 (catalogue, 4.108) · C2fa272ce (catalogue, 3.921).
3. **Top-100 cut**: 100 of 2177 rows kept; truth inside: **no**; score at the cut 2.067.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 1.925 | 4.545 (99) · `_sP` -3.455 | -2.108 (56) · `_sB` -3.496 | -2.676 (71) · `_sS` -6.169 | -3.457 (96) · `_sR4b` -0.83 | -0.407 (56) · `dmax` 0 | 0 (1) · `emax` 0 | 0 (1) · `top1cnt` 0 | 0 (1) · `n_hit07` 0 | 0 (1) · `fp_mlp` 0.133 | 0.152 (46) · `analog` 0.124 | 0.113 (22) · `pop_e1` 0 | 11.9 (101) · `mass_error_ppm` 5.6 | 2.462 (2) · `v2_int12w` 0.239 | 0.1 (6) · `cut_match_precision` 0 | 0 (13) · `logp` 2.299 | 3.207 (40) · `tpsa` 103.35 | 95.84 (87).
9. **Outcome**: RR@25 0 → 0. incumbent rank 122 > 100: outside the rerank depth; the reranker cannot move it

### class2 · E not in the pool (15 of 111 groups)

#### Q3dea9753 · class2 · E not in the pool · R3TRAIN · fold 3
1. **Query and pool**: 92 pool rows (`n_cand` 92), 3 spectra; catalogue 92 · expansion 0 · PubChem 0. The truth enters through **catalogue** at test time.
2. **Incumbent order**: no truth row in the pool. Top 3: C182d5afa (catalogue, 3.477) · Cb5b98839 (catalogue, 2.87) · Cec1bc46e (catalogue, 2.678).
3. **Top-100 cut**: 92 of 92 rows kept; truth inside: **no**; score at the cut -1.484.
9. **Outcome**: RR@25 0 → 0. no truth row in the pool: no ranking stage can recover it

#### Q00bef302 · class2 · E not in the pool · R3TRAIN · fold 1
1. **Query and pool**: 71 pool rows (`n_cand` 71), 2 spectra; catalogue 6 · expansion 0 · PubChem 65. The truth enters through **catalogue** at test time.
2. **Incumbent order**: no truth row in the pool. Top 3: C685314ed (catalogue, 6.158) · C1c690efa (catalogue, 4.396) · C20d2e73f (catalogue, 3.981).
3. **Top-100 cut**: 71 of 71 rows kept; truth inside: **no**; score at the cut -0.839.
9. **Outcome**: RR@25 0 → 0. no truth row in the pool: no ranking stage can recover it

#### Qda3c4e57 · class2 · E not in the pool · R3TRAIN · fold 1
1. **Query and pool**: 489 pool rows (`n_cand` 719), 1 spectrum; catalogue 115 · expansion 88 · PubChem 286. The truth enters through **catalogue** at test time.
2. **Incumbent order**: no truth row in the pool. Top 3: C3a30e110 (catalogue, 5.296) · Ce95cd204 (catalogue, 5.037) · C889f03c2 (catalogue, 3.565).
3. **Top-100 cut**: 100 of 489 rows kept; truth inside: **no**; score at the cut 0.748.
9. **Outcome**: RR@25 0 → 0. no truth row in the pool: no ranking stage can recover it

#### Qeacdf257 · class2 · E not in the pool · R3TRAIN · fold 1
1. **Query and pool**: 570 pool rows (`n_cand` 771), 4 spectra; catalogue 104 · expansion 167 · PubChem 299. The truth enters through **catalogue** at test time.
2. **Incumbent order**: no truth row in the pool. Top 3: C6e2925b3 (catalogue, 3.342) · C61b3edee (PubChem, 2.878) · C9a3b25b0 (PubChem, 2.864).
3. **Top-100 cut**: 100 of 570 rows kept; truth inside: **no**; score at the cut 1.035.
9. **Outcome**: RR@25 0 → 0. no truth row in the pool: no ranking stage can recover it

#### Qbfee623c · class2 · E not in the pool · R3TRAIN · fold 1
1. **Query and pool**: 632 pool rows (`n_cand` 833), 2 spectra; catalogue 202 · expansion 134 · PubChem 296. The truth enters through **catalogue** at test time.
2. **Incumbent order**: no truth row in the pool. Top 3: Cdd972e8c (catalogue, 4.635) · C5d9d28e4 (catalogue, 3.196) · C01197c24 (PubChem, 2.484).
3. **Top-100 cut**: 100 of 632 rows kept; truth inside: **no**; score at the cut 1.303.
9. **Outcome**: RR@25 0 → 0. no truth row in the pool: no ranking stage can recover it

#### Q57e8e32c · class2 · E not in the pool · R3TRAIN · fold 1
1. **Query and pool**: 34 pool rows (`n_cand` 34), 1 spectrum; catalogue 1 · expansion 33 · PubChem 0. The truth enters through **catalogue** at test time.
2. **Incumbent order**: no truth row in the pool. Top 3: C7f4b3c8f (catalogue, 2.882) · C8640be2b (expansion, 1.33) · Cac4aed84 (expansion, 1.33).
3. **Top-100 cut**: 34 of 34 rows kept; truth inside: **no**; score at the cut -1.616.
9. **Outcome**: RR@25 0 → 0. no truth row in the pool: no ranking stage can recover it

#### Q8725ed08 · class2 · E not in the pool · R3DEV · fold 3
1. **Query and pool**: 296 pool rows (`n_cand` 485), 2 spectra; catalogue 3 · expansion 10 · PubChem 283. The truth enters through **catalogue** at test time.
2. **Incumbent order**: no truth row in the pool. Top 3: Cf902c375 (PubChem, 3.605) · Cf5cc7e60 (PubChem, 2.71) · Cb774086a (PubChem, 2.597).
3. **Top-100 cut**: 100 of 296 rows kept; truth inside: **no**; score at the cut 0.59.
9. **Outcome**: RR@25 0 → 0. no truth row in the pool: no ranking stage can recover it

#### Qf4a1bba8 · class2 · E not in the pool · R3TRAIN · fold 3
1. **Query and pool**: 539 pool rows (`n_cand` 748), 2 spectra; catalogue 139 · expansion 280 · PubChem 120. The truth enters through **catalogue** at test time.
2. **Incumbent order**: no truth row in the pool. Top 3: Cda42fa1b (catalogue, 4.221) · C3b8b22ba (catalogue, 3.852) · Cc380ee99 (catalogue, 3.832).
3. **Top-100 cut**: 100 of 539 rows kept; truth inside: **no**; score at the cut 1.375.
9. **Outcome**: RR@25 0 → 0. no truth row in the pool: no ranking stage can recover it

#### Q1b1cf01f · class2 · E not in the pool · R3TRAIN · fold 3
1. **Query and pool**: 90 pool rows (`n_cand` 90), 4 spectra; catalogue 90 · expansion 0 · PubChem 0. The truth enters through **catalogue** at test time.
2. **Incumbent order**: no truth row in the pool. Top 3: C77b384be (catalogue, 2.408) · Cccdf1a4a (catalogue, 1.827) · C6e7d3017 (catalogue, 1.801).
3. **Top-100 cut**: 90 of 90 rows kept; truth inside: **no**; score at the cut -1.812.
9. **Outcome**: RR@25 0 → 0. no truth row in the pool: no ranking stage can recover it

#### Q768db19d · class2 · E not in the pool · R3DEV · fold 1
1. **Query and pool**: 420 pool rows (`n_cand` 620), 2 spectra; catalogue 59 · expansion 61 · PubChem 300. The truth enters through **catalogue** at test time.
2. **Incumbent order**: no truth row in the pool. Top 3: C62c33bbd (PubChem, 3.098) · Cdd1a0d38 (catalogue, 3.095) · Cc7da409a (catalogue, 2.835).
3. **Top-100 cut**: 100 of 420 rows kept; truth inside: **no**; score at the cut 0.872.
9. **Outcome**: RR@25 0 → 0. no truth row in the pool: no ranking stage can recover it

#### Q94938ebc · class2 · E not in the pool · R3TRAIN · fold 2
1. **Query and pool**: 34 pool rows (`n_cand` 34), 2 spectra; catalogue 1 · expansion 0 · PubChem 33. The truth enters through **catalogue** at test time.
2. **Incumbent order**: no truth row in the pool. Top 3: C0b4a0d31 (PubChem, 2.18) · C5d5d0ef6 (PubChem, 1.374) · C081eb574 (PubChem, 1.294).
3. **Top-100 cut**: 34 of 34 rows kept; truth inside: **no**; score at the cut -1.42.
9. **Outcome**: RR@25 0 → 0. no truth row in the pool: no ranking stage can recover it

#### Q1b850392 · class2 · E not in the pool · R3DEV · fold 4
1. **Query and pool**: 33 pool rows (`n_cand` 33), 4 spectra; catalogue 3 · expansion 0 · PubChem 30. The truth enters through **catalogue** at test time.
2. **Incumbent order**: no truth row in the pool. Top 3: C8d910b13 (PubChem, 2.034) · Cb307caa3 (PubChem, 1.867) · C9b062963 (PubChem, 1.663).
3. **Top-100 cut**: 33 of 33 rows kept; truth inside: **no**; score at the cut -1.246.
9. **Outcome**: RR@25 0 → 0. no truth row in the pool: no ranking stage can recover it

#### Qe769910e · class2 · E not in the pool · R3TRAIN · fold 0
1. **Query and pool**: 289 pool rows (`n_cand` 360), 2 spectra; catalogue 1 · expansion 2 · PubChem 286. The truth enters through **catalogue** at test time.
2. **Incumbent order**: no truth row in the pool. Top 3: C9c0985c6 (catalogue, 2.858) · Cbcc00e40 (PubChem, 2.594) · Ca6343d50 (PubChem, 2.287).
3. **Top-100 cut**: 100 of 289 rows kept; truth inside: **no**; score at the cut 0.908.
9. **Outcome**: RR@25 0 → 0. no truth row in the pool: no ranking stage can recover it

#### Q0b9e6fb1 · class2 · E not in the pool · R3TRAIN · fold 3
1. **Query and pool**: 1062 pool rows (`n_cand` 1281), 2 spectra; catalogue 461 · expansion 309 · PubChem 292. The truth enters through **catalogue** at test time.
2. **Incumbent order**: no truth row in the pool. Top 3: Ceb72fdf1 (catalogue, 3.907) · C02b5cf4f (catalogue, 3.644) · C889e385a (catalogue, 3.171).
3. **Top-100 cut**: 100 of 1062 rows kept; truth inside: **no**; score at the cut 1.869.
9. **Outcome**: RR@25 0 → 0. no truth row in the pool: no ranking stage can recover it

#### Q1620f979 · class2 · E not in the pool · R3TRAIN · fold 2
1. **Query and pool**: 315 pool rows (`n_cand` 559), 2 spectra; catalogue 8 · expansion 7 · PubChem 300. The truth enters through **catalogue** at test time.
2. **Incumbent order**: no truth row in the pool. Top 3: Ca8ad4b81 (PubChem, 2.914) · Cd8875626 (PubChem, 2.503) · Cf9a8a65a (PubChem, 2.387).
3. **Top-100 cut**: 100 of 315 rows kept; truth inside: **no**; score at the cut 0.512.
9. **Outcome**: RR@25 0 → 0. no truth row in the pool: no ranking stage can recover it

## class3

### class3 · A improved (15 of 554 groups)

#### Q8afda05c · class3 · A improved · R3TRAIN · fold 1
1. **Query and pool**: 314 pool rows (`n_cand` 541), 1 spectrum; catalogue 2 · expansion 21 · PubChem 291. The truth enters through **PubChem** at test time (truth_pc_rank 23); in the panel its row is the catalogue record, used test-like.
2. **Incumbent order**: truth at rank **4** (score 2.744, gap to rank 1 -0.566). Top 3: C7e358f64 (expansion, 3.31) · C1889b3cc (expansion, 2.891) · Cd9f5be55 (PubChem, 2.751).
3. **Top-100 cut**: 100 of 314 rows kept; truth inside: **yes**; score at the cut 0.28.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 2.744 | 3.31 (4) · `_sP` -1.403 | -1.403 (41) · `_sB` -2.78 | -3.185 (39) · `_sS` -0.134 | -1.022 (21) · `_sR4b` 1.525 | 1.209 (27) · `dmax` 0 | 0 (1) · `emax` 0 | 0 (1) · `top1cnt` 0 | 0 (1) · `n_hit07` 0 | 0 (1) · `fp_mlp` 0.221 | 0.22 (26) · `analog` 0.14 | 0.126 (33) · `pop_e1` 7.33 | 11.734 (10) · `mass_error_ppm` 0.044 | 0.044 (5) · `v2_int12w` 1 | 1 (1) · `cut_match_precision` 0.111 | 0.1 (49) · `logp` 1.15 | -0.033 (10) · `tpsa` 97.51 | 106.69 (59).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 4 | 1 · `rank__top1cnt` 4 | 1 · `rank__cut_spectrum_count` 4 | 1 · `rank___e5` 4 | 1 · `gapmax___e5` -0.566 | 0 · `gaptop1___e5` -0.566 | 0 · `lag1__coconut` 0 | 0 · `rank___sP` 41 | 42 · `gaptop1___sS` 0.887 | 0 · `rank__n_hit07` 4 | 1.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +2.415 | +2.887 (2) · CatBoost +3.077 | +3.895 (2) · LightGBM +2.779 | +2.648 (1) · ensemble +2.757 | +3.143 (2).
7. **XGBoost drivers** (fold-1 model; margin truth − rank 1 -0.725): -0.517 `rank__log_candidate_count` (4 | 1) · -0.354 `rank__pop_e1` (10 | 2) · +0.208 `lag1__pop_e1` (1.005 | 0) · -0.181 `gaptop1__pop_e1` (-4.404 | 0) · +0.108 `pow2___zP` (0.092 | 0.092) · +0.088 `gapmax___sS` (-1.705 | -2.592).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: C7e358f64 (expansion, incumbent rank 1) · ★C843e6d9f (PubChem at test time, incumbent rank 4) · C1889b3cc (expansion, incumbent rank 2).
9. **Outcome**: rank 4 → **2**; RR@25 0.25 → **0.5**.

#### Q90de23de · class3 · A improved · R3TRAIN · fold 4
1. **Query and pool**: 416 pool rows (`n_cand` 624), 1 spectrum; catalogue 127 · expansion 41 · PubChem 248. The truth enters through **expansion** at test time (truth_pc_rank 280); in the panel its row is the catalogue record, used test-like.
2. **Incumbent order**: truth at rank **11** (score 2.717, gap to rank 1 -0.707). Top 3: C9fbc525c (catalogue, 3.424) · C80814c78 (catalogue, 3.399) · Cd3afc3f9 (PubChem, 3.379).
3. **Top-100 cut**: 100 of 416 rows kept; truth inside: **yes**; score at the cut 1.073.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 2.651 | 3.245 (11) · `_sP` -0.746 | 0.28 (12) · `_sB` -5.808 | -4.203 (37) · `_sS` -4.038 | -6.027 (15) · `_sR4b` -0.049 | -0.168 (26) · `dmax` 0 | 0 (2) · `emax` 0 | 0 (1) · `top1cnt` 0 | 0 (1) · `n_hit07` 0 | 0 (1) · `fp_mlp` 0.199 | 0.179 (1) · `analog` 0.21 | 0.178 (28) · `pop_e1` 5.402 | 8.526 (19) · `mass_error_ppm` 0.8 | 0.8 (1) · `v2_int12w` 0.173 | 0.25 (87) · `cut_match_precision` 0.125 | 0.15 (49) · `logp` 5.504 | 5.502 (64) · `tpsa` 20.23 | 20.23 (1).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 11 | 1 · `rank__top1cnt` 11 | 1 · `rank__cut_spectrum_count` 11 | 1 · `rank___e5` 11 | 3 · `gapmax___e5` -0.728 | -0.134 · `gaptop1___e5` -0.595 | 0 · `lag1__coconut` 0 | 0 · `rank___sP` 12 | 5 · `gaptop1___sS` 1.989 | 0 · `rank__n_hit07` 11 | 1.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +2.187 | +2.452 (8) · CatBoost +1.823 | +3.082 (9) · LightGBM +2.511 | +2.198 (3) · ensemble +2.174 | +2.577 (7).
7. **XGBoost drivers** (fold-4 model; margin truth − rank 1 -0.383): -0.592 `rank__top1cnt` (11 | 1) · +0.532 `within__coconut` (-0.62 | 0.38) · -0.455 `rank__log_candidate_count` (11 | 1) · -0.229 `gaptop1__pop_e1` (-3.124 | 0) · +0.17 `lag1___zR4b` (-1.079 | 0) · -0.111 `rank__n_hit07` (11 | 1).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: C9fbc525c (catalogue, incumbent rank 1) · Cd3afc3f9 (PubChem, incumbent rank 3) · C80814c78 (catalogue, incumbent rank 2).
9. **Outcome**: rank 11 → **7**; RR@25 0.091 → **0.143**.

#### Qa83d11ba · class3 · A improved · R3DEV · fold 2
1. **Query and pool**: 877 pool rows (`n_cand` 1080), 1 spectrum; catalogue 104 · expansion 536 · PubChem 237. The truth enters through **expansion** at test time (truth_pc_rank 20); in the panel its row is the catalogue record, used test-like.
2. **Incumbent order**: truth at rank **5** (score 5.512, gap to rank 1 -0.461). Top 3: Ca77e7cd6 (catalogue, 5.973) · C22fb3d36 (catalogue, 5.754) · C6bd18926 (catalogue, 5.59).
3. **Top-100 cut**: 100 of 877 rows kept; truth inside: **yes**; score at the cut 1.156.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 5.302 | 5.763 (7) · `_sP` -0.009 | 2.656 (11) · `_sB` 0.624 | 2.161 (7) · `_sS` 1.51 | 1.405 (2) · `_sR4b` 2.752 | 2.995 (3) · `dmax` 0 | 0 (1) · `emax` 0 | 0 (1) · `top1cnt` 0 | 0 (1) · `n_hit07` 0 | 0 (1) · `fp_mlp` 0.311 | 0.291 (1) · `analog` 0.247 | 0.234 (2) · `pop_e1` 3.511 | 2.303 (27) · `mass_error_ppm` 4.361 | 4.361 (17) · `v2_int12w` 0.702 | 0.702 (13) · `cut_match_precision` 0.188 | 0.214 (29) · `logp` 3.455 | 3.167 (39) · `tpsa` 146.04 | 149.2 (7).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 5 | 1 · `rank__top1cnt` 5 | 1 · `rank__cut_spectrum_count` 5 | 1 · `rank___e5` 7 | 1 · `gapmax___e5` -0.461 | 0 · `gaptop1___e5` -0.461 | 0 · `lag1__coconut` -1 | 0 · `rank___sP` 11 | 1 · `gaptop1___sS` 0.105 | 0 · `rank__n_hit07` 5 | 1.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +3.258 | +2.82 (2) · CatBoost +3.994 | +4.086 (2) · LightGBM +3.492 | +3.099 (2) · ensemble +3.581 | +3.335 (2).
7. **XGBoost drivers** (fold-2 model; margin truth − rank 1 +0.941): +0.469 `within__coconut` (-0.55 | 0.45) · -0.396 `rank___sP` (11 | 1) · +0.278 `rank___sS` (2 | 3) · -0.275 `rank___e5` (7 | 1) · +0.254 `lag1__coconut` (-1 | 0) · +0.235 `raw__pop_e1` (3.511 | 2.303).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: Ca77e7cd6 (catalogue, incumbent rank 1) · C7f317628 (expansion, incumbent rank 9) · ★Ca8da0884 (expansion at test time, incumbent rank 5).
9. **Outcome**: rank 5 → **3**; RR@25 0.2 → **0.333**.

#### Q81fa6c60 · class3 · A improved · R3TRAIN · fold 1
1. **Query and pool**: 1231 pool rows (`n_cand` 1446), 1 spectrum; catalogue 198 · expansion 786 · PubChem 247. The truth enters through **expansion** at test time (truth_pc_rank 8); in the panel its row is the catalogue record, used test-like.
2. **Incumbent order**: truth at rank **3** (score 5.304, gap to rank 1 -1.069). Top 3: C00b4bc97 (catalogue, 6.373) · C7273a5fd (catalogue, 5.543) · ★Cce492c9e (expansion at test time, 5.304).
3. **Top-100 cut**: 100 of 1231 rows kept; truth inside: **yes**; score at the cut 1.591.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 5.304 | 6.373 (3) · `_sP` 0.987 | 4.333 (9) · `_sB` -1.396 | -0.294 (2) · `_sS` -1.255 | -0.517 (2) · `_sR4b` 1.71 | 2.698 (4) · `dmax` 0 | 0 (6) · `emax` 0 | 0 (4) · `top1cnt` 0 | 0 (1) · `n_hit07` 0 | 0 (1) · `fp_mlp` 0.33 | 0.372 (6) · `analog` 0.594 | 0.665 (4) · `pop_e1` 4.635 | 5.635 (14) · `mass_error_ppm` 0.467 | 0.467 (12) · `v2_int12w` 0.595 | 0.398 (1) · `cut_match_precision` 0.25 | 0.25 (6) · `logp` 3.301 | 2.781 (56) · `tpsa` 105.84 | 105.84 (5).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 3 | 1 · `rank__top1cnt` 3 | 1 · `rank__cut_spectrum_count` 3 | 1 · `rank___e5` 3 | 1 · `gapmax___e5` -1.069 | 0 · `gaptop1___e5` -1.069 | 0 · `lag1__coconut` -1 | 0 · `rank___sP` 9 | 1 · `gaptop1___sS` -0.738 | 0 · `rank__n_hit07` 3 | 1.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +3.024 | +3.216 (2) · CatBoost +4.157 | +4.695 (2) · LightGBM +3.185 | +3.36 (2) · ensemble +3.455 | +3.757 (2).
7. **XGBoost drivers** (fold-1 model; margin truth − rank 1 -0.448): -0.502 `rank__log_candidate_count` (3 | 1) · +0.463 `lag1__coconut` (-1 | 0) · -0.453 `rank___sP` (9 | 1) · +0.425 `within__coconut` (-0.43 | 0.57) · +0.246 `lag1___e5` (-0.239 | 0) · +0.147 `lag1__pop_e1` (1.138 | 0).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: C00b4bc97 (catalogue, incumbent rank 1) · ★Cce492c9e (expansion at test time, incumbent rank 3) · C08ed0958 (expansion, incumbent rank 5).
9. **Outcome**: rank 3 → **2**; RR@25 0.333 → **0.5**.

#### Q72fe78a4 · class3 · A improved · R3DEV · fold 2
1. **Query and pool**: 390 pool rows (`n_cand` 689), 3 spectra; catalogue 85 · expansion 11 · PubChem 294. The truth enters through **PubChem** at test time (truth_pc_rank 20526); in the panel its row is the catalogue record, used test-like.
2. **Incumbent order**: truth at rank **11** (score 3.632, gap to rank 1 -2.107). Top 3: C03c58e13 (catalogue, 5.738) · C18739e62 (catalogue, 5.511) · C56409167 (catalogue, 5.331).
3. **Top-100 cut**: 100 of 390 rows kept; truth inside: **yes**; score at the cut 0.556.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 3.495 | 5.528 (11) · `_sP` -6.094 | -1.813 (22) · `_sB` -7.303 | -2.393 (20) · `_sS` -3.36 | -2.205 (5) · `_sR4b` -2.785 | -1.125 (25) · `dmax` 0 | 0 (1) · `emax` 0 | 0 (1) · `top1cnt` 0 | 0 (1) · `n_hit07` 0 | 0 (1) · `fp_mlp` 0.188 | 0.197 (5) · `analog` 0.096 | 0.105 (92) · `pop_e1` 10.859 | 5.288 (3) · `mass_error_ppm` 9.906 | 9.906 (2) · `v2_int12w` 0.012 | 0.028 (89) · `cut_match_precision` 0 | 0 (69) · `logp` 1.648 | 1.997 (97) · `tpsa` 23.55 | 23.55 (74).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 11 | 1 · `rank__top1cnt` 11 | 1 · `rank__cut_spectrum_count` 11 | 1 · `rank___e5` 11 | 1 · `gapmax___e5` -2.033 | 0 · `gaptop1___e5` -2.033 | 0 · `lag1__coconut` -1 | 0 · `rank___sP` 22 | 1 · `gaptop1___sS` -1.154 | 0 · `rank__n_hit07` 11 | 1.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +3.025 | +3.886 (2) · CatBoost +2.717 | +5.269 (5) · LightGBM +2.851 | +4.06 (4) · ensemble +2.864 | +4.405 (4).
7. **XGBoost drivers** (fold-2 model; margin truth − rank 1 -1.457): -0.794 `rank__loss_intensity_coverage` (11 | 1) · -0.558 `rank___sP` (22 | 1) · +0.545 `within__coconut` (-0.27 | 0.73) · +0.514 `lag1___e5` (-0.332 | 0) · -0.353 `rank___e5` (11 | 1) · -0.333 `rank__log_candidate_count` (11 | 1).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: C03c58e13 (catalogue, incumbent rank 1) · C18739e62 (catalogue, incumbent rank 2) · C56409167 (catalogue, incumbent rank 3).
9. **Outcome**: rank 11 → **4**; RR@25 0.091 → **0.25**.

#### Qeb7b1e29 · class3 · A improved · R3TRAIN · fold 2
1. **Query and pool**: 1074 pool rows (`n_cand` 1336), 1 spectrum; catalogue 438 · expansion 352 · PubChem 284. The truth enters through **PubChem** at test time (truth_pc_rank 2411); in the panel its row is the catalogue record, used test-like.
2. **Incumbent order**: truth at rank **45** (score 2.013, gap to rank 1 -2.127). Top 3: Cf5f25d73 (PubChem, 4.141) · C237851af (PubChem, 4.059) · C68aa03af (PubChem, 3.872).
3. **Top-100 cut**: 100 of 1074 rows kept; truth inside: **yes**; score at the cut 1.68.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 2.013 | 4.141 (45) · `_sP` -4.919 | -2.349 (67) · `_sB` -8.803 | -3.034 (86) · `_sS` -7.222 | -1.182 (60) · `_sR4b` -2.905 | 2.243 (92) · `dmax` 0 | 0 (1) · `emax` 0 | 0 (1) · `top1cnt` 0 | 0 (1) · `n_hit07` 0 | 0 (1) · `fp_mlp` 0.164 | 0.237 (57) · `analog` 0.142 | 0.196 (80) · `pop_e1` 6.12 | 1.099 (15) · `mass_error_ppm` 0.012 | 0.012 (5) · `v2_int12w` 0.065 | 0.598 (56) · `cut_match_precision` 0.1 | 0.107 (10) · `logp` 2.015 | 2.853 (81) · `tpsa` 66.84 | 57.53 (27).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 45 | 1 · `rank__top1cnt` 45 | 1 · `rank__cut_spectrum_count` 45 | 1 · `rank___e5` 45 | 1 · `gapmax___e5` -2.127 | 0 · `gaptop1___e5` -2.127 | 0 · `lag1__coconut` 0 | 0 · `rank___sP` 67 | 5 · `gaptop1___sS` -6.04 | 0 · `rank__n_hit07` 45 | 1.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +0.638 | +3.216 (23) · CatBoost -0.071 | +4.272 (32) · LightGBM +0.433 | +3.052 (24) · ensemble +0.333 | +3.514 (22).
7. **XGBoost drivers** (fold-2 model; margin truth − rank 1 -3.52): -1.066 `rank__loss_intensity_coverage` (45 | 1) · +0.846 `raw__pop_e1` (6.12 | 1.099) · -0.438 `rank__log_candidate_count` (45 | 1) · -0.435 `rank___e5` (45 | 1) · -0.434 `rank___sS` (60 | 1) · -0.341 `gapmax___e5` (-2.127 | 0).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: Cf5f25d73 (PubChem, incumbent rank 1) · C237851af (PubChem, incumbent rank 2) · C05e5dbfb (catalogue, incumbent rank 4).
9. **Outcome**: rank 45 → **22**; RR@25 0 → **0.045**.

#### Q16f8eeed · class3 · A improved · R3TRAIN · fold 2
1. **Query and pool**: 437 pool rows (`n_cand` 641), 2 spectra; catalogue 87 · expansion 57 · PubChem 293. The truth enters through **PubChem** at test time (truth_pc_rank 51); in the panel its row is the catalogue record, used test-like.
2. **Incumbent order**: truth at rank **10** (score 1.837, gap to rank 1 -0.929). Top 3: C17ff1c76 (PubChem, 2.766) · C3bed4784 (catalogue, 2.287) · Cc026d985 (PubChem, 2.246).
3. **Top-100 cut**: 100 of 437 rows kept; truth inside: **yes**; score at the cut 0.9.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 1.837 | 2.766 (10) · `_sP` -2.824 | -0.438 (84) · `_sB` -7.286 | 0.209 (93) · `_sS` -5.729 | 0.098 (81) · `_sR4b` -2.459 | 2.538 (97) · `dmax` 0 | 0 (1) · `emax` 0 | 0 (1) · `top1cnt` 0 | 0 (1) · `n_hit07` 0 | 0 (1) · `fp_mlp` 0.213 | 0.302 (94) · `analog` 0.2 | 0.347 (93) · `pop_e1` 8.883 | 1.792 (2) · `mass_error_ppm` 1.335 | 1.335 (1) · `v2_int12w` 0.11 | 0.505 (98) · `cut_match_precision` 0.089 | 0.103 (29) · `logp` 3.565 | 2.986 (15) · `tpsa` 83.83 | 72.83 (7).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 10 | 1 · `rank__top1cnt` 10 | 1 · `rank__cut_spectrum_count` 10 | 1 · `rank___e5` 10 | 1 · `gapmax___e5` -0.929 | 0 · `gaptop1___e5` -0.929 | 0 · `lag1__coconut` -1 | 0 · `rank___sP` 84 | 5 · `gaptop1___sS` -5.827 | 0 · `rank__n_hit07` 10 | 1.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +1.733 | +3.444 (8) · CatBoost +2.255 | +4.31 (7) · LightGBM +2.344 | +3.212 (6) · ensemble +2.111 | +3.655 (6).
7. **XGBoost drivers** (fold-2 model; margin truth − rank 1 -2.431): +0.634 `raw__pop_e1` (8.883 | 1.792) · -0.611 `rank__loss_intensity_coverage` (10 | 1) · -0.466 `rank___sS` (81 | 1) · -0.395 `gapmax___sS` (-5.827 | 0) · -0.36 `gaptop1___sS` (-5.827 | 0) · -0.324 `rank___e5` (10 | 1).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: C17ff1c76 (PubChem, incumbent rank 1) · C3bed4784 (catalogue, incumbent rank 2) · Cc026d985 (PubChem, incumbent rank 3).
9. **Outcome**: rank 10 → **6**; RR@25 0.1 → **0.167**.

#### Qdd698876 · class3 · A improved · R3TRAIN · fold 3
1. **Query and pool**: 1086 pool rows (`n_cand` 1329), 1 spectrum; catalogue 67 · expansion 749 · PubChem 270. The truth enters through **PubChem** at test time (truth_pc_rank 8); in the panel its row is the catalogue record, used test-like.
2. **Incumbent order**: truth at rank **36** (score 2.265, gap to rank 1 -1.912). Top 3: C3869fee3 (catalogue, 4.177) · Ccb1f4593 (catalogue, 3.701) · C545d1e9f (catalogue, 3.607).
3. **Top-100 cut**: 100 of 1086 rows kept; truth inside: **yes**; score at the cut 1.657.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 2.265 | 3.967 (34) · `_sP` -4.542 | 0.201 (74) · `_sB` -5.428 | 0.256 (63) · `_sS` -1.232 | -0.625 (14) · `_sR4b` -1.012 | 1.017 (50) · `dmax` 0 | 0 (1) · `emax` 0 | 0 (1) · `top1cnt` 0 | 0 (1) · `n_hit07` 0 | 0 (1) · `fp_mlp` 0.233 | 0.235 (11) · `analog` 0.158 | 0.16 (11) · `pop_e1` 3.664 | 2.639 (16) · `mass_error_ppm` 0.908 | 0.908 (1) · `v2_int12w` 0.792 | 0.821 (70) · `cut_match_precision` 0 | 0 (42) · `logp` 3.345 | 3.345 (9) · `tpsa` 119.73 | 119.73 (81).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 36 | 1 · `rank__top1cnt` 36 | 1 · `rank__cut_spectrum_count` 36 | 1 · `rank___e5` 34 | 1 · `gapmax___e5` -1.702 | 0 · `gaptop1___e5` -1.702 | 0 · `lag1__coconut` -1 | 0 · `rank___sP` 74 | 1 · `gaptop1___sS` -0.607 | 0 · `rank__n_hit07` 36 | 1.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +1.703 | +3.43 (6) · CatBoost +1.246 | +4.796 (12) · LightGBM +1.214 | +3.687 (13) · ensemble +1.388 | +3.971 (10).
7. **XGBoost drivers** (fold-3 model; margin truth − rank 1 -2.235): -0.772 `rank__loss_intensity_coverage` (36 | 1) · -0.527 `rank___sP` (74 | 1) · -0.505 `rank__log_candidate_count` (36 | 1) · -0.451 `gapmax___sP` (-4.743 | 0) · -0.391 `rank__top1cnt` (36 | 1) · +0.291 `within__coconut` (-0.21 | 0.79).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: C3869fee3 (catalogue, incumbent rank 1) · C21ff9555 (expansion, incumbent rank 8) · Cb1988a4b (catalogue, incumbent rank 7).
9. **Outcome**: rank 36 → **10**; RR@25 0 → **0.1**.

#### Qf7d6e106 · class3 · A improved · R3TRAIN · fold 1
1. **Query and pool**: 246 pool rows (`n_cand` 423), 2 spectra; catalogue 31 · expansion 12 · PubChem 203. The truth enters through **expansion** at test time (truth_pc_rank 44); in the panel its row is the catalogue record, used test-like.
2. **Incumbent order**: truth at rank **27** (score 1.75, gap to rank 1 -2.726). Top 3: Ccb252abe (catalogue, 4.476) · C96a24fcc (catalogue, 4.391) · C278693f8 (catalogue, 4.002).
3. **Top-100 cut**: 100 of 246 rows kept; truth inside: **yes**; score at the cut 0.782.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 1.75 | 4.411 (27) · `_sP` -2.868 | -0.645 (30) · `_sB` -0.791 | -2.688 (1) · `_sS` -0.57 | -2.017 (1) · `_sR4b` -2.706 | 1.74 (88) · `dmax` 0 | 0.624 (5) · `emax` 0 | 0.591 (4) · `top1cnt` 0 | 0 (2) · `n_hit07` 0 | 0 (3) · `fp_mlp` 0.21 | 0.341 (61) · `analog` 0.203 | 0.305 (43) · `pop_e1` 3.078 | 13.852 (67) · `mass_error_ppm` 0.551 | 0.551 (1) · `v2_int12w` 0.066 | 0.478 (70) · `cut_match_precision` 0 | 0.075 (81) · `logp` 0.139 | 0.44 (47) · `tpsa` 43.37 | 54.37 (84).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 27 | 1 · `rank__top1cnt` 27 | 2 · `rank__cut_spectrum_count` 27 | 1 · `rank___e5` 27 | 1 · `gapmax___e5` -2.661 | 0 · `gaptop1___e5` -2.661 | 0 · `lag1__coconut` 0 | 0 · `rank___sP` 30 | 6 · `gaptop1___sS` 1.447 | 0 · `rank__n_hit07` 27 | 3.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +1.438 | +2.3 (13) · CatBoost +0.838 | +3.314 (16) · LightGBM +0.955 | +2.125 (16) · ensemble +1.077 | +2.58 (14).
7. **XGBoost drivers** (fold-1 model; margin truth − rank 1 -1.608): -1.425 `rank__log_candidate_count` (27 | 1) · +0.366 `rank___sS` (1 | 7) · -0.326 `rank__pop_e1` (67 | 2) · +0.304 `within__coconut` (-0.2 | 0.8) · -0.29 `gapmax___e5` (-2.661 | 0) · -0.24 `gaptop1___e5` (-2.661 | 0).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: Ccb252abe (catalogue, incumbent rank 1) · C193c70f9 (expansion, incumbent rank 12) · Cd1e9f364 (catalogue, incumbent rank 4).
9. **Outcome**: rank 27 → **14**; RR@25 0 → **0.071**.

#### Qff4bde59 · class3 · A improved · R3TRAIN · fold 1
1. **Query and pool**: 533 pool rows (`n_cand` 736), 2 spectra; catalogue 31 · expansion 210 · PubChem 292. The truth enters through **PubChem** at test time (truth_pc_rank 55); in the panel its row is the catalogue record, used test-like.
2. **Incumbent order**: truth at rank **70** (score 0.961, gap to rank 1 -3.357). Top 3: C25c824e0 (catalogue, 4.318) · Cdfe03cde (catalogue, 3.557) · Ce44a40e6 (catalogue, 3.536).
3. **Top-100 cut**: 100 of 533 rows kept; truth inside: **yes**; score at the cut 0.794.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 0.961 | 4.318 (70) · `_sP` -6.577 | -2.746 (80) · `_sB` -9.096 | -2.575 (90) · `_sS` -4.525 | -4.421 (30) · `_sR4b` -3.138 | -0.055 (97) · `dmax` 0 | 0 (1) · `emax` 0 | 0 (1) · `top1cnt` 0 | 0 (1) · `n_hit07` 0 | 0 (1) · `fp_mlp` 0.142 | 0.117 (14) · `analog` 0.063 | 0.067 (70) · `pop_e1` 2.996 | 2.996 (5) · `mass_error_ppm` 7.34 | 1.273 (19) · `v2_int12w` 0 | 0 (17) · `cut_match_precision` 0 | 0 (1) · `logp` 4.988 | 3.618 (38) · `tpsa` 84.1 | 96.97 (79).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 70 | 1 · `rank__top1cnt` 70 | 1 · `rank__cut_spectrum_count` 70 | 1 · `rank___e5` 70 | 1 · `gapmax___e5` -3.357 | 0 · `gaptop1___e5` -3.357 | 0 · `lag1__coconut` 0 | 0 · `rank___sP` 80 | 1 · `gaptop1___sS` -0.103 | 0 · `rank__n_hit07` 70 | 1.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +0.293 | +3.925 (25) · CatBoost +0.21 | +4.933 (20) · LightGBM +0.179 | +3.696 (28) · ensemble +0.227 | +4.185 (23).
7. **XGBoost drivers** (fold-1 model; margin truth − rank 1 -5.083): -1.742 `rank__log_candidate_count` (70 | 1) · -0.859 `gapmax___e5` (-3.357 | 0) · -0.542 `rank___sP` (80 | 1) · -0.43 `gaptop1___e5` (-3.357 | 0) · +0.253 `within__coconut` (-0.24 | 0.76) · -0.235 `rank__cut_spectrum_count` (70 | 1).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: C25c824e0 (catalogue, incumbent rank 1) · Cdfe03cde (catalogue, incumbent rank 2) · Ce44a40e6 (catalogue, incumbent rank 3).
9. **Outcome**: rank 70 → **23**; RR@25 0 → **0.043**.

#### Q0acad9f6 · class3 · A improved · R3TRAIN · fold 2
1. **Query and pool**: 229 pool rows (`n_cand` 236), 2 spectra; catalogue 28 · expansion 62 · PubChem 139. The truth enters through **expansion** at test time (truth_pc_rank 4); in the panel its row is the catalogue record, used test-like.
2. **Incumbent order**: truth at rank **4** (score 2.382, gap to rank 1 -0.255). Top 3: C9b1b35f7 (catalogue, 2.636) · Cda390263 (catalogue, 2.58) · Cecda0941 (catalogue, 2.58).
3. **Top-100 cut**: 100 of 229 rows kept; truth inside: **yes**; score at the cut -0.236.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 2.382 | 2.636 (4) · `_sP` -2.555 | -0.665 (11) · `_sB` -4.881 | -1.08 (19) · `_sS` -1.51 | -1.798 (1) · `_sR4b` 1.038 | 1.243 (7) · `dmax` 0 | 0 (4) · `emax` 0 | 0 (3) · `top1cnt` 0 | 0 (2) · `n_hit07` 0 | 0 (1) · `fp_mlp` 0.738 | 0.737 (1) · `analog` 0.467 | 0.453 (32) · `pop_e1` 4.112 | 2.398 (3) · `mass_error_ppm` 0.067 | 0.067 (19) · `v2_int12w` 0.06 | 0.06 (36) · `cut_match_precision` 0.023 | 0.031 (5) · `logp` 12.314 | 12.314 (2) · `tpsa` 117.31 | 117.31 (12).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 4 | 1 · `rank__top1cnt` 5 | 2 · `rank__cut_spectrum_count` 4 | 1 · `rank___e5` 4 | 1 · `gapmax___e5` -0.255 | 0 · `gaptop1___e5` -0.255 | 0 · `lag1__coconut` -1 | 0 · `rank___sP` 11 | 3 · `gaptop1___sS` 0.288 | 0 · `rank__n_hit07` 4 | 1.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +3.34 | +2.449 (1) · CatBoost +4.014 | +3.447 (1) · LightGBM +4.154 | +2.829 (1) · ensemble +3.836 | +2.908 (1).
7. **XGBoost drivers** (fold-2 model; margin truth − rank 1 +1.53): +0.433 `within__coconut` (-0.15 | 0.85) · +0.285 `lag1__coconut` (-1 | 0) · +0.267 `rank___sS` (1 | 3) · +0.238 `raw__pop_e1` (4.112 | 2.398) · -0.165 `rank__log_candidate_count` (4 | 1) · -0.147 `rank___e5` (4 | 1).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: C9b1b35f7 (catalogue, incumbent rank 1) · ★Cd6bbdf93 (expansion at test time, incumbent rank 4) · Cda390263 (catalogue, incumbent rank 2).
9. **Outcome**: rank 4 → **2**; RR@25 0.25 → **0.5**.

#### Qfb53725d · class3 · A improved · R3TRAIN · fold 4
1. **Query and pool**: 907 pool rows (`n_cand` 1143), 4 spectra; catalogue 154 · expansion 460 · PubChem 293. The truth enters through **PubChem** at test time (truth_pc_rank 2103); in the panel its row is the catalogue record, used test-like.
2. **Incumbent order**: truth at rank **11** (score 2.807, gap to rank 1 -1.262). Top 3: C89609bf4 (catalogue, 4.068) · C78911628 (catalogue, 3.754) · C22ccf41c (PubChem, 3.373).
3. **Top-100 cut**: 100 of 907 rows kept; truth inside: **yes**; score at the cut 1.484.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 2.807 | 4.068 (11) · `_sP` -6.046 | -2.315 (58) · `_sB` -6.681 | -3.671 (41) · `_sS` -4.062 | -5.59 (38) · `_sR4b` -1.621 | 0.374 (63) · `dmax` 0 | 0 (1) · `emax` 0 | 0 (1) · `top1cnt` 0 | 0 (1) · `n_hit07` 0 | 0 (1) · `fp_mlp` 0.154 | 0.09 (19) · `analog` 0.131 | 0.09 (63) · `pop_e1` 8.062 | 6.109 (4) · `mass_error_ppm` 0.426 | 0.112 (52) · `v2_int12w` 0.239 | 0.297 (6) · `cut_match_precision` 0.018 | 0.067 (43) · `logp` 2.885 | -0.203 (48) · `tpsa` 95 | 158.82 (50).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 11 | 1 · `rank__top1cnt` 11 | 1 · `rank__cut_spectrum_count` 11 | 1 · `rank___e5` 11 | 1 · `gapmax___e5` -1.262 | 0 · `gaptop1___e5` -1.262 | 0 · `lag1__coconut` 0 | 0 · `rank___sP` 58 | 3 · `gaptop1___sS` 1.528 | 0 · `rank__n_hit07` 11 | 1.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +2.602 | +3.435 (2) · CatBoost +2.122 | +4.013 (6) · LightGBM +2.02 | +3.809 (6) · ensemble +2.248 | +3.752 (5).
7. **XGBoost drivers** (fold-4 model; margin truth − rank 1 -1.093): -0.607 `rank__top1cnt` (11 | 1) · -0.437 `rank__log_candidate_count` (11 | 1) · -0.297 `gapmax___sP` (-4.12 | -0.389) · +0.232 `within__coconut` (-0.3 | 0.7) · -0.231 `gaptop1__st_v2_precision_z` (-2.394 | 0) · +0.196 `raw__st_fp_mlp_z` (1.56 | -2.346).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: C89609bf4 (catalogue, incumbent rank 1) · C78911628 (catalogue, incumbent rank 2) · Cfa432bb1 (PubChem, incumbent rank 7).
9. **Outcome**: rank 11 → **5**; RR@25 0.091 → **0.2**.

#### Q77fb7f19 · class3 · A improved · R3DEV · fold 4
1. **Query and pool**: 312 pool rows (`n_cand` 522), 4 spectra; catalogue 12 · expansion 13 · PubChem 287. The truth enters through **expansion** at test time (truth_pc_rank 16); in the panel its row is the catalogue record, used test-like.
2. **Incumbent order**: truth at rank **5** (score 2.138, gap to rank 1 -1.32). Top 3: Cdec74aa1 (catalogue, 3.458) · Ce95fa6e0 (catalogue, 3.425) · C05d3dd3e (catalogue, 3.01).
3. **Top-100 cut**: 100 of 312 rows kept; truth inside: **yes**; score at the cut 0.885.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 2.138 | 3.458 (5) · `_sP` -2.23 | 1.873 (17) · `_sB` -2.435 | 0.009 (4) · `_sS` -1.206 | -1.368 (3) · `_sR4b` 1.335 | 1.561 (4) · `dmax` 0 | 0 (1) · `emax` 0 | 0 (1) · `top1cnt` 0 | 0 (1) · `n_hit07` 0 | 0 (1) · `fp_mlp` 0.218 | 0.232 (12) · `analog` 0.144 | 0.132 (31) · `pop_e1` 4.858 | 6.277 (7) · `mass_error_ppm` 0.003 | 0.003 (1) · `v2_int12w` 0.457 | 0.396 (16) · `cut_match_precision` 0.104 | 0.104 (13) · `logp` 2.46 | 2.46 (45) · `tpsa` 50.44 | 50.44 (12).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 5 | 1 · `rank__top1cnt` 5 | 1 · `rank__cut_spectrum_count` 5 | 1 · `rank___e5` 5 | 1 · `gapmax___e5` -1.32 | 0 · `gaptop1___e5` -1.32 | 0 · `lag1__coconut` -1 | 0 · `rank___sP` 17 | 1 · `gaptop1___sS` 0.162 | 0 · `rank__n_hit07` 5 | 1.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +2.825 | +3.531 (3) · CatBoost +3.662 | +5.217 (3) · LightGBM +2.688 | +3.593 (4) · ensemble +3.058 | +4.114 (3).
7. **XGBoost drivers** (fold-4 model; margin truth − rank 1 -1.114): +0.411 `lag1__coconut` (-1 | 0) · -0.343 `rank___sP` (17 | 1) · -0.291 `gapmax___sP` (-4.103 | 0) · +0.204 `gapmax___zS` (-0.066 | -0.144) · -0.198 `rank__log_candidate_count` (5 | 1) · -0.189 `gapmax___zP` (-2.352 | 0).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: Cdec74aa1 (catalogue, incumbent rank 1) · Ce95fa6e0 (catalogue, incumbent rank 2) · ★C53aeddfd (expansion at test time, incumbent rank 5).
9. **Outcome**: rank 5 → **3**; RR@25 0.2 → **0.333**.

#### Q3e0a1aa5 · class3 · A improved · R3TRAIN · fold 0
1. **Query and pool**: 580 pool rows (`n_cand` 822), 1 spectrum; catalogue 245 · expansion 42 · PubChem 293. The truth enters through **PubChem** at test time (truth_pc_rank 881); in the panel its row is the catalogue record, used test-like.
2. **Incumbent order**: truth at rank **5** (score 5.246, gap to rank 1 -2.224). Top 3: Ce514883c (catalogue, 7.47) · C023ea7cd (catalogue, 6.491) · Ce4a818f8 (PubChem, 5.266).
3. **Top-100 cut**: 100 of 580 rows kept; truth inside: **yes**; score at the cut 0.998.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 5.036 | 7.26 (5) · `_sP` -3.65 | -0.377 (6) · `_sB` -2.625 | 0.083 (5) · `_sS` -0.196 | -0.043 (2) · `_sR4b` 1.15 | 2.175 (4) · `dmax` 0 | 0 (1) · `emax` 0 | 0 (1) · `top1cnt` 0 | 0 (1) · `n_hit07` 0 | 0 (1) · `fp_mlp` 0.161 | 0.167 (13) · `analog` 0.179 | 0.204 (3) · `pop_e1` 4.949 | 7.764 (20) · `mass_error_ppm` 0.709 | 0.709 (87) · `v2_int12w` 0.165 | 0.146 (52) · `cut_match_precision` 0.15 | 0.25 (5) · `logp` 5.718 | 5.433 (2) · `tpsa` 20.15 | 20.15 (85).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 5 | 1 · `rank__top1cnt` 5 | 1 · `rank__cut_spectrum_count` 5 | 1 · `rank___e5` 5 | 1 · `gapmax___e5` -2.224 | 0 · `gaptop1___e5` -2.224 | 0 · `lag1__coconut` -1 | 0 · `rank___sP` 6 | 1 · `gaptop1___sS` -0.153 | 0 · `rank__n_hit07` 5 | 1.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +3.124 | +4.595 (4) · CatBoost +3.407 | +5.553 (3) · LightGBM +2.867 | +3.981 (5) · ensemble +3.133 | +4.71 (4).
7. **XGBoost drivers** (fold-0 model; margin truth − rank 1 -2.092): -0.335 `rank__log_candidate_count` (5 | 1) · -0.322 `rank___sP` (6 | 1) · +0.312 `lag1__coconut` (-1 | 0) · -0.229 `gaptop1___e5` (-2.224 | 0) · -0.197 `gapmax___e5` (-2.224 | 0) · -0.189 `gapmax___sP` (-3.273 | 0).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: Ce514883c (catalogue, incumbent rank 1) · C023ea7cd (catalogue, incumbent rank 2) · Ce4a818f8 (PubChem, incumbent rank 3).
9. **Outcome**: rank 5 → **4**; RR@25 0.2 → **0.25**.

#### Q67f28d2a · class3 · A improved · R3TRAIN · fold 0
1. **Query and pool**: 266 pool rows (`n_cand` 292), 2 spectra; catalogue 41 · expansion 16 · PubChem 209. The truth enters through **expansion** at test time (truth_pc_rank 8); in the panel its row is the catalogue record, used test-like.
2. **Incumbent order**: truth at rank **4** (score 2.512, gap to rank 1 -0.817). Top 3: Cceedf294 (catalogue, 3.329) · C79a67229 (catalogue, 2.528) · C89adbf12 (catalogue, 2.528).
3. **Top-100 cut**: 100 of 266 rows kept; truth inside: **yes**; score at the cut 0.395.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 2.512 | 3.329 (4) · `_sP` 0.278 | 2.235 (4) · `_sB` -2.408 | 0.055 (5) · `_sS` -1.111 | -1.111 (1) · `_sR4b` 1.708 | 2.161 (2) · `dmax` 0 | 0 (5) · `emax` 0 | 0 (5) · `top1cnt` 0 | 0 (1) · `n_hit07` 0 | 0 (1) · `fp_mlp` 0.941 | 0.941 (1) · `analog` 0.929 | 0.929 (1) · `pop_e1` 0.099 | 1.386 (92) · `mass_error_ppm` 0.057 | 0.057 (1) · `v2_int12w` 0.351 | 0.351 (13) · `cut_match_precision` 0.146 | 0.146 (3) · `logp` 19.683 | 19.683 (1) · `tpsa` 61.83 | 61.83 (3).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 4 | 1 · `rank__top1cnt` 4 | 1 · `rank__cut_spectrum_count` 4 | 1 · `rank___e5` 4 | 1 · `gapmax___e5` -0.817 | 0 · `gaptop1___e5` -0.817 | 0 · `lag1__coconut` -1 | 0 · `rank___sP` 4 | 1 · `gaptop1___sS` 0 | 0 · `rank__n_hit07` 4 | 1.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +4.349 | +4.535 (2) · CatBoost +5.078 | +5.275 (2) · LightGBM +4.388 | +4.54 (2) · ensemble +4.605 | +4.783 (2).
7. **XGBoost drivers** (fold-0 model; margin truth − rank 1 -0.217): +0.489 `lag1__coconut` (-1 | 0) · -0.395 `rank__log_candidate_count` (4 | 1) · -0.33 `rank___sP` (4 | 1) · +0.237 `raw__pop_e1` (0.099 | 1.386) · +0.201 `within__coconut` (-0.23 | 0.77) · -0.099 `gaptop1__pop_e1` (-1.288 | 0).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: Cceedf294 (catalogue, incumbent rank 1) · ★Cf2055861 (expansion at test time, incumbent rank 4) · C79a67229 (catalogue, incumbent rank 2).
9. **Outcome**: rank 4 → **2**; RR@25 0.25 → **0.5**.

### class3 · B unchanged (15 of 538 groups)

#### Qbda9e5fa · class3 · B unchanged · R3TRAIN · fold 4
1. **Query and pool**: 1048 pool rows (`n_cand` 1278), 3 spectra; catalogue 115 · expansion 642 · PubChem 291. The truth enters through **PubChem** at test time (truth_pc_rank 6); in the panel its row is the catalogue record, used test-like.
2. **Incumbent order**: truth at rank **1** (score 8.506, gap to rank 1 0). Top 3: ★C37ba1605 (PubChem at test time, 8.506) · C22388ece (PubChem, 6.12) · C90908e5b (catalogue, 4.848).
3. **Top-100 cut**: 100 of 1048 rows kept; truth inside: **yes**; score at the cut 1.508.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 8.296 | 8.296 (1) · `_sP` -0.851 | -0.851 (1) · `_sB` 1.173 | 1.173 (1) · `_sS` 2.528 | 2.528 (1) · `_sR4b` 2.624 | 2.624 (1) · `dmax` 0 | 0 (3) · `emax` 0 | 0 (3) · `top1cnt` 0 | 0 (1) · `n_hit07` 0 | 0 (1) · `fp_mlp` 0.335 | 0.335 (1) · `analog` 0.182 | 0.182 (3) · `pop_e1` 7.56 | 7.56 (5) · `mass_error_ppm` 0.497 | 0.497 (28) · `v2_int12w` 0.347 | 0.347 (1) · `cut_match_precision` 0.118 | 0.118 (1) · `logp` 1.071 | 1.071 (93) · `tpsa` 116.56 | 116.56 (49).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 1 | 1 · `rank__top1cnt` 1 | 1 · `rank__cut_spectrum_count` 1 | 1 · `rank___e5` 1 | 1 · `gapmax___e5` 0 | 0 · `gaptop1___e5` 0 | 0 · `lag1__coconut` 0 | 0 · `rank___sP` 1 | 1 · `gaptop1___sS` 0 | 0 · `rank__n_hit07` 1 | 1.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +7.022 | +7.022 (1) · CatBoost +8.291 | +8.291 (1) · LightGBM +7.467 | +7.467 (1) · ensemble +7.593 | +7.593 (1).
7. **XGBoost drivers** (fold-4 model; margin truth − rank 1 0): 0 `raw__analog` (0.182 | 0.182) · 0 `raw__coconut` (0 | 0) · 0 `raw__mass_error_ppm` (0.497 | 0.497) · 0 `raw__logp` (1.071 | 1.071) · 0 `raw__tpsa` (116.56 | 116.56) · 0 `raw__hbd` (3 | 3).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: ★C37ba1605 (PubChem at test time, incumbent rank 1) · C22388ece (PubChem, incumbent rank 2) · C90908e5b (catalogue, incumbent rank 3).
9. **Outcome**: rank 1 → **1**; RR@25 1 → **1**.

#### Qa5e902ee · class3 · B unchanged · R3TRAIN · fold 2
1. **Query and pool**: 1748 pool rows (`n_cand` 1972), 3 spectra; catalogue 443 · expansion 1080 · PubChem 225. The truth enters through **PubChem** at test time (truth_pc_rank 46); in the panel its row is the catalogue record, used test-like.
2. **Incumbent order**: truth at rank **1** (score 4.176, gap to rank 1 0). Top 3: ★C891961e8 (PubChem at test time, 4.176) · C76ab42c2 (expansion, 3.69) · C9fc66808 (catalogue, 3.568).
3. **Top-100 cut**: 100 of 1748 rows kept; truth inside: **yes**; score at the cut 2.226.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 4.176 | 4.176 (1) · `_sP` 1.282 | 1.282 (17) · `_sB` 1.013 | 1.013 (1) · `_sS` 1.043 | 1.043 (1) · `_sR4b` 2.862 | 2.862 (1) · `dmax` 0 | 0 (2) · `emax` 0 | 0 (1) · `top1cnt` 0 | 0 (1) · `n_hit07` 0 | 0 (1) · `fp_mlp` 0.226 | 0.226 (1) · `analog` 0.467 | 0.467 (1) · `pop_e1` 3.135 | 3.135 (91) · `mass_error_ppm` 1.234 | 1.234 (1) · `v2_int12w` 0.632 | 0.632 (15) · `cut_match_precision` 0.107 | 0.107 (81) · `logp` 3.194 | 3.194 (57) · `tpsa` 82.06 | 82.06 (32).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 1 | 1 · `rank__top1cnt` 1 | 1 · `rank__cut_spectrum_count` 1 | 1 · `rank___e5` 1 | 1 · `gapmax___e5` 0 | 0 · `gaptop1___e5` 0 | 0 · `lag1__coconut` 0 | 0 · `rank___sP` 17 | 17 · `gaptop1___sS` 0 | 0 · `rank__n_hit07` 1 | 1.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +3.639 | +3.639 (1) · CatBoost +3.922 | +3.922 (1) · LightGBM +3.894 | +3.894 (1) · ensemble +3.818 | +3.818 (1).
7. **XGBoost drivers** (fold-2 model; margin truth − rank 1 0): 0 `raw__analog` (0.467 | 0.467) · 0 `raw__coconut` (0 | 0) · 0 `raw__mass_error_ppm` (1.234 | 1.234) · 0 `raw__logp` (3.194 | 3.194) · 0 `raw__tpsa` (82.06 | 82.06) · 0 `raw__hbd` (1 | 1).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: ★C891961e8 (PubChem at test time, incumbent rank 1) · C76ab42c2 (expansion, incumbent rank 2) · C32460928 (catalogue, incumbent rank 4).
9. **Outcome**: rank 1 → **1**; RR@25 1 → **1**.

#### Q36771340 · class3 · B unchanged · R3TRAIN · fold 2
1. **Query and pool**: 770 pool rows (`n_cand` 969), 5 spectra; catalogue 97 · expansion 402 · PubChem 271. The truth enters through **expansion** at test time (truth_pc_rank 1); in the panel its row is the catalogue record, used test-like.
2. **Incumbent order**: truth at rank **1** (score 5.058, gap to rank 1 0). Top 3: ★C68c967ab (expansion at test time, 5.058) · C0808459e (expansion, 5.052) · C5f7dff95 (expansion, 4.829).
3. **Top-100 cut**: 100 of 770 rows kept; truth inside: **yes**; score at the cut 1.133.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 4.848 | 4.848 (2) · `_sP` -4.553 | -4.553 (12) · `_sB` -0.739 | -0.739 (2) · `_sS` 1.288 | 1.288 (1) · `_sR4b` 0.918 | 0.918 (9) · `dmax` 0 | 0 (1) · `emax` 0 | 0 (1) · `top1cnt` 0 | 0 (1) · `n_hit07` 0 | 0 (1) · `fp_mlp` 0.243 | 0.243 (1) · `analog` 0.197 | 0.197 (2) · `pop_e1` 6.94 | 6.94 (2) · `mass_error_ppm` 0.025 | 0.025 (6) · `v2_int12w` 0.198 | 0.198 (27) · `cut_match_precision` 0.031 | 0.031 (35) · `logp` 5.851 | 5.851 (36) · `tpsa` 68.15 | 68.15 (65).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 1 | 1 · `rank__top1cnt` 1 | 1 · `rank__cut_spectrum_count` 1 | 1 · `rank___e5` 2 | 2 · `gapmax___e5` -0.204 | -0.204 · `gaptop1___e5` 0 | 0 · `lag1__coconut` 0 | 0 · `rank___sP` 12 | 12 · `gaptop1___sS` 0 | 0 · `rank__n_hit07` 1 | 1.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +3.196 | +3.196 (1) · CatBoost +4.335 | +4.335 (1) · LightGBM +3.421 | +3.421 (1) · ensemble +3.651 | +3.651 (1).
7. **XGBoost drivers** (fold-2 model; margin truth − rank 1 0): 0 `raw__analog` (0.197 | 0.197) · 0 `raw__coconut` (0 | 0) · 0 `raw__mass_error_ppm` (0.025 | 0.025) · 0 `raw__logp` (5.851 | 5.851) · 0 `raw__tpsa` (68.15 | 68.15) · 0 `raw__hbd` (2 | 2).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: ★C68c967ab (expansion at test time, incumbent rank 1) · C0808459e (expansion, incumbent rank 2) · C5f7dff95 (expansion, incumbent rank 3).
9. **Outcome**: rank 1 → **1**; RR@25 1 → **1**.

#### Q54ec81d3 · class3 · B unchanged · R3TRAIN · fold 3
1. **Query and pool**: 885 pool rows (`n_cand` 1096), 1 spectrum; catalogue 317 · expansion 271 · PubChem 297. The truth enters through **PubChem** at test time (truth_pc_rank 4); in the panel its row is the catalogue record, used test-like.
2. **Incumbent order**: truth at rank **1** (score 6.542, gap to rank 1 0). Top 3: ★Ccf198aa5 (PubChem at test time, 6.542) · C057ec77c (catalogue, 4.944) · Cb03aa4df (PubChem, 4.588).
3. **Top-100 cut**: 100 of 885 rows kept; truth inside: **yes**; score at the cut 1.795.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 6.542 | 6.542 (1) · `_sP` -0.724 | -0.724 (2) · `_sB` 1.394 | 1.394 (2) · `_sS` 1.807 | 1.807 (1) · `_sR4b` 2.435 | 2.435 (1) · `dmax` 0 | 0 (2) · `emax` 0 | 0 (2) · `top1cnt` 0 | 0 (2) · `n_hit07` 0 | 0 (2) · `fp_mlp` 0.363 | 0.363 (2) · `analog` 0.239 | 0.239 (2) · `pop_e1` 16.132 | 16.132 (2) · `mass_error_ppm` 0.971 | 0.971 (5) · `v2_int12w` 0.762 | 0.762 (4) · `cut_match_precision` 0.107 | 0.107 (4) · `logp` 1.321 | 1.321 (50) · `tpsa` 65.2 | 65.2 (41).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 1 | 1 · `rank__top1cnt` 2 | 2 · `rank__cut_spectrum_count` 1 | 1 · `rank___e5` 1 | 1 · `gapmax___e5` 0 | 0 · `gaptop1___e5` 0 | 0 · `lag1__coconut` 0 | 0 · `rank___sP` 2 | 2 · `gaptop1___sS` 0 | 0 · `rank__n_hit07` 2 | 2.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +5.303 | +5.303 (1) · CatBoost +7.053 | +7.053 (1) · LightGBM +5.638 | +5.638 (1) · ensemble +5.998 | +5.998 (1).
7. **XGBoost drivers** (fold-3 model; margin truth − rank 1 0): 0 `raw__analog` (0.239 | 0.239) · 0 `raw__coconut` (0 | 0) · 0 `raw__mass_error_ppm` (0.971 | 0.971) · 0 `raw__logp` (1.321 | 1.321) · 0 `raw__tpsa` (65.2 | 65.2) · 0 `raw__hbd` (2 | 2).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: ★Ccf198aa5 (PubChem at test time, incumbent rank 1) · Cb03aa4df (PubChem, incumbent rank 3) · C057ec77c (catalogue, incumbent rank 2).
9. **Outcome**: rank 1 → **1**; RR@25 1 → **1**.

#### Q6fe9d4d1 · class3 · B unchanged · R3TRAIN · fold 1
1. **Query and pool**: 372 pool rows (`n_cand` 547), 1 spectrum; catalogue 7 · expansion 67 · PubChem 298. The truth enters through **PubChem** at test time (truth_pc_rank 209); in the panel its row is the catalogue record, used test-like.
2. **Incumbent order**: truth at rank **1** (score 5.362, gap to rank 1 0). Top 3: ★Ca11bdaec (PubChem at test time, 5.362) · Cd2121031 (expansion, 4.791) · C8f0acba4 (expansion, 4.686).
3. **Top-100 cut**: 100 of 372 rows kept; truth inside: **yes**; score at the cut 0.51.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 5.152 | 5.152 (1) · `_sP` -1.373 | -1.373 (3) · `_sB` -0.957 | -0.957 (1) · `_sS` 1.286 | 1.286 (1) · `_sR4b` 2.303 | 2.303 (3) · `dmax` 0 | 0 (1) · `emax` 0 | 0 (1) · `top1cnt` 0 | 0 (1) · `n_hit07` 0 | 0 (1) · `fp_mlp` 0.113 | 0.113 (17) · `analog` 0.261 | 0.261 (1) · `pop_e1` 4.787 | 4.787 (2) · `mass_error_ppm` 0.446 | 0.446 (77) · `v2_int12w` 0.36 | 0.36 (11) · `cut_match_precision` 0.167 | 0.167 (4) · `logp` 8.543 | 8.543 (23) · `tpsa` 91.92 | 91.92 (77).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 1 | 1 · `rank__top1cnt` 1 | 1 · `rank__cut_spectrum_count` 1 | 1 · `rank___e5` 1 | 1 · `gapmax___e5` 0 | 0 · `gaptop1___e5` 0 | 0 · `lag1__coconut` 0 | 0 · `rank___sP` 3 | 3 · `gaptop1___sS` 0 | 0 · `rank__n_hit07` 1 | 1.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +4.635 | +4.635 (1) · CatBoost +5.698 | +5.698 (1) · LightGBM +4.78 | +4.78 (1) · ensemble +5.037 | +5.037 (1).
7. **XGBoost drivers** (fold-1 model; margin truth − rank 1 0): 0 `raw__analog` (0.261 | 0.261) · 0 `raw__coconut` (0 | 0) · 0 `raw__mass_error_ppm` (0.446 | 0.446) · 0 `raw__logp` (8.543 | 8.543) · 0 `raw__tpsa` (91.92 | 91.92) · 0 `raw__hbd` (3 | 3).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: ★Ca11bdaec (PubChem at test time, incumbent rank 1) · Cd2121031 (expansion, incumbent rank 2) · C8f0acba4 (expansion, incumbent rank 3).
9. **Outcome**: rank 1 → **1**; RR@25 1 → **1**.

#### Q49a7afc3 · class3 · B unchanged · R3TRAIN · fold 1
1. **Query and pool**: 558 pool rows (`n_cand` 768), 1 spectrum; catalogue 204 · expansion 56 · PubChem 298. The truth enters through **PubChem** at test time (truth_pc_rank 3); in the panel its row is the catalogue record, used test-like.
2. **Incumbent order**: truth at rank **1** (score 5.266, gap to rank 1 0). Top 3: ★C609dc811 (PubChem at test time, 5.266) · Cc20f87ce (PubChem, 4.938) · C4b436f32 (PubChem, 4.142).
3. **Top-100 cut**: 100 of 558 rows kept; truth inside: **yes**; score at the cut 1.187.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 5.266 | 5.266 (1) · `_sP` -1.139 | -1.139 (3) · `_sB` -0.929 | -0.929 (4) · `_sS` 0.105 | 0.105 (4) · `_sR4b` 2.058 | 2.058 (4) · `dmax` 0 | 0 (1) · `emax` 0 | 0 (1) · `top1cnt` 0 | 0 (1) · `n_hit07` 0 | 0 (1) · `fp_mlp` 0.491 | 0.491 (3) · `analog` 0.212 | 0.212 (18) · `pop_e1` 11.256 | 11.256 (1) · `mass_error_ppm` 2.996 | 2.996 (1) · `v2_int12w` 0.382 | 0.382 (10) · `cut_match_precision` 0.111 | 0.111 (3) · `logp` 2.776 | 2.776 (52) · `tpsa` 41.49 | 41.49 (7).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 1 | 1 · `rank__top1cnt` 1 | 1 · `rank__cut_spectrum_count` 1 | 1 · `rank___e5` 1 | 1 · `gapmax___e5` 0 | 0 · `gaptop1___e5` 0 | 0 · `lag1__coconut` 0 | 0 · `rank___sP` 3 | 3 · `gaptop1___sS` 0 | 0 · `rank__n_hit07` 1 | 1.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +4.735 | +4.735 (1) · CatBoost +5.561 | +5.561 (1) · LightGBM +4.613 | +4.613 (2) · ensemble +4.969 | +4.969 (1).
7. **XGBoost drivers** (fold-1 model; margin truth − rank 1 0): 0 `raw__analog` (0.212 | 0.212) · 0 `raw__coconut` (0 | 0) · 0 `raw__mass_error_ppm` (2.996 | 2.996) · 0 `raw__logp` (2.776 | 2.776) · 0 `raw__tpsa` (41.49 | 41.49) · 0 `raw__hbd` (2 | 2).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: ★C609dc811 (PubChem at test time, incumbent rank 1) · Cc20f87ce (PubChem, incumbent rank 2) · C0e1a732a (PubChem, incumbent rank 5).
9. **Outcome**: rank 1 → **1**; RR@25 1 → **1**.

#### Qd251839f · class3 · B unchanged · R3TRAIN · fold 1
1. **Query and pool**: 825 pool rows (`n_cand` 1070), 3 spectra; catalogue 35 · expansion 504 · PubChem 286. The truth enters through **PubChem** at test time (truth_pc_rank 3); in the panel its row is the catalogue record, used test-like.
2. **Incumbent order**: truth at rank **2** (score 6.042, gap to rank 1 -0.968). Top 3: Ccfc06881 (catalogue, 7.01) · ★Cb0d0098c (PubChem at test time, 6.042) · C008715f2 (catalogue, 5.955).
3. **Top-100 cut**: 100 of 825 rows kept; truth inside: **yes**; score at the cut 1.261.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 6.042 | 6.8 (2) · `_sP` -0.083 | 1.176 (3) · `_sB` 0.656 | 1.687 (2) · `_sS` 1.955 | 1.549 (1) · `_sR4b` 1.965 | 2.878 (3) · `dmax` 0 | 0.751 (3) · `emax` 0 | 0.787 (3) · `top1cnt` 0 | 1 (2) · `n_hit07` 0 | 1 (2) · `fp_mlp` 0.766 | 0.766 (1) · `analog` 0.575 | 0.575 (1) · `pop_e1` 4.7 | 6.292 (5) · `mass_error_ppm` 0.565 | 0.565 (3) · `v2_int12w` 0.359 | 0.357 (31) · `cut_match_precision` 0.056 | 0.056 (16) · `logp` -1.333 | -1.333 (71) · `tpsa` 238.73 | 238.73 (53).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 2 | 1 · `rank__top1cnt` 2 | 1 · `rank__cut_spectrum_count` 2 | 1 · `rank___e5` 2 | 1 · `gapmax___e5` -0.758 | 0 · `gaptop1___e5` -0.758 | 0 · `lag1__coconut` -1 | 0 · `rank___sP` 3 | 1 · `gaptop1___sS` 0.406 | 0 · `rank__n_hit07` 2 | 1.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +4.063 | +3.508 (1) · CatBoost +5.865 | +5.314 (1) · LightGBM +4.365 | +3.83 (1) · ensemble +4.764 | +4.217 (1).
7. **XGBoost drivers** (fold-1 model; margin truth − rank 1 +1.125): +0.322 `lag1__coconut` (-1 | 0) · +0.298 `rank___sS` (1 | 2) · -0.288 `rank___sP` (3 | 1) · +0.229 `lag1___e5` (-0.758 | 0) · -0.197 `rank__log_candidate_count` (2 | 1) · -0.139 `rank__pop_e1` (5 | 2).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: Ccfc06881 (catalogue, incumbent rank 1) · ★Cb0d0098c (PubChem at test time, incumbent rank 2) · C008715f2 (catalogue, incumbent rank 3).
9. **Outcome**: rank 2 → **2**; RR@25 0.5 → **0.5**.

#### Qa23baa70 · class3 · B unchanged · R3TRAIN · fold 4
1. **Query and pool**: 758 pool rows (`n_cand` 996), 4 spectra; catalogue 130 · expansion 331 · PubChem 297. The truth enters through **PubChem** at test time (truth_pc_rank 9); in the panel its row is the catalogue record, used test-like.
2. **Incumbent order**: truth at rank **1** (score 4.639, gap to rank 1 0). Top 3: ★Cf0d224c8 (PubChem at test time, 4.639) · Cf16b041a (PubChem, 3.668) · Ca41679db (PubChem, 3.209).
3. **Top-100 cut**: 100 of 758 rows kept; truth inside: **yes**; score at the cut 1.578.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 4.639 | 4.639 (1) · `_sP` -1.16 | -1.16 (1) · `_sB` -0.598 | -0.598 (1) · `_sS` 1.702 | 1.702 (1) · `_sR4b` 1.895 | 1.895 (1) · `dmax` 0 | 0 (1) · `emax` 0 | 0 (1) · `top1cnt` 0 | 0 (1) · `n_hit07` 0 | 0 (1) · `fp_mlp` 0.268 | 0.268 (1) · `analog` 0.154 | 0.154 (71) · `pop_e1` 4.736 | 4.736 (10) · `mass_error_ppm` 1.048 | 1.048 (8) · `v2_int12w` 0.404 | 0.404 (2) · `cut_match_precision` 0.107 | 0.107 (1) · `logp` 3.613 | 3.613 (86) · `tpsa` 48.71 | 48.71 (94).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 1 | 1 · `rank__top1cnt` 1 | 1 · `rank__cut_spectrum_count` 1 | 1 · `rank___e5` 1 | 1 · `gapmax___e5` 0 | 0 · `gaptop1___e5` 0 | 0 · `lag1__coconut` 0 | 0 · `rank___sP` 1 | 1 · `gaptop1___sS` 0 | 0 · `rank__n_hit07` 1 | 1.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +5.108 | +5.108 (1) · CatBoost +6.901 | +6.901 (1) · LightGBM +5.263 | +5.263 (1) · ensemble +5.757 | +5.757 (1).
7. **XGBoost drivers** (fold-4 model; margin truth − rank 1 0): 0 `raw__analog` (0.154 | 0.154) · 0 `raw__coconut` (0 | 0) · 0 `raw__mass_error_ppm` (1.048 | 1.048) · 0 `raw__logp` (3.613 | 3.613) · 0 `raw__tpsa` (48.71 | 48.71) · 0 `raw__hbd` (1 | 1).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: ★Cf0d224c8 (PubChem at test time, incumbent rank 1) · Ca41679db (PubChem, incumbent rank 3) · C6b8743c4 (PubChem, incumbent rank 9).
9. **Outcome**: rank 1 → **1**; RR@25 1 → **1**.

#### Qde43c5f8 · class3 · B unchanged · R3TRAIN · fold 1
1. **Query and pool**: 1088 pool rows (`n_cand` 1330), 1 spectrum; catalogue 418 · expansion 583 · PubChem 87. The truth enters through **expansion** at test time (truth_pc_rank 10); in the panel its row is the catalogue record, used test-like.
2. **Incumbent order**: truth at rank **2** (score 4.479, gap to rank 1 -0.275). Top 3: C9984f70b (catalogue, 4.753) · ★Ce4afc5c9 (expansion at test time, 4.479) · C649bd62f (catalogue, 3.761).
3. **Top-100 cut**: 100 of 1088 rows kept; truth inside: **yes**; score at the cut 1.887.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 4.356 | 4.543 (2) · `_sP` -1.417 | -0.14 (69) · `_sB` 1.221 | -4.185 (1) · `_sS` 1.16 | -3.096 (1) · `_sR4b` 1.014 | 1.379 (4) · `dmax` 0 | 0.695 (9) · `emax` 0 | 0.565 (8) · `top1cnt` 0 | 0 (2) · `n_hit07` 0 | 0 (5) · `fp_mlp` 0.237 | 0.232 (20) · `analog` 0.297 | 0.382 (10) · `pop_e1` 4.298 | 9.465 (27) · `mass_error_ppm` 4.615 | 4.615 (1) · `v2_int12w` 0.257 | 0.254 (32) · `cut_match_precision` 0.083 | 0.125 (80) · `logp` 1.392 | 1.39 (56) · `tpsa` 63.6 | 63.6 (16).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 2 | 1 · `rank__top1cnt` 3 | 2 · `rank__cut_spectrum_count` 2 | 1 · `rank___e5` 2 | 1 · `gapmax___e5` -0.187 | 0 · `gaptop1___e5` -0.187 | 0 · `lag1__coconut` -1 | 0 · `rank___sP` 69 | 18 · `gaptop1___sS` 4.256 | 0 · `rank__n_hit07` 6 | 5.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +4.197 | +2.26 (1) · CatBoost +5.092 | +3.419 (1) · LightGBM +4.365 | +1.953 (1) · ensemble +4.551 | +2.544 (1).
7. **XGBoost drivers** (fold-1 model; margin truth − rank 1 +2.458): +0.769 `within__coconut` (-0.87 | 0.13) · +0.417 `lag1__coconut` (-1 | 0) · +0.317 `lag1___e5` (-0.187 | 0) · +0.274 `gapmax___sS` (0 | -4.256) · +0.25 `rank___sP` (69 | 18) · +0.206 `rank___sS` (1 | 6).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: C9984f70b (catalogue, incumbent rank 1) · ★Ce4afc5c9 (expansion at test time, incumbent rank 2) · Ce38fdfb8 (catalogue, incumbent rank 4).
9. **Outcome**: rank 2 → **2**; RR@25 0.5 → **0.5**.

#### Q632e70f5 · class3 · B unchanged · R3TRAIN · fold 4
1. **Query and pool**: 762 pool rows (`n_cand` 982), 4 spectra; catalogue 314 · expansion 151 · PubChem 297. The truth enters through **PubChem** at test time (truth_pc_rank 103); in the panel its row is the catalogue record, used test-like.
2. **Incumbent order**: truth at rank **1** (score 4.602, gap to rank 1 0). Top 3: ★C373869c0 (PubChem at test time, 4.602) · C54346fe7 (PubChem, 3.728) · Cd757299c (PubChem, 3.687).
3. **Top-100 cut**: 100 of 762 rows kept; truth inside: **yes**; score at the cut 1.541.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 4.602 | 4.602 (1) · `_sP` 0.03 | 0.03 (8) · `_sB` 1.798 | 1.798 (5) · `_sS` 2.167 | 2.167 (6) · `_sR4b` 3.083 | 3.083 (7) · `dmax` 0 | 0 (1) · `emax` 0 | 0 (1) · `top1cnt` 0 | 0 (1) · `n_hit07` 0 | 0 (1) · `fp_mlp` 0.261 | 0.261 (13) · `analog` 0.331 | 0.331 (3) · `pop_e1` 8.533 | 8.533 (1) · `mass_error_ppm` 0.53 | 0.53 (1) · `v2_int12w` 0.89 | 0.89 (3) · `cut_match_precision` 0.188 | 0.188 (8) · `logp` 4.221 | 4.221 (51) · `tpsa` 55.12 | 55.12 (1).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 1 | 1 · `rank__top1cnt` 1 | 1 · `rank__cut_spectrum_count` 1 | 1 · `rank___e5` 1 | 1 · `gapmax___e5` 0 | 0 · `gaptop1___e5` 0 | 0 · `lag1__coconut` 0 | 0 · `rank___sP` 8 | 8 · `gaptop1___sS` 0 | 0 · `rank__n_hit07` 1 | 1.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +4.327 | +4.327 (1) · CatBoost +5.544 | +5.544 (1) · LightGBM +4.751 | +4.751 (1) · ensemble +4.874 | +4.874 (1).
7. **XGBoost drivers** (fold-4 model; margin truth − rank 1 0): 0 `raw__analog` (0.331 | 0.331) · 0 `raw__coconut` (0 | 0) · 0 `raw__mass_error_ppm` (0.53 | 0.53) · 0 `raw__logp` (4.221 | 4.221) · 0 `raw__tpsa` (55.12 | 55.12) · 0 `raw__hbd` (2 | 2).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: ★C373869c0 (PubChem at test time, incumbent rank 1) · Cd757299c (PubChem, incumbent rank 3) · C54346fe7 (PubChem, incumbent rank 2).
9. **Outcome**: rank 1 → **1**; RR@25 1 → **1**.

#### Q51ba881f · class3 · B unchanged · R3TRAIN · fold 1
1. **Query and pool**: 921 pool rows (`n_cand` 1160), 1 spectrum; catalogue 102 · expansion 524 · PubChem 295. The truth enters through **PubChem** at test time (truth_pc_rank 2); in the panel its row is the catalogue record, used test-like.
2. **Incumbent order**: truth at rank **2** (score 7.065, gap to rank 1 -0.894). Top 3: C91d10e69 (catalogue, 7.96) · ★C2f9e49db (PubChem at test time, 7.065) · C2a11992b (PubChem, 5.571).
3. **Top-100 cut**: 100 of 921 rows kept; truth inside: **yes**; score at the cut 1.241.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 7.065 | 7.96 (2) · `_sP` -0.318 | 3.155 (2) · `_sB` 1.106 | 2.112 (2) · `_sS` 1.696 | 1.734 (2) · `_sR4b` 2.717 | 3.285 (2) · `dmax` 0 | 0 (1) · `emax` 0 | 0 (1) · `top1cnt` 0 | 0 (1) · `n_hit07` 0 | 0 (1) · `fp_mlp` 0.476 | 0.503 (2) · `analog` 0.469 | 0.499 (3) · `pop_e1` 8.281 | 7.435 (4) · `mass_error_ppm` 1.732 | 1.732 (62) · `v2_int12w` 0.424 | 0.498 (8) · `cut_match_precision` 0.179 | 0.188 (11) · `logp` -2.167 | -2.167 (72) · `tpsa` 167.02 | 167.02 (9).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 2 | 1 · `rank__top1cnt` 2 | 1 · `rank__cut_spectrum_count` 2 | 1 · `rank___e5` 2 | 1 · `gapmax___e5` -0.894 | 0 · `gaptop1___e5` -0.894 | 0 · `lag1__coconut` -1 | 0 · `rank___sP` 2 | 1 · `gaptop1___sS` -0.037 | 0 · `rank__n_hit07` 2 | 1.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +5.481 | +5.793 (2) · CatBoost +6.315 | +6.631 (2) · LightGBM +5.747 | +5.976 (2) · ensemble +5.848 | +6.133 (2).
7. **XGBoost drivers** (fold-1 model; margin truth − rank 1 -0.511): -0.334 `rank___sP` (2 | 1) · +0.331 `lag1__coconut` (-1 | 0) · -0.303 `rank__log_candidate_count` (2 | 1) · +0.23 `lag1___e5` (-0.894 | 0) · -0.161 `gapmax___sP` (-3.474 | 0) · -0.151 `rank___sS` (2 | 1).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: C91d10e69 (catalogue, incumbent rank 1) · ★C2f9e49db (PubChem at test time, incumbent rank 2) · C2a11992b (PubChem, incumbent rank 3).
9. **Outcome**: rank 2 → **2**; RR@25 0.5 → **0.5**.

#### Q1f34fdb6 · class3 · B unchanged · R3TRAIN · fold 0
1. **Query and pool**: 979 pool rows (`n_cand` 1205), 1 spectrum; catalogue 92 · expansion 594 · PubChem 293. The truth enters through **PubChem** at test time (truth_pc_rank 1); in the panel its row is the catalogue record, used test-like.
2. **Incumbent order**: truth at rank **2** (score 8.314, gap to rank 1 -0.686). Top 3: C2dacc355 (catalogue, 9) · ★C950dbfb7 (PubChem at test time, 8.314) · C95544fbe (expansion, 7.651).
3. **Top-100 cut**: 100 of 979 rows kept; truth inside: **yes**; score at the cut 0.973.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 8.314 | 9 (2) · `_sP` 0.733 | 2.391 (2) · `_sB` 1.698 | 2.534 (2) · `_sS` 2.956 | 2.304 (1) · `_sR4b` 2.777 | 3.432 (2) · `dmax` 0 | 0.967 (2) · `emax` 0 | 0.928 (2) · `top1cnt` 0 | 1 (2) · `n_hit07` 0 | 1 (2) · `fp_mlp` 0.295 | 0.295 (2) · `analog` 0.536 | 0.573 (2) · `pop_e1` 5.557 | 5.529 (13) · `mass_error_ppm` 0.908 | 0.908 (43) · `v2_int12w` 0.935 | 0.935 (1) · `cut_match_precision` 0.122 | 0.122 (1) · `logp` 3.244 | 3.244 (43) · `tpsa` 122.81 | 122.81 (55).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 2 | 1 · `rank__top1cnt` 2 | 1 · `rank__cut_spectrum_count` 2 | 1 · `rank___e5` 2 | 1 · `gapmax___e5` -0.686 | 0 · `gaptop1___e5` -0.686 | 0 · `lag1__coconut` -1 | 0 · `rank___sP` 2 | 1 · `gaptop1___sS` 0.651 | 0 · `rank__n_hit07` 2 | 1.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +4.355 | +3.539 (1) · CatBoost +5.749 | +4.819 (1) · LightGBM +4.565 | +3.482 (1) · ensemble +4.889 | +3.946 (1).
7. **XGBoost drivers** (fold-0 model; margin truth − rank 1 +1.262): -0.378 `rank___sP` (2 | 1) · +0.352 `gapmax___zS` (0 | -0.358) · +0.262 `lag1__coconut` (-1 | 0) · +0.205 `within__coconut` (-0.29 | 0.71) · +0.174 `rank___sS` (1 | 2) · +0.139 `lag1___e5` (-0.686 | 0).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: C2dacc355 (catalogue, incumbent rank 1) · ★C950dbfb7 (PubChem at test time, incumbent rank 2) · C95544fbe (expansion, incumbent rank 3).
9. **Outcome**: rank 2 → **2**; RR@25 0.5 → **0.5**.

#### Q6e83da3c · class3 · B unchanged · R3DEV · fold 1
1. **Query and pool**: 576 pool rows (`n_cand` 776), 2 spectra; catalogue 112 · expansion 234 · PubChem 230. The truth enters through **expansion** at test time (truth_pc_rank 143); in the panel its row is the catalogue record, used test-like.
2. **Incumbent order**: truth at rank **2** (score 3.039, gap to rank 1 -0.078). Top 3: C01485505 (catalogue, 3.117) · ★C5cb161fc (expansion at test time, 3.039) · C4248aa7c (PubChem, 3.025).
3. **Top-100 cut**: 100 of 576 rows kept; truth inside: **yes**; score at the cut 1.23.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 3.039 | 2.907 (1) · `_sP` -2.894 | -2.09 (28) · `_sB` -4.195 | -5.403 (4) · `_sS` -3.518 | -7.297 (2) · `_sR4b` -0.145 | -2.024 (2) · `dmax` 0 | 0 (2) · `emax` 0 | 0 (1) · `top1cnt` 0 | 0 (1) · `n_hit07` 0 | 0 (1) · `fp_mlp` 0.21 | 0.194 (49) · `analog` 0.301 | 0.182 (2) · `pop_e1` 3.477 | 8.329 (35) · `mass_error_ppm` 0.14 | 0.14 (4) · `v2_int12w` 0.135 | 0.103 (43) · `cut_match_precision` 0.167 | 0.125 (14) · `logp` 5.468 | 5.537 (58) · `tpsa` 55.9 | 60.44 (57).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 2 | 1 · `rank__top1cnt` 2 | 1 · `rank__cut_spectrum_count` 2 | 1 · `rank___e5` 1 | 3 · `gapmax___e5` 0 | -0.132 · `gaptop1___e5` 0.132 | 0 · `lag1__coconut` -1 | 0 · `rank___sP` 28 | 9 · `gaptop1___sS` 3.78 | 0 · `rank__n_hit07` 2 | 1.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +2.876 | +2.339 (1) · CatBoost +3.11 | +3.4 (2) · LightGBM +2.982 | +2.82 (1) · ensemble +2.989 | +2.853 (1).
7. **XGBoost drivers** (fold-1 model; margin truth − rank 1 +0.679): +0.571 `within__coconut` (-0.5 | 0.5) · +0.352 `lag1__coconut` (-1 | 0) · +0.312 `gapmax___sS` (-1.374 | -5.154) · -0.304 `rank__log_candidate_count` (2 | 1) · +0.244 `rank___sP` (28 | 9) · -0.198 `raw__pop_e1` (3.477 | 8.329).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: C01485505 (catalogue, incumbent rank 1) · ★C5cb161fc (expansion at test time, incumbent rank 2) · C200717c4 (catalogue, incumbent rank 5).
9. **Outcome**: rank 2 → **2**; RR@25 0.5 → **0.5**.

#### Qe4a2e533 · class3 · B unchanged · R3TRAIN · fold 1
1. **Query and pool**: 1596 pool rows (`n_cand` 1798), 2 spectra; catalogue 312 · expansion 1011 · PubChem 273. The truth enters through **expansion** at test time (truth_pc_rank 1); in the panel its row is the catalogue record, used test-like.
2. **Incumbent order**: truth at rank **1** (score 6.354, gap to rank 1 0). Top 3: ★C0869f185 (expansion at test time, 6.354) · Cc1e49193 (PubChem, 5.17) · C023475fa (catalogue, 4.77).
3. **Top-100 cut**: 100 of 1596 rows kept; truth inside: **yes**; score at the cut 2.153.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 6.354 | 6.354 (1) · `_sP` 1.711 | 1.711 (2) · `_sB` 4.69 | 4.69 (1) · `_sS` 3.668 | 3.668 (1) · `_sR4b` 2.968 | 2.968 (1) · `dmax` 0 | 0 (1) · `emax` 0 | 0 (1) · `top1cnt` 0 | 0 (1) · `n_hit07` 0 | 0 (1) · `fp_mlp` 0.343 | 0.343 (1) · `analog` 0.479 | 0.479 (1) · `pop_e1` 1.565 | 1.565 (63) · `mass_error_ppm` 0.764 | 0.764 (2) · `v2_int12w` 0.657 | 0.657 (18) · `cut_match_precision` 0.224 | 0.224 (12) · `logp` 4.46 | 4.46 (43) · `tpsa` 46.15 | 46.15 (82).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 1 | 1 · `rank__top1cnt` 1 | 1 · `rank__cut_spectrum_count` 1 | 1 · `rank___e5` 1 | 1 · `gapmax___e5` 0 | 0 · `gaptop1___e5` 0 | 0 · `lag1__coconut` 0 | 0 · `rank___sP` 2 | 2 · `gaptop1___sS` 0 | 0 · `rank__n_hit07` 1 | 1.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +4.698 | +4.698 (1) · CatBoost +5.844 | +5.844 (1) · LightGBM +5.22 | +5.22 (1) · ensemble +5.254 | +5.254 (1).
7. **XGBoost drivers** (fold-1 model; margin truth − rank 1 0): 0 `raw__analog` (0.479 | 0.479) · 0 `raw__coconut` (0 | 0) · 0 `raw__mass_error_ppm` (0.764 | 0.764) · 0 `raw__logp` (4.46 | 4.46) · 0 `raw__tpsa` (46.15 | 46.15) · 0 `raw__hbd` (0 | 0).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: ★C0869f185 (expansion at test time, incumbent rank 1) · Cc1e49193 (PubChem, incumbent rank 2) · C023475fa (catalogue, incumbent rank 3).
9. **Outcome**: rank 1 → **1**; RR@25 1 → **1**.

#### Q40050e68 · class3 · B unchanged · R3TRAIN · fold 2
1. **Query and pool**: 1067 pool rows (`n_cand` 1301), 2 spectra; catalogue 461 · expansion 325 · PubChem 281. The truth enters through **PubChem** at test time (truth_pc_rank 10); in the panel its row is the catalogue record, used test-like.
2. **Incumbent order**: truth at rank **5** (score 5.944, gap to rank 1 -1.327). Top 3: Cdfdc119e (catalogue, 7.272) · C05730ac2 (catalogue, 7.205) · C5b343fef (PubChem, 6.213).
3. **Top-100 cut**: 100 of 1067 rows kept; truth inside: **yes**; score at the cut 1.406.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 5.944 | 7.272 (5) · `_sP` -0.684 | 2.963 (8) · `_sB` 0.329 | 2.899 (5) · `_sS` 0.921 | 1.957 (4) · `_sR4b` 1.436 | 1.907 (5) · `dmax` 0 | 0 (2) · `emax` 0 | 0 (2) · `top1cnt` 0 | 0 (2) · `n_hit07` 0 | 0 (2) · `fp_mlp` 0.386 | 0.403 (5) · `analog` 0.368 | 0.4 (6) · `pop_e1` 2.944 | 3.466 (23) · `mass_error_ppm` 0.838 | 0.838 (4) · `v2_int12w` 0.548 | 0.548 (20) · `cut_match_precision` 0.219 | 0.219 (2) · `logp` 3.127 | 3.127 (51) · `tpsa` 49.58 | 49.58 (69).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 5 | 1 · `rank__top1cnt` 5 | 2 · `rank__cut_spectrum_count` 5 | 1 · `rank___e5` 5 | 1 · `gapmax___e5` -1.327 | 0 · `gaptop1___e5` -1.327 | 0 · `lag1__coconut` 0 | 0 · `rank___sP` 8 | 1 · `gaptop1___sS` -1.036 | 0 · `rank__n_hit07` 5 | 2.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +2.987 | +4.303 (4) · CatBoost +2.693 | +6.042 (5) · LightGBM +2.954 | +4.896 (6) · ensemble +2.878 | +5.08 (5).
7. **XGBoost drivers** (fold-2 model; margin truth − rank 1 -2.396): -0.542 `rank___sP` (8 | 1) · -0.38 `rank___sS` (4 | 1) · -0.266 `rank__log_candidate_count` (5 | 1) · -0.227 `gapmax___sP` (-3.646 | 0) · -0.197 `rank__loss_intensity_coverage` (5 | 1) · +0.195 `within__coconut` (-0.09 | 0.91).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: Cdfdc119e (catalogue, incumbent rank 1) · C5b343fef (PubChem, incumbent rank 3) · C32be7e08 (PubChem, incumbent rank 4).
9. **Outcome**: rank 5 → **5**; RR@25 0.2 → **0.2**.

### class3 · C worsened (15 of 68 groups)

#### Q377ddfd3 · class3 · C worsened · R3DEV · fold 0
1. **Query and pool**: 681 pool rows (`n_cand` 879), 2 spectra; catalogue 58 · expansion 331 · PubChem 292. The truth enters through **expansion** at test time (truth_pc_rank 11); in the panel its row is the catalogue record, used test-like.
2. **Incumbent order**: truth at rank **2** (score 5.424, gap to rank 1 -0.307). Top 3: C3835c9a5 (expansion, 5.731) · ★Cf0ba7327 (expansion at test time, 5.424) · Ca03da8cb (expansion, 5.346).
3. **Top-100 cut**: 100 of 681 rows kept; truth inside: **yes**; score at the cut 1.099.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 5.214 | 5.731 (3) · `_sP` -2.563 | -2.269 (5) · `_sB` -2.386 | -1.432 (4) · `_sS` -0.382 | -0.17 (2) · `_sR4b` 2.332 | 2.412 (2) · `dmax` 0 | 0 (1) · `emax` 0 | 0 (1) · `top1cnt` 0 | 0 (1) · `n_hit07` 0 | 0 (1) · `fp_mlp` 0.177 | 0.175 (5) · `analog` 0.261 | 0.266 (3) · `pop_e1` 2.871 | 4.724 (28) · `mass_error_ppm` 0.618 | 0.618 (29) · `v2_int12w` 0.114 | 0.114 (14) · `cut_match_precision` 0.057 | 0.066 (4) · `logp` 6.271 | 6.415 (50) · `tpsa` 86.74 | 86.74 (62).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 2 | 1 · `rank__top1cnt` 2 | 1 · `rank__cut_spectrum_count` 2 | 1 · `rank___e5` 3 | 1 · `gapmax___e5` -0.517 | 0 · `gaptop1___e5` -0.517 | 0 · `lag1__coconut` 0 | 0 · `rank___sP` 5 | 3 · `gaptop1___sS` -0.213 | 0 · `rank__n_hit07` 2 | 1.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +3.369 | +4.016 (2) · CatBoost +2.861 | +4.815 (4) · LightGBM +3.036 | +4.165 (5) · ensemble +3.089 | +4.332 (4).
7. **XGBoost drivers** (fold-0 model; margin truth − rank 1 -0.924): -0.144 `rank__log_candidate_count` (2 | 1) · +0.124 `lag1___e5` (-0.517 | 0) · -0.122 `gaptop1__pop_e1` (-1.852 | 0) · -0.106 `gaptop1___sS` (-0.213 | 0) · -0.084 `rank___sS` (2 | 1) · -0.071 `gaptop1___zS` (-0.106 | 0).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: C3835c9a5 (expansion, incumbent rank 1) · Cbb7c4cb6 (expansion, incumbent rank 4) · Ca03da8cb (expansion, incumbent rank 3).
9. **Outcome**: rank 2 → **4**; RR@25 0.5 → **0.25**.

#### Q2d5f3303 · class3 · C worsened · R3TRAIN · fold 0
1. **Query and pool**: 711 pool rows (`n_cand` 945), 5 spectra; catalogue 180 · expansion 267 · PubChem 264. The truth enters through **PubChem** at test time (truth_pc_rank 174); in the panel its row is the catalogue record, used test-like.
2. **Incumbent order**: truth at rank **34** (score 1.929, gap to rank 1 -0.945). Top 3: Cc83db54b (catalogue, 2.874) · C9423386e (catalogue, 2.82) · C5d450f78 (catalogue, 2.734).
3. **Top-100 cut**: 100 of 711 rows kept; truth inside: **yes**; score at the cut 1.536.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 1.929 | 2.874 (34) · `_sP` -3.694 | -0.3 (85) · `_sB` -3.878 | -2.382 (40) · `_sS` -2.509 | -3.564 (31) · `_sR4b` -0.029 | -0.24 (56) · `dmax` 0 | 0 (1) · `emax` 0 | 0 (1) · `top1cnt` 0 | 0 (1) · `n_hit07` 0 | 0 (1) · `fp_mlp` 0.231 | 0.181 (35) · `analog` 0.13 | 0.126 (65) · `pop_e1` 3.401 | 6.109 (27) · `mass_error_ppm` 1.63 | 1.63 (1) · `v2_int12w` 0.472 | 0.339 (25) · `cut_match_precision` 0.1 | 0.175 (40) · `logp` 3.775 | 2.679 (15) · `tpsa` 67.51 | 74.6 (20).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 34 | 1 · `rank__top1cnt` 34 | 1 · `rank__cut_spectrum_count` 34 | 1 · `rank___e5` 34 | 1 · `gapmax___e5` -0.945 | 0 · `gaptop1___e5` -0.945 | 0 · `lag1__coconut` 0 | 0 · `rank___sP` 85 | 4 · `gaptop1___sS` 1.056 | 0 · `rank__n_hit07` 34 | 1.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost -0.061 | +2.987 (47) · CatBoost -0.089 | +3.975 (42) · LightGBM -0.217 | +3.26 (46) · ensemble -0.122 | +3.407 (44).
7. **XGBoost drivers** (fold-0 model; margin truth − rank 1 -3.298): -1.061 `rank__log_candidate_count` (34 | 1) · -0.419 `rank___e5` (34 | 1) · -0.341 `rank__top1cnt` (34 | 1) · -0.244 `gapmax___sP` (-3.975 | -0.581) · -0.205 `rank__cut_spectrum_count` (34 | 1) · +0.147 `within__coconut` (-0.25 | 0.75).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: Cc83db54b (catalogue, incumbent rank 1) · Cfb76af66 (PubChem, incumbent rank 5) · C9423386e (catalogue, incumbent rank 2).
9. **Outcome**: rank 34 → **44**; RR@25 0 → **0**.

#### Q7b2d1d08 · class3 · C worsened · R3TRAIN · fold 3
1. **Query and pool**: 1250 pool rows (`n_cand` 1459), 1 spectrum; catalogue 198 · expansion 802 · PubChem 250. The truth enters through **expansion** at test time (truth_pc_rank 2); in the panel its row is the catalogue record, used test-like.
2. **Incumbent order**: truth at rank **2** (score 5.635, gap to rank 1 -0.21). Top 3: C082ea48b (catalogue, 5.845) · ★C00b4bc97 (expansion at test time, 5.635) · Cfd308475 (catalogue, 5.344).
3. **Top-100 cut**: 100 of 1250 rows kept; truth inside: **yes**; score at the cut 1.541.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 5.635 | 5.845 (2) · `_sP` 1.5 | 1.878 (2) · `_sB` -0.608 | -1.144 (2) · `_sS` 0.125 | -1.317 (2) · `_sR4b` 1.948 | 2.827 (3) · `dmax` 0 | 0.872 (6) · `emax` 0 | 0.857 (5) · `top1cnt` 0 | 1 (2) · `n_hit07` 0 | 1 (3) · `fp_mlp` 0.544 | 0.486 (1) · `analog` 0.58 | 0.657 (6) · `pop_e1` 4.989 | 5.684 (10) · `mass_error_ppm` 0.467 | 0.467 (5) · `v2_int12w` 0.461 | 0.463 (6) · `cut_match_precision` 0.225 | 0.25 (5) · `logp` 2.781 | 2.863 (92) · `tpsa` 105.84 | 105.84 (5).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 2 | 1 · `rank__top1cnt` 2 | 1 · `rank__cut_spectrum_count` 2 | 1 · `rank___e5` 2 | 1 · `gapmax___e5` -0.21 | 0 · `gaptop1___e5` -0.21 | 0 · `lag1__coconut` -1 | 0 · `rank___sP` 2 | 1 · `gaptop1___sS` 1.442 | 0 · `rank__n_hit07` 3 | 1.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +3.143 | +2.681 (2) · CatBoost +4.094 | +3.86 (2) · LightGBM +3.061 | +2.979 (2) · ensemble +3.433 | +3.173 (2).
7. **XGBoost drivers** (fold-3 model; margin truth − rank 1 +0.903): +0.471 `within__coconut` (-0.32 | 0.68) · -0.337 `rank___sP` (2 | 1) · +0.301 `lag1__coconut` (-1 | 0) · -0.264 `raw__fp_mlp_gap` (0 | -0.058) · +0.23 `lag1___e5` (-0.21 | 0) · +0.23 `raw__dmax` (0 | 0.872).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: C082ea48b (catalogue, incumbent rank 1) · C712f6c7e (expansion, incumbent rank 4) · ★C00b4bc97 (expansion at test time, incumbent rank 2).
9. **Outcome**: rank 2 → **3**; RR@25 0.5 → **0.333**.

#### Q471e8694 · class3 · C worsened · R3TRAIN · fold 4
1. **Query and pool**: 302 pool rows (`n_cand` 472), 4 spectra; catalogue 1 · expansion 7 · PubChem 294. The truth enters through **PubChem** at test time (truth_pc_rank 222); in the panel its row is the catalogue record, used test-like.
2. **Incumbent order**: truth at rank **32** (score 1.572, gap to rank 1 -1.734). Top 3: Cccb321c6 (expansion, 3.306) · Ce1b17fcc (expansion, 3.227) · Cedfa0a16 (expansion, 3.176).
3. **Top-100 cut**: 100 of 302 rows kept; truth inside: **yes**; score at the cut 0.857.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 1.572 | 3.306 (32) · `_sP` -3.297 | -2.06 (16) · `_sB` -4.56 | -1.524 (19) · `_sS` -3.561 | 0.972 (27) · `_sR4b` 0.421 | 1.931 (11) · `dmax` 0 | 0 (1) · `emax` 0 | 0 (1) · `top1cnt` 0 | 0 (1) · `n_hit07` 0 | 0 (1) · `fp_mlp` 0.156 | 0.195 (17) · `analog` 0.154 | 0.146 (6) · `pop_e1` 0.693 | 4.347 (79) · `mass_error_ppm` 0.268 | 0.268 (2) · `v2_int12w` 0.583 | 0.782 (31) · `cut_match_precision` 0.062 | 0.141 (36) · `logp` 0.134 | 0.582 (81) · `tpsa` 65.72 | 79.11 (41).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 32 | 1 · `rank__top1cnt` 32 | 1 · `rank__cut_spectrum_count` 32 | 1 · `rank___e5` 32 | 1 · `gapmax___e5` -1.734 | 0 · `gaptop1___e5` -1.734 | 0 · `lag1__coconut` 0 | 0 · `rank___sP` 16 | 4 · `gaptop1___sS` -4.534 | 0 · `rank__n_hit07` 32 | 1.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost -0.524 | +3.364 (66) · CatBoost -0.464 | +4.705 (65) · LightGBM -0.928 | +3.837 (94) · ensemble -0.639 | +3.969 (76).
7. **XGBoost drivers** (fold-4 model; margin truth − rank 1 -5.978): -1.003 `rank__log_candidate_count` (32 | 1) · -0.881 `raw__pop_e1` (0.693 | 4.347) · -0.749 `rank__top1cnt` (32 | 1) · -0.229 `rank__cut_spectrum_count` (32 | 1) · -0.186 `rank__n_hit07` (32 | 1) · -0.164 `gapmax___sS` (-4.866 | -0.332).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: Cccb321c6 (expansion, incumbent rank 1) · Ce1b17fcc (expansion, incumbent rank 2) · Cedfa0a16 (expansion, incumbent rank 3).
9. **Outcome**: rank 32 → **76**; RR@25 0 → **0**.

#### Q1be7e723 · class3 · C worsened · R3TRAIN · fold 4
1. **Query and pool**: 885 pool rows (`n_cand` 1084), 1 spectrum; catalogue 214 · expansion 388 · PubChem 283. The truth enters through **PubChem** at test time (truth_pc_rank 4); in the panel its row is the catalogue record, used test-like.
2. **Incumbent order**: truth at rank **11** (score 3.343, gap to rank 1 -1.233). Top 3: C514dbdd8 (expansion, 4.575) · C6b3e8dd0 (expansion, 4.557) · Cf5e403b7 (PubChem, 4.3).
3. **Top-100 cut**: 100 of 885 rows kept; truth inside: **yes**; score at the cut 1.475.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 3.343 | 4.575 (11) · `_sP` -3.313 | -1.473 (24) · `_sB` -2.17 | 0.121 (7) · `_sS` -1.732 | -0.002 (8) · `_sR4b` 0.614 | 1.53 (8) · `dmax` 0 | 0 (2) · `emax` 0 | 0 (1) · `top1cnt` 0 | 0 (1) · `n_hit07` 0 | 0 (1) · `fp_mlp` 0.255 | 0.262 (35) · `analog` 0.267 | 0.382 (22) · `pop_e1` 0.693 | 2.989 (79) · `mass_error_ppm` 1.91 | 1.91 (10) · `v2_int12w` 0.322 | 0.266 (3) · `cut_match_precision` 0.096 | 0.115 (39) · `logp` 4.621 | 4.333 (28) · `tpsa` 74.6 | 74.6 (26).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 11 | 1 · `rank__top1cnt` 11 | 1 · `rank__cut_spectrum_count` 11 | 1 · `rank___e5` 11 | 1 · `gapmax___e5` -1.233 | 0 · `gaptop1___e5` -1.233 | 0 · `lag1__coconut` 0 | 0 · `rank___sP` 24 | 1 · `gaptop1___sS` -1.73 | 0 · `rank__n_hit07` 11 | 1.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +0.806 | +4.284 (17) · CatBoost +0.317 | +5.38 (19) · LightGBM +0.502 | +4.557 (20) · ensemble +0.541 | +4.74 (18).
7. **XGBoost drivers** (fold-4 model; margin truth − rank 1 -5.36): -0.884 `raw__pop_e1` (0.693 | 2.989) · -0.741 `rank__top1cnt` (11 | 1) · -0.616 `rank__log_candidate_count` (11 | 1) · -0.368 `rank___sP` (24 | 1) · -0.243 `gapmax___zS` (-0.734 | 0) · -0.242 `rank___sS` (8 | 1).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: C514dbdd8 (expansion, incumbent rank 1) · C6b3e8dd0 (expansion, incumbent rank 2) · C0e28977d (expansion, incumbent rank 4).
9. **Outcome**: rank 11 → **18**; RR@25 0.091 → **0.056**.

#### Q86aa7394 · class3 · C worsened · R3TRAIN · fold 4
1. **Query and pool**: 265 pool rows (`n_cand` 486), 1 spectrum; catalogue 53 · expansion 10 · PubChem 202. The truth enters through **PubChem** at test time (truth_pc_rank 559); in the panel its row is the catalogue record, used test-like.
2. **Incumbent order**: truth at rank **5** (score 3.902, gap to rank 1 -3.77). Top 3: C147be0c1 (catalogue, 7.672) · C1c90db08 (catalogue, 4.961) · Cd1ea23b7 (catalogue, 4.71).
3. **Top-100 cut**: 100 of 265 rows kept; truth inside: **yes**; score at the cut 0.368.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 3.692 | 7.462 (5) · `_sP` -3.335 | 1.156 (40) · `_sB` -3.602 | -0.78 (2) · `_sS` -3.107 | -0.942 (2) · `_sR4b` -0.004 | 2.808 (2) · `dmax` 0 | 0.991 (2) · `emax` 0 | 0.976 (2) · `top1cnt` 0 | 1 (2) · `n_hit07` 0 | 1 (2) · `fp_mlp` 0.141 | 0.146 (17) · `analog` 0.215 | 0.382 (7) · `pop_e1` 4.454 | 10.033 (61) · `mass_error_ppm` 0.016 | 0.016 (1) · `v2_int12w` 0.431 | 0.431 (11) · `cut_match_precision` 0.083 | 0.062 (21) · `logp` 2.516 | 2.345 (10) · `tpsa` 20.23 | 20.23 (1).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 5 | 1 · `rank__top1cnt` 5 | 1 · `rank__cut_spectrum_count` 5 | 1 · `rank___e5` 5 | 1 · `gapmax___e5` -3.77 | 0 · `gaptop1___e5` -3.77 | 0 · `lag1__coconut` -1 | 0 · `rank___sP` 40 | 1 · `gaptop1___sS` -2.165 | 0 · `rank__n_hit07` 5 | 1.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +2.166 | +4.437 (6) · CatBoost +1.632 | +6.449 (8) · LightGBM +1.559 | +4.871 (8) · ensemble +1.786 | +5.253 (7).
7. **XGBoost drivers** (fold-4 model; margin truth − rank 1 -3.337): +0.628 `within__coconut` (-0.47 | 0.53) · -0.596 `gapmax___e5` (-3.77 | 0) · -0.47 `rank___sP` (40 | 1) · +0.399 `lag1___e5` (-0.223 | 0) · -0.398 `rank__log_candidate_count` (5 | 1) · -0.396 `gapmax___sP` (-4.491 | 0).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: C147be0c1 (catalogue, incumbent rank 1) · C1c90db08 (catalogue, incumbent rank 2) · C609bdc78 (catalogue, incumbent rank 4).
9. **Outcome**: rank 5 → **7**; RR@25 0.2 → **0.143**.

#### Q3984c912 · class3 · C worsened · R3TRAIN · fold 0
1. **Query and pool**: 442 pool rows (`n_cand` 694), 4 spectra; catalogue 85 · expansion 130 · PubChem 227. The truth enters through **PubChem** at test time (truth_pc_rank 1); in the panel its row is the catalogue record, used test-like.
2. **Incumbent order**: truth at rank **39** (score 1.837, gap to rank 1 -4.323). Top 3: Ce28abe78 (catalogue, 6.16) · Cda5fbb96 (catalogue, 3.494) · C8cee5cc9 (catalogue, 3.473).
3. **Top-100 cut**: 100 of 442 rows kept; truth inside: **yes**; score at the cut 1.09.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 1.837 | 6.094 (39) · `_sP` -6.667 | -1.679 (80) · `_sB` -8.181 | -3.258 (78) · `_sS` -5.557 | -3.067 (33) · `_sR4b` -2.485 | -0.142 (67) · `dmax` 0 | 0 (4) · `emax` 0 | 0 (3) · `top1cnt` 0 | 0 (2) · `n_hit07` 0 | 0 (3) · `fp_mlp` 0.251 | 0.327 (9) · `analog` 0.155 | 0.121 (7) · `pop_e1` 7.306 | 11.095 (15) · `mass_error_ppm` 0.043 | 0.043 (1) · `v2_int12w` 0.006 | 0.004 (90) · `cut_match_precision` 0.016 | 0.031 (55) · `logp` 1.942 | 1.364 (17) · `tpsa` 59.42 | 70.16 (56).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 39 | 1 · `rank__top1cnt` 39 | 2 · `rank__cut_spectrum_count` 39 | 1 · `rank___e5` 39 | 1 · `gapmax___e5` -4.257 | 0 · `gaptop1___e5` -4.257 | 0 · `lag1__coconut` 0 | 0 · `rank___sP` 80 | 1 · `gaptop1___sS` -2.49 | 0 · `rank__n_hit07` 40 | 3.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +0.054 | +4.632 (38) · CatBoost -0.267 | +6.173 (51) · LightGBM -0.291 | +3.98 (55) · ensemble -0.168 | +4.928 (44).
7. **XGBoost drivers** (fold-0 model; margin truth − rank 1 -4.307): -1.076 `rank__log_candidate_count` (39 | 1) · -0.465 `gaptop1___e5` (-4.257 | 0) · -0.447 `gapmax___e5` (-4.257 | 0) · -0.38 `rank___e5` (39 | 1) · -0.342 `rank__top1cnt` (39 | 2) · -0.322 `rank___sP` (80 | 1).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: Ce28abe78 (catalogue, incumbent rank 1) · C21bd2fec (expansion, incumbent rank 4) · Cc5cea74c (PubChem, incumbent rank 6).
9. **Outcome**: rank 39 → **44**; RR@25 0 → **0**.

#### Q736ab3b7 · class3 · C worsened · R3TRAIN · fold 4
1. **Query and pool**: 2166 pool rows (`n_cand` 2421), 3 spectra; catalogue 525 · expansion 1358 · PubChem 283. The truth enters through **expansion** at test time (truth_pc_rank 131); in the panel its row is the catalogue record, used test-like.
2. **Incumbent order**: truth at rank **11** (score 3.533, gap to rank 1 -0.463). Top 3: C85fe22a6 (catalogue, 3.997) · C9bc87628 (catalogue, 3.945) · C4bf03de4 (catalogue, 3.833).
3. **Top-100 cut**: 100 of 2166 rows kept; truth inside: **yes**; score at the cut 2.448.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 3.533 | 3.997 (11) · `_sP` -1.93 | 0.149 (24) · `_sB` -2.684 | -1.234 (17) · `_sS` -1.931 | -3.284 (5) · `_sR4b` 1.972 | 0.592 (1) · `dmax` 0 | 0 (1) · `emax` 0 | 0 (1) · `top1cnt` 0 | 0 (1) · `n_hit07` 0 | 0 (1) · `fp_mlp` 0.201 | 0.176 (13) · `analog` 0.22 | 0.165 (3) · `pop_e1` 1.485 | 3.434 (80) · `mass_error_ppm` 1.265 | 1.265 (3) · `v2_int12w` 0.332 | 0.169 (12) · `cut_match_precision` 0.078 | 0.078 (37) · `logp` 3.915 | 4.208 (71) · `tpsa` 84.34 | 76.66 (22).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 11 | 1 · `rank__top1cnt` 11 | 1 · `rank__cut_spectrum_count` 11 | 1 · `rank___e5` 11 | 1 · `gapmax___e5` -0.463 | 0 · `gaptop1___e5` -0.463 | 0 · `lag1__coconut` -1 | 0 · `rank___sP` 24 | 1 · `gaptop1___sS` 1.353 | 0 · `rank__n_hit07` 11 | 1.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +0.389 | +3.067 (28) · CatBoost +1.447 | +3.7 (8) · LightGBM +0.471 | +2.821 (30) · ensemble +0.769 | +3.196 (19).
7. **XGBoost drivers** (fold-4 model; margin truth − rank 1 -3.309): -0.712 `raw__pop_e1` (1.485 | 3.434) · -0.672 `rank__top1cnt` (11 | 1) · -0.56 `rank__log_candidate_count` (11 | 1) · -0.549 `rank___sP` (24 | 1) · +0.404 `lag1__coconut` (-1 | 0) · +0.364 `within__coconut` (-0.32 | 0.68).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: C85fe22a6 (catalogue, incumbent rank 1) · C26428f6a (catalogue, incumbent rank 5) · Cc22be546 (catalogue, incumbent rank 8).
9. **Outcome**: rank 11 → **19**; RR@25 0.091 → **0.053**.

#### Qa5271d8d · class3 · C worsened · R3TRAIN · fold 4
1. **Query and pool**: 387 pool rows (`n_cand` 623), 1 spectrum; catalogue 8 · expansion 82 · PubChem 297. The truth enters through **expansion** at test time (truth_pc_rank 1); in the panel its row is the catalogue record, used test-like.
2. **Incumbent order**: truth at rank **3** (score 5.471, gap to rank 1 -0.455). Top 3: C655ef4b8 (expansion, 5.926) · Cd9fdf153 (expansion, 5.664) · ★C15c7ed31 (expansion at test time, 5.471).
3. **Top-100 cut**: 100 of 387 rows kept; truth inside: **yes**; score at the cut 0.472.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 5.261 | 5.926 (4) · `_sP` -2.543 | -1.491 (4) · `_sB` -1.659 | -0.322 (4) · `_sS` 0.102 | 0.545 (3) · `_sR4b` 1.532 | 2.046 (4) · `dmax` 0 | 0 (1) · `emax` 0 | 0 (1) · `top1cnt` 0 | 0 (1) · `n_hit07` 0 | 0 (1) · `fp_mlp` 0.412 | 0.381 (2) · `analog` 0.175 | 0.245 (8) · `pop_e1` 4.043 | 4.663 (19) · `mass_error_ppm` 0.647 | 0.647 (82) · `v2_int12w` 0.486 | 0.533 (8) · `cut_match_precision` 0.083 | 0.071 (3) · `logp` 4.248 | 4.353 (46) · `tpsa` 108.36 | 108.36 (27).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 3 | 1 · `rank__top1cnt` 3 | 1 · `rank__cut_spectrum_count` 3 | 1 · `rank___e5` 4 | 1 · `gapmax___e5` -0.665 | 0 · `gaptop1___e5` -0.665 | 0 · `lag1__coconut` 0 | 0 · `rank___sP` 4 | 1 · `gaptop1___sS` -0.443 | 0 · `rank__n_hit07` 3 | 1.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +2.657 | +3.661 (5) · CatBoost +3.072 | +4.851 (4) · LightGBM +2.484 | +3.855 (4) · ensemble +2.738 | +4.122 (4).
7. **XGBoost drivers** (fold-4 model; margin truth − rank 1 -2.153): -0.335 `rank___sP` (4 | 1) · -0.324 `rank__log_candidate_count` (3 | 1) · +0.198 `lag1___e5` (-0.404 | 0) · -0.141 `raw__pop_e1` (4.043 | 4.663) · -0.133 `gapmax___zP` (-0.687 | 0) · -0.119 `rank__top1cnt` (3 | 1).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: C655ef4b8 (expansion, incumbent rank 1) · Cd9fdf153 (expansion, incumbent rank 2) · C051e19d0 (expansion, incumbent rank 4).
9. **Outcome**: rank 3 → **4**; RR@25 0.333 → **0.25**.

#### Q24fb41d1 · class3 · C worsened · R3TRAIN · fold 4
1. **Query and pool**: 183 pool rows (`n_cand` 208), 4 spectra; catalogue 34 · expansion 23 · PubChem 126. The truth enters through **expansion** at test time (truth_pc_rank 11); in the panel its row is the catalogue record, used test-like.
2. **Incumbent order**: truth at rank **14** (score 1.699, gap to rank 1 -0.778). Top 3: Ca1f020c2 (catalogue, 2.477) · C80b3df57 (catalogue, 2.257) · C4bc39266 (catalogue, 2.238).
3. **Top-100 cut**: 100 of 183 rows kept; truth inside: **yes**; score at the cut -0.161.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 1.699 | 2.477 (14) · `_sP` -1.728 | 0.209 (38) · `_sB` -3.389 | -0.894 (26) · `_sS` -1.609 | -0.919 (23) · `_sR4b` 1.175 | 1.609 (25) · `dmax` 0 | 0 (3) · `emax` 0 | 0 (3) · `top1cnt` 0 | 0 (2) · `n_hit07` 0 | 0 (3) · `fp_mlp` 0.775 | 0.77 (13) · `analog` 0.725 | 0.746 (25) · `pop_e1` 1.944 | 4.248 (24) · `mass_error_ppm` 1.127 | 1.127 (6) · `v2_int12w` 0.693 | 0.689 (1) · `cut_match_precision` 0.014 | 0.014 (3) · `logp` 11.417 | 11.765 (54) · `tpsa` 94.12 | 94.12 (44).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 14 | 1 · `rank__top1cnt` 14 | 2 · `rank__cut_spectrum_count` 14 | 1 · `rank___e5` 14 | 1 · `gapmax___e5` -0.778 | 0 · `gaptop1___e5` -0.778 | 0 · `lag1__coconut` 0 | 0 · `rank___sP` 38 | 1 · `gaptop1___sS` -0.69 | 0 · `rank__n_hit07` 15 | 3.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +0.793 | +3.117 (20) · CatBoost +0.435 | +4.286 (28) · LightGBM +0.653 | +3.375 (25) · ensemble +0.627 | +3.592 (24).
7. **XGBoost drivers** (fold-4 model; margin truth − rank 1 -4.807): -0.695 `rank__log_candidate_count` (14 | 1) · -0.688 `rank__top1cnt` (14 | 2) · -0.66 `raw__pop_e1` (1.944 | 4.248) · -0.491 `rank___sP` (38 | 1) · +0.211 `within__coconut` (-0.11 | 0.89) · -0.188 `gapmax___zS` (-0.219 | -0.062).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: Ca1f020c2 (catalogue, incumbent rank 1) · C80b3df57 (catalogue, incumbent rank 2) · C41ff5114 (catalogue, incumbent rank 11).
9. **Outcome**: rank 14 → **24**; RR@25 0.071 → **0.042**.

#### Qc7d30c8c · class3 · C worsened · R3TRAIN · fold 3
1. **Query and pool**: 582 pool rows (`n_cand` 895), 1 spectrum; catalogue 189 · expansion 99 · PubChem 294. The truth enters through **PubChem** at test time (truth_pc_rank 1); in the panel its row is the catalogue record, used test-like.
2. **Incumbent order**: truth at rank **4** (score 5.969, gap to rank 1 -0.799). Top 3: C74d98c0f (PubChem, 6.769) · Cb8df7c5d (expansion, 6.726) · Cfd94f7b7 (PubChem, 6.171).
3. **Top-100 cut**: 100 of 582 rows kept; truth inside: **yes**; score at the cut 0.97.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 5.969 | 6.769 (4) · `_sP` -3.598 | -2.506 (4) · `_sB` -2.628 | -1.368 (4) · `_sS` -0.871 | -0.018 (4) · `_sR4b` 0.613 | 1.169 (5) · `dmax` 0 | 0 (1) · `emax` 0 | 0 (1) · `top1cnt` 0 | 0 (1) · `n_hit07` 0 | 0 (1) · `fp_mlp` 0.272 | 0.273 (2) · `analog` 0.221 | 0.228 (7) · `pop_e1` 1.099 | 1.099 (90) · `mass_error_ppm` 1.502 | 1.502 (47) · `v2_int12w` 0.607 | 0.607 (4) · `cut_match_precision` 0 | 0 (5) · `logp` 1.682 | 1.682 (77) · `tpsa` 150.45 | 150.45 (3).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 4 | 1 · `rank__top1cnt` 4 | 1 · `rank__cut_spectrum_count` 4 | 1 · `rank___e5` 4 | 1 · `gapmax___e5` -0.799 | 0 · `gaptop1___e5` -0.799 | 0 · `lag1__coconut` 0 | 0 · `rank___sP` 4 | 1 · `gaptop1___sS` -0.853 | 0 · `rank__n_hit07` 4 | 1.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +2.596 | +3.904 (5) · CatBoost +3.096 | +5.749 (4) · LightGBM +2.339 | +3.754 (8) · ensemble +2.677 | +4.469 (6).
7. **XGBoost drivers** (fold-3 model; margin truth − rank 1 -2.041): -0.451 `rank___sP` (4 | 1) · -0.286 `rank___sS` (4 | 1) · -0.24 `rank__log_candidate_count` (4 | 1) · -0.163 `gaptop1___sS` (-0.853 | 0) · +0.139 `lag1___e5` (-0.202 | 0) · -0.128 `raw__pop_e1` (1.099 | 1.099).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: C74d98c0f (PubChem, incumbent rank 1) · Cb8df7c5d (expansion, incumbent rank 2) · Cebfc0d2d (expansion, incumbent rank 5).
9. **Outcome**: rank 4 → **6**; RR@25 0.25 → **0.167**.

#### Q3d06db8e · class3 · C worsened · R3TRAIN · fold 1
1. **Query and pool**: 736 pool rows (`n_cand` 1012), 2 spectra; catalogue 232 · expansion 224 · PubChem 280. The truth enters through **PubChem** at test time (truth_pc_rank 993); in the panel its row is the catalogue record, used test-like.
2. **Incumbent order**: truth at rank **5** (score 2.91, gap to rank 1 -0.165). Top 3: C8a671ba7 (PubChem, 3.074) · Cb7fbb2c4 (catalogue, 2.959) · Cd0192187 (PubChem, 2.922).
3. **Top-100 cut**: 100 of 736 rows kept; truth inside: **yes**; score at the cut 1.598.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 2.91 | 3.074 (4) · `_sP` -1.709 | -1.609 (8) · `_sB` -2.658 | -0.419 (26) · `_sS` -1.811 | 0.455 (33) · `_sR4b` 0.059 | 1.643 (72) · `dmax` 0 | 0 (2) · `emax` 0 | 0 (1) · `top1cnt` 0 | 0 (1) · `n_hit07` 0 | 0 (2) · `fp_mlp` 0.206 | 0.168 (21) · `analog` 0.127 | 0.204 (90) · `pop_e1` 4.883 | 2.708 (12) · `mass_error_ppm` 0.304 | 0.304 (1) · `v2_int12w` 0.493 | 0.499 (69) · `cut_match_precision` 0.042 | 0.075 (75) · `logp` 2.826 | 2.743 (61) · `tpsa` 54.12 | 49.41 (41).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 5 | 1 · `rank__top1cnt` 5 | 1 · `rank__cut_spectrum_count` 5 | 1 · `rank___e5` 4 | 1 · `gapmax___e5` -0.165 | 0 · `gaptop1___e5` -0.165 | 0 · `lag1__coconut` -1 | 0 · `rank___sP` 8 | 5 · `gaptop1___sS` -2.266 | 0 · `rank__n_hit07` 6 | 2.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +1.936 | +3.197 (7) · CatBoost +2.221 | +3.056 (5) · LightGBM +1.903 | +2.817 (6) · ensemble +2.02 | +3.023 (7).
7. **XGBoost drivers** (fold-1 model; margin truth − rank 1 -1.632): -0.554 `rank__log_candidate_count` (5 | 1) · +0.312 `lag1__coconut` (-1 | 0) · -0.218 `lag1___e5` (0.132 | 0) · +0.191 `rank__pop_e1` (12 | 47) · -0.162 `gaptop1___sS` (-2.266 | 0) · -0.153 `rank___sP` (8 | 5).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: C8a671ba7 (PubChem, incumbent rank 1) · Cb7fbb2c4 (catalogue, incumbent rank 2) · C80ff4994 (catalogue, incumbent rank 4).
9. **Outcome**: rank 5 → **7**; RR@25 0.2 → **0.143**.

#### Q9db05fc8 · class3 · C worsened · R3TRAIN · fold 4
1. **Query and pool**: 659 pool rows (`n_cand` 925), 2 spectra; catalogue 214 · expansion 172 · PubChem 273. The truth enters through **PubChem** at test time (truth_pc_rank 4); in the panel its row is the catalogue record, used test-like.
2. **Incumbent order**: truth at rank **12** (score 3.3, gap to rank 1 -1.393). Top 3: C09d1c860 (catalogue, 4.693) · C6f1d21b7 (catalogue, 4.221) · Cf405b66b (PubChem, 4.169).
3. **Top-100 cut**: 100 of 659 rows kept; truth inside: **yes**; score at the cut 1.169.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 3.3 | 4.483 (12) · `_sP` -4.351 | -2.043 (31) · `_sB` -4.607 | -2.678 (19) · `_sS` -2.29 | -4.934 (7) · `_sR4b` -0.154 | 0.636 (13) · `dmax` 0 | 0 (1) · `emax` 0 | 0 (1) · `top1cnt` 0 | 0 (1) · `n_hit07` 0 | 0 (1) · `fp_mlp` 0.193 | 0.183 (7) · `analog` 0.223 | 0.196 (7) · `pop_e1` 1.946 | 5.858 (69) · `mass_error_ppm` 1.181 | 1.181 (22) · `v2_int12w` 0.026 | 0.041 (55) · `cut_match_precision` 0.014 | 0 (19) · `logp` -1.328 | -1.731 (40) · `tpsa` 145.91 | 156.91 (62).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 12 | 1 · `rank__top1cnt` 12 | 1 · `rank__cut_spectrum_count` 12 | 1 · `rank___e5` 12 | 1 · `gapmax___e5` -1.183 | 0 · `gaptop1___e5` -1.183 | 0 · `lag1__coconut` 0 | 0 · `rank___sP` 31 | 1 · `gaptop1___sS` 2.643 | 0 · `rank__n_hit07` 12 | 1.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +0.229 | +3.532 (33) · CatBoost +0.024 | +4.802 (36) · LightGBM +0.291 | +3.382 (32) · ensemble +0.181 | +3.905 (35).
7. **XGBoost drivers** (fold-4 model; margin truth − rank 1 -4.232): -0.979 `raw__pop_e1` (1.946 | 5.858) · -0.697 `rank__top1cnt` (12 | 1) · -0.666 `rank__log_candidate_count` (12 | 1) · -0.489 `rank___sP` (31 | 1) · +0.259 `within__coconut` (-0.36 | 0.64) · -0.186 `gapmax___zP` (-1.534 | 0).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: C09d1c860 (catalogue, incumbent rank 1) · C6f1d21b7 (catalogue, incumbent rank 2) · Cf405b66b (PubChem, incumbent rank 3).
9. **Outcome**: rank 12 → **35**; RR@25 0.083 → **0**.

#### Q0c8e2764 · class3 · C worsened · R3TRAIN · fold 2
1. **Query and pool**: 548 pool rows (`n_cand` 792), 3 spectra; catalogue 71 · expansion 192 · PubChem 285. The truth enters through **PubChem** at test time (truth_pc_rank 469); in the panel its row is the catalogue record, used test-like.
2. **Incumbent order**: truth at rank **8** (score 2.974, gap to rank 1 -2.046). Top 3: C9f54de9b (expansion, 5.02) · Cde516328 (expansion, 4.851) · Caedc689c (expansion, 4.462).
3. **Top-100 cut**: 100 of 548 rows kept; truth inside: **yes**; score at the cut 1.193.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 2.974 | 5.02 (8) · `_sP` -2.772 | -2.611 (8) · `_sB` -3.416 | -3.275 (7) · `_sS` -1.515 | -1.182 (2) · `_sR4b` 0.152 | 0.283 (8) · `dmax` 0 | 0 (1) · `emax` 0 | 0 (1) · `top1cnt` 0 | 0 (1) · `n_hit07` 0 | 0 (1) · `fp_mlp` 0.142 | 0.143 (27) · `analog` 0.083 | 0.092 (90) · `pop_e1` 2.708 | 15.56 (54) · `mass_error_ppm` 0.048 | 0.048 (70) · `v2_int12w` 0.598 | 0.592 (34) · `cut_match_precision` 0.167 | 0.167 (2) · `logp` 4.29 | 4.29 (7) · `tpsa` 20.23 | 20.23 (65).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 8 | 1 · `rank__top1cnt` 8 | 1 · `rank__cut_spectrum_count` 8 | 1 · `rank___e5` 8 | 1 · `gapmax___e5` -2.046 | 0 · `gaptop1___e5` -2.046 | 0 · `lag1__coconut` -1 | 0 · `rank___sP` 8 | 7 · `gaptop1___sS` -0.333 | 0 · `rank__n_hit07` 8 | 1.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +1.678 | +4.034 (10) · CatBoost +1.312 | +4.756 (9) · LightGBM +1.79 | +3.941 (9) · ensemble +1.593 | +4.244 (10).
7. **XGBoost drivers** (fold-2 model; margin truth − rank 1 -3.982): -0.387 `rank__pop_e1` (54 | 1) · -0.34 `rank___e5` (8 | 1) · -0.33 `gapmax___e5` (-2.046 | 0) · -0.329 `rank__loss_intensity_coverage` (8 | 1) · +0.311 `lag1__coconut` (-1 | 0) · -0.299 `gaptop1___e5` (-2.046 | 0).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: C9f54de9b (expansion, incumbent rank 1) · Cde516328 (expansion, incumbent rank 2) · Caedc689c (expansion, incumbent rank 3).
9. **Outcome**: rank 8 → **10**; RR@25 0.125 → **0.1**.

#### Q6f288a3a · class3 · C worsened · R3DEV · fold 0
1. **Query and pool**: 1166 pool rows (`n_cand` 1370), 4 spectra; catalogue 267 · expansion 611 · PubChem 288. The truth enters through **expansion** at test time (truth_pc_rank 8); in the panel its row is the catalogue record, used test-like.
2. **Incumbent order**: truth at rank **4** (score 3.431, gap to rank 1 -0.222). Top 3: Cfb7eef58 (PubChem, 3.652) · C5a2bedd0 (PubChem, 3.507) · Ccfa7d60b (expansion, 3.483).
3. **Top-100 cut**: 100 of 1166 rows kept; truth inside: **yes**; score at the cut 1.791.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 3.431 | 3.652 (4) · `_sP` -1.634 | -1.023 (8) · `_sB` -0.839 | -0.089 (6) · `_sS` 0.202 | 0.574 (2) · `_sR4b` 2.309 | 2.05 (1) · `dmax` 0 | 0 (1) · `emax` 0 | 0 (1) · `top1cnt` 0 | 0 (1) · `n_hit07` 0 | 0 (1) · `fp_mlp` 0.288 | 0.302 (7) · `analog` 0.273 | 0.234 (1) · `pop_e1` 2.135 | 2.639 (51) · `mass_error_ppm` 0.392 | 0.392 (1) · `v2_int12w` 0.36 | 0.299 (47) · `cut_match_precision` 0.163 | 0.163 (44) · `logp` 4.841 | 4.841 (37) · `tpsa` 59.67 | 59.67 (18).
5. **Expanded features**, truth | rank 1: `rank__log_candidate_count` 4 | 1 · `rank__top1cnt` 4 | 1 · `rank__cut_spectrum_count` 4 | 1 · `rank___e5` 4 | 1 · `gapmax___e5` -0.222 | 0 · `gaptop1___e5` -0.222 | 0 · `lag1__coconut` 0 | 0 · `rank___sP` 8 | 2 · `gaptop1___sS` -0.373 | 0 · `rank__n_hit07` 4 | 1.
6. **Rankers** (z truth | z rank 1, truth's rank): XGBoost +1.47 | +3.375 (11) · CatBoost +1.761 | +3.575 (10) · LightGBM +1.747 | +3.026 (9) · ensemble +1.659 | +3.325 (10).
7. **XGBoost drivers** (fold-0 model; margin truth − rank 1 -2.248): -0.434 `rank__log_candidate_count` (4 | 1) · -0.397 `raw__pop_e1` (2.135 | 2.639) · -0.202 `gapmax___zS` (-0.144 | 0) · -0.162 `rank___sP` (8 | 2) · -0.153 `gaptop1___sS` (-0.373 | 0) · -0.084 `lag1__coconut` (0 | 0).
8. **Fusion**: incumbent rank 1 stays rank 1; below rank 1: ensemble order. Final top 3: Cfb7eef58 (PubChem, incumbent rank 1) · C0b5b142f (catalogue, incumbent rank 13) · Ccfdb4cfd (catalogue, incumbent rank 15).
9. **Outcome**: rank 4 → **10**; RR@25 0.25 → **0.1**.

### class3 · D beyond the top-100 cut (15 of 48 groups)

#### Q56567917 · class3 · D beyond the top-100 cut · R3TRAIN · fold 3
1. **Query and pool**: 587 pool rows (`n_cand` 798), 3 spectra; catalogue 25 · expansion 271 · PubChem 291. The truth enters through **PubChem** at test time (truth_pc_rank 2); in the panel its row is the catalogue record, used test-like.
2. **Incumbent order**: truth at rank **121** (score 0.922, gap to rank 1 -3.208). Top 3: C4d807edc (catalogue, 4.13) · C3ff5f41d (catalogue, 3.848) · Cd95a76bc (catalogue, 3.163).
3. **Top-100 cut**: 100 of 587 rows kept; truth inside: **no**; score at the cut 1.044.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 0.922 | 3.92 (101) · `_sP` -6.705 | -3.021 (94) · `_sB` -8.716 | -2.8 (79) · `_sS` -5.458 | -3.84 (82) · `_sR4b` -2.983 | -0.218 (96) · `dmax` 0 | 0 (1) · `emax` 0 | 0 (1) · `top1cnt` 0 | 0 (1) · `n_hit07` 0 | 0 (1) · `fp_mlp` 0.16 | 0.15 (15) · `analog` 0.113 | 0.093 (34) · `pop_e1` 2.773 | 2.773 (8) · `mass_error_ppm` 5.958 | 3.283 (9) · `v2_int12w` 0 | 0 (12) · `cut_match_precision` 0 | 0 (7) · `logp` 4.017 | -0.927 (24) · `tpsa` 136.31 | 215.91 (74).
9. **Outcome**: RR@25 0 → 0. incumbent rank 121 > 100: outside the rerank depth; the reranker cannot move it

#### Qd54165a6 · class3 · D beyond the top-100 cut · R3DEV · fold 3
1. **Query and pool**: 1028 pool rows (`n_cand` 1217), 1 spectrum; catalogue 104 · expansion 732 · PubChem 192. The truth enters through **expansion** at test time (truth_pc_rank 35); in the panel its row is the catalogue record, used test-like.
2. **Incumbent order**: truth at rank **211** (score 0.856, gap to rank 1 -4.989). Top 3: Ceed82a44 (catalogue, 5.845) · Cef35e635 (catalogue, 5.588) · C56d065f2 (catalogue, 5.242).
3. **Top-100 cut**: 100 of 1028 rows kept; truth inside: **no**; score at the cut 1.448.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 0.856 | 5.72 (101) · `_sP` -7.854 | -1.685 (101) · `_sB` -9.015 | -0.151 (101) · `_sS` -4.955 | -1.653 (92) · `_sR4b` -3.499 | 0.724 (101) · `dmax` 0 | 0 (1) · `emax` 0 | 0 (1) · `top1cnt` 0 | 0 (1) · `n_hit07` 0 | 0 (1) · `fp_mlp` 0.176 | 0.287 (86) · `analog` 0.107 | 0.094 (12) · `pop_e1` 7.266 | 9.832 (9) · `mass_error_ppm` 1.631 | 1.631 (1) · `v2_int12w` 0 | 0 (1) · `cut_match_precision` 0 | 0 (1) · `logp` 8.115 | 7.804 (1) · `tpsa` 63.6 | 63.6 (18).
9. **Outcome**: RR@25 0 → 0. incumbent rank 211 > 100: outside the rerank depth; the reranker cannot move it

#### Qe52f81fd · class3 · D beyond the top-100 cut · R3DEV · fold 0
1. **Query and pool**: 1563 pool rows (`n_cand` 1790), 1 spectrum; catalogue 456 · expansion 872 · PubChem 235. The truth enters through **expansion** at test time (truth_pc_rank 869); in the panel its row is the catalogue record, used test-like.
2. **Incumbent order**: truth at rank **108** (score 1.841, gap to rank 1 -2.661). Top 3: C46fb8cee (catalogue, 4.503) · C81e67577 (catalogue, 4.186) · Cc25d524a (catalogue, 4.072).
3. **Top-100 cut**: 100 of 1563 rows kept; truth inside: **no**; score at the cut 1.898.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 1.631 | 4.293 (101) · `_sP` -4.9 | -0.928 (83) · `_sB` -8.026 | -4.375 (80) · `_sS` -6.351 | -6.258 (33) · `_sR4b` -2.439 | -0.962 (91) · `dmax` 0 | 0 (1) · `emax` 0 | 0 (1) · `top1cnt` 0 | 0 (1) · `n_hit07` 0 | 0 (1) · `fp_mlp` 0.205 | 0.223 (64) · `analog` 0.116 | 0.126 (48) · `pop_e1` 0.792 | 8.781 (94) · `mass_error_ppm` 0.021 | 0.021 (1) · `v2_int12w` 0.105 | 0.033 (42) · `cut_match_precision` 0.111 | 0.111 (9) · `logp` 2.962 | 1.961 (10) · `tpsa` 69.04 | 69.67 (76).
9. **Outcome**: RR@25 0 → 0. incumbent rank 108 > 100: outside the rerank depth; the reranker cannot move it

#### Qb0fb1123 · class3 · D beyond the top-100 cut · R3TRAIN · fold 4
1. **Query and pool**: 1591 pool rows (`n_cand` 1851), 3 spectra; catalogue 199 · expansion 1102 · PubChem 290. The truth enters through **PubChem** at test time (truth_pc_rank 162); in the panel its row is the catalogue record, used test-like.
2. **Incumbent order**: truth at rank **693** (score 0.675, gap to rank 1 -2.571). Top 3: Cfd272bf8 (catalogue, 3.247) · Ccbfe472b (catalogue, 3.238) · C7e4f5e66 (catalogue, 3.221).
3. **Top-100 cut**: 100 of 1591 rows kept; truth inside: **no**; score at the cut 1.419.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 0.675 | 3.247 (101) · `_sP` -7.203 | -3.061 (100) · `_sB` -9.553 | -2.35 (101) · `_sS` -5.765 | -4.767 (96) · `_sR4b` -3.026 | -0.348 (100) · `dmax` 0 | 0 (1) · `emax` 0 | 0 (1) · `top1cnt` 0 | 0 (1) · `n_hit07` 0 | 0 (1) · `fp_mlp` 0.168 | 0.177 (66) · `analog` 0.089 | 0.119 (93) · `pop_e1` 2.565 | 4.317 (61) · `mass_error_ppm` 1.498 | 1.498 (4) · `v2_int12w` 0 | 0 (52) · `cut_match_precision` 0 | 0 (3) · `logp` 3.129 | 0.635 (5) · `tpsa` 99.13 | 116.45 (96).
9. **Outcome**: RR@25 0 → 0. incumbent rank 693 > 100: outside the rerank depth; the reranker cannot move it

#### Qa3b7b7f3 · class3 · D beyond the top-100 cut · R3TRAIN · fold 4
1. **Query and pool**: 545 pool rows (`n_cand` 781), 1 spectrum; catalogue 34 · expansion 217 · PubChem 294. The truth enters through **PubChem** at test time (truth_pc_rank 3); in the panel its row is the catalogue record, used test-like.
2. **Incumbent order**: truth at rank **186** (score 0.418, gap to rank 1 -3.797). Top 3: Cd13078ea (catalogue, 4.215) · C40169bad (catalogue, 4.139) · C8c99ddba (catalogue, 4.056).
3. **Top-100 cut**: 100 of 545 rows kept; truth inside: **no**; score at the cut 0.909.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 0.418 | 4.007 (101) · `_sP` -7.061 | -2.924 (97) · `_sB` -10.198 | -0.4 (101) · `_sS` -6.527 | -3.02 (89) · `_sR4b` -3.566 | 0.285 (100) · `dmax` 0 | 0 (1) · `emax` 0 | 0 (1) · `top1cnt` 0 | 0 (1) · `n_hit07` 0 | 0 (1) · `fp_mlp` 0.148 | 0.151 (16) · `analog` 0.114 | 0.137 (72) · `pop_e1` 2.398 | 2.197 (54) · `mass_error_ppm` 8.61 | 3.11 (17) · `v2_int12w` 0 | 0 (3) · `cut_match_precision` 0 | 0 (2) · `logp` 3.921 | 0.128 (27) · `tpsa` 114.99 | 165.92 (79).
9. **Outcome**: RR@25 0 → 0. incumbent rank 186 > 100: outside the rerank depth; the reranker cannot move it

#### Q9997def8 · class3 · D beyond the top-100 cut · R3TRAIN · fold 1
1. **Query and pool**: 625 pool rows (`n_cand` 833), 1 spectrum; catalogue 195 · expansion 195 · PubChem 235. The truth enters through **PubChem** at test time (truth_pc_rank 154); in the panel its row is the catalogue record, used test-like.
2. **Incumbent order**: truth at rank **190** (score 0.639, gap to rank 1 -2.421). Top 3: Cf933fea6 (catalogue, 3.06) · Ceb6ae05f (catalogue, 3.054) · C3431d522 (catalogue, 2.987).
3. **Top-100 cut**: 100 of 625 rows kept; truth inside: **no**; score at the cut 1.584.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 0.639 | 2.85 (101) · `_sP` -5.354 | -1.014 (101) · `_sB` -9.304 | -0.552 (101) · `_sS` -6.102 | -2.155 (94) · `_sR4b` -3.665 | 0.716 (101) · `dmax` 0 | 0 (1) · `emax` 0 | 0 (1) · `top1cnt` 0 | 0 (1) · `n_hit07` 0 | 0 (1) · `fp_mlp` 0.124 | 0.151 (89) · `analog` 0.126 | 0.152 (92) · `pop_e1` 3.638 | 4.127 (31) · `mass_error_ppm` 1.491 | 1.491 (1) · `v2_int12w` 0 | 0.183 (95) · `cut_match_precision` 0 | 0 (5) · `logp` 6.947 | 6.333 (11) · `tpsa` 68.28 | 74.6 (49).
9. **Outcome**: RR@25 0 → 0. incumbent rank 190 > 100: outside the rerank depth; the reranker cannot move it

#### Q52522282 · class3 · D beyond the top-100 cut · R3DEV · fold 2
1. **Query and pool**: 479 pool rows (`n_cand` 759), 3 spectra; catalogue 113 · expansion 135 · PubChem 231. The truth enters through **expansion** at test time (truth_pc_rank 244); in the panel its row is the catalogue record, used test-like.
2. **Incumbent order**: truth at rank **229** (score 0.509, gap to rank 1 -8.621). Top 3: Cc78aa8ac (catalogue, 9.131) · C9a64d54d (PubChem, 3.861) · C6c56b217 (catalogue, 3.555).
3. **Top-100 cut**: 100 of 479 rows kept; truth inside: **no**; score at the cut 1.208.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 0.509 | 9.131 (101) · `_sP` -4.999 | 1.55 (87) · `_sB` -10.152 | 1.146 (100) · `_sS` -7.794 | 1.456 (71) · `_sR4b` -1.98 | 2.339 (97) · `dmax` 0 | 1 (2) · `emax` 0 | 1 (2) · `top1cnt` 0 | 3 (2) · `n_hit07` 0 | 3 (2) · `fp_mlp` 0.228 | 0.182 (11) · `analog` 0.099 | 0.29 (80) · `pop_e1` 3.682 | 10.822 (78) · `mass_error_ppm` 0.023 | 0.023 (1) · `v2_int12w` 0.968 | 1 (62) · `cut_match_precision` 0.033 | 0.062 (80) · `logp` 2.824 | 2.682 (3) · `tpsa` 29.46 | 37.3 (50).
9. **Outcome**: RR@25 0 → 0. incumbent rank 229 > 100: outside the rerank depth; the reranker cannot move it

#### Qae84acfd · class3 · D beyond the top-100 cut · R3TRAIN · fold 4
1. **Query and pool**: 1218 pool rows (`n_cand` 1475), 4 spectra; catalogue 343 · expansion 595 · PubChem 280. The truth enters through **PubChem** at test time (truth_pc_rank 79); in the panel its row is the catalogue record, used test-like.
2. **Incumbent order**: truth at rank **436** (score 0.654, gap to rank 1 -2.978). Top 3: C062d98d2 (catalogue, 3.632) · Cd594ba10 (catalogue, 3.425) · Ccbf922dc (catalogue, 2.868).
3. **Top-100 cut**: 100 of 1218 rows kept; truth inside: **no**; score at the cut 1.503.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 0.654 | 3.482 (101) · `_sP` -6.312 | -2.176 (101) · `_sB` -7.323 | -1.857 (101) · `_sS` -3.674 | -3.602 (47) · `_sR4b` -1.725 | 0.805 (101) · `dmax` 0 | 0.569 (4) · `emax` 0 | 0.558 (3) · `top1cnt` 0 | 0 (1) · `n_hit07` 0 | 0 (1) · `fp_mlp` 0.131 | 0.139 (14) · `analog` 0.136 | 0.121 (5) · `pop_e1` 1.792 | 8.777 (73) · `mass_error_ppm` 0.392 | 0.392 (1) · `v2_int12w` 0.106 | 0.111 (41) · `cut_match_precision` 0.037 | 0.042 (66) · `logp` 1.992 | 1.378 (13) · `tpsa` 64.99 | 71.59 (93).
9. **Outcome**: RR@25 0 → 0. incumbent rank 436 > 100: outside the rerank depth; the reranker cannot move it

#### Q4ebc649d · class3 · D beyond the top-100 cut · R3DEV · fold 2
1. **Query and pool**: 1162 pool rows (`n_cand` 1351), 2 spectra; catalogue 290 · expansion 728 · PubChem 144. The truth enters through **expansion** at test time (truth_pc_rank 342); in the panel its row is the catalogue record, used test-like.
2. **Incumbent order**: truth at rank **166** (score 1.395, gap to rank 1 -2.768). Top 3: C4c8a2481 (catalogue, 4.162) · C9e6d5f5b (catalogue, 3.756) · C57584029 (catalogue, 3.685).
3. **Top-100 cut**: 100 of 1162 rows kept; truth inside: **no**; score at the cut 2.044.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 1.395 | 4.037 (101) · `_sP` -5.742 | -0.828 (101) · `_sB` -6.586 | -1.056 (101) · `_sS` -3.356 | -2.758 (44) · `_sR4b` -1.715 | 0.818 (101) · `dmax` 0 | 0 (1) · `emax` 0 | 0 (1) · `top1cnt` 0 | 0 (1) · `n_hit07` 0 | 0 (1) · `fp_mlp` 0.188 | 0.204 (67) · `analog` 0.122 | 0.159 (76) · `pop_e1` 5.047 | 11.925 (22) · `mass_error_ppm` 0.089 | 0.089 (1) · `v2_int12w` 0.013 | 0.008 (32) · `cut_match_precision` 0.028 | 0 (2) · `logp` 1.31 | 2.216 (99) · `tpsa` 107.22 | 107.22 (5).
9. **Outcome**: RR@25 0 → 0. incumbent rank 166 > 100: outside the rerank depth; the reranker cannot move it

#### Q79a38b10 · class3 · D beyond the top-100 cut · R3TRAIN · fold 3
1. **Query and pool**: 1115 pool rows (`n_cand` 1419), 4 spectra; catalogue 248 · expansion 657 · PubChem 210. The truth enters through **PubChem** at test time (truth_pc_rank 2963); in the panel its row is the catalogue record, used test-like.
2. **Incumbent order**: truth at rank **129** (score 1.604, gap to rank 1 -2.74). Top 3: Ce836b411 (catalogue, 4.344) · Cf8b25c24 (catalogue, 4.042) · C464eec6b (catalogue, 4.027).
3. **Top-100 cut**: 100 of 1115 rows kept; truth inside: **no**; score at the cut 1.734.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 1.604 | 4.134 (100) · `_sP` -6.032 | -0.152 (99) · `_sB` -7.418 | -1.88 (100) · `_sS` -4.671 | -2.146 (49) · `_sR4b` -1.896 | 1.128 (100) · `dmax` 0 | 0 (2) · `emax` 0 | 0 (2) · `top1cnt` 0 | 0 (1) · `n_hit07` 0 | 0 (1) · `fp_mlp` 0.18 | 0.232 (86) · `analog` 0.142 | 0.163 (92) · `pop_e1` 7.161 | 7.968 (22) · `mass_error_ppm` 0.058 | 0.058 (1) · `v2_int12w` 0.09 | 0.093 (34) · `cut_match_precision` 0.125 | 0.125 (12) · `logp` 2.672 | 3.41 (100) · `tpsa` 52.6 | 44.76 (66).
9. **Outcome**: RR@25 0 → 0. incumbent rank 129 > 100: outside the rerank depth; the reranker cannot move it

#### Q31e05089 · class3 · D beyond the top-100 cut · R3DEV · fold 4
1. **Query and pool**: 1497 pool rows (`n_cand` 1757), 1 spectrum; catalogue 203 · expansion 1008 · PubChem 286. The truth enters through **expansion** at test time (truth_pc_rank 0); in the panel its row is the catalogue record, used test-like.
2. **Incumbent order**: truth at rank **171** (score 1.495, gap to rank 1 -2.494). Top 3: C834ca85f (catalogue, 3.989) · Cd46d697b (catalogue, 3.917) · C3617820a (catalogue, 3.873).
3. **Top-100 cut**: 100 of 1497 rows kept; truth inside: **no**; score at the cut 1.806.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 1.495 | 3.989 (101) · `_sP` -7.256 | -3.818 (98) · `_sB` -10.723 | -3.91 (100) · `_sS` -7.644 | -5.498 (66) · `_sR4b` -4.095 | -0.945 (100) · `dmax` 0 | 0 (1) · `emax` 0 | 0 (1) · `top1cnt` 0 | 0 (1) · `n_hit07` 0 | 0 (1) · `fp_mlp` 0.146 | 0.116 (13) · `analog` 0.074 | 0.142 (97) · `pop_e1` 10.171 | 6.62 (12) · `mass_error_ppm` 13.774 | 2.307 (7) · `v2_int12w` 0 | 0 (9) · `cut_match_precision` 0 | 0 (4) · `logp` 0.152 | 0.84 (72) · `tpsa` 160.07 | 102.01 (9).
9. **Outcome**: RR@25 0 → 0. incumbent rank 171 > 100: outside the rerank depth; the reranker cannot move it

#### Q00667aab · class3 · D beyond the top-100 cut · R3TRAIN · fold 0
1. **Query and pool**: 793 pool rows (`n_cand` 994), 2 spectra; catalogue 41 · expansion 459 · PubChem 293. The truth enters through **PubChem** at test time (truth_pc_rank 56); in the panel its row is the catalogue record, used test-like.
2. **Incumbent order**: truth at rank **101** (score 1.494, gap to rank 1 -2.638). Top 3: C13df6237 (catalogue, 4.132) · C9623f07b (catalogue, 2.993) · Ce76bd336 (catalogue, 2.981).
3. **Top-100 cut**: 100 of 793 rows kept; truth inside: **no**; score at the cut 1.499.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 1.494 | 4.132 (100) · `_sP` -5.873 | -2.213 (86) · `_sB` -9.611 | -1.036 (99) · `_sS` -6.557 | -2.897 (96) · `_sR4b` -2.55 | 0.103 (70) · `dmax` 0 | 0 (1) · `emax` 0 | 0 (1) · `top1cnt` 0 | 0 (1) · `n_hit07` 0 | 0 (1) · `fp_mlp` 0.138 | 0.168 (81) · `analog` 0.13 | 0.089 (7) · `pop_e1` 3.738 | 2.485 (11) · `mass_error_ppm` 2.067 | 4.457 (96) · `v2_int12w` 0 | 0 (2) · `cut_match_precision` 0 | 0 (1) · `logp` 1.787 | -7.37 (13) · `tpsa` 216.8 | 305.6 (75).
9. **Outcome**: RR@25 0 → 0. incumbent rank 101 > 100: outside the rerank depth; the reranker cannot move it

#### Q847c20f1 · class3 · D beyond the top-100 cut · R3TRAIN · fold 2
1. **Query and pool**: 353 pool rows (`n_cand` 575), 2 spectra; catalogue 48 · expansion 53 · PubChem 252. The truth enters through **PubChem** at test time (truth_pc_rank 14); in the panel its row is the catalogue record, used test-like.
2. **Incumbent order**: truth at rank **119** (score 0.987, gap to rank 1 -2.496). Top 3: C8eceb350 (catalogue, 3.483) · C2cc936ba (catalogue, 3.431) · C4383873b (catalogue, 3.377).
3. **Top-100 cut**: 100 of 353 rows kept; truth inside: **no**; score at the cut 1.2.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 0.949 | 3.357 (101) · `_sP` -4.909 | -0.656 (92) · `_sB` -5.457 | -3.23 (93) · `_sS` -3.433 | -3.1 (75) · `_sR4b` -1.316 | 0.264 (99) · `dmax` 0 | 0 (2) · `emax` 0 | 0 (1) · `top1cnt` 0 | 0 (1) · `n_hit07` 0 | 0 (2) · `fp_mlp` 0.155 | 0.17 (48) · `analog` 0.072 | 0.037 (11) · `pop_e1` 3.951 | 11.088 (50) · `mass_error_ppm` 0.082 | 0.082 (1) · `v2_int12w` 0.6 | 0.6 (66) · `cut_match_precision` 0 | 0 (65) · `logp` 2.615 | 2.765 (74) · `tpsa` 30.21 | 40.46 (53).
9. **Outcome**: RR@25 0 → 0. incumbent rank 119 > 100: outside the rerank depth; the reranker cannot move it

#### Qedea4623 · class3 · D beyond the top-100 cut · R3DEV · fold 0
1. **Query and pool**: 413 pool rows (`n_cand` 616), 2 spectra; catalogue 66 · expansion 53 · PubChem 294. The truth enters through **PubChem** at test time (truth_pc_rank 57); in the panel its row is the catalogue record, used test-like.
2. **Incumbent order**: truth at rank **150** (score 0.373, gap to rank 1 -3.413). Top 3: Cb27edfba (catalogue, 3.787) · C1f90b233 (catalogue, 3.693) · Cad417f64 (catalogue, 3.64).
3. **Top-100 cut**: 100 of 413 rows kept; truth inside: **no**; score at the cut 0.619.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 0.373 | 3.576 (101) · `_sP` -6.03 | -1.649 (88) · `_sB` -9.316 | -3.62 (97) · `_sS` -7.129 | -5.582 (92) · `_sR4b` -2.911 | -0.271 (98) · `dmax` 0 | 0 (1) · `emax` 0 | 0 (1) · `top1cnt` 0 | 0 (1) · `n_hit07` 0 | 0 (1) · `fp_mlp` 0.122 | 0.119 (45) · `analog` 0.121 | 0.136 (70) · `pop_e1` 2.565 | 1.609 (21) · `mass_error_ppm` 0.25 | 0.25 (16) · `v2_int12w` 0.006 | 0.007 (51) · `cut_match_precision` 0.014 | 0.033 (52) · `logp` 2.273 | -0.441 (35) · `tpsa` 94.83 | 101.15 (8).
9. **Outcome**: RR@25 0 → 0. incumbent rank 150 > 100: outside the rerank depth; the reranker cannot move it

#### Qc88d6224 · class3 · D beyond the top-100 cut · R3DEV · fold 0
1. **Query and pool**: 1141 pool rows (`n_cand` 1347), 2 spectra; catalogue 678 · expansion 375 · PubChem 88. The truth enters through **PubChem** at test time (truth_pc_rank 472); in the panel its row is the catalogue record, used test-like.
2. **Incumbent order**: truth at rank **262** (score 1.012, gap to rank 1 -2.666). Top 3: Cf8736994 (catalogue, 3.679) · Cdaf34cd4 (catalogue, 3.607) · Cf210697d (catalogue, 3.386).
3. **Top-100 cut**: 100 of 1141 rows kept; truth inside: **no**; score at the cut 1.926.
4. **Raw evidence**, truth | rank 1 (truth's rank in the cut): `_e5` 1.012 | 3.469 (101) · `_sP` -4.296 | 0.375 (101) · `_sB` -4.921 | -1.568 (101) · `_sS` -3.828 | -1.713 (89) · `_sR4b` -0.435 | 1.46 (97) · `dmax` 0 | 0 (7) · `emax` 0 | 0 (3) · `top1cnt` 0 | 0 (1) · `n_hit07` 0 | 0 (1) · `fp_mlp` 0.168 | 0.188 (87) · `analog` 0.136 | 0.158 (91) · `pop_e1` 4.19 | 10.743 (29) · `mass_error_ppm` 2.329 | 2.329 (1) · `v2_int12w` 0.484 | 0.43 (7) · `cut_match_precision` 0.098 | 0.25 (92) · `logp` 5.23 | 4.443 (3) · `tpsa` 54.37 | 54.37 (56).
9. **Outcome**: RR@25 0 → 0. incumbent rank 262 > 100: outside the rerank depth; the reranker cannot move it

### class3 · E not in the pool (15 of 292 groups)

#### Q508f1479 · class3 · E not in the pool · R3TRAIN · fold 3
1. **Query and pool**: 95 pool rows (`n_cand` 95), 3 spectra; catalogue 95 · expansion 0 · PubChem 0. The truth has **no channel** at test time (not in the PubChem top-300, no expansion parent) (truth_pc_rank 0).
2. **Incumbent order**: no truth row in the pool. Top 3: C6a7c5421 (catalogue, 4.162) · Cf1db0dae (catalogue, 4.126) · C0f6c97d5 (catalogue, 3.82).
3. **Top-100 cut**: 95 of 95 rows kept; truth inside: **no**; score at the cut -1.028.
9. **Outcome**: RR@25 0 → 0. no truth row in the pool: no ranking stage can recover it

#### Qc8e82210 · class3 · E not in the pool · R3TRAIN · fold 4
1. **Query and pool**: 235 pool rows (`n_cand` 235), 1 spectrum; catalogue 15 · expansion 220 · PubChem 0. The truth has **no channel** at test time (not in the PubChem top-300, no expansion parent) (truth_pc_rank 0).
2. **Incumbent order**: no truth row in the pool. Top 3: C6d111d7e (catalogue, 2.792) · Cac795940 (catalogue, 2.564) · C4511e00b (catalogue, 2.489).
3. **Top-100 cut**: 100 of 235 rows kept; truth inside: **no**; score at the cut 0.278.
9. **Outcome**: RR@25 0 → 0. no truth row in the pool: no ranking stage can recover it

#### Qf9cdf435 · class3 · E not in the pool · R3DEV · fold 3
1. **Query and pool**: 842 pool rows (`n_cand` 1115), 1 spectrum; catalogue 261 · expansion 287 · PubChem 294. The truth has **no channel** at test time (not in the PubChem top-300, no expansion parent) (truth_pc_rank 0).
2. **Incumbent order**: no truth row in the pool. Top 3: Ccc117bd5 (catalogue, 5.848) · C2faa00ba (PubChem, 4.839) · C1c6773fe (PubChem, 4.322).
3. **Top-100 cut**: 100 of 842 rows kept; truth inside: **no**; score at the cut 1.395.
9. **Outcome**: RR@25 0 → 0. no truth row in the pool: no ranking stage can recover it

#### Qdfdb5871 · class3 · E not in the pool · R3DEV · fold 2
1. **Query and pool**: 951 pool rows (`n_cand` 1175), 4 spectra; catalogue 141 · expansion 513 · PubChem 297. The truth has **no channel** at test time (not in the PubChem top-300, no expansion parent) (truth_pc_rank 0).
2. **Incumbent order**: no truth row in the pool. Top 3: C6ec54168 (catalogue, 3.987) · C8cc2e5b1 (catalogue, 3.77) · Ccebabbd7 (catalogue, 3.409).
3. **Top-100 cut**: 100 of 951 rows kept; truth inside: **no**; score at the cut 1.601.
9. **Outcome**: RR@25 0 → 0. no truth row in the pool: no ranking stage can recover it

#### Q3d7dc61b · class3 · E not in the pool · R3TRAIN · fold 3
1. **Query and pool**: 576 pool rows (`n_cand` 811), 5 spectra; catalogue 94 · expansion 191 · PubChem 291. The truth has **no channel** at test time (not in the PubChem top-300, no expansion parent) (truth_pc_rank 0).
2. **Incumbent order**: no truth row in the pool. Top 3: C2caab9f8 (catalogue, 5.89) · Ce993ea8f (catalogue, 5.61) · Cf3447917 (catalogue, 5.55).
3. **Top-100 cut**: 100 of 576 rows kept; truth inside: **no**; score at the cut 0.929.
9. **Outcome**: RR@25 0 → 0. no truth row in the pool: no ranking stage can recover it

#### Q73de5dbb · class3 · E not in the pool · R3DEV · fold 4
1. **Query and pool**: 1073 pool rows (`n_cand` 1315), 1 spectrum; catalogue 214 · expansion 571 · PubChem 288. The truth has **no channel** at test time (not in the PubChem top-300, no expansion parent) (truth_pc_rank 0).
2. **Incumbent order**: no truth row in the pool. Top 3: C01c9c6ea (catalogue, 4.339) · Cd3e67c38 (catalogue, 4.223) · Cbbcbef97 (catalogue, 4.133).
3. **Top-100 cut**: 100 of 1073 rows kept; truth inside: **no**; score at the cut 1.714.
9. **Outcome**: RR@25 0 → 0. no truth row in the pool: no ranking stage can recover it

#### Q2de8dffd · class3 · E not in the pool · R3TRAIN · fold 0
1. **Query and pool**: 170 pool rows (`n_cand` 170), 1 spectrum; catalogue 3 · expansion 65 · PubChem 102. The truth has **no channel** at test time (not in the PubChem top-300, no expansion parent) (truth_pc_rank 0).
2. **Incumbent order**: no truth row in the pool. Top 3: C4b861e45 (catalogue, 4.267) · C527a74f4 (catalogue, 3.924) · C87046413 (catalogue, 3.871).
3. **Top-100 cut**: 100 of 170 rows kept; truth inside: **no**; score at the cut -0.301.
9. **Outcome**: RR@25 0 → 0. no truth row in the pool: no ranking stage can recover it

#### Q23a101f8 · class3 · E not in the pool · R3TRAIN · fold 3
1. **Query and pool**: 633 pool rows (`n_cand` 868), 1 spectrum; catalogue 151 · expansion 189 · PubChem 293. The truth has **no channel** at test time (not in the PubChem top-300, no expansion parent) (truth_pc_rank 0).
2. **Incumbent order**: no truth row in the pool. Top 3: Cd225ef7d (catalogue, 4.646) · Ccc33fd0c (catalogue, 4.556) · Cd70293a8 (catalogue, 3.711).
3. **Top-100 cut**: 100 of 633 rows kept; truth inside: **no**; score at the cut 1.382.
9. **Outcome**: RR@25 0 → 0. no truth row in the pool: no ranking stage can recover it

#### Qb817f48e · class3 · E not in the pool · R3TRAIN · fold 3
1. **Query and pool**: 316 pool rows (`n_cand` 515), 1 spectrum; catalogue 3 · expansion 16 · PubChem 297. The truth has **no channel** at test time (not in the PubChem top-300, no expansion parent) (truth_pc_rank 0).
2. **Incumbent order**: no truth row in the pool. Top 3: C5f5b978e (PubChem, 3.094) · C6cca33a6 (catalogue, 2.925) · Cdf13aa8a (PubChem, 2.821).
3. **Top-100 cut**: 100 of 316 rows kept; truth inside: **no**; score at the cut 0.486.
9. **Outcome**: RR@25 0 → 0. no truth row in the pool: no ranking stage can recover it

#### Q5f872b56 · class3 · E not in the pool · R3DEV · fold 1
1. **Query and pool**: 408 pool rows (`n_cand` 709), 1 spectrum; catalogue 82 · expansion 57 · PubChem 269. The truth has **no channel** at test time (not in the PubChem top-300, no expansion parent) (truth_pc_rank 0).
2. **Incumbent order**: no truth row in the pool. Top 3: C301ba554 (catalogue, 5.85) · Ced5b334f (PubChem, 4.701) · Cb340206e (PubChem, 3.89).
3. **Top-100 cut**: 100 of 408 rows kept; truth inside: **no**; score at the cut 0.934.
9. **Outcome**: RR@25 0 → 0. no truth row in the pool: no ranking stage can recover it

#### Q1eb2bd30 · class3 · E not in the pool · R3TRAIN · fold 3
1. **Query and pool**: 925 pool rows (`n_cand` 1146), 2 spectra; catalogue 386 · expansion 246 · PubChem 293. The truth has **no channel** at test time (not in the PubChem top-300, no expansion parent) (truth_pc_rank 0).
2. **Incumbent order**: no truth row in the pool. Top 3: C00f17708 (expansion, 3.12) · C9ab6e9fc (catalogue, 3.083) · Ce69e63a9 (PubChem, 2.805).
3. **Top-100 cut**: 100 of 925 rows kept; truth inside: **no**; score at the cut 1.774.
9. **Outcome**: RR@25 0 → 0. no truth row in the pool: no ranking stage can recover it

#### Q5c90af93 · class3 · E not in the pool · R3TRAIN · fold 2
1. **Query and pool**: 373 pool rows (`n_cand` 659), 4 spectra; catalogue 42 · expansion 56 · PubChem 275. The truth has **no channel** at test time (not in the PubChem top-300, no expansion parent) (truth_pc_rank 0).
2. **Incumbent order**: no truth row in the pool. Top 3: C77679978 (catalogue, 5.351) · Cb7a54c34 (catalogue, 4.784) · C6e29f156 (catalogue, 4.234).
3. **Top-100 cut**: 100 of 373 rows kept; truth inside: **no**; score at the cut 0.603.
9. **Outcome**: RR@25 0 → 0. no truth row in the pool: no ranking stage can recover it

#### Qe586904b · class3 · E not in the pool · R3TRAIN · fold 3
1. **Query and pool**: 843 pool rows (`n_cand` 1057), 1 spectrum; catalogue 71 · expansion 477 · PubChem 295. The truth has **no channel** at test time (not in the PubChem top-300, no expansion parent) (truth_pc_rank 0).
2. **Incumbent order**: no truth row in the pool. Top 3: C7905a662 (catalogue, 4.205) · Ce50789c9 (catalogue, 4.129) · Cd916aab8 (catalogue, 3.938).
3. **Top-100 cut**: 100 of 843 rows kept; truth inside: **no**; score at the cut 1.281.
9. **Outcome**: RR@25 0 → 0. no truth row in the pool: no ranking stage can recover it

#### Qa6999989 · class3 · E not in the pool · R3TRAIN · fold 3
1. **Query and pool**: 1748 pool rows (`n_cand` 2074), 3 spectra; catalogue 442 · expansion 1020 · PubChem 286. The truth has **no channel** at test time (not in the PubChem top-300, no expansion parent) (truth_pc_rank 0).
2. **Incumbent order**: no truth row in the pool. Top 3: C85eff142 (catalogue, 3.796) · C5c45aa4c (PubChem, 3.746) · C5ab317b4 (catalogue, 3.255).
3. **Top-100 cut**: 100 of 1748 rows kept; truth inside: **no**; score at the cut 2.16.
9. **Outcome**: RR@25 0 → 0. no truth row in the pool: no ranking stage can recover it

#### Q92681297 · class3 · E not in the pool · R3TRAIN · fold 1
1. **Query and pool**: 683 pool rows (`n_cand` 929), 1 spectrum; catalogue 163 · expansion 338 · PubChem 182. The truth has **no channel** at test time (not in the PubChem top-300, no expansion parent) (truth_pc_rank 0).
2. **Incumbent order**: no truth row in the pool. Top 3: Ca6307c66 (catalogue, 3.957) · C6b2d8ff6 (catalogue, 3.741) · C9520038d (catalogue, 3.52).
3. **Top-100 cut**: 100 of 683 rows kept; truth inside: **no**; score at the cut 1.684.
9. **Outcome**: RR@25 0 → 0. no truth row in the pool: no ranking stage can recover it

