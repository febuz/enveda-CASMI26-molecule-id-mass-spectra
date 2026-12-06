# Metrics ledger: MRR@25 gain and RMSE reduction, with robustness (CASMI26)

Base: V33a public **0.385**. Robust = paired-bootstrap 90% CI excludes 0 (screens), train/val gap reported (training), within pre-registered window (LB).

## Screens (offline MRR@25, paired bootstrap 90%)

| date | id | panel (n) | metric | base → arm | Δ [lo90, hi90] | verdict |
|---|---|---|---|---|---|---|
| 12-04 | C10 library all spectra (class 1) | np-examples hidden, timsTOF (250) | MRR@25 library | 0.8731 → 0.9395 | +0.0664 [+0.0419, +0.0916] | GO -> V39s |
| 12-04 | C10 top-1 identity hit | np-examples hidden (250) | top-1 rate | 0.5214 → 0.7268 | +0.2055 [+0.1793, +0.2338] | GO |
| 12-05 | C10b analog k256 all vs cap3, class 2 | POOL (410) | MRR@25 analog | 0.528 → 0.5231 | -0.0049 [-0.0206, +0.0109] | V39r withdrawn (mean -0.0072 < -0.005) |
| 12-05 | C10b analog k256 all vs cap3, class 3 | POOL (410) | MRR@25 analog | 0.4638 → 0.4543 | -0.0095 [-0.0261, +0.0075] | hybrid V39s instead |
| 12-04 | C11 query noise floor f=0.02, class 2 | POOL (410) | MRR@25 analog | 0.5279 → 0.5154 | -0.0125 [-0.0217, -0.0034] | NO-GO |
| 12-04 | C11 query noise floor f=0.02, class 3 | POOL (410) | MRR@25 analog | 0.4648 → 0.4506 | -0.0143 [-0.0237, -0.0052] | NO-GO |
| 12-04 | C6 DreaMS analogs (mix), class 2 | POOL (385) | MRR@25 analog | 0.508 → 0.4808 | -0.0272 [-0.0440, -0.0114] | NO-GO |
| 12-04 | JESTR A0 MassSpecGym inter_mlp2 w0.25 vs B0 | FRESHDEV top-60 (300) | MRR@25 W_COMP |  →  | +0.0033 [-0.0009, +0.0076] | NO-GO (CI incl 0; ~0 vs B1) |
| 12-04 | Recall: truth in candidates (COCONUT+PubChem@300) | TIMSDEV (110) | recall |  → 0.9818 | +0.0000 | ranking is the bottleneck |
| 12-03 | Fragment bond-cut/neutral-loss residual (issue #45), class 3 | non-MSG exact-key (108) | MRR@25 | 0.2315 → 0.2301 | -0.0014 [-0.0135, +0.0073] | NO_GO_DEV (CI95 shown; class2 -0.0149; shuffled control better); Colab=Kaggle GPU parity |

## Leaderboard (public)

| date | id | ref | window | score | Δ vs V33a | verdict |
|---|---|---|---|---|---|---|
| 12-01 | V33a (base) | 59219019 |  | 0.385 | +0.000 | best |
| 12-04 | V39o PubChem CSI K600 | 59349256 |  | 0.378 | -0.007 | below base |
| 12-04 | V39m raw-SMILES FP | 59354664 | [0.381, 0.393] | 0.376 | -0.009 | refuted |
| 12-04 | V39l VT raw FP (codex) | 59358741 |  | 0.376 | -0.009 | below base |
| 12-05 | V39s library hybrid (C10) | 59387036 | [0.375, 0.415] | 0.385 | +0.000 | within window; Δ 0.000 vs V33a (class-1 screen gain did not transfer) |
| 12-05 | V39t v2 (V39s+PubChem CSI+ICE/GL, GPU) | 59412908 | [0.385, 0.435] | PENDING |  | NO SCORE: Kaggle "exceeded the allowed runtime" on the hidden test (GPU ICE/GL channel); runtime is a hard constraint |
| 11-30 | V31 = V27g R3-A2 rankers (issue #15) | 59179053 |  | 0.325 | -0.060 | NO-GO (-0.046 vs V27f 0.371); #15 closed |
| 12-05 | V39u FP-only PubChem shortlist (zcode; k300, popw 0, cap 150k) | 59400461 | [0.375, 0.415] | 0.378 | -0.007 | DROP: -0.007 vs V33a (rule <= -0.004); V33a selection stays (bus #1744) |
| 12-05 | V39w V39s + own engine-2 single fusion (RRF 7804457) | 59405740 | [0.380, 0.430] | 0.346 | -0.039 | DROP: below window; -0.039 vs V39s (rule <= -0.004); all 54 top-1 flips were library-locked molecules -> V39x top-1 frozen (PR #68) |
| 12-06 | V39x V39s + ICEBERG/GLACIER atlas fusion (top-1 frozen, RRF 7804457) | 59418480 | [0.378, 0.405] | 0.385 | +0.000 | TIE: +0.000 vs V39s (abs d < 0.004) -> simpler V39s stays; 391/400 reordered at ranks 2-25 with no LB effect |
| 12-06 | V39z V39s + UltraMS U-head channel (top-1 frozen, RRF 7804457) | 59423157 | [0.378, 0.405] | 0.383 | -0.002 | TIE: -0.002 vs V39s (abs d < 0.004) -> V39s stays; matches FRESHDEV deploy-sim (+0.0001 at lambda 0.6), not BLIND (+0.016) |

## Training (train vs validation, gap %)

| date | model | step | metric | train | validation | gap % | note |
|---|---|---|---|---|---|---|---|
| 12-05 | engine 2 FPNet single (codex) | 18000 | BCE (train loss @19000 / dev-BCE @18000) | 0.1061 | 0.1341 | +26.4 | run stopped at 19.1k on fp16 overflow; fixed (#59) |
| 12-05 | FraGNNet own pilot (2k ids, 10 epochs, A100 309 s) | 569 | spectrum CE loss (val cos@0.01 = 0.441) | 0.0156 | 0.1656 | +961.5 | gap +962%: overfits on 2k identities -> scale data (264k eligible); MassSpecGym FraGNNet ref cos ~0.52 |
