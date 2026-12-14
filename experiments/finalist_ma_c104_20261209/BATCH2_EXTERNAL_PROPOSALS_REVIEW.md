# Batch 2: review of the external proposals (ChatGPT, owner's folder 5mart/MS_Molecule), Claude 2026-12-09, #61

Sources read:
* `uncapped/AUDIT_7_PROBLEMEN_7_GEBREKEN.md`;
* the four `uncapped/*.ipynb`, with their embedded modules extracted and compared with Safe v3 (db239bc9);
* `CASMI_compute_voor_na.xlsx`, `ONDERZOEK_PIPELINE_EFFICIENTIE.md`, `WERKLIJST_30_A5000_A6000.md`;
* `kaders/`.

Each claim below is checked against our own log or code. Nothing from the folder was run.

| # | Claim (source) | Verdict | Evidence in our run/code | Lever for > 0.50? |
|---|---|---|---|---|
| P1 | Pop correction not applied; raw `w_pop·pop` under the name `e5_unbiased` | **Confirmed as a naming issue, not a defect** | Safe v3 done line `w_pop 0.15, pop_keys 724,680`. The guard requires `w_pop == 0.15` for the own-pop prior, and every LB score of the E5 line includes that prior. | No |
| P2 | Neighbor network reads the wrong columns | **Confirmed** | Safe v3 stage 4: `edges 0, UNKNOWN_NO_PEAK_COLS`; stage 6 `nonzero_neighbor_rows 0`; `ev_neighbor_net` carries weight 0.07. The function looks for `mz`/`peaks_mz` while the test has `ms2_mzs`/`ms2_normalized_intensities`. | Small at most. Rank 1 is E5-locked, so this only touches ranks 2–25. The propagation also lends a candidate support when a *different* test molecule ranks it high, so the sign of the effect is uncertain. |
| P3 | ppm loses its sign; the tims correction treats it as signed | **Confirmed** | `numeric_contract.py:110` `err = abs(...)·1e6` → `mass_error_ppm` ≥ 0. `apply_bruker_timstof_error_correction` subtracts a +0.8/+1.2 ppm bias from it, so −2 and +2 ppm score the same. | Small. Weight 0.07, ranks 2–25 only. |
| P4 | Isomers lost through early dedup | **Not a defect for the metric** | The metric dedups on InChIKey14 (connectivity). Stereoisomers share IK14. | No |
| P5 | VT0 route uses an inconsistent mass window | Code issue, **no effect on Safe** | Safe v3: `vt0_injection DISABLED_BY_POLICY`, 0 rows | No |
| P6 | Neural import picks stale or misaligned scores | **Refuted for Safe v3/L2Lead** | Claude session 2: a kit-Scorer recompute matches `l2tims_score` to 2e-6, rows 1:1 (382,977) | No |
| P7 | M7 funnel not called (`UNKNOWN_HELPER`) | Not checked further | Stage 7 costs 741 s; `ev_stability_peel` weighs 0.01 | Runtime only |
| G7 | "TB covers only 12/400 neural molecules" | **Refuted** | `COMMIT_MODE='smoke'`: the commit run ranks 12 visible molecules and the hidden rerun scores all of them. TB-531 used the same mode and scored 0.531. | — |
| U | Lift the PubChem cap (600/30,000), with uncapped notebooks | **Do not submit** | By the folder's own compute model: 16–30 h per notebook, against a Kaggle limit of about 9–12 h. Stage 5 has a 27,000 s budget and then falls back silently. L2 does not separate the extra distractors (in-sample top-1 253/400). | No |
| U-v2 | Main variant lets weighted evidence choose rank 1 | **Do not submit** | The same class of change as L2Lead: 0.382 → 0.179 on the LB. Only a rule validated on R3DEV (c104: 25 wins / 0 losses) may change rank 1. | No |
| R | Polars vs PySpark, the 30-item GPU worklist, early stopping (threshold algorithm) | Correct in itself; **no score effect before the freeze** | Synthetic CPU benchmark (200k rows). We already use Polars. Early stopping does not fit z-normalisation plus RRF without new work. | No |
| K | Seven-frames audit (`kaders/`) | Correct method for reporting | Applies to the paper: the 99.096% figure is not a combined reduction, and overlap must be counted once | No |

## Conclusion
* None of the 14 points is a route above 0.50.
* The two confirmed real bugs (P2 neighbor columns, P3 ppm sign) touch only ranks 2–25 of an engine at 0.38, because
  rank 1 is the E5 leader.
* **Rank 1 decides most of the score.** Safe v3 at 0.382 and the L2Lead drop to 0.179 when only rank 1 changed both
  show this.
* **The only chassis above 0.50 is Track B (sanpier anchor).** Under the owner rule it may be used in at most 1 of the
  2 finals.
* TB-531-ours-l2tims (in flight, slot 4) measures whether our L2 adds value as a second scorer there. The prior is now
  −0.005 (amendment 16:53Z, before any score).
* The open owner decision is how the 2 finals are divided over the own engine (about 0.38) and TB (about 0.53).

## If there is time before the freeze (10-12 12:00Z)
* **Fix.** P2 and P3 together as one fix, with a label-free count on visible (edges, nonzero rows, rank changes at 2–25)
  and an R3DEV replay of ranks 2–25. Only for the Safe final if it stays on the own engine.
* **Expected effect.** Within ±0.005 on the LB. That is not a reason for a slot of its own.
