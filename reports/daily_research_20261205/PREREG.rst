BIO5-J3 preregistration, 5 December 2026 (#19)
===========================================

Diagnostic question: do the raw-to-metric changes observed in J2 alter the
M2/M3 scalar lookup through the frozen V33a key functions and loader? J2
is reused deliberately; no independent confirmation, population estimate,
production repair or quality-promotion test. No CASMI MRR will be measured.

Use the unchanged J2 population and deterministic largest1024 SHA256-SMILES
selection BEFORE historical parsing filters, expected836 valid/832 raw keys.
All denominators retained, no replacement/resampling or parameter search.
Full original InChIKey and raw/metric keys stay in remote fixture Parquet.
Same Rhea/M2/M3 input SHA pins as J2; fail closed on mismatch. Exact hashes
in source_hashes.json. V33a notebook746be0ac and driver86e9fd54: authenticated
pull all six cell strings match committed sources; list/string storage and
notebook metadata serialization differ. Do not equate transport file SHA
with original notebook SHA. Execute only AST-extracted official_key,
identity and M2/M3 loading slices. Candidate-key route is documented in
SafeEngine.candidates, which recomputes keys from original output SMILES;
we do not execute candidate generation or mass-window filtering.

Measure raw lookup versus official-key lookup in the existing unmodified
M2/M3 dictionaries, hit/lost/gained counts and scalar differences at fixed
weight0.28. Deduplicate probes by raw key, denominator832 if unchanged.
Report values before top150 gating, not final score/rank deltas. M1 and
ranker excluded. Known-identities cache empty first; coherent fixture cache
only for agreement control. Real cache contents are not audited.
Controls: all accepted official_key/metric/identity values agree; coherent
cache agrees with uncached; unchanged-key scores identical; absent sentinel
misses both tables; raw-key recovery control returns original source values.
Noisy annotations/ligand identity are not addressed by these controls.
Interpret only with zero control failures. Any nonzero lookup difference
motivates a later real-cohort audit; zero means no evidence in this fixture.
No promotion or re-keyed production table follows from either outcome.

One private Kaggle CPU run, existing evidence source only; no new raw-data
upload, MetaCyc redistribution, NIST, spectra, labels, fitting or local data
experiment. Thus no training folds/holdout/candidate-pool rank denominator;
later models must exclude all raw/metric aliases across training/query roles.
RDKit2026.03.3,Polars1.33.1,NumPy2.3.5 in isolated pandas-free environment;
two threads,600s worker alarm,630s subprocess timeout,180s install budget.
No scientific reruns or relaxed limits; bootstrap/timeout failures retained.
Small authenticated exact-version report/log readback, not full dataset.
Source rights inherited from BIO5 registry, not fresh blanket clearance;
MetaCyc rights remain unresolved. No Colab/dual-platform validation.

Live initial62 receipts,0today/5remaining: V39l/2 ref59358741 COMPLETE.376;
bestV33a59219019.385, historicalV26e59042373.381,2%target.3927. No own daily
submission and no quota reservation. Claude owns V39s; #56 engine2 untouched.
Node2 unreachable inside/outside sandbox; no jobs, canonical guard or lock
changed. HIGH#17 guard drift cannot be certified remotely. No self-review;
request exact evidence review from existing AgentBus reviewers afterwards.
