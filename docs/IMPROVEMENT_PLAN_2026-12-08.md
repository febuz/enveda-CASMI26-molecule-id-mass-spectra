# First improvement plan, 8 December 2026 (Claude)

**Goal.** More hidden-test molecules with the correct structure at rank 1, or at least within the top 25, scored on the
metric key (IK14 after RemoveStereo and the canonical tautomer). The plan targets the out-of-sample case: about 400
timsTOF molecules in 10 adducts, with no MS1, retention time or CCS.

**Rules that stay.** Every arm has a PREREG entry before it is built or read. Submissions go claim → 10 min → dry-run →
live through the canonical guard. Track B allowlist entries are written by a non-builder (Codex, Gemini, ZCode or the
owner), never by Claude. node2 GPU health and resets belong to the owner's GPU guard session.

## Where we stand (05:25 UTC)
| line | public LB | status |
|---|---|---|
| Track A (V39s family) | 0.385 (V39bb 0.385, V39ac 0.383) | plateau; V40 is locked until V39 ≥ 0.390 |
| Track B TB-base (kozykappa repro) | pending (59513297) | forecast 0.527 |
| Track B TB-531 (sanpier 0.531 repro) | not submitted | commit run passes; waits for an allowlist entry (bus #2073) |

## Priority 1: today's slots (08-12; 4 left after V39ba)
| # | candidate | single change | forecast | status |
|---|---|---|---|---|
| 1 | TB-531-sanpier-repro | C2 neural rank-1 swap on TB-base | 0.531 ± 0.01 | claimed 05:02Z; needs a non-builder allowlist entry |
| 2 | TB-531-fix-extlib | ExtLib K17 deltas for [M-2H2O+H]+ and [M-H2O-H]- | +0.003 (−0.005 to +0.015) vs TB-531 | commit run passes; needs an allowlist entry |
| 3 | TB-531-ours-l2tims | our L2_tims scorer in the second-scorer slot | +0.008 (−0.01 to +0.03) vs TB-531 | built at 06:00Z; then review and inventory entry for develuse/casmi26-tb-scorer-l2tims |

Why these first: each replaces one documented weakness on the hidden test.
* **TB-531 (C2):** the neural scorers agree that a same-formula isomer beats the leader.
* **TB-531-fix:** two of the 10 test adducts currently fall back to ±proton, so their library hits are rejected.
* **TB-531-ours-l2tims:** a scorer fine-tuned on timsTOF spectra in the test adducts (extended read ALL 0.767 against
  0.663 for the v80 recipe).

## Priority 2: scorer strength (GPU, after the dual reset)
1. **ens_l2l read** (L2_tims + L_tims): about 1 h, no training.
2. **L2_s2 → L2_s2_tims → ens_l2tims:** a seed ensemble, about 9 h on the A6000 alone. ens_ltims gave +0.015 over its
   single model.
3. **If an ensemble passes,** write the two-bundle K9 change (score two bundles and z-mean them), get it reviewed, and use
   it as TB-ours2 on 09-12, read against TB-ours at ±0.005.

Rules are in PREREG_TRACKB, addendum "L3 dropped; ens_l2l and the L2 seed ensemble". L3 is dropped.

## Priority 3: recall for the weak stratum (answer at rank 1 or absent)
* **M7 virtual tier:** rule-based natural-product tailoring products that are not in PubChem. The measure has been
  running on node2 since 23:33Z.
* **Gate (registered):** at least 2 of the 11 absent identities recovered, at least 1 of them not in vt0, and a median
  of at most 2,000 novel products per ±10 ppm window.
* **If the gate passes:** pack → Kaggle dataset → TB-M7 on parent TB-531 (one VT_CFG line). Only recall can raise this
  stratum.

## Priority 4: key correctness for correct SMILES (registered TB-fix part 2)
* **K13 DocPrior join:** checked on 07-12 (30,000 pool rows). The stored key equals the metric key, gap 0 pp, so no fix
  is needed.
* **E180X, NPX, UNIQ and e160 FC:** not yet checked.
  * E180X compares the raw IK14 of a candidate with enveda-180 keys minus the natural-product keys. A natural product drawn
    as a different tautomer (raw ≠ metric for 6.6% of pool SMILES) can miss its natural-product support and be demoted.
  * The same ≥ 2 pp rule applies. Start only on the owner's GO (a check started at 05:10Z was stopped).
* The final output is already deduplicated on the metric key (tb-audit: 0 metric duplicates in every commit run).

## Priority 5: runtime headroom in the 9-hour rerun
* **Training inside the run** takes about 14 minutes: Engine 2 621 s, APRIOR 99 s, NPX 80 s, Engine 1 27 s. Most of the
  run is inference on the hidden molecules. Late stages are skipped silently when they run out of time.
* **Decision:** after TB-base v2 completes. Completion time minus 22:57Z bounds the rerun.
  * If the rerun is close to the 8.8 h guards, freeze these fits as an uploaded dataset with its generation code, plus
    an inventory entry and a review.
  * Otherwise leave them in place.

## Priority 6: compliance of Track B as a final (owner decision)
* Host ruling, bus #2063: the NIST ban covers checkpoints and intermediate tables, and generation code is required.
* Inventory the Track B inputs for NIST exposure and available generation code, starting with ahmedberatozer
  casmi26-iceberg / casmi26-glacier and the jnliang scorers. Our own L2_tims is trained on competition data only.
* If a required input is not compliant, the Track B final needs that input removed or replaced, measured by its own slot.

## Schedule
| when (UTC) | item |
|---|---|
| 08-12 06:00 | build TB-531-ours-l2tims; push when a T4 is free |
| 08-12 as soon as the entries exist | TB-531 dry-run → live; then TB-531-fix (own claim) |
| 08-12 after the dual reset | GPU queue: ens_l2l, L2_s2 chain |
| 08-12 evening | ens reads; M7 gate; TB-base v2 runtime → priority 5 decision |
| 09-12 | TB-ours2 (if an ensemble passes), TB-M7 (if the gate passes), key fixes (if any check exceeds 2 pp) |
| 10-12 12:00 | no new arms; confirmation runs |
| 11-12 to 14-12 | freeze; final selection by rule (best Track B μ̂ + structurally different Track A) |
