Mass and adduct diagnosis
========================

This is a post-hoc diagnosis of the 300 NP DEV queries and the 23
current-catalog misses. It reads the already frozen query mass from
the PubChem coverage audit and all source structure/formula/adduct
variants for those same identities. It compares their exact masses
to the production 30 ppm or 3 mDa window. It does not generate
candidates or change a score using the true structure.

Interpretation: a target outside the mass window cannot be recovered
by simply adding a larger same-window structure catalogue. A
formula/SMILES disagreement may indicate source annotation or
normalization trouble; an adduct-specific neutral-mass discrepancy
points to precursor/adduct handling. The source training parquet
can contain multiple rows per identity, so the audit uses the
minimum discrepancy over its distinct structure and formula
variants rather than one arbitrary row.

The Kaggle run is private CPU, offline, pinned to RDKit 2026.03.3,
with HOLDOUT unopened. Diagnostic labels cannot be incorporated into
competition inference or candidate generation.
