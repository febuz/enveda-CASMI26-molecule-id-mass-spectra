# Jev, local confidence routing and exact tree pruning

Status: research protocol, 23 November 2026. No Jev inference performed. No compute or accuracy improvement measured.

Primary sources checked:
- https://docs.typesafe.ai/llms.txt
- https://docs.typesafe.ai/models.md
- https://docs.typesafe.ai/confidence.md
- https://docs.typesafe.ai/patterns/confidence-routing.md
- https://typesafe.ai/
User discovery link: https://www.jevdirectory.org/resources/language/typescript . Directory descriptions are not benchmark evidence.

Jev is a hosted typed decision model in the documented vendor interface, not a faster implementation of LightGBM trees. No supported local weight deployment has been established from the checked primary documentation. Hosted API calls cannot execute inside the required offline Kaggle rerun. A third-party open reimplementation needs separate licensing, pretrained-data lineage and host eligibility review. Do not present it as the official model.

Vendor confidence is a function of its probability distribution, not independent evidence of correctness. For fixed K choices, the documented Choice confidence is (K*p_max - 1)/(K-1). Thresholding both confidence and p_max does not create two independent checks. Domain calibration must be measured on held-out NP identities/scaffolds.

Three distinct experiments:
1. Offline local router on query-time spectral quality, mass-window candidate count, cheap library scores and margins. Actions: keep fast path or invoke measured expensive scorer. Compare fixed fast, fixed full and router on identical independent queries. Fit and calibrate on disjoint training/calibration identities; lock thresholds before confirmation. Report action coverage, selective error, MRR@25, top1, risk-coverage AUC (not ROC AUC), Brier/ECE when calibrated probabilities exist, wall time, p50/p95, peak RSS and full-fallback fraction. Fingerprint RMSE only if structural-bit reference data is evaluated.
2. Jev typed route decision using same label-blind state, only outside official inference and only with approved public non-test examples. Include network overhead/cost. No API key available in this task, no requests made. Training a local student on Jev labels requires a separate source-policy review; do not assume hosted teacher output is eligible external data.
3. Exact tree candidate pruning. For partial raw additive score s_i and remaining per-tree leaf min/max totals L/U, final score lies in [s_i+L,s_i+U]. Discard candidate i only if its UPPER bound is strictly below at least 25 other LOWER bounds, with conservative floating-point tolerance. Evaluate survivors completely and retain deterministic tie rules. Compare ordered top25 byte-for-byte and wall time against full native LightGBM. Group z-normalisation plus prior changes ordering and must be bounded too; raw-score bounds cannot silently certify the production blend. Native vectorised full inference may outperform Python pruning even with fewer evaluated nodes. First implement numerical parity on remote held-out feature tables before claiming speedup.

Go/no-go: no promotion from reused known-leaky panel. Need corrected frozen panel, full upstream exposure checks and independently held-out confirmation. No daily leaderboard-driven threshold search.

Compute break-even: router cost C_r plus expensive-route fraction q times C_full is cheaper than full inference only if C_r < (1-q) C_full, plus any fast-path cost and data transfer. 95% confidence on an unrelated text task provides no bound on spectral identification risk.
