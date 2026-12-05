Owner-approved external input integration (issue #48, 3 December 2026)
===================================================================

This isolated research profile implements actual supplemental inference:

* Official RDKit 2026.03.3 wheel, chosen by Python ABI and installed offline.
* GNPS provenance library: precursor/adduct-gated, one-to-one peak cosine;
  per-record source/licence retained. The owner-cited exception covers only
  the 117 GNPS-NIST14-MATCHES records in this exact full variant.
* Harmonized MassBank: precursor/adduct-gated retrieval, ND records excluded.
  rebuild_massbank.py supplies a deterministic replacement build from a clean,
  pinned MassBank checkout, with source-file hashes, licences and fingerprints.
  It is not a byte-identical reconstruction of an unpublished historical script.
* Fold-safe FPNet: original architecture/preprocessing and 10,226 selected bits
  from a 16,551-bit composite fingerprint. Scores are computed in this own bit
  space, not averaged with our 4,096 Morgan probabilities. Safe tensor loading.
  Public fold-0 split supports only checkpoint 0 for its held-out identities;
  NP identities are excluded by all five checkpoints. No assumed fivefold OOF.
* VT0: memory-mapped sorted mass search; bounded 256-candidate prior shortlist.
  VTLP: published float16 e1 logits; separate prior evidence in rank fusion.
  VTPID: explicit pid join against the frozen original pool, not implicit row
  indexing. Published export scripts and all consumed arrays are hashed.
* NP panel: separate validation notebook; not an inference attachment. Its
  reused train identities and publisher audits are not independent validation.

The private integrated notebook recomputes its V39e/1 baseline on the current
input, then writes a new submission, details and matching audit. It never uses
cached test predictions. The baseline's existing source dependencies remain
visible and are not independently recertified by this integration. The production
submission guard is unchanged. No competition submission is made by this work.

Version pins and residual dependencies
-------------------------------------

See reports/approved_inputs_20261203/dataset_versions.json. Active versions:
RDKit 1, GNPS 1, FPNet 5, MassBank 1, VT0 1, VTLP 2, VTPID 1, VT code 3,
parent pool 1; validation panel 10, vendored architecture 4. VT upstreams include
the v4b derive transforms, PubChem popularity prior and RDKit NP_Score. The panel
is a historical holdout dependency of VT training, never loaded for inference.
Publisher build code uses pandas; we do not execute it. Our adapter, validation
and rebuild use Polars/Arrow and NumPy without pandas dataframes.

The owner's named-source authorization is recorded as such; host discussion
clearance was supplied by the owner and is not represented as a new independent
host certification. Remaining published limitations include nondeterministic
parent selection for about 1.1 percent of multi-route VT rows and MPS retraining
drift. Byte hashes freeze current files but do not by themselves prove training
exclusion or semantic alignment of a future regenerated tier.

Build / validation
------------------

  python experiments/approved_inputs_20261203/build_notebooks.py smoke
  # Run on Kaggle CPU; retrieve approved_loaded_inputs.json and approved_wheel.json.
  python experiments/approved_inputs_20261203/build_notebooks.py integrated

The integrated build refuses to proceed without the frozen discovery manifest;
its runtime rejects absent or changed file hashes. Discovery is confined to the
explicit functional fixture. Fixed RRF weights (baseline 1, libraries 1,
virtual prior .25, FP 1, denominator 60) are research defaults, not optimized
on the visible test. The complete baseline-plus-integration notebook still needs
an exact-source full execution and grouped OOF/holdout comparison before release.
Functional fixture success is not a leaderboard score or evidence of .57.

Evidence notebooks: schema-probe/1, functional-check/2, panel-validation/2 and
source-contracts/3, all develuse/casmi26-approved-* on Kaggle CPU. Current exact
statuses, source hashes and limitations are in the reports directory and registry.
