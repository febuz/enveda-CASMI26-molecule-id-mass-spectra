CASMI26 handoff: remote execution and evidence
============================================

This repository belongs to Edwin Hauwert. Keep it private. Kaggle user:
``develuse``. No official submission score is implied by a completed notebook.

Latest state -- 17 November, after actual Colab execution
---------------------------------------------------------

The shared explained notebook ID 1qFsXLuBTQLX-5QSw6rxYFniqJbrZwfC3 ran on a
real Tesla T4 under ehhauwert@gmail.com. DreaMS FP32 and raw/head/hybrid
transformer numerical fixtures passed; FP16 errored and BF16 failed stability.
Private SynapseML/H2O/trained-checkpoint phases remain NOT RUN. Later private
access attempts failed SDK authentication and then secret-format validation.
The user reported a Google sign-out in another tab; browser retries and profile
switching stopped. The local Kaggle API still authenticates as develuse. Never
put the token into source or outputs. The official Chrome extension is installed;
desktop ChatGPT app binding is not yet verified.
Read docs/COLAB_LIVE_DEMO_2026-11-17.rst and the saved small receipts in
reports/progress_20261117/colab_public_v1/ before interpreting older pending
statements below.

The 1,536-grid numeric audit v1 failed; v2 passed all 36,864 checks after fixed
centering/tie handling. The frozen-cache reevaluation retained identical nested
scores and fold selections. No new fits or accuracy improvement from that
repair; no production promotion. See docs/NESTED_SCREEN_1536_2026-11-17.rst.

The updated Colab source handles missing/invalid private credentials with an
explicit NOT RUN receipt, tries the supported secret aliases, isolates SDK calls
and serializes SDK status objects correctly. It is source code, not proof of a
successful new Colab run. See docs/PRIVATE_ACCESS_REPAIR_2026-11-17.rst.

Catalogue research -- 17 November
---------------------------------

New catalogue research on 17 November: the mass-window scan of 18,030,902
PubChem/COCONUT rows completed on Kaggle CPU without pandas. The union verifies
201/332 structures versus 135/332 baseline: +66, or 19.88 coverage percentage
points. This is a lower bound on a reused diagnostic panel, not an MRR gain.
Kaggle source iteration 2 is notebook version 3. Version 1's final pandas guard
failed; exact source and failure are preserved and its per-identity CSV matches
the successful isolated replay byte for byte.

The fixed 5/10/20/30 ppm follow-up also completed. With a 0.003 Da floor, 5 ppm kept
all 201 verified hits and reduced query-candidate associations 65.40% on this
mass-consistency-preselected panel. Production tolerance/model remain unchanged.
See docs/RESEARCH_PRIORITIES_2026-11-17.rst, reports/progress_20261117/coverage_v2/
and window_study_v1/. Next: formula-hypothesis recall and raw-input MIST 4096
ranking, preserving the baseline catalogue union. The frozen design is
experiments/campaign_20261117/next_ranking_confirmation_plan.json.

Filtered diagnostic rows are research caches, not a universal catalogue for
production. Actual inference must filter the original full shards using its
own observed query masses.

Start here on another computer
-----------------------------

1. Clone ``febuz/enveda-CASMI26-molecule-id-mass-spectra`` and read
   ``AGENTS.md``, ``README.rst`` and ``VERSIONS.json``.
2. Install only control tools on the laptop: Git, Python and the Kaggle CLI.
   Authenticate with your own Kaggle credentials. Do not copy tokens into
   notebooks, command files, Git or documentation.
3. Open the existing private notebooks on Kaggle. Large data, caches and model
   weights stay there. The local scripts generate/upload notebooks and fetch
   small reports; they are not instructions to run model tests locally.
4. Confirm notebook version, source hashes and dataset manifest before comparing
   scores. Preserve every audit result, including unsuccessful experiments.

Kaggle jobs and their order
--------------------------

* ``develuse/casmi26-approved-model-preparation``: internet-enabled CPU job.
  Downloads the official DreaMS TorchScript checkpoint at a pinned HF revision,
  checks its published LFS SHA-256 and exports a model manifest.
* ``develuse/casmi26-approved-model-offline-functional-test``: offline CPU job.
  Depends on that preparation output, our assets dataset and the public
  ``rishavae/casmi-2026-candidate-database``. Checks baseline retrieval, DreaMS
  embeddings, a small illustrative fusion and streaming candidate retrieval.
  Its same-fixture neighbors are ONLY a functional check, not a quality score.
* ``develuse/casmi26-fragment-ablation-and-audit``: offline CPU experiment.
  Builds fresh features and evaluates a development-selected ranker on a new
  120-identity audit. Uses competition train data and our assets, not hidden
  test labels. Does not train neural models or consume GPU quota.
* ``develuse/casmi26-msg-model-artifact-preparation``: internet-enabled CPU job.
  Downloads official MIST MSG noaug, GLACIER MSG, a small MSG feature cache,
  and pinned source code. Validates publisher MD5 and records SHA-256.
* ``develuse/casmi26-mist-msg-offline-functional-test``: offline CPU job.
  Depends on the MSG preparation output. Tests one spectrum-only input batch
  with pretrained MIST; separately checks GLACIER checkpoint format.
  It does not yet test GLACIER forward inference or raw CASMI featurization.
* ``develuse/casmi26-colab-training-and-selection``: historical CPU Kaggle
  compatibility job / portable Colab training notebook. Long GPU training is
  enabled only in Colab. Original candidate ranker was not promoted.
* ``develuse/casmi26-offline-ensemble-inference``: production baseline,
  internet disabled. Writes ``submission.csv``. New research branches remain
  outside production selection until quality and platform checks pass.

Each URL is ``https://www.kaggle.com/code/`` followed by its identifier above.
Preparation internet access is separate from competition inference, which must
remain offline. All jobs are private. No automatic official submission occurs.

Remote control commands
-----------------------

The generated notebook files contain their shared source; uploading them does
not require local raw data or model weights::

    python make_integration_notebooks.py
    python make_mist_notebooks.py
    kaggle kernels push -p kaggle/casmi26-approved-model-preparation --timeout 3600
    kaggle kernels status develuse/casmi26-approved-model-preparation

Wait for preparation to be COMPLETE before launching a dependent offline job::

    kaggle kernels push -p kaggle/casmi26-approved-model-offline-functional-test --timeout 32400
    kaggle kernels push -p kaggle/casmi26-fragment-ablation-and-audit --timeout 32400
    kaggle kernels push -p kaggle/casmi26-msg-model-artifact-preparation --timeout 3600
    kaggle kernels status develuse/casmi26-msg-model-artifact-preparation
    kaggle kernels push -p kaggle/casmi26-mist-msg-offline-functional-test --timeout 32400

``kaggle_workflow.py`` wraps the first three jobs. Fetch only evidence files::

    python kaggle_workflow.py reports functional --version 1
    python kaggle_workflow.py reports audit --version 1

For MIST use an explicit small-file filter; do not download the weight outputs::

    kaggle kernels output develuse/casmi26-mist-msg-offline-functional-test/1 \
      -p reports/remote_runs/mist/v1 --file-pattern '^mist_functional_report.json$' -q

The Kaggle platform retains raw caches, predictions, model files and complete
output listings. The repository retains the small reports, source snapshots or
their pinned download instructions, and evidence hashes. Use versioned output
references (``/1`` etc.) for readback; never silently overwrite a historical run.

Metrics and comparison protocol
-------------------------------

The contest metric is mean reciprocal rank at 25. Higher is better. Record:
MRR@25, top-1, top-5, top-10, top-25, candidate recall, absolute and relative MRR
delta, per-cohort results, identity count and a paired confidence interval.

RMSE is not meaningful for this structure-ranking target. LambdaRank scores are
not class probabilities, so log loss and Brier remain null unless a separate
calibration protocol is fitted on development data and tested independently.
Neural fingerprint BCE/Tanimoto are model diagnostics, not contest MRR.

The old 156-identity cohort has been examined. It is now development data.
The new audit uses 60 natural-product and 60 synthetic identities, chosen with
seed 20261115; all 276 development/audit identities and metric aliases are
excluded from the reference spectra. The target structure remains in the
candidate catalog. This is retrieval validation, not de novo success.

Freeze ``frozen_plan.json`` before feature scoring and
``frozen_selection.json`` before computing audit metrics. Select feature family
and fusion weights using 3 grouped development OOF folds. Report the fresh audit
once and do not tune again on its outcome. A future model-selection cycle needs
another untouched audit or a nested validation protocol.

Compare models on identical candidates, reference exclusions and identities.
The v1 71-identity holdout and new 120-identity audit are different cohorts:
their scores cannot be used as a direct improvement delta.

An 80% gold probability is a target, not a measured result. Keep
``gold_probability`` null until an official score and a defensible calibration
to final private rank exist. A bootstrap interval on this audit is not a medal
probability. Public leaderboard cutoffs are dated targets and can change.

Platform and storage policy
---------------------------

* No further model/data tests on the laptop. Use Kaggle CPU for functional
  checks and CPU ablations. Use Colab for GPU training and heavy GPU preparation.
* Kaggle GPU quota is reserved for short compatibility and final inference
  checks. Both Colab and Kaggle runs must be recorded before claiming parity.
* RDKit 2026.03.3 is mandatory. Remove stereochemistry before tautomer
  canonicalization; compare the first InChIKey block and deduplicate top-25.
* DreaMS adapter currently accepts positive ``[M+H]+`` with precursor <=1000.
  Other modes/adducts need validated routes; keep the existing baseline fallback.
* MIST functional prediction uses 4096-bit output. Our old analogue baseline
  uses 2048-bit fingerprints. Do not mix them without the correct fingerprint
  specification and a candidate-side adapter. Raw CASMI formula/subformula
  assignment is not yet validated; never provide true held-out formulae as if
  the competition supplied them.
* External candidate IK14 labels are raw source identifiers. Recompute the
  official metric identity; a raw IK14 is not a scaffold identifier and may not
  match the tautomer-normalized contest key.

Local cleanup
-------------

``reports/local_data_cleanup.json`` records deletion of the reproducible local
competition downloads. ``reports/local_asset_cleanup.json`` records only cache
files whose hashes match the read-back Kaggle v4 manifest. Scripts, reports,
credentials and unrelated user documents were preserved. Future runs attach
the competition and private assets directly on Kaggle, rather than restoring
datasets onto this laptop.

``reports/local_coconut_cleanup.json`` also records deletion of the two cached
original COCONUT download archives after matching their recorded source hash.
The three ``cleanup_*.py`` files are historical, scoped maintenance helpers for
the original control host. Do not run them on a new machine; they are not part
of the model workflow. Large downloadable data belongs on Kaggle.

Open implementation work
------------------------

17 November update: the 1,536-configuration screen completed on Kaggle T4,
with 216 CPU fits and CUDA fusion. Nested MRR rose .579989 to .612596 but
the interval includes zero. See docs/NESTED_SCREEN_1536_2026-11-17.rst and
docs/PROGRESS_LAST24H_2026-11-17.rst. A frozen-cache numeric audit was submitted
as develuse/casmi26-frozen-fusion-numpy-cuda-audit/1. Collect its small receipt.
The shared Colab now has 31 explained cells. Its public DreaMS FP32 and untrained
transformer numerical execution was verified subsequently. Private access is
still unresolved in Colab. See the latest state above rather than interpreting
this older checkpoint as the current result.

Account notebook update: ten separate module files and a shared index now have
verified Drive readbacks. Modules 04/09/10 use develusey@gmail.com, as explicitly
requested. Colab execution remains NOT RUN; inspect
docs/COLAB_MODULAR_ACCOUNTS_2026-11-16.rst for links, assignments and honest
CPU/GPU scope. Do not ask again which account replaces the two work emails.

2026-11-16 update: SynapseML and H2O Sparkling Water now pass real Kaggle CPU
tests without pandas, including exact native/MOJO export parity. Their reused
external gains are not statistically established. See
docs/ADVANCED_ML_POLARS_SPARK_GPU_2026-11-16.rst.

The user subsequently requested background experiments on Kaggle, 100 improvement
hypotheses, measured accuracy and robustness, a transformer and quantum-chemistry
investigation. This explicitly authorizes bounded Kaggle background GPU work.
Do not claim a Colab test from a Kaggle receipt. The frozen first-wave plan is
experiments/campaign_20261116/campaign_plan.json; the 100 hypotheses are listed
in docs/IMPROVEMENT_100_NO_OVERFIT_2026-11-16.rst.

The small spectrum transformer compares raw peaks, a frozen-DreaMS fingerprint
head and a hybrid. Its own development and confirmation identities are separate
from all earlier ranker dev/audit identities. It is a conditional-catalogue
experiment; pretraining corpus exposure is not established. Do not reinterpret
the fresh confirmation set as reusable tuning data after the first result.

Remote job status and small reports can be collected without downloading data::

    uv run --no-project --with kaggle --with six python experiments/campaign_20261116/monitor_background_runs.py

The first actual xTB probe passed numerical/physical invariance checks on four
small molecules. It establishes feasibility only; see
docs/QUANTUM_CHEMISTRY_CASMI_2026-11-16.rst for method and domain limits.

1. Complete raw CASMI -> MIST formula/subformula features without oracle input.
2. Run DreaMS reference embedding preparation in Colab; exclude all future
   validation identities and keep nearest structural neighbors as diagnostics.
3. Validate GLACIER's exact optional environment and candidate-forward adapter.
4. Benchmark broader candidate coverage and candidate dilution together. More
   molecules can increase recall while reducing top-25 precision and runtime.
5. Add generative FRIGID / MS-BART only with permitted checkpoints, predicted
   formula handling and a measured budget. Then calibrate ensemble weights on
   OOF predictions and evaluate a new independent audit.
6. Execute the same fixtures on Colab and Kaggle before promotion. Record an
   official public submission score separately from all local/audit scores.

Do not restart the research from scratch: inspect ``reports/research/`` and
``reports/run_index.json`` first for source hashes, notebook versions and status.


Quantum and entropy research, November 18
-----------------------------------------

See QUANTUM_AND_MS_PRIORITIES_2026-11-18.rst and
experiments/campaign_20261118/quantum_branch_plan.json. These separate actual
xTB numerical feasibility from a proposed ion-aware inference branch. No quantum
identification gain or hardware advantage is established. The independent CPU
probe develuse/casmi26-entropy-fidelity-comparison/3 compares cosine, amplitude
fidelity and entropy on the existing 128 known-library identities. Its failed
v1/v2 attempts are archived. collect_entropy_research_20261118.py collects only
small v3 receipts and publishes them; it never opens sealed fresh confirmation.
The separate run_neural_campaign.py controller continues the existing MIST chain.
