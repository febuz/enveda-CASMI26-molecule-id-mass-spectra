# Offline score model: forecasts versus Kaggle results

**Snapshot:** 22 November 2026 (Europe/Amsterdam)
**Purpose:** Track whether the class-panel model predicts the public leaderboard, using fixed rules rather than tuning against each result.
**Status:** V9 scored 0.313 public MRR@25. Submission 58699932 ran version 2 of develuse/casmi26-own-rfp-pop.

## Theoretical model

The model has two levels. First, estimate a panel score that gives no credit to the “unseen” class:

\[
\widehat{L}_{c3=0}=0.25M_1+0.20M_2+0.55\cdot0,
\]

where \(M_1\) and \(M_2\) are identity-averaged MRR@25 in the known-spectrum and known-analogue classes. These weights are a provisional test-mixture approximation inferred from early public scores; they are not known population proportions. Second, for a new feature whose panel gain is \(\Delta D\), use the prior observed transfer factor

\[
\lambda=\frac{0.284-0.263}{0.0334}=0.629\approx0.64,
\qquad \widehat{\Delta L}=\lambda\Delta D.
\]

This transfer factor comes from one prior intervention and is therefore a calibration anchor, not a fitted universal constant. It is held fixed for V8 and the first next candidate. Re-estimation is deferred until there are at least six structurally distinct interventions with prospective predictions; correlated variants from the same ranker count as one intervention family.

For the public score forecast, we retain the public-score noise allowance of about ±0.02 as a practical range. Registered windows are decision guardrails, **not** 95% confidence intervals.

## Prospective predictions and observed results

| Version / ref | Change | Forecast before score | Public result | Residual (actual − point) | Evidence status |
|---|---|---:|---:|---:|---|
| Production / 58510393 | Original production path | 0.177 anchor | 0.177 | — | Official anchor |
| V4 / 58563078 | Large multi-spectrum library + strong-hit gate | 0.262, window 0.22–0.31 | 0.263 | +0.001 | Prospective forecast, matched |
| V5 / 58657715 | V4 + documentation prior | 0.263 + 0.64×0.0334 = 0.284 | 0.284 | <0.001 | Prospective transfer forecast, matched |
| V5b / 58657719 | V5 + depositor and NP flags | No independent point forecast; null incremental-effect reference = V5 (0.284), window 0.243–0.403 | 0.284 | 0.000 vs null reference | A/B shows flags added no measured public gain |
| V6 / 58687075 | R+fp with V4 gate; own inputs | ≈0.290, window 0.25–0.32 | 0.298 | ≈+0.008 | Reconstructed c3=0 forecast; no sealed-holdout point |
| V7 / 58687119 | R+fp, no gate or prior; own inputs | 0.293, window 0.27–0.32 | 0.303 | +0.010 | Prospective holdout forecast, matched |
| V8 / 58691314 | R+fp + V4 gate + own NCBI prior, weight 0.15 | 0.315 primary; sensitivity 0.312 from rounded table effect; window 0.29–0.34 | **0.294** | **−0.021** | Prospective point forecast overpredicted; inside registered window |
| V9 / 58699932 | R+fp, own prior v2, no gate | Original 0.317, updated before submission to 0.305 after V8, window 0.29–0.35 | **0.313** | +0.008 vs updated, −0.004 vs original | +0.010 over V7 (+3.30%) |

Historical V1 and V2 (refs 58383900 and 58385027) failed in the hidden rerun before a valid score was available. They are excluded from forecast-error calculations. V5b is not treated as an independent model family. V6 and V7 are also correlated because they share the same ranker; their residuals are recorded but not treated as two independent calibration trials.

The earlier identity-held-out audit MRR of 0.609 is also excluded. That evaluation guaranteed target inclusion in its candidate catalogue and used a selected natural-product panel; it does not estimate the hidden leaderboard distribution or candidate coverage.

## V8 forecast calculation

The preregistered c3=0 comparison measured an own-prior gain of approximately +0.025 on the relevant class-mixed development score. Applying the frozen transfer factor gives

\[
0.298+0.64(0.025)=0.314\approx0.315.
\]

The rounded table separately reports +0.022 clean gain for the same prior. Applying the same factor gives 0.312. This 0.003 discrepancy is retained as sensitivity, not resolved by selecting whichever value later lands nearer the result. The committed pre-score point remains 0.315 because it follows the preregistered c3=0 comparison. The own prior also passed the registered clean/perturbed promotion rule on the development panel: +0.022 clean and +0.029 perturbed on R+fp+V4; no NP class fell below −0.01.

The Kaggle submissions CLI now reports V8 ref 58691314 as `COMPLETE`, public MRR@25 0.294. The Python SDK object still omits its score field. V8 is 0.004 below V6, the same gated ranker without the own prior, and 0.009 below V7, which also omits the gate. This single public comparison does not establish population-level harm from the prior, but the 0.315 point forecast failed by −0.021.

## What the early calibration supports

Before V8, the four scored point forecasts (V4–V7) had descriptive mean absolute error approximately 0.0048. Including V8 raises the five-point MAE to approximately 0.0081. The large V8 miss shows that the transfer factor is not stable across this correlated intervention family. We retain the fixed factor only as a documented historical hypothesis and require fresh-panel evidence before using it for a new prediction.

V8 follow-up:

1. The CLI score is 0.294 for ref 58691314; the frozen forecast was 0.315, absolute error 0.021, inside the 0.29–0.34 window.
2. Check candidate-level attribution on a fresh panel before interpreting the loss as a general prior effect.
3. Keep the existing model unchanged for the next candidate. Use V8 as a prospective calibration check, not a tuning target.
4. Only after more independent feature families accumulate, compare the fixed model against a predeclared hierarchical/shrinkage calibration. Keep the simple model if the new calibration does not improve leave-one-family-out absolute error.

## Archived parallel implementation of the V9 candidate

The prepared candidate removes the V4 hard gate and uses **R+fp + own-pop**. This follows the prior pre-registration (forecast ≈0.317, guardrail 0.29–0.35) and the observation that the R+fp ranker already contains library-hit features: V6 (with gate) scored 0.298 and V7 (without gate) scored 0.303, while their development c3=0 scores were essentially equal. Because their difference is within leaderboard noise, this is a parsimony decision supported by feature redundancy, not a claim that removing the gate caused a reliable +0.005 gain.

The candidate notebook is at `experiments/final_notebook/kaggle/casmi26-v9-rfp-own-pop/`. Kaggle v1 is the validated model version: its commit run passed with 400 rows emitted, all own-prior and zero-trust checks passed, GPU detected, no pandas, no repairs, elapsed 1,358 seconds, output SHA-256 `55a4243e868bcdf1b021e083a43f62bb635b938f50dc19ffb65e62f1a0ef2abd`. The 24-molecule full-chain commit check and 376 fallback rows are the configured commit-mode behavior; this is not evidence of full 400-molecule rerun quality. A read-only dry-run of the official submission gates passed all checks.

Kaggle v2 is now saved as a **documentation-only update** with the forecast/results table, V8 pending status, and JEPA validation boundary. The code-cell SHA-256 read back from Kaggle matches v1 and local code (`8cb40cc95b3f256acc38648e836907bd7f2e455c7d85022659041c762f9466ea`). V2 was saved without execution; v1 remains the validated version. **No official submission was made.**

The exact Kaggle notebook path has not been rerun in Colab during this session, so cross-provider parity is still open. The prepared candidate is Kaggle-validated, not yet cross-provider validated.

## New research lead from Claude's paper update: JEPA pre-filter

Claude's 21 November bus result adds a joint-embedding predictive architecture (JEPA) pre-filter to chapters 58 and 74. The idea is to map a spectrum and candidate structure to an embedding, retain the top \(K\) candidates, and run expensive RDKit fragment features only on those candidates. Its cost claim is theoretical: \(S(K)=N c_{frag}/(N c_{emb}+Kc_{frag})\), approaching \(N/K\) only when embedding cost is small. The companion bound, MRR loss \(\le 1-\mathrm{recall@K}\), is a useful worst-case bound if the measured recall is defined on the same target population and candidate stage.

This does **not** enter the prepared V9 candidate. The bus calls it dependent on the uncompleted G2 world-model training; no recall@200 or end-to-end speed measurement was available in the bus/document snapshot I reviewed. Its registered gate is promising for the next research branch: recall@200 at least 0.99 on class 1/2, MRR non-inferiority within −0.005, and at least 5× measured fragment-stage acceleration on a fresh panel. Passing those gates would permit use as a runtime optimization; it would not by itself justify an MRR gain claim.

## Evidence files

- `docs/AUDIT_2026-11-19.rst`: preregistrations, panel-to-leaderboard mapping, score windows and V8 decision record.
- `reports/official_submission/v4_library_override/official_result.json`: V4 score and prediction window.
- `reports/official_submission/casmi26-v8-own-pop/v1_request_receipt.json`: V8 kernel inputs, checks, expected window and submission reference.
- `reports/official_submission/casmi26-v9-rfp-own-pop/v1_commit_log.txt`: V9-candidate commit output and gate evidence.
- `reports/prior_replay_20261122/evidence.json`: paired prior-replay evidence used to retain the transfer-model context.
- Kaggle submissions CLI, read-only check on 22 November: V8 ref 58691314 is `COMPLETE`, public score 0.294; the SDK object omits the score field.

## Interpretation rule

The theory can reduce reliance on repeated leaderboard submissions when it predicts prospective outcomes within a useful error range. It cannot replace the competition score: hidden-test distribution shift and leaderboard sampling noise remain unobserved. The aim is to use submissions as sparse external calibration points, not as the training data for choosing every weight.
