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
