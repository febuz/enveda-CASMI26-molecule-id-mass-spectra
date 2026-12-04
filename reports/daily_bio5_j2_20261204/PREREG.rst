BIO5-J2 fixed-sample identity diagnostic (#19), 4 December 2026
============================================================

Mechanism: direct raw InChIKey14 joins may partition compounds differently
from RDKit2026.03.3 no-stereo then canonical-tautomer metric keys. This may
change biological annotations, but does not establish a CASMI ranking effect.
J1 stopped at600s without a full census; this is a NEW sample diagnostic,
not its successful completion or permission to extend its compute budget.

Population: frozen Rhea reaction components, exactly the1024 largest SHA256
SMILES hashes, descending BEFORE historical parsing/wildcard/>=4heavy-atom
filters. No replacement for rejected strings. Keep input/sample hashes and
full original InChIKey. First128 accepted strings receive idempotence control;
all accepted receive stereo-only-prefix invariance/full-key-prefix control.
Both controls must have zero failures. Fail closed on input or RDKit mismatch.
No alternate sample or parameter search if negative. No population confidence
interval, full-census absence, disjointness from J1, or biological effect claim.

Input pins: existing BIO5 kernel output only; Rhea2527ca690b774dec931fc509814c1b38f8fae95650cbccde3539e7bd6217ff54;
M2a898a78c2e61c46c175ae6914d9251a10a76bb7ff6466b94d90a880f40509e9c;
M376b8e63266525f6ab2cd75b508d400cbd38a0e9f1d4c4ee1c73e99576e62cb01.
Exact worker/notebook/metadata SHA in source_hashes.json. Inherited source
registry is not fresh rights clearance. No MetaCyc, NIST, new data upload,
competition train/test/answers, measured spectra or model fitting. Rhea
reactions, M2 orthology and M3 protein-associated annotations remain distinct;
AlphaFold folds are not measured small-molecule spectra or ligand identity.

Denominators: all source strings,1024 selected, valid/filtered sample strings,
unique sampled raw/metric keys, changed strings/raw keys, within-sample
splits/merges. M2/M3 joins and annotation disagreements restricted to sampled
mapping; unobserved table keys are NOT globally unmappable. Any nonzero
partition difference motivates separately registered fold-safe studies only.
Zero difference gives no support in this sample, not the whole source.

No training/folds/candidate pool/MRR denominator apply. Later promotion must
freeze a current baseline and group all raw AND metric aliases across every
training/query/candidate role with negative controls and independent review.

One private KaggleCPU run; no GPU/Colab/local data experiment. Isolated venv
without pandas; RDKit2026.03.3,Polars1.33.1,NumPy2.3.5. Two CPU threads,
600s worker alarm,630s subprocess deadline,180s install budget. No retries
that change science/sample/limits. Small report/input/log readback only;
structure mapping Parquet stays remote/research-only. All failures recorded.

Diagnostic only; no competition submission/slot, quality promotion, new
numbered book or dual-platform claim. Existing independent reviewers review
exact evidence. No other jobs/guards/scheduler changes. HIGH#17 guard split
and fixed-example-bound scope remain unresolved release concerns.
