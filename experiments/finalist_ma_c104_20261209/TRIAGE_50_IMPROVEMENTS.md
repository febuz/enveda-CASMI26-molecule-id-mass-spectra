# Triage of the 50 prioritised improvements (owner 09-12, 5mart/MS_Molecule/verbeteringen_gebreken) — Claude, #61

**Timeline.** Freeze: no new arms after 10-12 12:00Z. Deadline 14-12.

**Hidden test.** About 400 molecules, all Bruker timsTOF, high resolution, MS2 only. There are no RT, CCS or MS1
columns in test.parquet.

**How each item is judged:**
1. Does it reach the hidden test?
2. Can its effect be measured before the freeze?
3. Does it change a feature that a trained model expects? Item 5 says such a change needs a retrain.

## Before the freeze (score-bearing or required for the Colab walk-through)

| # | Item | Our status | Action |
|---|---|---|---|
| 3 | Full run in a clean environment | **Colab notebook of Safe v3 built** (`colab_safe_v3_20261209`, T4, Drive inputs) | The owner steps through it. Colab-C records the package versions. |
| 8 | Hidden caps | Inventory A1–A12 (`BATCH3_LIMITS_INVENTORY.md`). A1–A4 and A8 are removed in `remove_limits.py`. | Full window: runtime plan via 35–37 (below). |
| 9 | Loss per stage | PubChem stage measured held-out (`v5_retention.py`). Retention, PubChem-only: K300 82.6% → K1500 91.1% → full 98.0%. | Other stages after 14-12. |
| 10 | Signed ppm | V3 (session 2, a912b56c) is in Uncap. The prior of −2.0 ppm is fitted on the visible test. | Covered by the Uncap GPU run. |
| 19 | Popularity policy | Selection-score variants are being measured held-out (z/log-pop weights, rank sum; `full_r2`). | Report; a ranking prior change only with a measurement. |
| 31 | Rank-1 policy | Measured on the LB. An L2 / ensemble leader gave 0.179 against E5 0.382. | E5 leader stays. `ensemble` is not used. |
| 32 | Full isomer details | Confirmed defect: `two_level_isomer_details` keeps only 20 molecules × 5. | Colab-D exports every isomer alternative of the top-25 from `CTX.candidates`. |
| 35–37 | Shards, compute once per unique structure, caches | Confirmed. Candidate fragmentation (`hypotheses_v2`, lru_cache per worker) is recomputed per process. | Required for a full-window run inside 9 h. Batch per mass group, fragment once per unique SMILES, vectorised matching. Profiling first. |

## Confirmed defects, deliberately not changed before the freeze

| # | Item | Finding | Why not now |
|---|---|---|---|
| 20 | Entropy coverage | `query_features.py:14` sets `ENT_ROWS = 32`; the smr only logs a target of 128. | E5 was trained on the 32-row feature. Changing it without a retrain shifts the input distribution (item 5). Retrain after 14-12. |
| 11, 12 | Instrument aliases, rounded precursors | Affects non-timsTOF and low-resolution spectra. | The hidden test is all timsTOF HR, so there is no LB effect. After 14-12. |
| 5 | Feature contract | Codex #2306: `fp_mlp` in the c104 training features differs from `e5_dump`. | c104 is left out of the Uncap rebuild. |

## After 14-12 (infrastructure, research, or no data in the hidden test)
* **1, 2, 4, 6, 7:** evaluation contract, manifests, output contract, identity keys, joint registry. Partly present
  (fold-safe R3 harness, guard receipts, sample_submission export check, two-level isomer ranking).
* **13–18, 21–25, 27–30:** retrieval, scoring and ensemble research. Each needs an OOF measurement.
* **26, 45, 46:** MS1 isotopes, CCS and RT. The hidden test has no such columns, so these are parked.
* **33, 34, 38–44:** planning, uncertainty, GPU, precision, Polars/PySpark, compute model, checkpoints, early stopping,
  seven frames.
* **47–50:** research.
