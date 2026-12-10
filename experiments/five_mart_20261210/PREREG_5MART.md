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
