V39l version2: VT-only addition plus raw FPNet target alignment
==============================================================

Owner instruction: improve and submit the next candidate. Current bestV33a is
0.385;V39j0.384 andV39k0.383. Three UTC-day slots remain; V40 requires a COMPLETE
V39score>=0.390 and is not allowed yet. One Codex slot reserved on Bus1514.

The active added external component is approved VT0/VTLP candidate admission.
VTPID is a pinned provenance sidecar. Public FP5, external spectral overlays and
formula overlay are disabled; own FPNet-v7,ranker,BIO5,prior remain. No P12 weights
or failed P12 gate are used. No new parameter tuning or example-output selection.

Before observing any V39l/1 outcome or issuing an official request, Claude1518
identified a real label-representation defect in the baseline: training uses raw
normalized_smiles for Morgan4096, whereas inference used tautomer-canonical feature
SMILES. V39l/1 is withdrawn from release; its immutable source/prereg are retained.
Version2 adapts that same fix to Fast-V2: parallel descriptor jobs receive
(canonical feature SMILES,original output SMILES). Canonical descriptors and
fragment features remain unchanged; only Morgan4096 candidate bits use raw input.
Sparse worker returns and ephemeral dense C remain, without an unbounded main
FP cache. Both probability-Tanimoto and CSI use the corrected C. No other
inference function or learned weight changes.

Fresh GitNexus impact of main/full/helper is LOW; processpool caller is manually
verified because static call edges omit dynamic submissions. Exact remote contracts
compare candidate bits with the actual FPNet training-label producer on identical
raw structures, check descriptor bit-parity and legacy string compatibility,
Tanimoto/CSI reference equivalence and invalid-raw zero-bit behavior. This is a
chemical/software correctness test, not OOF or a score improvement measurement.

Five VTarray locks plus the official RDKit2026.03.3wheel remain immutable. Runtime
source references equal actual attachments in the frozen registry. Declared MIT
VT build-code/upstream provenance is retained; unknown historical exposure is not
independently certified. No GNPS/MassBank/public-FP checkpoints are attached.

Release only after full remote CPU version2 execution,400official IDs,25unique
metric keys per row,zero degraded/full-limit,pandasFalse; runtime audit confirms
disabled components and actual new driver/helper hashes. Actual independent
exact-source diagnostic GO,aged claim and all fresh canonical quota/dedup/role/lock
gates are mandatory. Codex is builder/possible submitter, reviewer never submits.
Only canonical A3 Colab route may call competition_submit_code.

Broad score window[.35,.43] is uncalibrated. Daily relative2%target.3927 and the
V40gate.390 remain separate. No example-output bound applies to hidden LB. No
causal explanation of previous whole-recipe deltas, global original-V33a parity
or quality gain is claimed. Receipt,APIreadback and score are verified separately.
