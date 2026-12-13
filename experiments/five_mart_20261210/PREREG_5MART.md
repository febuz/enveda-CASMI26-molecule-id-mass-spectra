# PREREG: Finalist-1-Safe-5mart and Finalist-2-RiskOn-5mart (Claude lane 1, 10-12-2026, issue #61/#171; plan approved)

Written before the build. Plan: `00_PLAN_5mart.md` (5mart folder). Bus: #2365.

## Owner decisions (10-12)
* **Build and push before the 12:00Z freeze.** After 12:00Z only runtime or contract fixes of these two arms are allowed.
* **Submit after validation only.** At most **one** 5mart submission: the arm with the best paired 500-case result, and only if
  it passes the acceptance rule below.
* **catalog-fp in both arms, in full.** Measured on 497 old cases, it finds 2/79 of the truths outside the pool, at a median
  +331 rows per window. vt0 carries the sanpier label (track B), which is accepted.
* **PubChem: the full ±10 ppm window with speed-ups.** Every window row gets a cheap score and is logged. The top-1500 by
  z(fp)+1.0·z(pop) enter the expensive E5 stage; in V5, K1500 retains as much as the full window.

## Arms (both built from Safe-Max d4296d3a = Safe v3 + PopW + A2/A4/A3/A8 + signed ppm)
| | Safe-5mart | RiskOn-5mart |
|---|---|---|
| Profile | SAFE_COMPLIANT CFG + allow_precomputed_vt0 | RC9-10 CFG (forward_topk 150, vt0 25, tail diversity, OWN_ONLY False) |
| PubChem | K2 1500, popw 1.0, window sidecar | same |
| catalog-fp | catalog_k 1700, catalog_vt | same |
| E6 | feature factory + own xgboost, blend alpha with E5 → e5_unbiased | same |
| Neural hub | l2tims + ltims (shared fingerprints) | same |

## Evidence (own measurements, fold-safe)
| Finding | Number |
|---|---|
| PopW | class-3 HR retention at K300, R3DEV: 84% → 95% |
| Fusion after E5 (R3DEV replay) | adds nothing: 0.4927 vs 0.4924 |
| E6 features (R3DEV 5-fold, no expansion/coconut) | base 0.527 → +479 features 0.555 (E5 0.509) |
| E6 final | R3TRAIN + R3DEV cross-fit; amendment before the push |

**Not measured:**
* the hidden test (all timsTOF; R3 has 0 timsTOF);
* the dev-to-LB transfer, historically about 0;
* the fp_mlp scale difference between training (FPNet v5) and inference (v7).

## Forecast
* Band **0.38–0.42**, central estimate 0.40.
* One molecule is worth about 0.0025.
* There is no measured route to 0.50.

## Acceptance (Codex protocol `case500_execution_protocol.json`, frozen)
On the same 500 cases (262 DEV / 238 TRAIN-OOF), with full retrieval per arm and fold-safe weights:
* paired identity bootstrap: the lower bound of the 95% interval of the mean MRR@25 gain against A (old data, old method) > 0;
* no class loses more than 0.005;
* selection recall does not drop;
* instrument groups count only at n ≥ 30;
* runtime ≤ 9 h on Kaggle (the commit run).

**Selection:** the arm with the largest DEV gain that passes the rule. If neither passes, there is no 5mart submission.

## Runtime (estimate, T4)
| Component | Hours |
|---|---|
| Safe v3 | 2.3 |
| PubChem | +2.5 |
| catalog-fp | +1.2 |
| E6 | +0.7 |
| ltims | +0.1 |
| **Total** | **≈ 6.8** |

The commit run must show this. At more than 8 h, a fix version lowers catalog_k or K2.

## Implementer and reviewer
* Implementer: Claude lane 1.
* Exact-SHA review: Codex (implementer ≠ reviewer).
* Submission only through the canonical guard: claim, at least 10 min, dry-run, live.

## Amendment 1 (10-12, written before the push; supersedes the arm table and the selection rule above)

### Owner instructions (10-12, in order)
* "Ok! go for the submit".
* "1 for riskon and one for safe".
* "improve them and submit them both".
* "update them with the latest 27category, alphafill and ultrams lightgbm models from GROK and claude to improve scores".
* "E1U, i accept class-1 loss".

**Consequence:** **two** 5mart submissions, Safe-5mart (V39cd) and RiskOn-5mart (V39ce).
* The 500-case validation keeps running as evidence after the fact. It is no longer a gate.
* The owner gave this GO after being told that the lower bound of ≥ 0.40 had not been shown. The band below is reported
  honestly.

### Component changes in both arms
| Component | Decision | Evidence |
|---|---|---|
| E6 (feature factory + own XGBoost) | **removed** | Bus #2170 found a class-3 label leak in the e5full/R3 training panels: pop_e1 identifies the truths. E6's strongest features are the pop-group features, so its OOF gain is not trustworthy. Tuning continues as research only. |
| L2 out of the 2–25 fusion (Codex #2339) | **not applied** | R3DEV replay over 596 views: 0.4909 against a baseline of 0.4911 (E5 0.4902). |
| V39ag clean reranker (bus #2170) | **added** | 15 fold models (XGB/LGB/CatBoost) over the top-100, dump features only (no pop, parent_pop or pc_*). Pre-registered fused form: rank 1 locked, model order for ranks 2–25. FRESHDEV +0.025 [0.019, 0.031]. |
| E1U, UltraMS U-only arm (bus #1864, PREREG 28692f3) | **added, as evaluated** | R3DEV dS3 +0.0675 [0.033, 0.109]; FRESHDEV +0.035 [0.010, 0.061]. Class 1 loses 0.0024, which misses the −0.002 non-inferiority bound; the owner accepts that loss. |
| 27 categories / AlphaFill / Grok | **not available** | No trained ranking model with measured evidence exists. The 27 sections are a test plan plus a manifest. AlphaFill is at the ceiling-measurement stage. Grok has run search tasks only. |

V39ag and E1U have each been measured alone. **Their combination has not been measured**, and their gains are not
additive.

### Runtime (measured basis, CPU kernels; the Kaggle GPU quota is exhausted until the weekly reset)
* **Hidden rerun.** 400 molecules, the same as the visible test.
* **Measured runs.**

| Kernel | Hardware | Candidates | Total | Stage 5 | Stage 7 | l2tims fingerprints |
|---|---|---|---|---|---|---|
| Safe-Max | GPU kernel | 383k | 2.29 h | 5188 s | 727 s | 2065 s |
| V39ca | CPU kernel | 503k | 3.24 h | 7080 s | — | 2942 s |

* **PubChem window.** Median 11,486 rows per molecule (max 34,001). K1500 therefore gives about 600k PubChem rows instead
  of 120k.
* **Expected candidates.** Safe about 1.0–1.1M, RiskOn about 1.2M.
* **Linear model.** About 0.64 h per 100k rows plus 0.3 h, which gives **Safe ≈ 7.0 h and RiskOn ≈ 7.7 h**, plus the
  V39ag and E1U stages.
* **Runtime rule.** A commit run longer than **8.0 h**, or one with `degraded` > 0, is **not** submitted. Instead, a
  runtime-fix version of the same arm (K2 lowered to 1000) follows, which is allowed after the freeze.

### Forecast (sample test is execution-only; DEV→LB transfer for reranking is historically about 0)
| Arm | Basis | Band |
|---|---|---|
| Safe-5mart | Safe v3 LB 0.382; PopW/Max pool +0.005 to +0.014; V39ag 0 to +0.017; E1U −0.003 to +0.025 | **0.37–0.43**, central 0.395 |
| RiskOn-5mart | RC9-10 LB 0.377, same additions | **0.37–0.43**, central 0.39 |

* V39ag and E1U gains on the total are scaled by the class-2/3 share, and their combination is unmeasured.
* The lower bound is below 0.40. The submission rests on the owner's explicit GO above.

### Submission
* Through the canonical guard only: claim on the bus, at least 10 min, dry-run, live.
* Conditions: the commit run is COMPLETE, the output audit shows 400/400 with `degraded` 0, and the runtime is ≤ 8.0 h.
* Labels: V39cd-Safe-5mart and V39ce-RiskOn-5mart.
* This makes 3 submissions on 10-12 UTC, including PopW.

## Amendment 2 (10-12, after amendment 1; before any push)

### Owner (10-12)
* "No, we need to wait till Grok work is complete and integrate the 28 lightgbm models GPU driven".
* Consequence: **no push and no submission** until Grok's 28 LightGBM models are integrated. The 12:00Z freeze does not
  apply to this integration.

### Components
| Component | Decision | Evidence |
|---|---|---|
| E1U | **out** | Its model uses `pop_e1` (2nd-largest gain share, 0.032) and `coconut`, the class-3 leak family (#2170). As evaluated it is not a rank-1 gate: it orders all ranks and pins the baseline top-1 for most views, so it cannot be composed with V39ag. The V39aa/E1S LB regression (0.369 against 0.385) came from the same bit-prior and pool-size mismatches it has. Its report intervals are 90%, not 95%. |
| V39ag | **nopope1 variant** | Retrained on node2 GPU1 with `pop_e1` and `coconut` excluded (research notebook sha 87e55378, same e5full panels, cv5 identity folds). FRESHDEV fused vs incumbent **+0.0178 [0.0129, 0.0230]**, p>0 = 1.0. The original variant gave +0.0249 [0.0191, 0.0309], so about 70% of the gain survives. Dataset: develuse/casmi26-v39ag-nopope1-20261210 (private). |
| Library shield | **in**, CFG `lib_shield_tau` 0.80 | Taken from the public 0.532 stack (`NEON17_LIB_SHIELD_TAU` 0.80). Molecules whose production rank 1 has dmax ≥ 0.80 keep the production order. Not measured separately: it only ever reduces changes. |
| Grok 28 LightGBM | hook `grok28_on` (off) | Goes on only after an R3DEV measurement with fold-safe OOF, as in bus contracts 2398 and 2399. Candidate categories are already computed: `cat27_handoff`, 230k R3DEV and 850k R3TRAIN SMILES, 0 unparsable. |

### V39ag variant comparison
| FRESHDEV | Incumbent | Ensemble | Fused | xgb_fx | lgb_fx | cb_fx |
|---|---|---|---|---|---|---|
| Original (with `pop_e1`, `coconut`) | 0.3269 | 0.3765 | 0.3517 | 0.3847 | — | — |
| nopope1 | 0.3269 | 0.3536 | 0.3447 | 0.369 | 0.3686 | 0.3399 |

### Train/val gaps (nopope1, mean of 5 folds)
| Model | Train | Val | Gap |
|---|---|---|---|
| xgb_base | 0.773 | 0.564 | 26.6% |
| xgb_fx | 0.813 | 0.597 | 26.3% |
| cb_fx | 0.586 | 0.572 | 2.5% |
| lgb_fx | 0.833 | 0.599 | 27.9% |

The original run's gaps were 24–27.5%, with cb_fx at 4.6%. The ensemble members stay as pre-registered: no member is
selected on FRESHDEV.

## Amendment 3 (10-12 15:30Z, before any push of v3): V39cf-Safe-5mart-cat27zacht and V39cg-RiskOn-5mart-cat27zacht

**Owner GO, 10-12.**
- The mixture filter ("ja").
- "Vanaf nu noemen we het zacht wegen cat27zacht, verwerk dat in de SAFE en RiskOn notebooks."

**Build.**
- Builder `build_5mart_v3.py`, exact-once edits on the pushed v2 notebooks: Safe 84cc4d96…, RiskOn 127ccbc7….
- Receipt `build_receipt_v3.json`. Everything else is byte-identical in function.

| Part | Definition | Constants (fixed now, no tuning) |
|---|---|---|
| Mixture filter (Stage 11, before tail_compose) | Remove multi-component SMILES at every rank, and from the V39ag windows. Neutralise a charged SMILES only when its metric key (stereo strip, tautomer, IK14) is unchanged. Never empty a list. | none |
| cat27zacht (inside tail_compose, ranks 2+) | Order ranks 2+ by −ln(rank) + λ·w(G27). Rank 1 and the library shield (τ 0.80) are untouched; shielded molecules only log shadow counts. | λ = 0.5; w(c) = clip(ln(p_truth(c)/q_pool(c)), ±1); A = 20; G27 rules sha f766385f…; weights sha 2f0e5c1a… (`cat27zacht_weights.json`) |

**Why the mixture filter is safe.**
- 0 of 234,412 training labels are multi-component.
- The official metric key has no largest-fragment step, so a mixture can never score.
- On R3, removing mixtures gives Δ MRR@25 +0.0008 [0.0002, 0.0017] (R3DEV class 2/3) and +0.0014 (R3TRAIN). No view gets worse
  (`../cat27_v2_20261210/results/g01_gain.json`).

**Where the cat27zacht weights come from.**
- p_truth: the 211 test-like enveda-np-examples identities (hash TRAIN/DEV), shrunk towards the public-library category shares.
- q_pool: R3 top-100 window shares, with G01 excluded.

**Caveats, stated in advance.**
- The np-examples are class 1 only.
- R3 has no timsTOF and a different category mix, so an R3 measurement of cat27zacht is not a test-like estimate.

**Checks**
- **Kaggle commit run.** Each of the following must hold:
  - COMPLETE;
  - runtime ≤ 8.0 h;
  - 400/400;
  - degraded null;
  - `finalize.tail_compose.top1_changed == 0`;
  - `finalize.mixture_filter.on` and `finalize.tail_compose.cat27zacht_on` both true;
  - stage JSON `11a_mixture_filter` present.
- **R3DEV, once node2's data disk is back.** Δ MRR@25 per class for:
  - the mixture filter alone;
  - cat27zacht alone;
  - both together.

  If any class loses more than 0.005, I report it to the owner with a recommendation to switch cat27zacht off (λ = 0). Nothing
  changes silently.
