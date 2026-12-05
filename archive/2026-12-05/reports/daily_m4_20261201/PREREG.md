# M4 source/split feasibility diagnostic — issue #19
Registered 2026-12-01 before execution. Diagnostic only; no promotion candidate.

Mechanism: atom-neighbourhood features and aggregated pathway prototypes may encode held-out molecules when built before splitting. A split of compound–pathway pairs does not establish generalization to unseen metric identities. Our counterfactual measures alias leakage under source-ID folds and removes the entire metric identity before pathway support construction.

Frozen inputs: existing node2 MetaCyc.zip SHA256 3ebdb2cb018f5eac53b03a741cd3f75cb0f91b01233538abbb5574b26b0e1de8; compound–pathway JSON b9cf6fd3d879f2152d23ce14e92274a045e56eda1cb27fa52789387af86b4d1f; existing normalized research-only Parquet (hash recorded at run). RDKit 2026.03.3, stereo stripped before tautomer canonicalization. Preserve source ID and full original InChIKey alongside metric key. No spectra, NIST, CASMI labels, example answers or holdout labels are read.

Population: all valid normalized source records; denominator is unique metric identities, with source rows and identity–pathway edges separately counted. No candidate pool is expanded, no ranker is fit, no MRR is calculated. No development/holdout selection.

Protocol: deterministic five folds, SHA256('M4-20261201:'+metric_key) modulo 5. All aliases share a fold. Compare source-ID hash folds as an intentionally unsafe control. Construct unique identity–pathway edges and training-only pathway support in every fold. Retain full-key/source-level annotations; union at metric-key level is flagged as ambiguous when source annotation sets disagree, not asserted to be stereochemically valid.

Negative control: fixed seed 20261201 permutation of whole pathway annotation sets across sorted metric identities, preserving per-pathway global support and per-identity annotation-degree distribution. Report changed annotation sets and support conservation. No biological inference from this control alone.

Pass: exactly 9,005 identities/9,839 valid rows; zero held-out metric identities in every training edge table; source/full keys preserved; permutation preserves pathway support; at least one annotation set changes. Failure stops downstream feature use. Report alias collisions and annotation disagreement without preselecting a favorable threshold. The authors' CV is statically audited, not reproduced, and no claim that its stated task is invalid follows from our different exclusion requirement.

Runtime: node2 CPU, two Polars threads, nice 15, hard timeout 180 seconds; no GPU or other jobs changed; isolated environment without pandas. Outputs stay research-only on node2; only aggregate evidence/code hashes return locally. Unverified underlying MetaCyc rights block competition upload, derived model release and redistribution. Figshare CC BY metadata does not resolve inherited terms.

Downstream ranking remains separate: freeze V26e; exclude held-out identities/canonical aliases from library, source prototypes, vocabulary and scaler fitting; use grouped OOF spectrum-derived pathway posteriors, matched M1/M2/M3 controls, degree-matched permutation and spectrum swap; fixed unseen confirmation only after DEV gate. Training-only pathway support alone is constant across query candidates and is not an independent ranking feature.
