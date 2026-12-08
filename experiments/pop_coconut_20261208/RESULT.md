# RESULT: pop damping within isomer groups (#14) and spec weighting without library evidence (N1)

* **Date:** 8 December 2026, 21:12 UTC.
* **Prereg:** `PREREG.md`, commit bfaf1e27 (20:58:41 UTC), registered before any number of these variants was read.
* **Run:** Kaggle CPU kernel `develuse/casmi26-pop-coconut-test` v1.
  * Notebook sha256 c1bc9343…, built by `build_kernel.py` at commit d790810e.
  * Output `result_v1.json`, sha256 5fbeec9c2123f3c5…; runtime 138 s.
* **Issues:** #148, #61. Bus: claim #2196.

## Outcome
**Neither variant is recommended.** No grid point in either family meets the selection rule on R3TRAIN. Per the prereg,
no λ* or α* exists, AB is not formed, and only V0 was read on R3DEV.

## Parity
V0 reproduces the stored scores on every cohort, so the read was allowed.

| Cohort | max \|E5 − stored `_e5`\| | max \|E0 − stored `baseline`\| |
|---|---:|---:|
| R3TRAIN | 0.0 | 8.9e-16 |
| R3DEV | 0.0 | 4.4e-16 |
| FRESHDEV | 0.0 | 8.9e-16 |

## Data
| Cohort | Views | Class 1 / 2 / 3 | Views with `grp_dmax_max` < 0.5 (gate B) |
|---|---:|---|---:|
| R3TRAIN | 3,087 | 687 / 1,200 / 1,200 | 1,747 (57 %) |
| R3DEV | 750 | 150 / 300 / 300 | 452 (60 %) |
| FRESHDEV | 600 | 0 / 300 / 300 | 364 (61 %) |

## Selection on R3TRAIN
The rule allows a grid point only if no class falls more than 0.005 below V0. Deltas are MRR@25 against V0.

| Variant | Class mean | Δ class 1 | Δ class 2 | Δ class 3 | Top-1 | Allowed |
|---|---:|---:|---:|---:|---:|---|
| V0 | 0.5964 | (0.7851) | (0.6611) | (0.3429) | 0.4668 | – |
| A(0.75) | 0.5923 | +0.0018 | −0.0024 | −0.0114 | 0.4610 | no |
| A(0.5) | 0.5834 | −0.0025 | −0.0092 | −0.0271 | 0.4516 | no |
| A(0.25) | 0.5711 | −0.0113 | −0.0223 | −0.0423 | 0.4412 | no |
| A(0) | 0.5482 | −0.0259 | −0.0496 | −0.0690 | 0.4156 | no |
| B(0.25) | 0.5947 | −0.0060 | −0.0163 | +0.0174 | 0.4674 | no |
| B(0.5) | 0.5890 | −0.0130 | −0.0409 | +0.0317 | 0.4610 | no |
| B(0.75) | 0.5802 | −0.0236 | −0.0700 | +0.0452 | 0.4519 | no |
| B(1) | 0.5701 | −0.0345 | −0.1060 | +0.0618 | 0.4467 | no |

## Read on R3DEV (V0 only) and FRESHDEV (secondary)
| Cohort | Class mean | Class 1 | Class 2 | Class 3 | Top-1 |
|---|---:|---:|---:|---:|---:|
| R3DEV | 0.5444 | 0.7323 | 0.5973 | 0.3036 | 0.4067 |
| FRESHDEV | 0.4932 | – | 0.6163 | 0.3702 | 0.3867 |

The class means of every grid point were printed for transparency only and decide nothing:

| Cohort | A(0.75) | A(0.5) | A(0.25) | A(0) | B(0.25) | B(0.5) | B(0.75) | B(1) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| R3DEV | 0.5362 | 0.5304 | 0.5174 | 0.4972 | 0.5421 | 0.5450 | 0.5420 | 0.5307 |
| FRESHDEV | 0.4821 | 0.4687 | 0.4423 | 0.4130 | 0.4923 | 0.4849 | 0.4773 | 0.4702 |

The five PDF cases at V0 on R3DEV:

| Case | Rank |
|---|---|
| C1-04 | 2 |
| C1-10 | 1 |
| C1-01 | not in the pool |
| C2-08 | 2 |
| C3-04 | 7 |

## Interpretation
* **Family A: `pop_e1` carries signal within isomer groups.**
  * Damping lowers MRR@25 monotonically in λ, in every class. The only exception is +0.0018 for class 1 at λ = 0.75.
  * The more-documented isomer is more often the truth. C2-08, where the prior picks the wrong isomer, is the minority
    pattern.
  * The class-2 gain from dropping `pop_e1` entirely in the PDF (45 views) moved only 2 views. The full drop was not
    tested on R3TRAIN; the narrower A(0), which removes only the within-group spread, already costs class 2 −0.050
    there.
* **No grid point reaches V0 + 0.005 on R3DEV or FRESHDEV either.** This is descriptive only; the decision rule was not
  re-applied there. It shows the outcome does not hinge on R3TRAIN possibly overlapping with ranker training.
* **Family B is a trade-off, not a gain.**
  * Class 3 rises monotonically, by +0.017 to +0.062.
  * Class 2 falls faster, by −0.016 to −0.106, and class 1 falls by −0.006 to −0.035. On R3TRAIN the class mean
    drops at every α.
  * The gate opens in about 60 % of all views, which is too broad.
  * Part of the class-3 gain is probably the HX-00b harness choice: the class-3 truth enters with `coconut` = 0, and the
    spec models do not use `coconut`. It is not known whether the hidden test resembles this.

## Deviations from the prereg
* **Isomer-group merges across formulas were not counted.** The kernel did not read a formula column. Group statistics
  stand in for the count: R3DEV has 28,028 groups, 17,915 of them with more than one candidate (median size 2).
* **Some prereg metrics were not computed.** These are the CI, the truth up/down counts and the variant ranks of the five
  cases. They apply only to read variants, and no variant was read.

## Follow-up
None before the freeze. A narrower label-free gate for B would need a new registration and an unseen read set. The grid
class means on R3DEV and FRESHDEV are now known.
