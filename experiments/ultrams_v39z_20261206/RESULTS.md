# UltraMS proof: results (Claude, 6 December 2026, 02:16 UTC; rules in PREREGISTRATION.md)

## U-head training (`results/epochs.json`, `results/selected.json`)
* Embeddings: 2,440,569 of 2,539,608 train rows usable (96%); 1,466,693 + 973,876 in the two shards.
* 12 epochs in 589 s on the A6000. **Selected epoch 4** (max dev_sel formula-MRR): dev_sel 0.769, matched train 0.893,
  gap 13.8%. Later epochs overfit: epoch 12 has dev 0.763, train 0.958, gap 20.3%.
* Head `uhead.pt` sha256 `68971f658444867acc01b670da94ae46c5d462f57c362ca222c61f93e79ba675`.

## Pool proof (`results/ums_pool_test.json`; CAS9-base = cas9_30M_ep80)
MRR@25 deltas with paired 90% bootstrap (lo90):

| Set | LR(RAW+U) − LR(RAW) | swapped share | LR(RAW+CAS9+U) − LR(RAW+CAS9) | U − RAW (solo) | U − CAS9 (solo) |
|---|---|---|---|---|---|
| FRESHDEV (297) | +0.0153 (lo90 −0.0089) | < 0 | +0.0224 (lo90 +0.0055) | −0.0889 | −0.0897 |
| NP-DEV (324) | +0.0379 (lo90 +0.0160) | 0.42 | +0.0243 (lo90 +0.0048) | −0.0599 | −0.0656 |
| BLIND (2,000) | +0.1048 (lo90 +0.0937) | < 0 | +0.0213 (lo90 +0.0138) | +0.0232 | −0.0879 |

**Primary gate: PASSED.** Two of three sets are ≥ +0.005 with lo90 > 0 (NP-DEV, BLIND), no set is below −0.005, and the
swapped share is ≤ 0.5.
* **Secondary:** U adds over CAS9 on all three sets, lo90 > 0.
* **Solo:** U is weaker than RAW and CAS9 on FRESHDEV and NP-DEV. Its value is complementary, not as a replacement.

## Kaggle-path parity (`test_channel_parity.py`, engineering)
* **Setup:** the channel path (UltraMS on CPU in fp32 from raw peaks, polars reader, U-head) against the pool-test U
  scores (row-aligned TF32/fp16 table) on 40 FRESHDEV queries.
* **Result:** max |Δscore| 1.9e-4 (threshold 2e-3) and top-25 position agreement 0.990. **PASS.**
* **Found on the way:** `pyarrow.parquet.read_table` imports pandas on these parquet files, so the channel reads with
  polars (pandas-free, checked). V39x's `atlas_rerank.py` uses `read_table` in its own subprocess; the driver audit's
  `pandas_imported` is unaffected, but noted.

## Descriptive: the deployed V39z form on the pools (not a gate; `src/ums_deploy_sim.py`)
* **Method:** RAW top-25 stands in for the main driver. The channel reorders ranks 2–25 within their slots, then the
  fixed RRF 7804457 is applied with top-1 frozen.

| Set | main (RAW) | + U channel | + CAS9 channel (same form, for comparison) |
|---|---|---|---|
| FRESHDEV | 0.3083 | 0.3085 (+0.0002) | 0.3169 (+0.0086) |
| NP-DEV | 0.2872 | 0.2922 (+0.0050) | 0.2950 (+0.0078) |
| BLIND | 0.3702 | 0.3864 (+0.0162) | 0.3908 (+0.0206) |

* **Reading:** the learned stacking gain (LR) is much larger than what the fixed, top-1-frozen fusion keeps. On the
  most test-like set (FRESHDEV) the deployed form is almost neutral.
* **Expected V39z LB:** inside the tie band (±0.004) is the most likely outcome. CAS9 in a similar form did not transfer
  to the LB earlier.
* **Decision:** the pre-registration fixes V39z on a gate pass, so V39z proceeds. This expectation is stated before
  launch.
