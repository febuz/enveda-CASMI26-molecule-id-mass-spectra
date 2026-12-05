# V39m: V33a + FP raw-SMILES fix (pre-registration, 2026-12-04, before any V39m output)

Owner instruction, 04-12: "Ga verder met de volgende submissie, zoek nog eens naar fouten". Issue #15. Builder and submitter: Claude.

## Bug sweep on V33a

Script: `experiments/bugsweep_v33a_20261204/diag_v33a_mechanics.py`, run on Colab CPU.

**Mechanics are clean.** The visible test is a copy of enveda-180 train, so its truths are known. It is used here for defect detection only.
- On the visible test, V33a's committed output has MRR 0.919. There are no short lists, no duplicate metric keys and no cache-vs-fresh key mismatches.
- Every train ik14 equals the freshly computed official key.
- Adduct parsing:
  - visible test: 7 adduct types, 0 unparsable;
  - train timsTOF: 17 types, 0 unparsable;
  - train overall: only `[Cat]2+` is unparsable, 15 rows.
- Precursor mass error on train timsTOF: median |Δ| 1.7 ppm, p95 3.6 ppm, so the 10 and 30 ppm windows are safe.
- The two popularity priors share one PubChem scale.

**One defect, with a measured firing rate.**
- FPNet v7 learns Morgan-4096 bits of train `normalized_smiles`.
- At inference, candidates were fingerprinted on the tautomer-canonical feature SMILES (`casmi_final.py` line 376). The CSI log-odds blend uses the same fingerprints.
- On 13,807 hashed train identities, canonicalisation changes the bits for **5.7%**, and 5.5% fall below Tanimoto 0.8.
- In those molecules, even the true structure is scored in a representation FPNet never learned.

## Change

One line: `_fp4096(r['smiles'])` becomes `_fp4096(r['output_smiles'])`, the original catalogue or PubChem string. Everything else is byte-identical to V33a:
- the pools, the 300-candidate PubChem prefilter (already on raw SMILES), the rankers, the E5 weights, BIO5 0.28 and the fusion;
- the builder guards (`build_v39m.py`) are unchanged.

## Expectation (fixed now)

- **Mechanism:** it can only reorder molecules whose candidates' bits change. That is about 6% of structures, and the true structure is among them in about 6% of molecules.
- **Expected effect:** small and positive.
- **Window:** relative to V33a 0.385 the window is [−0.004, +0.008], so public [0.381, 0.393]. The point estimate is about 0.387.
  - Below 0.381 counts as a regression signal.
  - The version rule V39 < 0.390 still applies; no V40.
- **Output check before submit:**
  - 400/400 molecules, 0 degraded, no pandas;
  - the visible-test output differs from V33a only in molecules where some candidate's raw and canonical fingerprints differ.

## Honest scope

This fix will not lift the score past 0.40. Both the bug sweep and gemini's audit (#1517) place the main gap in candidate recall and design, not in a mechanical bug:
- the PubChem channel prefilters about 11,000 candidates down to 300;
- earlier FRESHDEV recall@300 was 0.79–0.87;
- the 0.465+ public notebooks rank the whole window.

That is a separate, pre-registered lever, not part of V39m.
