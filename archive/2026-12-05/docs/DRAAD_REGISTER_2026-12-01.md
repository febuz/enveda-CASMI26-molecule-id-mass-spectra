# CASMI26 thread register: every modelling thread since 15-11-2026

Built 01-12-2026 from the worktree at main `84add94` (read only; nothing was run). Best public LB: **V26e = 0.381** (V26i equals it).

## Sources and abbreviations

| Abbr. | File |
|---|---|
| A:n | `docs/AUDIT_2026-11-19.rst` |
| LBC:n | `docs/LB_CALIBRATION_2026-12-01.md`. Its A:refs were spot-checked against this worktree (A:1595, 2333, 2461, 3510, 4055, 4874, 5030, 5223, 5522, 5605) and match. |
| ATTR:n | `docs/ATTRIBUTIE_EN_FINALEPLAN_2026-11-30.md` (ch126 is the same text) |
| IDE:n | `docs/IDEEEN_ONDERZOEK_2026-11-30.md` |
| METH:n | `docs/ONDERZOEK_METHODIEK_MODELLEN_2026-11-29.md` |
| VP:n | `docs/VERVOLGPLAN_2026-11-28.md` |
| VW:n | `docs/VERWACHT_VS_GEREALISEERD_2026-11-28.md` |
| ROAD:n | `docs/CAS9_ROADMAP_2026-11-29.md` |
| E2E:n | `docs/E2E_RANKER_RETRAIN_PLAN_2026-11-29.md` |
| chNNN:n | `docs/monografie_20261119/hoofdstukken/NNN_*.md` |
| OB | `reports/output_bound_20261201.json`: rank-1 changes over all 400 molecules between scored outputs |
| NB | V26e driver args, `experiments/v26e_v26a_fpnetv7_20261128/kaggle/casmi26-v26e-v26a-fpnet-v7/notebook.ipynb`, cell 5 |

**What V26e contains**, from NB and ATTR:48:
- library + R+fp ranker;
- H2e experts + R4 inside E5_specR4, weights 0.40/0.20/0.15/0.10/0.15, with w_pop 0.15;
- BIO5 M1 at w 0.28;
- T9 expansion + parent prior;
- X7 PubChem as `--pubchem-k 150 --pubchem-popw 0.3 --pubchem-k2 300` (PCP300);
- FPNet v7 with the TF/MLP mean, plus the log1p(n_peaks) pooling inherited from V25c (A:4082);
- CSI log-odds blend 0.5.

It does **not** contain: T2, FP4, H1b, H2h, the expansion gate, R1/T4, or M2–M5. The notebook comment reads "zero H1b, zero M5".

## Verdict rule, applied mechanically

- **Public resolution.** About 124 public molecules. One molecule moving to rank 1 is worth at most 0.008 (A:5795-5796).
- **Commit outputs.** Older commit outputs are degraded by design (`full_limit` 24 or 1; e.g. `reports/official_submission/casmi26-t9-x7/v1_commit_log.txt`), while the hidden reruns run in full. Commit-output comparisons (V22) therefore say nothing. The public LB numbers themselves remain valid.
- **ADOPTED**: in the V26e recipe, or superseded by something that is.
- **REFUTED** needs one of:
  - |ΔLB| > 0.010 with ≥ 5 rank-1 changes, and no LB-predictive offline panel pointing the other way. BLIND does not count as LB-predictive (0/2, LBC:9).
  - A smaller |ΔLB| only together with agreeing offline evidence on FRESHDEV/NP-DEV (≈0 or negative) for a well-powered change.
  - A clearly negative offline result on a clean or fresh panel.
  - A label-free falsification of the mechanism.
- **UNDERPOWERED** covers:
  - |ΔLB| ≤ 0.008 without an offline negative;
  - a change bundled with others (confounded);
  - an arm that by design cannot move rank 1;
  - a tiny weight;
  - an offline near-miss.
- **Borderline rows** (|ΔLB| 0.009–0.015 against positive offline evidence) are marked ⚠ so the owner sees the call.
- **BLOCKED**: licence, NIST, zero-trust, no-fork, or credentials.
- **NEVER TESTED**: no valid measurement exists, including invalid runs such as CAS9 in V28.

**Name collisions.**
- "E1" is noise correction (A:1434), not T9-E1 (V10).
- "M1" is the BIO5 taxonomy, not the PubChem coverage result (A:2230).
- "M2" is BIO5 enzymes, not the H1 calibration gate (A:2333).
- "M3" is BIO5 AlphaFold, not library holes (A:2469).
- "T1" is QEC-1 (A:1476), not the forward model T1/T1-v3/T1-cc.
- "H2" is the v7ext lever (A:4880), not the H2a/b/e/h rankers.
- "A2" is the Pad57 prefilter (V26g), not the R3 A2 rankers (V31D).
- "A3" is log1p pooling, not CAS9 LambdaRank arm A3 and not VP-A3 (M8).
- "X1–X6" exist twice: on 22-11 (A:1846) and on 28-11 (A:4671).
- "P1–P3" exist in IDE and as the V32 probes.
- "C1" is the CAS9 residual (ATTR:112), not cascade C1 (A:937).

## Register

### A. Library and candidate generation

| thread | first seen | what it is | tests done | in V26e? | verdict | reopen? |
|---|---|---|---|---|---|---|
| Library 1.02M multi + library-hit override τ 0.7 (V4) | 19-11, A:28-34 (F2) | full reference library instead of 120k sample, plus a strong-hit rule | V4 0.263, +0.086 vs 0.177 (LBC:17); the consensus gate is worse than the override (A:336-340) | yes (ATTR:53) | ADOPTED | no |
| Full 2.54M library | early V4, IDE:24 | even larger reference set | early AUDIT: more decoys, "multi" wins (IDE:24) | no | REFUTED | no |
| V4 hard gate on the R path | 21-11, A:1452-1455 | keep the hard library gate on top of R+fp | V7 − V6 +0.005 LB; DEV c3=0 0.272 vs 0.271 (A:1611-1619; LBC:21) | no (dropped) | UNDERPOWERED | no: the ranker already absorbs dmax/n_hit (A:1617-1619) |
| T9 NP expansion + parent prior (V10) | 22-11, A:1671 (A:1113) | COCONUT one-step tailoring products as candidates | T9 NP-DEV mapped +0.066, corrected ≈ +0.017 (A:1827; ch97:34); V10 0.334, +0.021 vs V9 (ATTR:29; LBC:24) | yes | ADOPTED | no |
| T9 E1c expansion gate (V11) | 22-11, A:1970 | catalogue-only lists when the library hit is strong | offline +0.068 vs +0.066 (LBC:25); V11 0.328, −0.006 vs V10 | no | UNDERPOWERED | no: expansion almost never takes rank 1 from a correct catalogue answer (A:2068-2070) |
| E0 parent-prior ablation (V13) | 22-11, LBC:27 | expansion without the parent prior | offline +0.003; V13 0.335, +0.001 vs V10 | parent prior kept | UNDERPOWERED | no |
| X8 more parents (LOTUS/NPAtlas) | 22-11, A:1981 | more parents for the expansion | regeneration Δρ 0.000 against a rule of ≥ +0.03 (A:2010-2016) | no | REFUTED | no |
| R1 rank-1 protection / T4 same-mass reorder | 23-11, A:2052 | protect the catalogue leader; slot-preserving isomer resort | R1 +0.0008, T4 −0.0002 on T9 NP-DEV (A:2066-2073) | no | REFUTED (≈0) | only with an independent isomer scorer (A:2074); see CAS9 and ICEBERG |
| T2 derivatization as a stand-alone source | 23-11, A:2082 | query-conditioned derivatives of spectral analogs | regeneration 0.167 / 0.222 against 0.30 / 0.40 (A:2111-2119) | no | REFUTED | no |
| T2u / PPD δ / knob battery | 23-11, A:2135, 2192; 26-11, A:3311 | T2 on panels; parent-prior offset | T2u corrected +0.005 (lo90 +0.001), rule not met (A:2260-2266); PPD flat (A:2274-2284); δ knob leak voided, battery null after the fix (A:3331, 3344) | no | REFUTED (PPD / knobs) | no |
| T2_x / B7 on H2e (Z4/Z5/B8/Z6) | 26-11, A:2916, 3045 | T2 without the exact-mass analogs | Z4 missed only its class-2 guard (−0.0068 vs −0.005; A:2932); Z5 T2_x +0.0271 (lo90 +0.0178; A:3070); B8 fails (A:3083); Z6 no class-1 harm (A:3086); on the LB only inside V24 | no | UNDERPOWERED (only tested bundled) | low; see the V24 row |
| V24 megastack T2_x + A3 + FP4 | 26-11, A:3105 | stack of the above on V23a | V24 0.351, −0.003 vs V23a (LBC:38); V24b 0.351, −0.008 vs V23b with the same E5 (A:3835-3841); HOLDOUT proof failed (A:3227); pool-change transfer t≈0.15 (A:4516) | no (V26e comes from the V23b line) | UNDERPOWERED ⚠ two consistent small negatives, components confounded | low |
| L350 generated layer (361M) / 1B candidate layer | 27-11, A:3930; A:4211 | biosynthetic mega-library | regeneration 58% (A:4135-4141); L350-F prefilter −0.052 FRESHDEV (VW:58), NP-DEV −0.060, generated-only 0.6% (A:4701-4707); generation adds at most 2–4% coverage (A:4714); 1B scaling curve negative (METH:81) | no | REFUTED (as a candidate source) | no |
| L350 `gen_reachable` as a ranking feature | 28-11, A:5054-5058 | is the PubChem candidate reachable from NP parents? (biosynthetic plausibility) | covers 14–15% of the pool but 64–68% of truths; LambdaRank +0.069 / +0.093 vs LR-without, +0.031 / +0.047 vs RAW (FRESHDEV / NP-DEV); linear −0.012; BLIND +0.0068 (A:5086-5092); "kept" | no; never integrated, R3 used unchanged feature recipes (A:5227-5236) | NEVER TESTED (production / LB) | yes, but only as a linear residual on fixed V26e pools; the learned-ranker route failed (A:5396-5402, V31D) |
| M8 spectral-neighbour analogue support (SNAS) | 28-11, A:4678 | structural support from the query's top-k spectral neighbours in train | reachability 48% (A:4782-4787); v2 FRESHDEV +0.036 (lo90 +0.014), NP-DEV +0.018 (lo90 −0.005) (A:4853-4857); blind +0.070 (lo90 +0.061); fixed linear −0.018, learned linear +0.009 (A:5072-5075) | no | NEVER TESTED (production / LB) | yes (Top-6 #5) |
| X1 ENV180-NT layer (22-11) | 22-11, A:1846-1853 | enveda-180 structures absent from train | deprioritised before any measurement (A:1938-1946) | no | NEVER TESTED | no: the organisers say enveda-180 is a different chemical space (A:1940-1946) |
| Public 47.7M virtual-NP tier (VT0) | 28-11, A:4668-4669 | static virtual NPs | proxied by L350/X1: ≤ 2–4% extra coverage (A:4714) | no | REFUTED (proxy) | no |
| I7 biosynthetic neighbours in the test / I1 scaffold prior | 30-11, IDE:21-22 | transductive tricks | label-free: 0 pairs with cosine ≥ 0.5; NN-Tanimoto 0.30 vs 0.27 random | no | REFUTED (mechanism) | no |
| Adduct / measured-mass window coverage | 28-11, A:5028-5036 | truth presence in the measured-mass window | A2 replay: 81.8% vs 92.3% with the truth mass, partly an artefact of a reduced adduct map; flagged as "next lever" (A:5036) | n/a | NEVER TESTED | yes (Top-6 #4) |

### B. PubChem channel and priors

| thread | first seen | what it is | tests done | in V26e? | verdict | reopen? |
|---|---|---|---|---|---|---|
| Third-party documentation prior (V5, V5b) | 19-11, A:313-323 | public PubChem popularity prior | V5 0.284 (+0.021 vs V4), V5b 0.284 (LBC:18-19) | no | BLOCKED (zero-trust rule, A:1415-1432) | no: the own rebuild gives ≈90% of its effect (A:1600) |
| Own pop prior v1 (V8) | 21-11, A:1500 | own NCBI rebuild | popdev-own +0.022 (A:1587-1596); V8 0.294, −0.004 vs V6 (LBC:22) | superseded by v2 | UNDERPOWERED (superseded) | no |
| Own pop prior v2 (V9) | 22-11, A:1655 | improved key mapping | +0.0231 (LBC:23); V9 0.313, +0.010 vs V7 | yes (`--pop`, w_pop 0.15) | ADOPTED | no |
| P1–P3: obscurity prior / X7 without pop / LB probe w_pop = 0 | 30-11, IDE:62-69 | treat the test as obscure | premise retracted: the locks are enveda-180 class 1 (IDE:34-43; A:5554) | no | REFUTED (premise) | no |
| X7 own PubChem channel, PC150 (V12) | 22-11, A:1891 | ±10 ppm PubChem window, FP top-K | H1 DEV +0.097 vs E1, calibration gate failed (A:2321-2333); V12 0.341, +0.007 vs V10 (LBC:26) | yes | ADOPTED | no |
| PCP300: doc-aware prefilter, z(fp) + 0.3·pop → 300 (V14) | 23-11, A:2224, 2230-2240 | prior-weighted shortlist | incumbent +0.0159 (lo90 +0.0096) (A:2342); V14 0.344, +0.003 (LBC:28) | yes | ADOPTED | no |
| PCP150 (V15) | 23-11, A:2341 | same, top 150 | +0.0143; V15 0.343 (LBC:29) | no | UNDERPOWERED | no: K150 and K300 are indistinguishable (A:2458) |
| PCP350 + popw 0.60 (in V23c with FP4) | 26-11, A:2857 | larger K, heavier prior | no point estimate; V23c 0.352, −0.002 vs V23a, confounded (A:3527; LBC:37) | no | UNDERPOWERED (confounded) | see the next row |
| X7 popw ↑ (0.5–0.8) = V26h; D1 knownness v2 (synonyms, patents, Wikidata) | 29-11, A:5098, 5159-5172 | heavier or richer documentation prior in the prefilter | D1 LINP − LIN1 +0.019 (lo90 +0.004); 0.5·pop +0.028 exploratory; LINV2 − LINP +0.012 (lo90 −0.005); the cap loses nothing (A:5104-5170) | no | NEVER TESTED (V26h cancelled with V26g, A:5174-5185) | yes (Top-6 #6); it is a pool change, so an end-to-end screen comes first (A:5183) |
| H1b prefilter: Bernoulli LLR + NP-likeness (V17) | 23-11, A:2365, 2461 | NP-likeness in the PubChem shortlist | NP-DEV +0.047 without H2b (A:2461); V17 0.347, −0.002 vs V16 (LBC:31) | no ("zero H1b", NB) | UNDERPOWERED ("neither confirmed nor refuted", A:2553) | low; overlaps with `gen_reachable` |
| BIO5 M1 taxonomy kingdom mask | 24-11, ch110; A:2803 | query-profile kingdom compatibility | DEV +0.0004 (A:2829); shuffle control passes (A:2839); V22 M1-only +0.004 vs noBIO5 (A:2808-2821); w 0.28: +0.001 (LBC:35); w 0.42 changes rank 1 nowhere (A:5799-5807) | yes (w 0.28) | ADOPTED | no |
| BIO5 M2 (Rhea/Swiss-Prot) + M3 (AlphaFold/AlphaFill) | 24-11, ch111:55; A:2803 | molecule-side biology priors | only V22-BIO5 at w 0.06: 0.353 = 0.353, offline +0.0002, commit output degraded (A:5818-5821); FRESHDEV now ΔW_COMP +0.0054 [+0.0017; +0.0096] (ch127:132) | no | UNDERPOWERED | already reopened as V33a (in flight; not analysed here) |
| BIO5 M4 Rhea reaction-network edges | ch127:160; ATTR:64 | 21,334 non-hub Rhea edges as support | none ("not implemented") | no | NEVER TESTED | after V33a, only if M2/M3 carries |
| BIO5 M5 cross-scale mappings | ATTR:65 | cross-scale biology mappings | "negative control failed; removed" (ATTR:65); the source doc `MLFLOW_M1M5…` is not in this worktree, so this is unclear | no | REFUTED (per ATTR:65) | no |
| Bio-3 / BioLigand-likeness / CatNet v1 | 24-11, ch111:9-12, 84-95 | PDB-CCD/Rhea/LIPID MAPS likeness; spectrum→category classifier | expected bands only; CONFIRM-200 gate defined; "no proof of MRR gain" (ch111:3); no run found | no | NEVER TESTED (unclear) | no; subsumed by V33a and M4 |

### C. Rankers, blends and weights

| thread | first seen | what it is | tests done | in V26e? | verdict | reopen? |
|---|---|---|---|---|---|---|
| R+fp class-mixed ranker (V6/V7) | 19-11, A:348-351 | LambdaRank with fpnet features | HOLDOUT vs V4: class 2 +0.154, class 3 +0.146 (A:1455-1456); V6 0.298 (+0.035), V7 0.303 (LBC:20-21) | yes | ADOPTED | no |
| Cascade C1–C4 (class routers) | 21-11, A:816 | per-level classifiers | C0 stays; C3 class 1 +0.030 but class 2 −0.037 and class 3 −0.028 (A:937-948) | no | REFUTED (DEV reused) | no |
| Theory-weighted ranking T/D/B | 21-11, A:1142 | down-weight library features | T −0.052, D −0.0098, B −0.012 (A:1222-1236) | no | REFUTED | no |
| X2 UNIQ exact assignment | 22-11, A:1856 | Hungarian unique rank 1 | +0.0017 (ch97:36); lever lab +0.0001 (A:4771) | no | REFUTED (≈0) | no |
| X4 equal-weight kNN channels | 22-11, A:1862 | z-average of channels | −0.064, class 2 −0.117 (ch97:37; ch100:69) | no | REFUTED | no |
| X5 margin-gated rank-1 lock | 22-11, A:1867 | lock rank 1 when z1 − z2 ≥ δ | +0.0023 (ch97:38) | no | REFUTED (≈0) | no |
| Fingerprint/fragment tail reorders | 23-11, ch97:39-40 | reorder ranks 2–25 | −0.025 / −0.022 | no | REFUTED | no |
| H2a: ranker with generated/novel rows + provenance | 23-11, A:2286 | train in test proportions | novel +0.0142 but class 2 −0.0218; provenance −0.0042 (A:2348-2358) | no | REFUTED (class-2 trade) | no |
| H2b ensemble (V16) | 24-11, A:2456 | ranker ensemble | DEV +0.041 (LBC:30); V16 0.349, +0.005 | superseded by H2e | ADOPTED | no |
| H2e_ens_spec (rk-leak fix) | 24-11, A:2400, 2439 | H2b recipe without the leak | +0.0024 / +0.0033 vs H2b (A:2441-2446); V22-noBIO5 0.349 = V16 (A:2815) | yes | ADOPTED (LB-neutral) | no |
| E5_specR4 blend (H2e + R4 extratrees) | 25-11, A:2836-2840 | five-term blend | DEV −0.0001 / +0.0015; FRESHDEV +0.0018 with class 2 −0.0103; HOLDOUT +0.0013 (A:3505-3516); V23b 0.359, +0.005; on V24 0.000 (A:3841) | yes | ADOPTED (LB ≈ 1 molecule) | no |
| SetRank-GPU (Gemini) | 26-11, A:3460 | set-wise ranker | HOLDOUT +0.0236 (lo90 +0.0137), class 2 −0.020; the planned FRESHDEV read (A:3470) was not found | no | NEVER TESTED (fresh / LB) | low: the class-2 pattern is the one that lost on the LB |
| H2h experts on production-faithful TRAIN | 26-11, A:3427 | E_bal/E_spec retrained | HOLDOUT +0.0140 (class 2 −0.015), FRESHDEV +0.0026 (A:3531-3566); V24e − V24b +0.004 (A:3842); "V26a + H2h" proposed (A:4087) and never built | no | UNDERPOWERED | low; superseded by R3 |
| H2e/H2h class-gated router | 26-11, A:3544 | label-free routing | FRESHDEV −0.0061 [−0.0108; −0.0019] (A:3553-3565) | no | REFUTED | no |
| R3 A1: four experts retrained on 3× panels, PROD frozen | 29-11, A:5227 | "H2h at scale" | FRESHDEV +0.006 (lo90 −0.0003, class 2 −0.005), R3EVAL +0.014 (lo90 +0.009) (A:5630-5637) | no | UNDERPOWERED (gate missed on lo90; never on the LB) | low |
| R3 A2: PROD + four experts retrained (V27g / V31D) | 30-11, A:5639-5650 | full ranker retrain | FRESHDEV +0.034 / R3EVAL +0.046; with N2 +0.0273 / +0.0322 (A:5664); V31D 0.325, −0.056, 20 rank-1 changes (OB; LBC:54); V27g withdrawn (A:5707-5712) | no | REFUTED | no |
| N2: E5 weight refit + M1 0.42 (V27f) | 30-11, IDE:45; A:5560 | cross-fitted E5 weights | FRESHDEV +0.012 [+0.006; +0.018], class 2 −0.022; R3EVAL +0.021 (A:5599-5605); V27f 0.371, −0.010, 9 rank-1 changes (LBC:53; OB); the loss comes from the E5 weights (A:5807) | no | UNDERPOWERED ⚠ (\|ΔLB\| 0.010; the post-hoc class-2 rule predicts the loss) | no; V32c covers it |
| V32 probes (a: M1 0.42; b: N2 rankers; c: class-2 fit) | 01-12, A:5734 | decomposition probes | V32a/b withdrawn: 0 rank-1 changes, bounds 0.0044 / 0.0077 (A:5793-5807); V32c changes 30 rank-1 positions and awaits a GO (A:5808) | no | NEVER TESTED (V32c in flight; V32a/b withdrawn) | V32c is already built |
| V31 spectral router + refit A–D | 30-11, ATTR:94 | route per spectrum type | development gate not met (ATTR:94); RESULTAAT.md is absent from the worktree | no | REFUTED (offline) | no |
| C2: class-2-protecting pairwise residual on V26e | 30-11, ATTR:120-126 | train-time class-2 guard | none | no | NEVER TESTED | possible, behind CAS9 C1 |
| Leader-safe RRF fusion of own lines | 28-11, VP:84; A:4380 (+0.004 publicly) | asymmetric RRF | none found | no | NEVER TESTED | low |
| V26e ablation matrix (TF/MLP/CSI/pop/M1/expansion/PubChem/each E5 term) | 26-11, A:2881 (V23a-noPC probe built, never submitted); ATTR:170-187 | attribution | none | – | NEVER TESTED | useful for attribution, not for score |

### D. Spectrum models, isomer scoring, instruments and data

| thread | first seen | what it is | tests done | in V26e? | verdict | reopen? |
|---|---|---|---|---|---|---|
| FP4 (prod + v5 FPNet ensemble) | 26-11, A:2857 | fingerprint ensemble | isomer +0.012 (VW:16); only inside V23c and V24, both confounded (LBC:37-38) | no (superseded by v6/v7, isomer 0.735 vs 0.647, VW:16-18) | UNDERPOWERED (superseded) | no |
| A3: log1p(n_peaks)-weighted spectrum averaging (Gemini) | 26-11, A:3108 | multi-spectrum pooling | isomer +0.008, CI95 [+0.003, +0.013] (docs/V24_THEORIE_038_2026-11-26.md:29); on the LB only bundled (V24, V25c) | yes: NB driver weights FPNet spectra by `np.log1p(max(n_peaks,1))`; came in via V25c (A:4082) | ADOPTED (bundled, never isolated) | no |
| FPNet v6 TF/MLP mean (V25c) | 27-11, A:3920-3928 | new fingerprint model | FRESHDEV +0.0102 (LBC:42); V25c 0.371, +0.012 vs V23b (bundled) | the TF/MLP mean, yes (v6 → v7) | ADOPTED | no |
| N128 in the fp_mlp mix (V25d) | 27-11, A:3920 | 128-neighbour head | forced-OOV −0.0025; V25d − V25c −0.006; `ingest_lib` slot untrained on the test (A:4080-4081) | no | REFUTED (weak; offline, LB and mechanism agree) | no |
| CSI log-odds blend 0.5 (V26a) | 27-11, A:3844-3849 | Bayesian fingerprint score | FRESHDEV +0.0052; V26a 0.377, +0.006 (LBC:43) | yes | ADOPTED | no |
| FPNet v7 (V26e) | 27-11, A:3891, 4010-4069 | longer TF training | FRESHDEV +0.0065 (lo90 +0.0013); V26e 0.381, +0.004, 24 rank-1 changes vs V26a (OB) | yes | ADOPTED | no |
| S2a1 TriBlend (V26c) | 28-11, A:4088, 4115 | three-way fingerprint blend | FRESHDEV +0.008 (A:4126); V26c 0.377 = V26a (28 rank-1 changes); −0.004 vs V26e (7 changes) (LBC:44; OB) | no | UNDERPOWERED | low |
| FPNet v8 (V26d) | 28-11, A:4070 | 24 TF rounds | FRESHDEV −0.0013 (VW:35); ENS v7+v8 n.s., deleted (A:5096); V26d 0.370, −0.007 vs V26c (LBC:51) | no | REFUTED (weak; offline and LB agree; overfit on the selection cohort, VW:19) | no |
| v7ext: FPNet + clean MassBank / + GNPS MULTIPLEX (lever "H2") | 28-11, A:4864-4905 | more public training spectra | mb isomer −0.003, all −0.013 (lo90 −0.017); all four FRESHDEV reads negative (A:4888-4900); ENS v7+v7ext-mb NP-DEV +0.013 (lo90 +0.005), FRESHDEV +0.005 n.s. (A:5087) | no | REFUTED (as training data); the ensemble partner is NEVER TESTED | low (≈ +0.0003 LB by the chain, A:4866) |
| Path 8: public FPNet recipe retrained fold-safe | 26-11, A:3626 | own retrain of the public recipe | paused for credentials; no result (A:3651, 3672, 3704) | no | NEVER TESTED | no; own v6/v7 supersede it in practice (unclear) |
| V21-FS-MLP | 24-11, A:2588 | fold-safe MLP build | no `source_policy` line, so ineligible (A:2910-2914) | no | BLOCKED (zero-trust gate) | no |
| DreaMS: Proof 1 / DreaMS-B b1 / b1x | 26–28-11, A:4198-4205 | SSL spectrum model (GeMS-pretrained) | Proof 1 0.43 vs 0.67 (A:4204); b1 blind −0.270, ensemble −0.056 (A:4498-4510); b1x +0.012 over b1, still −0.258 vs v7 (A:4519-4532) | no (deleted, A:5060) | REFUTED | no |
| Pad57 TriModal top-25 re-ranker (V26f) | 28-11, A:4620; VP:31 | BiEnc + JEPA + ForwardMS2 | BLIND isomer +0.093 (A:4921); spectral control passes (A:5317-5322); V26f 0.367, −0.014, 9 rank-1 changes (LBC:49; OB) | no | REFUTED ⚠ (−0.014, 9 rank-1 changes ≈ 2–3 public molecules; the only positive panel is BLIND, which is not LB-predictive, LBC:9) | no in this form |
| A2: Pad57 fusion in the X7 prefilter (V26g) | 28-11, A:4744 | Pad57 in the PubChem shortlist | prefilter MRR +0.045 / +0.047 (lo90 +0.030) (A:4828, 5028-5030); V26g 0.372, −0.009, 7 rank-1 changes (LBC:47; OB) | no | UNDERPOWERED ⚠ (\|ΔLB\| 0.009 ≈ 1 molecule; no end-to-end offline read, only prefilter-level, A:5181-5183) | only via the E2E retrain below |
| A2b (Pad57 BiEnc fine-tune) / Pad57-T | 28-11, A:4906, 4913 | Pad57 variants | A2b fusion −0.011 (lo90 −0.024) (A:4995-5004); Pad57-T Δ0 (A:5083) | no | REFUTED | no |
| E2E source-aware ranker retrain on the new X7 pools | 29-11, E2E:1-27 | rankers that know the candidate source | not run; R3 used the fixed V26e pools, and X7/Pad57 pools were "phase 2" (A:5235) | no | NEVER TESTED | low (expensive; the R3/V31D retrain lost) |
| FPNet-LW v1/v2 + V29 order transplant | 29-11, A:5297-5313 | listwise contrastive fine-tune | v1 NP gain is all prior (swapped share ≈1); v2 FRESHDEV +0.003, NP-DEV −0.004, BLIND +0.109 (A:5364-5389); V29 0.372, −0.009, **37** rank-1 changes, regime F as pre-registered (A:5503-5526; OB) | no | REFUTED (basis: offline NP sets ≈0 (+0.003 / −0.004) agree with the LB on a well-powered change; the LB delta alone would not refute it) | no |
| CAS9 own ranking model (planned as "M9") | 28-11, A:4972 | spectrum↔structure dual tower | 30M ep8: blind TriModal +0.0125 (lo90 +0.009), novel scaffold +0.0165 (A:5283-5289); spectral control passes (A:5317-5322); pools: #1b met with a caveat, transfer not met, #1c not met, **#1d z(RAW)+z(CAS9): FRESHDEV +0.020 / NP-DEV +0.020 (lo90 +0.002)** (A:5330-5418); the V28 test is invalid because of the CPU MHA fast path (A:5536-5547) | no | NEVER TESTED (validly, on the production path / LB) | yes (Top-6 #1); C1 is in progress (A:5725-5732) |
| CAS9 size scaling (100M / 300M / 1B) | 29-11, A:5186-5200 | bigger models | 100M ep3 +0.0035; 300M stopped (A:5200); 100M ep6 diverged (A:5290); the stable-lr recipe (ROAD:48) was never run | no | UNDERPOWERED (unstable training) | no before the freeze (METH:81) |
| CAS9 EMA/soup, timsTOF last-2-block adaptation, GNN tower, simulated spectra | 29-11, METH:68-70; ROAD:47-54 | robustness and instrument adaptation | none | no | NEVER TESTED | after C1 |
| S8B LLM (Qwen3-8B LoRA, spectrum → SMILES) | 28-11, A:4342 | generative LLM | hit@25 0/300; 0.5% mass-consistent (A:4577-4592) | no | REFUTED | no |
| T1 forward model (T1-v2 / T1-v3 / T1-cc) | 23-11, A:2155, 2636, 2666 | own fragmentation scorer | T1-cc pair accuracy 0.821 vs FPNet 0.793 (A:2709-2715); T1-v3 swap consistency 0.622 < 0.65, the cc variant would pass (A:3013-3027); HOLDOUT +0.0008, coverage 183/668 truths (A:3444-3458); the cc eval-only confirmation never ran (A:3035-3040) | no | UNDERPOWERED (coverage-limited) | low |
| M6 3D geometry / MMFF | 28-11, A:4612 | conformer energetics | v1 −0.0038; v2 refuted model-free (A:4629-4643, 4794-4817) | no | REFUTED | no |
| ICEBERG/GLACIER same-formula re-rank (V27b) | 19-11, A:324 (lever 4); 28-11, A:4441 | NIST-free MassSpecGym forward simulation | weights verified identical (A:4469-4481); no offline or LB number exists (ch120:255); ATTR:160 mentions "an earlier overlay label with zero successfully scored candidates" without naming V27b, so whether V27b's compat run failed is unclear; +0.010 then +0.006 on the public line (A:4378); used by 71/80 public notebooks (A:4667) | no | NEVER TESTED | yes (Top-6 #2) |
| V30 fragment motifs / site localisation | 30-11, ATTR:94 | isomer-specific fragment evidence | A −0.0158, B −0.0007, A+B −0.0082 on FRESHDEV (ATTR:94); ch124 is not in the worktree | no | REFUTED (A, A+B) | no |
| QEC-1 (series test T1) | 21-11, A:1476 | majority decoding over repeat spectra | clean −0.0061 (A:1476-1490) | no | REFUTED | no |
| E1 noise correction (not T9-E1) | 21-11, A:1039, 1434 | peak purification | E1a +0.0008 / −0.0047, E1b +0.0022 / −0.0038 (A:1434-1444) | no | REFUTED (offline, non-timsTOF) | see NOISE-1 |
| NOISE-1 / TIMSDEV / C5 instrument-noise adapter | 30-11, IDE:28-32, 70-73; ATTR:144-150 | timsTOF noise handling | diagnostic only: 92.6% of test peaks lie below 1% of the base peak, against 63% in GNPS (IDE:30) | no | NEVER TESTED | possible, but no in-domain dev set exists |
| T3 experts per energy / C3 multi-spectrum agreement | 21-11, A:1396-1413; ATTR:128-134 | gate or aggregate across the ≈3 spectra per molecule | T3 implemented in `fpnet_train.py`, no result recorded (unclear); C3 is a design only | only the log1p pooling | NEVER TESTED | yes (Top-6 #3) |
| MASS + APRIOR + NPX lever bundle (V26i) / timsTOF-DEV | 28-11, A:4722 | instrument mass-error and adduct priors, NP-likeness | lever lab +0.0033 (E5-score base), +0.0005 (rank base) (A:5223); V26i 0.381, 0 rank-1 changes by design, ranks 2–25 only (ATTR:88; OB); the timsTOF-DEV was never built (A:4759-4760) | no | UNDERPOWERED (could not move rank 1) | low |
| Test-network re-rank (V27c / V27e) | 28-11, A:4482 | support from other test spectra | V27c −0.001 vs V26a; V27e −0.003 vs V26e; both 0 rank-1 changes (OB); only 3.4% of edges join analogs (A:5582; IDE:44) | no | REFUTED (mechanism) | no |
| External-library rank-1 overlay (V27a) | 28-11, A:4409 | MassBank/GNPS overlay | changed 0 lists; the sources are CC BY-NC-SA (ch120:17-29) | no | BLOCKED (licence, A:4558) | no |
| Clean primary MassBank/GNPS class-1 library (D3) | 28-11, VP:33, 102 | own clean extlib | the generator was never built | no | NEVER TESTED | low ceiling: MassBank is 95.4% in train already (A:2486-2487) |
| M3 library holes (H3 gate) | 24-11, A:2469 | public identities missing from train | Q1 = 0, Q2 = 0.006 (A:2483-2492); GNPS unmeasured (HTTP 403) | no | REFUTED (on the measured part) | no |
| MSnLib novelty (dataset X2, 28-11) | 28-11, A:4673 | new identities for training | no result found | no | NEVER TESTED (unclear) | low |
| ISDB in-silico NP spectra (dataset X4, 28-11) | 28-11, A:4675 | CFM-ID 4 spectra | research-only until the NIST lineage is confirmed (ROAD:42; ATTR:158) | no | BLOCKED | no |
| GeMS A10 pretraining | 28-11, A:4951-4971 | SSL spectrum tower | conditional GO; deprioritised (METH:79-80; ROAD:52) | no | NEVER TESTED | no: DreaMS-on-GeMS was weak |
| MULTIPLEX as labels | 28-11, A:4660; ROAD:43 | synthetic combinatorial library | v7ext-all −0.013 (A:4880-4886); the unambiguous-subset ablation was never run | no | REFUTED (as labels) | no |
| Fusion with the public 0.496 engine (helios496) / 0.511 fork | 21-11, A:593; 28-11, A:4695 | two-engine RRF with a public notebook | the commit test passed (A:689-700); withdrawn (A:1415-1432); the 0.511 stack is not admissible (A:4695-4700) | no | BLOCKED (no-fork / zero-trust) | no |
| Formula annotation (SIRIUS-like) | 30-11, IDE:23 | formula filter | 98% of wrong winners already share the formula | no | REFUTED (mechanism) | no |
| V26K lock-gate (V26f lists on the 103 non-locked molecules) | 30-11, A:5527 | diagnostic | format error on the hidden rerun; no score (A:5676) | no | NEVER TESTED | no (Pad57 is closed) |
| Runtime: F1a cache line / S1 pushdown / G1 GPU | 27–30-11, A:3790-3884; IDE:9-15 | speed | F1a is byte-identical and 40% faster (IDE:12-14); GPU adds no score (A:3694) | F1a in V27f/V32/V33 builds; not in V26e | ADOPTED (runtime) | no |

**Umbrella: isomer handling.** Not a separate row; see these rows:
- R1/T4 (≈0);
- T1 forward model (UNDERPOWERED);
- ICEBERG/GLACIER (NEVER TESTED);
- Pad57 V26f/V26g;
- CAS9 (NEVER TESTED validly);
- V30 motifs (REFUTED);
- formula annotation (98% of wrong winners share the formula);
- C2 (NEVER TESTED).

Enantiomers are out of scope by physics and by the metric, which uses InChIKey14 (A:5011).

**Umbrella: instrument-aware ideas.** Not a separate row; see these rows:
- MASS/APRIOR (V26i, UNDERPOWERED by design);
- NOISE-1/TIMSDEV/C5 (NEVER TESTED);
- DreaMS-B Bruker adaptation (REFUTED);
- CAS9 timsTOF adaptation (NEVER TESTED);
- E1 noise correction (REFUTED, non-timsTOF panels).

No dev set matches the test on both instrument and chemistry (A:5464).

## Counts per verdict (98 rows)

| verdict | n | notes |
|---|---|---|
| ADOPTED | 15 | |
| REFUTED | 36 | 1 borderline ⚠ (V26f); 4 weak or source not in the worktree (N128, v8, M5, V30) |
| UNDERPOWERED | 19 | 3 borderline ⚠ (V24 megastack, V26g, N2/V27f) |
| NEVER TESTED | 23 | includes V32c, which is in flight |
| BLOCKED | 5 | |

Where a row carries two labels, the first is counted.

## Top reopen candidates

Ranked by (expected effect on rank-1 decisions among the 103 unlocked molecules, IDE:43) × (cost of one clean isolated test on the V26e base). V33a is excluded as instructed.

### Standing check for every candidate

Before any slot:
1. Compute the output bound against every scored output (A:5809).
2. Read the result with the pre-registered class-2 rule R_c2 (A:5757-5760). FRESHDEV and R3 totals are non-predictive (LBC:5-11).

### The six candidates

1. **CAS9 as z(v7) + z(CAS9) on fixed V26e pools (C1).**
   - **Why.** It is the only signal with a spectral-control-verified NP gain: +0.020 on both FRESHDEV and NP-DEV (A:5404-5418). It acts within same-mass windows, where rank 1 is decided. The LB test (V28) was invalid (A:5536-5547).
   - **Status.** In progress (Codex): the C1 data are complete, 72/72 files (A:5732).
   - **Next test.** Codex's production-faithful replay first, with no duplicate work and with the MHA fast path off. Then count the rank-1 changes against V26e and, if the bound exceeds 0.005, a labelled LB probe.
2. **ICEBERG/GLACIER same-formula re-rank (V27b).**
   - **Why.** No offline or LB number exists (ch120:255). An overlay label with zero scored candidates is mentioned, but V27b is not named (ATTR:160). The weights are verified NIST-free (A:4469-4481), and it is the largest public-line step (+0.010 / +0.006, A:4378). It targets exactly the same-formula rank-1 errors: 98% of wrong winners share the formula (IDE:23).
   - **Next test.** Run `experiments/v27_extlib_20261128/build_v27b.py` as a 40-molecule smoke and require ≥ 90% of same-formula groups to be scored, fixing the path if needed. Then a paired read on fixed V26e pools with class 2 reported, then the output bound.
3. **Multi-spectrum consistency (T3 / C3).**
   - **Why.** The test has ≈3 spectra per molecule (1,213 / 400; A:4202). Only log1p pooling is in production. T3 never reported a result (A:1396-1413), and C3 is costed at about 1 day on fixed pools (ATTR:134).
   - **Next test.** Weighted median / min-support aggregation against the current mean on fixed V26e pools, reported by number of independent spectra. Use the swapped-second-spectrum control.
4. **Adduct / measured-mass window coverage.**
   - **Why.** A missing truth scores 0. The A2 replay found 81.8% presence with measured mass against 92.3% with the truth mass. This is partly an artefact of a reduced adduct map, and it was never followed up (A:5028-5036).
   - **Next test.** Re-measure truth presence on FRESHDEV and NP-DEV with the production driver's `neutral_mass` / adduct set. Act only if the gap is above 2 points. A label-free count on the downloadable test needs an explicit owner decision (AGENTS.md rule, IDE:60).
5. **M8 SNAS as a single learned weight on fixed V26e pools.**
   - **Why.** The offline effects are large (FRESHDEV +0.036, blind +0.070), but only through LambdaRank (A:4853-5075). LambdaRank-based integration lost on the LB (V31D), whereas the CAS9 single-weight form passed (A:5404).
   - **Next test.** z(V26e score) + w·z(SNAS), with w chosen on BLIND and applied unchanged to FRESHDEV/NP-DEV, with the swapped-spectrum control. The same design can carry L350 `gen_reachable`.
6. **X7 prefilter popw 0.3 → 0.5 (V26h).**
   - **Why.** It is a single knob: window-level LINP +0.019 (lo90 +0.004) (A:5138-5170). It was cancelled only because V26g failed (A:5174-5185).
   - **Next test.** An end-to-end FRESHDEV screen through the frozen E5 (pool change, A:5183), then the output bound. Expected transfer is low (t≈0.15 for pool changes, A:4516).

### Not in the top six

- **V32c** (30 rank-1 changes) is already built and waiting for a GO (A:5808).
- **BIO5 M4** waits on V33a.
- **H2h/R3 A1 and SetRank** trade class 2 for class 3. That pattern is the one that lost on the LB (LBC:11; ch127:72).
