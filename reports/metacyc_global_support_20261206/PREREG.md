# M4 global-versus-fold support diagnostic, 6 December 2026

Issue #19 continued under #61; AgentBus claim 1814. Research-only diagnostic,
not an author reproduction, promotion candidate, or competition submission.
Question: for the previously frozen metric-identity folds, how much of a
globally built compound-pathway support table consists of held-out identities,
and how frequently does a held-out annotated edge contribute to its own global
pathway support? Global support is a proxy for exposure in the author's
pre-split pathway sums, not the author's atom-color feature values or CV split.

Inputs: typed identity-pathway annotations SHA256
`7a4e751331531ce45d9b821471cd060af1176ffd2c438e1ef522292650600077` and
fold support SHA256
`47e20900c28b0e00fb30870d9b94cf8a7d62a612fc602ad0f529af47cdfe2285`.
Both derive from MetaCyc archive SHA256
`3ebdb2cb018f5eac53b03a741cd3f75cb0f91b01233538abbb5574b26b0e1de8`;
existing research-only files stay on node2. For each of five previously frozen
folds, group all source aliases by metric InChIKey14 and union their pathway
annotations for auditing only, not as a claim of biological equivalence.
Compare count of global versus train-fold unique identities per pathway.
For all held-out identity-pathway edges report: edge denominator, count with
positive own contribution, singleton-global support, no training support,
mean and median fraction of support comprised of all held-out identities.
Also report the count of distinct pathways with held-out support per fold.
Report zero-edge identities separately; no CASMI candidate pool, labels,
spectra, fit, score or platform-parity claim. This reuse is not independent
confirmation. No model selection, threshold, parameter search or submission.

Controls: exact input hashes; 9,839 source rows, 9,005 identities and 126,256
unique identity-pathway edges; each metric key has one fold in 0..4; all raw
full keys remain unchanged in the input; each source record has typed curated
evidence. Recomputed global/train/held-out counts must match the pinned prior
support table in both directions for every pathway and every fold, and no
test identity is in the training identity set. Sum of held-out edges across
folds equals all unique edges. Any mismatch fails closed and precludes
substantive interpretation. Zero support or zero change is a valid result.

Once only: node2 CPU, pandas-free existing environment, RDKit 2026.03.3,
Polars, two threads, nice 15, 120-second timeout. Small aggregate report and
hashes only leave node2. Author code is not executed. MetaCyc item and
underlying rights remain unresolved; no redistribution or model assets.
This estimates membership exposure in the alternate grouped split, not the
degree of author-model leakage, the importance of its features, or CASMI MRR.
