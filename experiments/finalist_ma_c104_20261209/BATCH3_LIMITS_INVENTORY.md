# Batch 3: inventory of every limit in Safe v3 (db239bc9), Claude 2026-12-09, #61

The owner (09-12, after batch 2) said: "Je hebt niet gekeken naar alle limitaties die weggenomen moeten worden".

**Sources.**
* Code: the embedded modules of Safe v3 (cell 7), extracted with `ast` from the submitted notebook (`casmi_final.py`,
  `polars_catalogue_inference.py`, `shared_matrix_runtime.py`).
* Config: CFG (cell 1) and `_cf_args` (cell 11).
* Run: the Safe v3 log (done line, stage lines).
* Measured pool loss: the panel recall analysis of 08-12 (4,437 views, `view_truths_v2`).
  * Weighted pool recall is 0.852.
  * Fixing mass raises it to 0.941.
  * Fixing the PubChem selection as well raises it to 0.997.

## A. Pool limits: decide whether the truth can be in the list at all
| # | Limit | Where | Value in Safe v3 | Binds? | Measured or expected effect | Cost of removal | Proposal |
|---|---|---|---|---|---|---|---|
| A1 | PubChem selection K2 per molecule from the ±10 ppm window | `casmi_final.py:218-223` | 300 (`pubchem_k2`), ranked by z(FPNet prob-Tanimoto) + 0.1·z(pop) | **Yes** (median 300 = the cap) | **Largest measured lever.** Class-3 pool loss is "in own PubChem, not selected"; recall 0.941 → 0.997 when fixed. | Each extra row costs E5 features at about 13.5 ms (stage 5: 5,183 s for 383k rows) plus L2 stage 8b at 5.4 ms/row. K = 1,500 adds about 2.5 h; the full window (median about 10.8k) adds about 16 h. | **Raise to the runtime maximum** (K about 1,500, total under 9 h). Fix K with recall@K on labeled identities. |
| A2 | PubChem pre-trim on windows > 30,000 rows: top 20,000 by pop plus the *first* 10,000 with pop 0 in mass order (arbitrary) | `casmi_final.py:208-209` | 30,000 | In large windows (count not logged) | A truth with pop 0 in a large window can drop out at random | Only an RDKit parse plus Morgan per extra row (about 0.1 ms) | **Remove.** Score every window row; log the window sizes. |
| A3 | Quota for pop-0 structures | `casmi_final.py:223` | 75 of K | Yes | Protects undocumented structures inside K | None | Scale with K (75 → K/4) |
| A4 | PubChem only for molecules with FPNet probabilities (`mid in probs`) | `casmi_final.py:204` | — | Unknown (not logged) | A molecule without FPNet output gets no PubChem candidates | None | Fallback ranked by pop alone; log the count |
| A5 | PubChem mass window | `casmi_final.py:84,130` | ±10 ppm, centred on the query (catalogue and expansion ±30 ppm) | Not for recall. Session 2 on visible timsTOF: truth (cand−query)/query median −2.03 ppm, 98% negative, q01 −4.2, q99 +0.55. [−5.5, +1.5] keeps 397/400. | The window is about 2 ppm off-centre and 3× wider than needed, so the same K covers more distractors | None (lo = M·(1−5.5e-6), hi = M·(1+1.5e-6)) | Separate arm after the pair; not in Uncap |
| A6 | Neutral mass = unweighted median over all spectra | `casmi_final.py:187` | — | On mixed instruments (panel): classes 1/2 lose 100% of their misses to mass (recall 0.852 → 0.941) | Hidden test is all timsTOF, so little effect is expected there | Fix exists: Codex C1-01 `estimate_neutral_mass` (4cffcdac), ported in `port_mass_anchor.py` | **On** |
| A7 | Library cap 3 rows per host key for analog and CSI | `casmi_final.py:143-147` (`--library-cap`) | 2,539,608 → 1,024,873 rows (−59.6%) | Yes. Direct match uses all rows; analog/CSI uses only the cap-3 rows. | Analog evidence misses 1.5M reference spectra | GPU library kernel; memory to be measured | Measure the analog on the full library (D6) |
| A8 | CSI bit prior on a sample | `casmi_final.py:154` | 25,000 of 276,605 unique SMILES (seed 42) | Yes (sampling) | Small (a prior averaged over bits) | About 30 s | **Use all** |
| A9 | T2 analog tailoring | `--t2-k` | 0 (off): `t2_median_per_molecule 0` | Yes | Extra class-3 candidates from library analogs; effect not measured for Safe | Unknown | Measure as a separate arm |
| A10 | Expansion: one biochemical step on COCONUT parents | `casmi_final.py:119-203` | ±30 ppm, median 245/molecule, no top-k | No cap | — | — | Keep |
| A11 | Library direct scores per spectrum | `casmi_final.py:374` | top 256 | Rarely | — | — | Keep |
| A12 | Stage-5 time budget and full-limit | `--budget 27000`, `full_limit 0` | 7.5 h | Not at K2 = 300 (`degraded 0`) | **Becomes the limit at a larger K**: after the budget the engine falls back without full features | — | Size K so that `degraded` stays 0; fail hard on `degraded > 0` |

## B. Scoring limits: decide whether the truth reaches the top
| # | Limit | Where | Value | Binds? | Effect | Proposal |
|---|---|---|---|---|---|---|
| B1 | Rank 1 = E5 leader (finalize lock, swap only at margin ≥ 1.25) | finalize, `leader_col=e5_unbiased` | 398/400 locked | Yes | LB: L2 as leader 0.179 against E5 0.382. The lock is right as long as no better rank-1 scorer exists. | Only rank-1 swaps validated on R3DEV: c104 (25 wins / 0 losses) |
| B2 | Active neural channels | hub, `active_channels` | CFG lists 8; only `l2tims_score` is joined | Yes | L2 is weak (visible in-sample top-1 253/400) yet weighs 0.26 in the fusion | Reweight (ranks 2–25): lower L2's weight, measured on R3DEV |
| B3 | Neighbor network | `shared_matrix_runtime.build_neighbor_network` | 0 edges (`UNKNOWN_NO_PEAK_COLS`), weight 0.07 | Bug | Dead channel | Fix the columns (`ms2_mzs`/`ms2_normalized_intensities`), no self-edges |
| B4 | ppm sign | `numeric_contract.py:110` (`abs`) and `apply_bruker_timstof_error_correction` | −2 and +2 ppm score the same; prior +1.2 has the wrong sign | Bug | Session 2 V3 (a912b56c): sign recovered exactly per query, prior −2.0/σ 1.1; mass-only MRR 0.635 → 0.752 | **In Uncap** (session 2's patch, applied by `remove_limits.py --signed-ppm`) |
| B5 | Late IK14 dedup + top 25 | finalize | 25 | Metric | — | Keep (metric definition) |

## Batch 3: the 5 removals (code + experiment)
1. **A2 + A4.** Remove the PubChem 30k pre-trim; pop-only fallback when FPNet probabilities are missing.
   Experiment: count windows > 30k and molecules without probs (log); show truth recall stays the same or rises.
2. **A1 + A3.** Raise K2 to the runtime maximum and scale the pop-0 quota with it.
   Experiment: truth recall@K for K = 300/600/1,500/3,000/full under Safe's exact selection rule, on labeled identities
   with full windows (Claude session 2's E1e dump), plus a runtime test on T4.
3. **A7 + A8.** Analog/CSI on the full library and the full CSI prior. Experiment: memory and time on T4; R3DEV
   ranks 2–25.
4. **A9.** T2 on (t2_k > 0) as a separate arm. Experiment: products per molecule, truth recall.
5. **A6 + B3 + B4.** Mass anchor (already ported) plus the neighbor and ppm bug fixes. Experiment: label-free counts on
   visible; R3DEV ranks 2–25.

**Expectation and submission rule.** Removing the limits raises pool recall, but it also adds distractors to a ranking
that puts the truth first in only about 45% of the cases where it is in the pool (0.38 / 0.852). A variant goes to Kaggle
only with an offline forecast above 0.50 (owner directive cap-0385), or as an owner-approved measurement submission.

## Status 17:12Z
* **Built:** `remove_limits.py` applies A2, A4, A3 and A8 to the engine, sets A1 K2 = 1,500 and applies V3.
* **Notebook:** Safe-MA-C104-Uncap (sha 494f75be…). Receipt: `scratchpad/massfix/kernel_safe_ma_c104_uncap/remove_limits_receipt.json`; it gets copied into the repo on push.
* **Pre-registration:** PREREG_SAFE_MA_C104_UNCAP.md, as a measurement pair with MA-C104.
* **Not in this pair:** A7 (full library for analog), A9 (T2), A5 (shifted window) and B3 (neighbor columns). These are the next arms.
* **Per-cap truth loss already measured (V5, view_truths_v2):** mass 230 views (classes 1/2), PubChem not selected 131, outside the PubChem window 53, not in PubChem 10. On high-resolution views: 122 / 9 / 4.
