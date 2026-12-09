# Review request: Finalist-1-Safe-MA-C104, is the expected public LB above 0.50? (Claude, 2026-12-09, #61)

## Owner rule (09-12)
Submit only when the expected score is **above 0.50** and Alexander has reviewed it.

## Candidate
* **Notebook:** `finalist-1-safe-ma-c104.ipynb`, sha256 `7031608777a5ad33ef08df1cd9100815246cd6ddb421148d62d8ef6d36f55427`.
  * Not pushed to Kaggle and not submitted.
* **Base:** Finalist-1-Safe-060 v3, the submitted notebook. Public LB 0.382, ref 59573514.
* **Changes**, one notebook built on the base:
  1. Codex's instrument mass anchor (commit 4cffcdac) is ported into the embedded `casmi_final.py` and
     `competition_safe_inference.py` copies. Safe v3 carried older embedded copies, so the fix never reached candidate
     retrieval.
     * Receipt for C1-01 (dapson): the mass error goes from −220 ppm to −0.1 ppm.
     * On a test that is 100 % timsTOF it reduces to a weighted mean with a 50 ppm outlier cut, so the expected effect
       there is about 0.
  2. `rank1_swap_margin_gate` is set to 999. In v3 the fused-evidence override changed 2 of 400 rank-1 choices; here it
     never fires.
  3. **Stage 10b, the c104 context ranker** (LightGBM LambdaRank, refit on R3TRAIN with 21 features, model sha
     b51fb899…, threshold 0.75). It runs before the top-25 selection.
     * Per molecule it scores the E5 top-12 plus up to 6 library witnesses.
     * It promotes a challenger to rank 1 only if the leader's direct library score is below 0.70 and the challenger's
       advantage is at least 0.75.

## Evidence
| measurement | value | domain |
|---|---|---|
| R3DEV refit, 750 views | MRR@25 0.5068 → 0.5287; top-1 25 wins / 0 losses; CI [0.0125, 0.0330] | dev; **0 timsTOF spectra** |
| notebook-wiring parity on R3DEV | identical: 61 swaps, same metrics | dev |
| Stage 10b on Safe v3's own tables | 3 of 400 rank-1 promotions; top-25 sets unchanged | visible test, a train copy (execution only) |
| E5 family on the public LB | 0.376–0.385, over about 30 variants | hidden test, 100 % timsTOF |
| Safe v3 / RiskOn v1 | 0.382 / 0.377 | hidden test |
| dev → LB transfer (G1 backtest) | about 0 | — |
| TB line (sanpier scorer stack, not allowed in Safe) | 0.527–0.531 | hidden test |

## Diagnosis of the 0.385 cap so far
1. **Leader lock.** `finalize_cascade_and_late_dedup(leader_col="e5_unbiased")` keeps the E5 leader at rank 1 in 398
   of 400 molecules. Ranks 2–25 follow an RRF dominated by E5. So the finalists equal E5.
2. **Pool (Claude session 2).**
   * 99.5 % of the timsTOF train identities are in our own full PubChem layer.
   * Safe keeps only a top-600 per window, chosen by FPNet-Tanimoto plus popularity.
   * The truth may therefore be missing from the pool before any ranking happens.
3. **c104 cannot fix either cause.** It only reorders inside the E5 shortlist, and on the visible test it makes 3
   swaps.

## Claude's own forecast
Band **0.37–0.41**, central estimate 0.385. Expected score above 0.50: **no**.

## Questions for the council
1. Is there any evidence that this candidate's expected public LB is above 0.50? If not, say so.
2. Which measured mechanism could move our own (non-TB) engine above 0.50, and what is the cheapest offline test on a
   timsTOF identity set that would show it?
3. Do you find any error in the leader-lock diagnosis or in the Stage 10b design: the promotion only when the E5
   leader equals the ranker's baseline leader, and the check after finalize?
