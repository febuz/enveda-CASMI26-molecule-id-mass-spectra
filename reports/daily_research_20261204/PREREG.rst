BIO5-J1: official-metric join diagnostic, preregistered 4 December 2026 (#19)
============================================================================

Question: Does the recovered Rhea builder's direct InChIKey14 representation
partition compounds differently from the official no-stereo/canonical-tautomer
metric? Quantify alias merges, splits and conflicting M2 annotations before
any proposal to change biological features. This is a diagnostic data audit,
not a promotion candidate, a ranking experiment or a new biological prior.

Inputs: existing private develuse/casmi26-bio5-m234-evidence output only.
M2 SHA a898a78c2e61c46c175ae6914d9251a10a76bb7ff6466b94d90a880f40509e9c;
M3 SHA 76b8e63266525f6ab2cd75b508d400cbd38a0e9f1d4c4ee1c73e99576e62cb01.
Rhea reaction-SMILES bytes are hashed and frozen in remote inputs.json before
parsing; that hash is not yet known locally. Fail if required sources are
missing, ambiguous or either known artifact hash changes. Existing source
registry declares Rhea/SwissProt/AlphaFold/AlphaFill CC-BY4.0; this is inherited
provenance, not a fresh full rights audit. Read only Rhea SMILES and M2/M3;
no MetaCyc upload, no NIST, spectra, labels, hidden test or example predictions.

Population: all unique dot-separated reaction-side SMILES; same historical
filters (no wildcard, parseable, >=4 heavy atoms). Sorted complete census,
no label-based selection. Max 50,000 unique strings; 600-second worker limit,
2 CPU threads, no GPU, private Kaggle CPU, isolated venv without pandas.
RDKit exactly 2026.03.3, Polars/native Parquet, preserve original full InChIKey
alongside raw and metric InChIKey14 in remote-only mapping Parquet.

Denominators: report input reaction lines, distinct component strings,
valid/filtered strings, unique raw and metric keys; changed strings separately
from changed raw keys, raw-to-many-metric splits and metric-to-many-raw merges.
For each M2/M3 table report unmapped keys and mapped metric groups; identify
M2 annotation disagreement for primary_ec_class and is_secondary_metab_ec,
without silently merging conflicts. No CASMI recall, MRR or effect estimate.

Controls: all-valid stereo-removal-only key invariance; deterministic first
512 accepted strings ordered by SHA256, metric canonicalization idempotence;
assert retained full key prefix equals raw key. Zero control failures required
for an interpretable diagnostic. Structural partition difference >0 triggers
only a separately preregistered fold-safe join study; zero difference gives no
support for this mechanism within this census. Failures are reported as such.

No folds/training/candidate ranking apply to this unsupervised census. Any
later learning experiment must exclude all held-out raw AND metric aliases
in every role and compare to frozen V33a with grouped development controls.
Do not touch scored V33a, rejected C1/M4, running P12 or existing releases.

Publish small remote report/readback and negative results. No competition
submission or numbered book from this audit alone. Existing reviewers must
review exact evidence claims before manuscript publication. Current HIGH #17
guard divergence is separate; no guard is changed or bypassed.
