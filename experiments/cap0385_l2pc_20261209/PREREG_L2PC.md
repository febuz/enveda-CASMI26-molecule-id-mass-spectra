# PREREG Finalist-1-Safe-L2PC (cap-0385, Claude, 09-12-2026, written before the Kaggle build run)

## Question
Is the Safe family capped near 0.38 because the right structure never enters the candidate pool? Safe keeps
300 PubChem rows per molecule. It picks them by z(FPNet probability-Tanimoto) + 0.1 z(pop), out of a ±10 ppm window
with a median of about 10,700 structures. Hidden-test facts: all molecules are Bruker timsTOF, and about 12 % can be
solved from the library (V39ab LockOnly 0.120).

## The single change versus Finalist-1-Safe-L2Lead v1 (ref 59597225)
The PubChem prefilter score `sc` becomes the L2_tims score. The model is the same deploy checkpoint `tb_scorer.pt` that
Stage 8b uses; the dataset is already mounted. The fingerprint is the "fast" variant: stereo removed, no tautomer step,
Morgan r2 2048. Unchanged:
- the ±10 ppm window;
- the 30k rule;
- K2 = 300 rows;
- the 75 slots for undocumented rows;
- `engine.candidates`;
- every downstream stage (E5, L2 hub, finalize with leader `ev_dual_neural`, gate 999).

No new inputs. Build: `build_l2pc.py` (exact-once anchors in `l2pc_patch.py`); manifest `build_manifest.json`.

## Offline evidence (node2, fold-0 L2 bundle, 150 fold-0 validation timsTOF identities never seen by that model)
| run | window centre | featurisation | MRR@25 L2 alone | recall @1/5/25/100/600 | seconds |
|---|---|---|---|---|---|
| E1 | true mass | kit (tautomer) | 0.4921 | 56/96/129/145/149 | 5390 |
| E1b | true mass | fast | 0.4939 | 57/97/129/145/149 | 1252 |
| E1d | notebook mass anchor | fast | see e1d json | (pending at writing) | |

- Mass anchor on these timsTOF spectra: median |error| 1.82 ppm, none above 5 ppm, so the ±10 ppm window holds the truth.
- Pool = the whole PubChem window plus the other train identities in the window (catalogue distractors).
- Pop-only order: MRR 0.0013.

Implementation parity (`test_l2pc_parity.py`): the patched helper text must score windows like the kit `Scorer` on the
same fingerprints, with max |diff| ≤ 1e-3 and the same top-25 order. Result: `l2pc_parity_fold0.json`.

## Forecast (LB MRR@25, before the score exists)
- Upper reference, L2 alone over the full window: 0.12 + 0.88 × 0.49 ≈ 0.55.
- Lower reference: Safe v3 0.382, and L2Lead v1 once scored (window 0.34–0.48).
- The notebook fuses L2 with E5 and the other channels for ranks 2–25. E1 does not measure that fusion.
- **Window 0.38–0.55, central 0.46.**
- Read against L2Lead v1 (S):
  - L2PC − S ≥ +0.02: pool selection was a binding cap. The L2 prefilter becomes the default in the Safe base. Next
    knobs: K2, and a wider K for undocumented rows.
  - |L2PC − S| < 0.02: the pool is not the binding cap at K2 = 300. The fusion/leader (lane 1) is the lever.
  - L2PC − S ≤ −0.02: revert. Inspect the 75 undocumented slots and how E5 treats the new rows.

## Submission rule
At most one submission today (owner 09-12: "Doe 1 submissie vandaag"; the one owner slot is shared with Codex and the
lane-1 session; no second submission). Conditions:
1. the Kaggle commit run passes the canonical guard (dry-run all green);
2. the Alexander council review is read and none of its blockers is left unanswered;
3. the slot choice between candidates is agreed on the bus (#61), and the owner decides when sessions disagree.

Kernel `develuse/finalist-1-safe-l2pc` is new. Do not re-push `finalist-1-safe-l2lead` while its score is pending.

## Amendment RiskOn (2026-12-09T12:24Z, before any Kaggle run of it)
On 09-12 the owner moved the RiskOn >0.50 work from Codex to Claude lane 2. That gives a second candidate.

**Finalist-2-RiskOn-L2PC** (`build_riskon_l2pc.py`, sha 8a1c098e) is Safe-L2PC with the four RiskOn-RC9-10 v1 cells:
- K2 600, forward_topk 150, vt0_max_inserts 25, tail diversity on, OWN_ONLY False;
- gate 999;
- no c104 stage, so the class-3 top-1 loss Codex saw in ae1884c9 stays out;
- no third-party dataset mounted.

**Forecast**
- Expected difference from Safe-L2PC is small: E1 recall@300 vs @600 is about 147 vs 149 of 150, and tail diversity
  only touches slots 15–25.
- Window 0.37–0.55, central 0.46.
- RiskOn-L2PC − Safe-L2PC within ±0.01 counts as equal.

**Slot rule** (one slot today across all lanes):
- If both commit runs pass the guard, the slot goes to the candidate the Alexander council rates higher.
- If the council has not answered by 21:00Z, Safe-L2PC goes, because it is the smallest change over a scored base
  (L2Lead v1). RiskOn-L2PC then gets the next day's slot.
- The owner can always overrule this.
