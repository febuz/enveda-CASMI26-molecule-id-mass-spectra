# V28b exact-asset numerical parity review

Issue #15, 2026-12-01. This checks execution fidelity and cannot establish a
competition-score gain. The existing candidate and its weights are unchanged.

The previous report has Pearson 0.99999156 but median/minimum Spearman NaN and
`gate_K1=false`. Read-only inspection of its existing reference identified one
singleton among the fixed first 40 FRESHDEV queries. A singleton has no defined
rank correlation. No BLIND or HOLDOUT result is used here. Existing FRESHDEV
group IDs are retained for pairing only; no truth ranks or selection targets
are computed, and no group ID is passed to the model.

Repeat those 40 inputs on Kaggle CPU against the exact V28b asset (checkpoint
prefix 7687da0f, its manifest and overlay verified by SHA-256), with RDKit
2026.03.3 and MHA fast path disabled. Require every score finite. Report every
query, singleton and any other non-informative group explicitly. Compute median
Spearman only over groups with a defined statistic. Keep the original threshold
of 0.99; do not lower it based on the new outcome. Record top-1 agreement and
maximum absolute difference as diagnostics, without selecting a new model.

New inference runs only on Kaggle CPU. Node2 only exports the existing small
test input and reference arrays to a private dataset. No data/model restore or
model test runs on the laptop. This test never submits to the competition.

Amendment before the new exact-checkpoint read: v2 returned median 0.547619
against the mutable source file. The last A3 pool run overwrites that file and
uses checkpoint a4b9f066, whereas the candidate uses ep8 7687da0f. Do not treat
this comparison as an ep8 execution failure. Generate an immutable Colab GPU
fixture with the exact ep8 checkpoint and overlay on the same 40 inputs, then
compare on Kaggle CPU. Checkpoint, overlay, ordered SMILES and payload hashes
must match, and the fixture SHA-256 is embedded in the CPU check. Keep the same
0.99 threshold and report the singleton separately. No weights or test inputs
are selected using this repair. The original failed comparison is retained.
