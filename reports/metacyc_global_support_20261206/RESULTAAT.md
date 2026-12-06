# M4 global pathway-support exposure — 6 December 2026

The preregistered node2 CPU diagnostic completed on commit
`13514cf888d883bf6ca6f8a0314d8b3e04ea6069` in 0.341 s of worker time.
Remote and local report SHA256:
`bcde1728d97d1e979c332f0acc3137d08d1de5a4493fbafba68bdc1605bab047`.
Input hashes and all five previously published fold support tables matched;
no held-out metric identity appeared in its corresponding training set.
RDKit 2026.03.3, Polars 1.33.1, pandas unavailable. No author code ran.

The 9,005 identities have 126,256 unique identity–pathway edges. Every one
of these held-out edges belongs to a pathway that includes that identity in
global support; this is a direct consequence of counting its annotation,
not an independently measured performance effect. The held-out-share mean,
weighted by held-out edges, is 0.2101, 0.2105, 0.2145, 0.2578 and 0.2285
in folds 0–4 respectively. These proportions include the entire held-out
fold and roughly reflect a five-fold partition; they are not the individual
query's contribution or model accuracy. Across folds, 39 held-out edges
have zero training-only support and 16 have global support of exactly one.
This compares support counts, not atom-color sums or trained predictions.

The authors constructed pathway sums before a compound–pathway row split;
this different identity-grouped counterfactual demonstrates why our
future features must reconstruct pathway representations within each
training fold. It does not establish a numeric leak, invalidity or inflation
of the paper's reported task. This diagnostic reuses previously analyzed
MetaCyc data; no CASMI candidate recall, ranking, MRR, labels, score gain,
Kaggle/Colab validation, source clearance or release follows. Underlying
MetaCyc rights remain unresolved. Independent evidence review requested.

Next: verify complete fold-safe spectrum/identity source lineage and
production-baseline parity before preregistering a ranking experiment; do
not promote support counts as a query-conditioned biological feature.
