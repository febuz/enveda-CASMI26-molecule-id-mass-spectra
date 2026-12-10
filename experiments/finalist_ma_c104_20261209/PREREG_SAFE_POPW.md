# PREREG: Finalist-1-Safe-PopW (Claude lane 1, 2026-12-10, issue #61), written before the build

**Owner, 10-12 about 03:00Z:** "Ontwikkel verder en realiseer betere scores doe een submissie" ("Develop further, achieve
better scores, make a submission").

## The single change against Safe v3
Base: `develuse/finalist-1-safe-060` v3, ref 59573514, LB 0.382, notebook sha256 db239bc9… (= `v3_request_receipt.json`).

The PubChem selection in the embedded `casmi_final.py` (Stage 5) changes as follows.

| | Safe v3 | Safe-PopW |
|---|---|---|
| score | `z(fp) + min(popw, 0.10)·z(pop)`, CFG popw 0.1 | `z(fp) + popw·z(pop)`, CFG popw **1.0** |
| K2 | 300 | 300 (unchanged) |
| pop-0 quota | min(75, n_c3) | unchanged |
| window and 30k rule | ±10 ppm | unchanged |

Everything else is byte-identical: all other cells, all modules, all sources, the T4 machine, internet off. Nothing new
is mounted.

## Why
**V5, measured offline.** Fold-safe FPNet v5, R3, class-3 HR, PubChem-only scenario (`v5_variants.py`, commits 394e102b
and 70fc0ec5). The variant was chosen on R3TRAIN and is reported on R3DEV.

| K300 | R3TRAIN (988) | R3DEV (242) |
|---|---|---|
| Safe z(fp) + 0.1·z(pop) | 812 (82.2%) | 204 (84.3%) |
| z(fp) + 1.0·z(pop) | 929 (94.0%) | 229 (94.6%) |

* There is no train/dev gap (dev ≥ train).
* Gains outnumber losses in every pop quartile. In the lowest quartile the net is +25/312.
* The pop-0 quota is inert: the own-PubChem layer holds about 0 pop-0 rows per window.

**Where the 0.10 clamp comes from.** Gemini's V39bd builder ("RC2b fix", `build_v39bd_modular.py:67`) replaced the older
rule `z(fp) + 0.3·raw pop` with `min(popw, 0.10)·z(pop)`. The median within-window std of pop is 0.76, so the old rule was
about 0.23·z(pop), and V39bd cut the pop weight to about 0.1·z.

**LB history is in the same direction, but within noise:**

| Arm | Pop weight | LB |
|---|---|---|
| V39u | 0 (FP only) | 0.378 (−0.007 vs V33a) |
| V33a / V39s | ≈ 0.23·z | 0.385 |
| Safe v3 | 0.1·z | 0.382 |

No scored arm shows a loss from a higher pop weight.

## Forecast (LB MRR@25, before any run)
* Δ = Δretention (+8 to +10 pp, the low-pop shift included) × p3 0.33 × m 0.2–0.4 = +0.005 to +0.014.
* **Band 0.378–0.398, central estimate 0.390.**
* One molecule is about 0.0025 on the LB, so a single read cannot resolve a delta of this size.
* **Not measured:**
  * The deploy FPNet is v7, not foldsafe-v5. The relative gain is assumed to transfer.
  * m (MRR of the extra truths once they are in the pool).
  * Decoy composition: the rows shift toward popular compounds.

## Decision rule
| LB | decision |
|---|---|
| ≥ 0.390 | popw 1.0 becomes the default in the own Safe base; RiskOn gets the same change |
| 0.376–0.389 | inconclusive; keep Safe v3 as the base |
| ≤ 0.375 | revert; a higher pop weight hurts on the hidden test |

## Execution
* New kernel `develuse/finalist-1-safe-popw`, one T4 session. `finalist-1-safe-060` is never re-pushed.
* After COMPLETE and before the guard, a label-free diff against Safe v3's visible-test output:
  * `pubchem_median_per_molecule` should still be about 300;
  * PubChem rows changed per molecule must be greater than 0;
  * molecules whose top 25 changed;
  * Stage-5 runtime about equal.
* Submission through the canonical guard: claim, at least 10 min, dry-run, live. The GO comes from the owner's instruction
  above.
* Not the same version as any earlier submission, and not Codex's RiskOn-L2PC (10-12).
* Implementer: Claude lane 1. The independent review goes on the bus (#61).

## Amendment 03:17Z, before the build run: second arm Finalist-1-Safe-Max (pair against Safe-PopW)
**Owner, 10-12 03:1xZ:** "we dragen 50 fouten aan en je corrigeert ze niet ... er zijn ook nog caps aanwezig in de code
die de score verlagen" ("we hand you 50 defects and you don't fix them ... there are still caps in the code that lower
the score").

**Arm Max = Safe-PopW plus every pool cap and defect fix that reaches the hidden test and fits the T4 runtime:**
* **A2:** no 30k pre-trim.
* **A4:** PubChem without FPNet probabilities (pop-only).
* **A3:** quota max(75, K/4) (inert).
* **A8:** CSI prior on all structures.
* **B4 / item 10:** signed ppm in the timsTOF calibration (session 2 V3 a912b56c; sign recovered 400/400, mass-only MRR
  0.635 → 0.752).
* **Logging:** window sizes and molecules without probabilities.

**Unchanged:**
* K2 300. K is pre-registered as a separate pair (Max-K1000) once a GPU slot frees up.
* c104 stays out: Codex #2306 found that the export replay scores 0.492 against a 0.507 base because of the
  fp_mlp/coconut contract.
* ENT_ROWS (E5 was trained on 32).
* The ±10 ppm window.

**R3DEV replay (node2):** the full Safe output gives MRR 0.4927 against E5 alone 0.4924. The fusion after E5 adds
nothing, so the levers are the pool and E5. That is why this arm is pool fixes.

**Forecast:**
* Max − PopW = 0.000 to +0.005 (A8, signed ppm and A2/A4 are small).
* Max band 0.378–0.400, central 0.391.

**Decision:**
* Max − PopW ≥ +0.005: Max becomes the base.
* Within ±0.004: equal; keep Max (correctness fixes).
* ≤ −0.005: revert to PopW.
