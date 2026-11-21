Scaffold exposure audit
=======================

This Kaggle CPU job computes metadata only for the 300 NP DEV identities
and 1,117 NP TRAIN identities actually used by the frozen v4 ranker.
The panel has 1,200 TRAIN identities, but 83 groups without a correct
candidate were filtered before ranker fitting. It loads
normalized SMILES from the competition training parquet, canonicalizes
ring scaffolds with pinned RDKit 2026.03.3, and computes the maximum
Morgan radius-2 Tanimoto similarity from each DEV identity to a TRAIN
identity. Exact identity overlap is an assertion. Acyclic structures are
reported separately because a single empty Murcko scaffold would
falsely group unrelated chains.

The output is a per-identity parquet and aggregate JSON. It never
reads the reserved HOLDOUT, does not inspect hidden competition labels,
does not score a new model, and cannot on its own prove generalization.
It gives a source-exposure check for designing a later scaffold-held-out
validation panel.

Private kernel: develuse/casmi26-scaffold-exposure. The notebook
installs the pinned RDKit wheel offline and runs in the isolated
runtime used for the v4 harness.

Version 1 used all 1,200 TRAIN panel identities and was superseded.
Version 2 restricts the reference to the 1,117 identities with a
positive training candidate; the performance notebook asserts this
corrected version before scoring strata.

The performance follow-up compares frozen V4 to frozen R+fp+pop on
the same NP DEV queries. It reports MRR@25, top-1 and recall@25
for seen ring scaffolds, unseen ring scaffolds and acyclic molecules,
in clean and perturbed conditions. Version 3 adds 4,000 paired
identity bootstrap draws within each stratum. This is exploratory
development evidence and cannot promote a model by itself.
