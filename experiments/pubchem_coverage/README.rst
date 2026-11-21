PubChem mass-window feasibility audit
=====================================

This is a fixed, label-blind retrieval over all 300 NP DEV query masses.
The query mass is reconstructed from the already frozen candidate
features (candidate exact mass and absolute mass error in ppm), with
the sign selected by agreement among all candidates. It does not
use a target formula, target SMILES, or target key to generate
candidates. The target key is checked only after retrieval.

Search the 105.9 million PubChem tier and its delta/growth supplements
at 10 ppm and at the incumbent production window (30 ppm with a 3 mDa
floor). Count raw InChIKey14 matches and candidate pressure both for
all 300 identities and for the 23 missing from the incumbent catalog.
Raw keys are a lower-bound diagnostic because the competition metric
canonicalizes tautomers; this stage does not canonicalize every
retrieved SMILES. Version 3 also checks the original source-SMILES
InChIKey; version 4 checks the source structure's exact mass as a
post-retrieval diagnostic. Candidate presence is not MRR improvement.

The run uses the publicly available PubChem structure/mass arrays
from dmitriigluzdov/casmi26-pubchem-popularity-prior. No local
training data or large dataset files are downloaded. The Kaggle
notebook runs privately on CPU, offline, with pinned RDKit 2026.03.3
via the v4 isolation runtime. HOLDOUT is never read.

The go/no-go for a later ranker experiment is: at least one of the 23
missed targets must be recovered at a reasonable candidate count.
If no target is recovered, prioritize precursor/adduct and
formula consistency diagnostics. Even with recovered targets, an
actual MRR/top-1 ablation across *all* DEV identities, followed
by an independent source panel, is required.
