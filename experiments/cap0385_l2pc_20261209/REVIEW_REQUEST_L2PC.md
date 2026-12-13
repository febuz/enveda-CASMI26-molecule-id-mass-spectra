# Review request: Finalist-1-Safe-L2PC (Claude lane 2, 09-12-2026)

The owner allows one submission today and asks for an Alexander review.

## Questions
1. Do the offline measurements support an expected official LB above 0.50? Give a band and the main reason.
2. Does the evidence show the claimed mechanism, pool recall rather than ranking, or something else? What would
   falsify it?
3. Risks to rate:
   - the downstream fusion (E5 weight 0.24 vs L2 0.26 for ranks 2–25);
   - the 75 undocumented slots;
   - the Kaggle runtime;
   - distribution shift between the CV5 random molecular split and the hidden test;
   - how realistic the train-distractor pool is.
4. Is there a cheap extra check before the slot is used?

## Facts
**Hidden test:** about 400 molecules, all Bruker timsTOF. About 12 % can be solved from the library (LockOnly probe
0.120).

**Our scores:**
- Safe v3 0.382.
- Safe-L2Lead v1 (L2_tims leads rank 1) is submitted; score pending, window 0.34–0.48.
- Public TB stack 0.531: same kit model family, PubChem shortlist of 5000 plus a kit-scorer rank. We may not submit it.

**Safe PubChem channel today:** ±10 ppm window, median about 10,700 structures. It keeps 300 rows by z(FPNet
probability-Tanimoto) + 0.1 z(pop), including 75 undocumented rows.

**Change:** the same 300 rows are chosen by the L2_tims score: the deploy checkpoint Stage 8b already uses, with a fast
fingerprint (stereo removed, no tautomer step). See `l2pc_patch.py` and `PREREG_L2PC.md`.

**E1 harness:**
- Setup: CV5 fold 0, with the L2 bundle trained without these identities.
- Queries: 150 fold-0 validation timsTOF identities, with their own spectra in test adducts.
- Pool: the full PubChem window plus the other train identities in the window.

| run | MRR@25 (L2 alone) | recall@1/5/25/100/600 | pop-only order |
|---|---|---|---|
| E1 (kit fingerprint) | 0.4921 | 56/96/129/145/149 | 0.0013 |
| E1b (fast fingerprint) | 0.4939 | 57/97/129/145/149 | |

**Mass anchor** on these spectra: median |error| 1.8 ppm, none above 5 ppm.

**Projection:** 0.12 + 0.88 × 0.49 ≈ 0.55 as the upper reference. The notebook's fusion is not measured.
Pre-registered window 0.38–0.55, central 0.46.
