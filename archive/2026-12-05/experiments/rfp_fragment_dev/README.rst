R+fp fragment attribution on natural-product development data
==============================================================

The sole intervention is the previously frozen V5 fragment rule: when no
candidate in a query has direct-library similarity ``dmax >= 0.70``, add
``0.25 * clip(z(v2_int12w), -2, 2)`` to candidate scores. This is tested
without changing the rule or ranker against four factorial arms:
``R+fp``, ``R+fp+frag``, ``R+fp+pop``, and
``R+fp+pop+frag``. The fixed popularity weight is 0.15.

Only the 300 NP DEV identities from the v4 panel are loaded. The already
inspected HOLDOUT is not read. Class 1 has 150 eligible identities; classes
2 and 3 have 300. Clean and perturbed spectra are paired. The ranker uses
the three frozen R+fp LightGBM seeds from the completed v4 analysis and
fold-safe fingerprint features. Scores are evaluated by MRR@25, top-1,
recall@25, and 4,000 identity-level paired bootstrap replicates.

Before seeing the result, the go/no-go rule is: adopt the fragment addition
only if the lower 95% paired interval for MRR improvement over R+fp+pop is
positive, the clean class-1 MRR loss is no worse than 0.005, and the
perturbed MRR difference is not negative. A significant gain here remains
development evidence and requires an independent confirmation panel before
production promotion. Fingerprint RMSE cannot change in this score-only
ablation and is not measured.

Kaggle kernel: ``develuse/casmi26-rfp-fragment-dev``, private, CPU,
internet disabled. Version 1 failed on an assertion because the upstream
evaluation artifact also includes S1 continuity identities; version 2
filters to NP DEV explicitly. Both attempted runs are retained in the
remote kernel history.
