# Family-normalised voting councils

Three planned councils: empirical library/DreaMS; inverse FPNet/CAS9/JESTR;
forward ICEBERG/GLACIER/FraGNNet/FIORA. Source eligibility and exact-version
quality gates must be supplied by callers; listing a model here enables nothing.

`voting.py` is a pure ranking combiner. It receives canonical metric keys from
upstream validation, preserves their entire union, and only exposes a top25 view.
Variants share a family weight, families share a council weight. Uniform RRF
uses k30. Baseline is only a fallback/tie order, not an extra unbounded vote.
Constant-score experts should abstain before their ranking is passed in.

`protocol.json` defines the three planned council presets. `replay_prereg.json`
freezes the first narrower real-data replay: anchor V26e vs ICE/GL forward
council. It is not a test of all proposed models, class1 or candidate expansion.
Its equal-weight configuration failed against baseline and is not promoted.
The contract kernel passed10 tests. See the report in
`docs/VOTINGPANELS_EN_KLASSEMETRIEKEN_2026-12-04.md` for exact results.

A source database is a proposal source, not automatically a model voter.
ICEBERG cached/live predictions share a family. No novelty labels or answer
structures enter the combiner. Learn any later router on identity-grouped OOF,
and confirm on fresh canonical identities. Do not tune on example test data.
