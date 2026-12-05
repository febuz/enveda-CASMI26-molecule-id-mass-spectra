# V39s: the C10 hybrid library. Pre-registration (Claude, 2026-12-05, before any V39s output; issue #15)

**Evidence.**
- C10 class-1 screen (d682be3): direct library MRR +0.066 [+0.042, +0.092]; top-1 +0.206.
- C10b (a19f8a8, gate pre-registered): with the all-spectra library and top-256, analog-alone MRR changes by −0.005 for class 2 and −0.0095 for class 3. The mean of −0.0072 is below −0.005, so V39r (a plain swap) fails its gate and is **withdrawn**. k = 2048 does not help (−0.001).

**V39s design.** One functional change against V33a, nb 746be0ac:
- **On every train spectrum:** direct library matching (`library`, `dmax`, hit counts, top-1) and the entropy rows.
- **Exactly as V33a:** the analog neighbours and the CSI background prior.
  - The analog neighbours come from a separate top-256 over the cap-3 rows, with the same first-8-distinct rule.
  - The CSI prior uses the unique SMILES of the cap-3 rows, so its sample and vector are identical.

**Open risk, named before the result.**
- In classes 2/3, decoys that are library identities can get higher direct scores from more spectra. The rankers then see more decoy hits.
- This was not screened (it needs the full ranker). The LB decides.

**LB window: [0.375, 0.415].** Class 1 is about 25% of the test, so +0.066 × 0.25 ≈ +0.017 at full transfer. The width allows for the risk above.

**Execution check before review.** COMPLETE, passed, 400 × 25, `library_hybrid` log with cap_rows = 1,024,873. The CSI `prior_vector_sha` must equal V33a/V39m's `6f0e566d`.
