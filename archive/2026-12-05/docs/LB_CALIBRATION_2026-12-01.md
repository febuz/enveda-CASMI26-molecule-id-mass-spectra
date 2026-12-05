# CASMI26 LB calibration: offline prediction vs public LB (2026-12-01)

Sources: `origin/main:docs/AUDIT_2026-11-19.rst` @ debeab3 (**A:line**), `docs/VERWACHT_VS_GEREALISEERD_2026-11-28.md` (**VW:line**), `docs/VERVOLGPLAN_2026-11-28.md` (**VP:line**), `reports/official_submission/*` receipts (**RCPT**), Kaggle API (read-only, 43 entries). Timing: **pre** = offline value existed before submit; **pre-score** = after submit, before the LB was known; **POSTHOC** = after the LB was known (kept out of headline stats). ΔLB is against the listed base. Kaggle dates are UTC.

## Conclusion

1. FRESHDEV stopped predicting dLB. Blind points before 30-11: n=9, signs 6/6, Spearman 0.74, slope 0.70 (origin) / 0.99 (OLS), resid SD 0.0035. Adding V27f: Spearman 0.25 (n=10). Adding the V27g proxy too: Spearman -0.07, slope -0.85 (n=11). n is small, and the break rests on V27f plus one inferred point. The section-F slope of 0.91 is post hoc.
2. Score-type changes on fixed pools are not a safe regime. Without the ranker retrains: n=9, Spearman 0.22, slope 0.27. The pure score-type misses are V26c (+0.008 -> 0.000) and V27f (+0.012 -> -0.010). From 29-11 on, the only sign hit is V26d (-0.0013 -> -0.007).
3. No other panel reaches n>=5. BLIND 0/2 (V26f +0.093, V29 +0.109; both lost). R3EVAL 0/2 (V27f +0.021, V27g +0.032). The A2 prefilter's +0.047 became -0.009 for V26g. T9 and H1 were 3/3 on sign for the V10-V16 expansion, prefilter and ranker changes, at a transfer t of about 0.1-0.4; t for V10/V11 is inflated because their formula base V7 lacks prior v2.
4. The pre-registered point predictions are anti-correlated with the result: n=19, Spearman -0.55. From V24 on: n=13, Spearman -0.60, signs 3/9. All 7 window misses out of 38 are on the low side, so the estimates are systematically optimistic.
5. Post hoc, a hypothesis only: the FRESHDEV class-2 delta alone ranks the 10 blind points with Spearman 0.87 and 8/8 signs; class 3 alone gives 0.01. V27f, A2 and V24b traded class 3 up for class 2 down. V26c (class 2 +0.010 -> 0.000) is the counterexample. Until a pre-registered test confirms this, keep FRESHDEV and R3 deltas non-predictive for slot choice (A:5712).

## Table

| version | ref | date | base (LB) | change_type | predicted (panel Δ, timing, source) | window [lo; hi] point (source) | LB | ΔLB | in_window |
|---|---|---|---|---|---|---|---|---|---|
| V4 | 58563078 | 2026-11-19 13:58 | frozen-fragment repair v1 (58510393) (0.177) | other (library + override) | null<br>_note: no offline delta documented_ | [0.22; 0.31] pt null (A:292; RCPT) | 0.263 | +0.086 | True |
| V5 | 58657715 | 2026-11-21 08:14 | V4 (0.263) | score-type (third-party doc prior) | null<br>_note: harness explicitly cannot select this change (A:339-341); only forum +0.075 cited_ | [0.243; 0.383] pt null (A:343) | 0.284 | +0.021 | True |
| V5b | 58657719 | 2026-11-21 08:14 | V5 (0.284) | score-type (prior bundle) | null<br>_note: no offline delta documented_ | [0.243; 0.403] pt null (A:367) | 0.284 | 0 | True |
| V6 | 58687075 | 2026-11-21 21:06 | V4 (0.263) | ranker (R+fp) + V4 gate | NP-DEV c3=0 (harness v4) **+0.02** (POSTHOC; A:1562-1563 (DEV 0.271 vs 0.251, stated after score)) | [0.25; 0.32] pt null (RCPT (Codex prereg); receipt point 0.29 is 'reconstructed' -> not used) | 0.298 | +0.035 | True |
| V7 | 58687119 | 2026-11-21 21:07 | V6 (0.298) | score-type (drop V4 gate) | NP-DEV c3=0 (harness v4) **+0.001** (POSTHOC; A:1617 (0.272 vs 0.271, stated after score)) | [0.27; 0.32] pt 0.293 (A:1614) | 0.303 | +0.005 | True |
| V8 | 58691314 | 2026-11-21 23:28 | V6 (0.298) | score-type (own pop prior) | NP-DEV popdev-own (clean) **+0.022** (pre; A:1595 (result ~23:00 UTC; submit 23:28 UTC))<br>predicted dLB (DEV x0.64) **+0.016** (pre; A:1582-1583) | [0.29; 0.34] pt 0.315 (A:1582) | 0.294 | -0.004 | True |
| V9 | 58699932 | 2026-11-22 03:33 | V7 (0.303) | score-type (own pop prior v2) | NP-DEV popdev-own v2 (clean) **+0.0231** (pre; A:1772 (03:15 UTC; submit 03:33 UTC)) | [0.29; 0.35] pt 0.305 (A:1791) | 0.313 | +0.01 | True |
| V10 | 58714147 | 2026-11-22 09:30 | V7 (registered formula base 0.303) (0.303) | pool change (T9 NP expansion) | T9 NP-DEV (mapped dLB) **+0.066** (pre; A:1827; window formula A:1833-1834)<br>_note: V10 also carries own prior v2 (V9-V7=+0.010) on top of the formula base_ | [0.349; 0.389] pt 0.369 (A:1834) | 0.334 | +0.031 | False |
| V11 | 58726472 | 2026-11-22 14:47 | V7 (registered formula base 0.303) (0.303) | pool change (T9 E1c gated expansion) | T9 NP-DEV (mapped dLB) **+0.068** (pre; A:1828; window A:1835) | [0.351; 0.391] pt 0.371 (A:1835; updated expectation ~0.335 after V10 (A:1973)) | 0.328 | +0.025 | False |
| V12 | 58734466 | 2026-11-22 17:49 | V10 (0.334) | pool change (own PubChem channel X7) | H1 panels (PC150 vs E1) **+0.097** (POSTHOC; A:2333 (M2 calibration gate FAILED: +0.097 DEV vs +0.007 LB)) | [0.3; 0.45] pt null (A:1908 ('no offline evidence')) | 0.341 | +0.007 | True |
| V13 | 58745805 | 2026-11-22 22:58 | V10 (0.334) | score-type (E0 parent-prior ablation) | T9 NP-DEV (mapped dLB) **+0.003** (pre derived; A:1826-1827 (E0 +0.069 minus E1 +0.066)) | [0.3; 0.39] pt null (RCPT/Kaggle description) | 0.335 | +0.001 | True |
| V14 | 58794398 | 2026-11-23 20:37 | V12 (0.341) | pool change (PubChem prefilter PCP300) | H1 panels incumbent (vs PC150) **+0.0159** (pre; A:2342 (17:20 UTC; submit 20:37 UTC))<br>predicted dLB **+0.002** (pre; A:2345 ('+0.001 to +0.003')) | [0.325; 0.361] pt 0.345 (A:2313) | 0.344 | +0.003 | True |
| V15 | 58795195 | 2026-11-23 21:04 | V12 (0.341) | pool change (PubChem prefilter PCP150) | H1 panels incumbent (vs PC150) **+0.0143** (pre; A:2341) | [0.325; 0.361] pt 0.345 (A:2313 (same Z1 window)) | 0.343 | +0.002 | True |
| V16 | 58801148 | 2026-11-24 00:04 | V14 (0.344) | ranker retrain (H2b ensemble) | H1-PCP300 DEV panel **+0.041** (pre-score; A:2460 (05:45 UTC; submitted 00:04 UTC))<br>T2u DEV panel **+0.026** (pre-score; A:2460)<br>predicted dLB **+0.008** (pre-score; A:2460 ([+0.003,+0.014])) | [0.347; 0.358] pt 0.352 (A:2460 (receipt at submit: [0.34,0.405])) | 0.349 | +0.005 | True |
| V17 | 58801152 | 2026-11-24 00:04 | V16 (0.349) | pool change (H1b prefilter) | H1b NP-DEV PubChem (dMRR, without H2b) **+0.047** (pre-score; A:2461)<br>predicted dLB **+0.004** (pre-score; A:2461 ([-0.005,+0.009])) | [0.346; 0.367] pt null (A:2461 (receipt at submit: [0.345,0.415])) | 0.347 | -0.002 | True |
| V22-noBIO5 | 58853403 | 2026-11-24 22:54 | V16 (indicative, A:2829) (0.349) | ranker change (H2e_ens_spec vs H2b) | null | [0.348; 0.365] pt 0.354 (RCPT (plan.json)) | 0.349 | 0 | True |
| V22-M1-only | 58853406 | 2026-11-24 22:54 | V22-noBIO5 (0.349) | score-type (M1 taxonomy mask) | HX-00 DEV (reused) **+0.0004** (pre; A:2829 ('DEV predicted only +0.0004'; plan #371)) | [0.348; 0.365] pt 0.354 (RCPT (plan.json)) | 0.353 | +0.004 | True |
| V22-BIO5 | 58849021 | 2026-11-24 20:15 | V22-M1-only (0.353) | score-type (M2+M3 molecule priors) | HX-00 DEV (reused) **+0.0002** (pre; A:2824 ('the DEV estimate (+0.0002)'; plan #371))<br>_note: base scored after BIO5; ordering is the plan's attribution chain_ | [0.348; 0.365] pt 0.354 (A:2805) | 0.353 | 0 | True |
| V23a | 58933046 | 2026-11-26 07:04 | V22-M1-only (0.353) | score-type (M1 weight 0.06->0.28) | null<br>_note: DEV gain not quantified in AUDIT (A:2839); duplicate ref 58933050 scored 0.354 (A:3405)_ | [0.351; 0.362] pt 0.356 (A:2843; point A:3089) | 0.354 | +0.001 | True |
| V23b | 58933124 | 2026-11-26 07:06 | V23a (0.354) | score-type (E5 ranker blend) | T2u DEV **-0.0001** (pre; A:2840)<br>H1 DEV **+0.0015** (pre; A:2840)<br>FRESHDEV (E5 vs H2e) **+0.0018** (POSTHOC; A:3510 (26-11 19:52 UTC, after V23b scored))<br>NP HOLDOUT (E5 vs H2e) **+0.0013** (POSTHOC; A:3513) | [0.352; 0.365] pt null (A:2845) | 0.359 | +0.005 | True |
| V23c | 58943421 | 2026-11-26 11:13 | V23a (0.354) | pool change (FP4 + PCP350 popw 0.60) | null<br>_note: only FP4 CI95 [-0.009,0.014] documented (A:2871), no point_ | [0.352; 0.366] pt null (RCPT) | 0.352 | -0.002 | True |
| V24 | 58963527 | 2026-11-26 19:42 | V23a (0.354) | pool change (T2_x + A3 + FP4 megastack) | Z5 NP-DEV (T2_x - noT2) **+0.0271** (pre; A:3070)<br>T2u exact (T2 - noT2) **+0.0155** (pre; A:2963)<br>predicted dLB **+0.018** (pre; A:3072 (centre 0.374 built on V23a centre 0.356, not on its actual 0.354)) | [0.355; 0.39] pt 0.374 (A:3080 + RCPT (Gemini claim); also A:3089 [0.350,0.380], A:3115 [0.350,0.375]) | 0.351 | -0.003 | False |
| V24b | 58991514 | 2026-11-27 08:39 | V24 (0.351) | score-type (E5 ranker blend on V24) | FRESHDEV (E5 vs H2e) **+0.0018** (pre; A:3510)<br>NP HOLDOUT (E5 vs H2e) **+0.0013** (pre; A:3513 / A:3681) | [0.345; 0.366] pt 0.355 (A:3681 (re-registered 27-11 08:27 UTC)) | 0.351 | 0 | True |
| V24e | 58991499 | 2026-11-27 08:38 | V24b (0.351) | ranker retrain (H2h experts) | FRESHDEV (E5h vs E5) **+0.0052** (pre derived; A:3596 (+0.0070) minus A:3510 (+0.0018))<br>NP HOLDOUT (E5h vs E5) **+0.0129** (pre derived; A:3591 (+0.0142) minus A:3513 (+0.0013)) | [0.343; 0.369] pt 0.356 (A:3682) | 0.355 | +0.004 | True |
| V25d | 59008649 | 2026-11-27 15:32 | V23b (0.359) | score-type (FPNet V6 N128 + pooling; multi-change) | FRESHDEV (E5/S1 e2e) **+0.0113** (pre-score; reports/s1_bayesian_scoring_20261127/s1_verdict.json V25d_N128_with_lib 0.011265 (16:14 UTC; submit 15:32 UTC); VW:102) | [0.35; 0.4] pt null (RCPT) | 0.365 | +0.006 | True |
| V25c | 59015815 | 2026-11-27 19:06 | V23b (0.359) | score-type (FPNet V6 TF/MLP + pooling) | FRESHDEV (E5/S1 e2e) **+0.0102** (pre; s1_verdict.json 0.010211 (16:14 UTC; submit 19:06 UTC); A:4049 reproduces it; VW:101) | [0.35; 0.4] pt null (RCPT) | 0.371 | +0.012 | True |
| V26a | 59019327 | 2026-11-27 21:02 | V25c (0.371) | score-type (CSI log-odds blend) | FRESHDEV (E5/S1 e2e) **+0.0052** (pre; A:4162 (+0.0052); s1_verdict.json vs_V25c S1d 0.005187 (16:14 UTC; submit 21:02 UTC); VW:31)<br>predicted dLB **+0.001** (pre; A:3849) | [0.365; 0.381] pt 0.372 (A:3849 relative [-0.006,+0.010] on V25c; VW:44 (receipt [0.35,0.40])) | 0.377 | +0.006 | True |
| V26c | 59030969 | 2026-11-28 02:42 | V26a (0.377) | score-type (S2a1 TriBlend + FPNet v7) | FRESHDEV (E5/S1 e2e) **+0.008** (pre-score; A:4126 (04:20 UTC 28-11, after 02:42 submit; components S2a1 +0.0018 and v7 +0.0065 pre-submit, A:4502))<br>FRESHDEV direct S2a1_v7 - S1d_V6 **+0.0091** (pre-score derived; VW:103,105 (0.0241-0.0150); fpnet_v8_freshdev verdict 05:16 UTC) | [0.371; 0.393] pt 0.385 (A:4126 relative [-0.006,+0.016] centre +0.008 (receipt [0.35,0.40])) | 0.377 | 0 | True |
| V26e | 59042373 | 2026-11-28 07:57 | V26a (0.377) | score-type (FPNet v6->v7) | FRESHDEV (E5/S1 e2e) **+0.0065** (pre; A:4055 (00:50 UTC; submit 07:57 UTC))<br>predicted dLB (method E) **+0.0025** (pre; A:4574 / VW:§E) | [0.371; 0.389] pt 0.3795 (A:4573-4574 (A:4167 relative [-0.006,+0.012]; section-C range 0.381-0.384)) | 0.381 | +0.004 | True |
| V27c | 59065873 | 2026-11-28 18:51 | V26a (0.377) | score-type (test-network re-rank 2-25) | public notebook chain (not own panel) **+0.004** (pre; A:4491) | [0.372; 0.387] pt null (RCPT (A:4493 relative [-0.005,+0.010])) | 0.376 | -0.001 | True |
| V26g | 59069202 | 2026-11-28 20:43 | V26e (0.381) | pool change (X7 Pad57 fusion prefilter) | FRESHDEV prefilter MRR@25 (A2) **+0.045** (pre; A:4874 (A2 17:30 UTC))<br>FRESHDEV prefilter MRR@25 (A2 replay) **+0.047** (pre; A:5030 (20:04 UTC; submit 20:43 UTC))<br>predicted dLB **+0.01** (pre; A:4877) | [0.371; 0.411] pt 0.391 (A:4877) | 0.372 | -0.009 | True |
| V27e | 59071511 | 2026-11-28 22:09 | V26e (0.381) | score-type (test-network re-rank 2-25) | predicted dLB **+0.002** (pre; A:4943 (point 0.383); no own panel delta) | [0.376; 0.391] pt 0.383 (A:4943) | 0.378 | -0.003 | True |
| V26f | 59107329 | 2026-11-29 14:13 | V26e (0.381) | score-type (Pad57 TriModal top-25 re-ranker) | BLIND isomer MRR@25 (Pad57 vs V6) **+0.093** (pre; A:4921 (0.808 vs 0.715, 28-11 18:33 UTC); VP:31)<br>predicted dLB **+0.008** (pre derived; VP:31 ('+0.004 ... +0.012', midpoint)) | [0.38; 0.399] pt null (VP:31 + RCPT/Kaggle description (Codex prereg; not in AUDIT); ch.120 l.261 states 0.389) | 0.367 | -0.014 | False |
| V26i | 59120789 | 2026-11-29 20:12 | V26e (0.381) | score-type (NPX+APRIOR+MASS bundle, ranks 2-25) | FRESHDEV lever lab (rank base, as built) **+0.0005** (pre; A:5223 (17:02 UTC; submit 20:11 UTC))<br>FRESHDEV lever lab (E5-score base, superseded) **+0.0033** (pre; A:5213 / A:4772) | [0.373; 0.389] pt 0.381 (A:5218 window; revised point A:5224) | 0.381 | 0 | True |
| V26d | 59125038 | 2026-11-29 22:21 | V26c (0.377) | score-type (FPNet v7->v8) | FRESHDEV (E5/S1 e2e, S2a1 v8 - v7) **-0.0013** (pre; reports/fpnet_v8_freshdev_20261128 verdict -0.001314 (28-11 05:16 UTC); VW:35; not in AUDIT) | [0.361; 0.393] pt 0.377 (A:5282 (#998 governs); A:5276 point 0.377) | 0.370 | -0.007 | True |
| V29 | 59161279 | 2026-11-30 14:08 | V26e (0.381) | pool change (FPNet-LW order transplant in X7 admission + fp features) | BLIND pool LW_COS (model-only) **+0.109** (pre; A:5522)<br>FRESHDEV pool LW_COS (model-only) **+0.003** (pre; A:5522)<br>NP-DEV pool LW_COS (model-only) **-0.004** (pre; A:5522) | [0.376; 0.386] pt null (A:5525 regime F (regime B 0.425-0.446, A:5524; receipt [0.366,0.446])) | 0.372 | -0.009 | False |
| V27f | 59168991 | 2026-11-30 17:45 | V26e (0.381) | score-type (E5 weight re-fit N2) | FRESHDEV (cross-fitted) **+0.012** (pre; A:5562)<br>R3EVAL (R3DEV+R3HOLD) **+0.021** (pre; A:5605 (R3DEV +0.023 A:5603, R3HOLD +0.020 A:5604))<br>predicted dLB (0.9 x FRESHDEV) **+0.011** (pre; A:5575) | [0.376; 0.406] pt 0.392 (A:5575 / A:5627) | 0.371 | -0.01 | False |
| V31D | 59179053 | 2026-11-30 23:20 | V26e (0.381) | ranker retrain (R3 A2 rankers, other E5 weights) | null<br>_note: no own offline delta documented; = V27g v3 with other E5 weights (A:5710); see V27g-proxy row_ | [0.39; 0.45] pt null (A:5703 (diagnostic window)) | 0.325 | -0.056 | False |
| V27g-proxy | — (not submitted) | — | V27f (0.371) | ranker retrain (R3 A2 rankers on N2 weights) | FRESHDEV (A2N2 - N2) **+0.0273** (pre; A:5664 (18:23 UTC; V31D submit 23:20 UTC))<br>R3EVAL (A2N2 - N2) **+0.0322** (pre; A:5664)<br>predicted dLB **+0.039** (pre; A:5664 (0.9 x +0.0429 vs V26e; point 0.42))<br>_note: NOT a Kaggle submission; counted in stats instead of V31D (never both)_ | [0.404; 0.436] pt 0.42 (A:5664 (retracted A:5711)) | 0.325 (proxy = V31D) | -0.046 | False |

Excluded: V26K (59150251): no public score: format error on hidden rerun (A:5676-5680); V23a dup (58933050): duplicate of V23a (0.354), A:3405; frozen ensemble v1/v2 (58383900/58385027): unscored (15-11); frozen repair v1 (58510393): 0.177 baseline; no prediction (no quality claim).

## Stats

### FRESHDEV (end-to-end E5/S1 harness, fixed pools), blind points only

Points (ΔFRESHDEV → ΔLB): V24b +0.0018→0, V24e +0.0052→+0.004, V25d +0.0113→+0.006, V25c +0.0102→+0.012, V26a +0.0052→+0.006, V26c +0.008→0, V26e +0.0065→+0.004, V26i +0.0005→0, V26d -0.0013→-0.007, V27f +0.012→-0.01, V27g-proxy +0.0273→-0.046

| subset | n | sign agree | Spearman | Pearson | slope ΔLB/ΔF (origin) | OLS slope / intercept | resid SD | RMSE of rule 0.9·ΔF |
|---|---|---|---|---|---|---|---|---|
| FRESHDEV e2e, all blind points (incl. V27g proxy) | 11 | 6/8 (ties ΔLB=0: 3) | -0.065 | -0.706 | -0.854 | -1.416 / 0.0083 | 0.0116 | 0.0224 |
| FRESHDEV e2e, blind, without V27g proxy | 10 | 6/7 (ties ΔLB=0: 3) | 0.254 | 0.257 | 0.291 | 0.362 / -0.0007 | 0.0066 | 0.0074 |
| FRESHDEV e2e, score-type only (excl. ranker retrains V24e, V27g) | 9 | 5/6 (ties ΔLB=0: 3) | 0.221 | 0.267 | 0.265 | 0.374 / -0.001 | 0.007 | 0.0078 |
| FRESHDEV e2e, blind, before 30-11 (V24b..V26d) | 9 | 6/6 (ties ΔLB=0: 3) | 0.738 | 0.795 | 0.698 | 0.987 / -0.0024 | 0.0035 | 0.0036 |
| FRESHDEV e2e, blind, submitted from 28-11 on | 6 | 2/4 (ties ΔLB=0: 2) | -0.551 | -0.864 | -1.344 | -1.548 / 0.0038 | 0.0104 | 0.0303 |
| FRESHDEV e2e, blind, abs(dF) >= 0.004 | 8 | 5/7 (ties ΔLB=0: 1) | -0.461 | -0.912 | -0.864 | -2.341 / 0.0221 | 0.0082 | 0.0262 |
| FRESHDEV e2e, blind, abs(dF) >= 0.004, without proxy | 7 | 5/6 (ties ΔLB=0: 1) | -0.183 | -0.303 | 0.276 | -0.724 / 0.0092 | 0.0071 | 0.0086 |
| EXPLORATORY post-hoc: FRESHDEV class-2 delta alone (incl. proxy) | 10 | 8/8 (ties ΔLB=0: 2) | 0.869 | 0.849 | 0.68 | 0.693 / -0.0039 | 0.0092 | 0.01 |
| EXPLORATORY post-hoc: FRESHDEV class-2 delta alone (no proxy) | 9 | 7/7 (ties ΔLB=0: 2) | 0.819 | 0.766 | 0.332 | 0.336 / -0.0002 | 0.0047 | 0.0098 |
| EXPLORATORY post-hoc: FRESHDEV class-3 delta alone (no proxy) | 9 | 6/7 (ties ΔLB=0: 2) | 0.008 | -0.277 | 0.01 | -0.212 / 0.0038 | 0.007 | 0.0134 |
| POSTHOC: VW section F (28-11 16:44 UTC, all scores known), deltas vs V23b | 5 | 5/5 (ties ΔLB=0: 0) | 0.718 | 0.772 | 0.911 | 0.785 / 0.0023 | 0.0046 | 0.0036 |
| Section-F frame extended with later blind points (vs V23b; V26i/V27f via V26e, V26d via V26c) | 8 | 8/8 (ties ΔLB=0: 0) | 0.145 | 0.253 | 0.691 | 0.19 / 0.0113 | 0.006 | 0.0078 |

All FRESHDEV points are fixed-pool changes, so "score-type incl. retrain" = the first row. The AUDIT (A:5712) itself counts N2 and A2 as score-type changes on fixed pools.

### Other panels

| subset | n | sign agree | Spearman | Pearson | slope ΔLB/ΔF (origin) | OLS slope / intercept | resid SD | RMSE of rule 0.9·ΔF |
|---|---|---|---|---|---|---|---|---|
| R3EVAL | 2 | 0/2 (ties ΔLB=0: 0) | — | — | — | — / — | — | — |
| BLIND (isomer / pool) | 2 | 0/2 (ties ΔLB=0: 0) | — | — | — | — / — | — | — |
| NP-protocol HOLDOUT | 2 | 1/1 (ties ΔLB=0: 1) | — | — | — | — / — | — | — |
| NP-DEV popdev-own | 2 | 1/2 (ties ΔLB=0: 0) | — | — | — | — / — | — | — |
| T9 NP-DEV mapped | 3 | 3/3 (ties ΔLB=0: 0) | 0.5 | 0.977 | 0.417 | 0.419 / -0.0002 | 0.0048 | 0.0266 |
| H1 NP-DEV panels | 3 | 3/3 (ties ΔLB=0: 0) | 1.0 | 0.961 | 0.132 | 0.098 / 0.001 | 0.0006 | 0.0205 |
| EXPLORATORY pooled NP-DEV-family (heterogeneous harnesses; not one panel) | 12 | 8/11 (ties ΔLB=0: 1) | 0.378 | 0.71 | 0.265 | 0.332 / -0.0031 | 0.0081 | 0.0238 |
| Pre-registered point prediction of dLB (includes transfer factor) vs actual; all versions with a point | 19 | 7/15 (ties ΔLB=0: 4) | -0.549 | -0.853 | -0.986 | -1.282 / 0.0055 | 0.0075 | pred RMSE 0.0246, bias 0.0113 |
| same, without V27g proxy | 18 | 7/14 (ties ΔLB=0: 4) | -0.469 | -0.441 | -0.337 | -0.505 / 0.0018 | 0.0057 | pred RMSE 0.0116, bias 0.0066 |
| same, V24 onward (incl. proxy) | 13 | 3/9 (ties ΔLB=0: 4) | -0.602 | -0.89 | -1.141 | -1.323 / 0.0039 | 0.0076 | pred RMSE 0.029, bias 0.0148 |

Only the pooled NP-DEV family (different harnesses, exploratory) and the pre-registered point predictions reach n ≥ 5; R3EVAL (2), BLIND (2), HOLDOUT (2), popdev-own (2), T9 (3), H1 (3) are reported for n only. Pre-registered point predictions exclude V10/V11 (formula base), V15 and V22 arms (one shared window for several arms), V7 (registered before its base V6 was scored) and V31D (no own prediction); V24 uses +0.018 and V24e +0.001 (centres built on the base's predicted, not actual, score); the V27g proxy is paired with ΔLB vs V26e (−0.056) because its +0.039 is vs V26e. For these rows the last column is RMSE(predicted − actual) and mean bias (predicted − actual).

Panel population check: the 26-11 E5 FRESHDEV read (V24b/V24e; 600 groups, E5_M1 0.305657) and the S1 harness (V25c…V26d; 297 query molecules, E5_M1 base 0.30566) are the same panels.

**Windows:** 31/38 hit overall; from V24 on 12/17, misses V24, V26f, V29, V27f, V31D; every miss overall is on the low side.

