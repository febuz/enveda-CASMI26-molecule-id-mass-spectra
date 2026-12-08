# BIO5-J4 frozen candidate lookup diagnostic — 6 December 2026

Issue #19, continued under #61 after owner closure. AgentBus claim 1805. This is a
diagnostic, not a promotion candidate, submission, training experiment or
independent confirmation of J3. Question: on an existing, reused FRESHDEV
PubChem candidate panel, how often do the V33a M2/M3 tables return different
values for the original raw molecular key and the competition metric key?

Frozen source files on node2 and SHA-256, checked before reading values:

* `runs/L350F/pqA5000_base_FRESHDEV_cands.parquet`:
  `312cca451a5a60f0fc5cccfac9e7c96693bbcb6c3ac9400ea08f944cdb3d9df1`.
* `runs/L350F/pqA5000_base_FRESHDEV_queries.parquet`:
  `e72b7ded1825f4e06c1e18d2a29f04ad16deff9294701f988679d6df4bf17bb9`.
* `runs/ideas/v33/m234/m2_enzyme_orthology.parquet`:
  `a898a78c2e61c46c175ae6914d9251a10a76bb7ff6466b94d90a880f40509e9c`.
* `runs/ideas/v33/m234/m3_molecule_alphafold.parquet`:
  `76b8e63266525f6ab2cd75b508d400cbd38a0e9f1d4c4ee1c73e99576e62cb01`.

Use the full fixed panel and report its selected candidate rows, distinct
SMILES, raw and metric keys and query counts. Read only `mid`, `smiles`, `RAW`
and the query `mid` list. Sort each query by descending RAW, with SMILES and
original row as deterministic tie breakers; report all panel rows and first 150
separately. RAW is an existing proxy and this is NOT production top-150 parity.
Missing, invalid and unscored groups stay in the query denominator. No labels,
RR columns, example-test answers, holdout data, spectra, weight selection or
model fitting. There are no learned folds; this diagnostic makes no unseen-
identity generalization claim. Any future fit must exclude all spectra, raw
keys and canonical aliases of each held-out metric identity before building
feature tables and must use grouped OOF and an untouched confirmation cohort.

Compute raw full InChIKey from the source SMILES, raw InChIKey14 and the metric
key after stripping stereo and canonicalizing tautomers using RDKit 2026.03.3.
Preserve full keys in memory and report aggregate collisions only. The original
M2/M3 loaders produce scalar dictionaries exactly as in the published J3
`production_slices.json`; report per-row raw hit, metric hit, gained/lost hit,
changed scalar and mean signed delta at the fixed historical weight 0.28. A
missing hit contributes zero. Separately count metric aliases with distinct
raw keys, and those whose raw keys have conflicting M2/M3 scalar values; do
not merge or overwrite any annotations. The pairwise counts have row and
query denominators and are not an MRR, candidate recall or leaderboard score.

Controls: input hashes and RDKit version must match; pandas must be unavailable
and unimported; no duplicate table keys (otherwise stop: loader order may
matter); unchanged raw/metric keys must have identical hits/scalars; an absent
sentinel must miss both tables; all candidate mids must appear in the frozen
query list. At least one query and one valid structure must exist. Any failed
control means FAIL and no substantive interpretation. Zero changes is an
observed result, not a reason to expand or retune. No threshold can promote
this diagnostic: even nonzero differences only motivate an independently
preregistered, fold-safe ranking comparison with conflict handling and rights
review. Freeze baseline, candidate pools and controls before any such test.

Run once on node2 CPU, two Polars threads, nice 15, hard timeout 600 seconds;
no GPU, no other job changes. Inputs remain remote; only aggregate report,
script and hashes are returned. Existing BIO5 inputs are research-only for
this measurement; no new source-policy or redistribution approval is inferred.
MetaCyc is not uploaded or used here, and underlying rights remain unresolved.
No Colab/Kaggle platform or official performance claim follows from node2.
