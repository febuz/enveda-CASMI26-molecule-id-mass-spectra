Enveda CASMI 2026 - Molecule ID From Mass Spectra
================================================

Active integration — 5 December 2026
------------------------------------

`Cell-by-cell Dutch Colab evidence notebook <notebooks/engine2_evidence_colab.ipynb>`_
uses internet and a lightweight T4, with pinned data/source hashes and one full
architecture forward/backward proof. It does not duplicate the full Kaggle run.
The private full single/merged FP training is
`running on Kaggle <https://www.kaggle.com/code/develuse/casmi26-full-own-fp-training-20261205>`_.
Actual completed steps and quality must be read from its output reports.
See `integration contract <experiments/own_engine2_recovery_20261205/ARCHITECTURE_CONTRACT.md>`_.
Verified best score remains V33a 0.385; new FP weights are unpromoted.
The older dated results and schedule below are historical evidence.

All 31 outstanding PR heads have been integrated with their commit history.
`Integration audit <reports/all_pr_integration_20261205/>`_ records conflict
resolutions and validation limits. The live public leader was 0.575 at
11:14 UTC on 5 December; our verified V33a baseline remains 0.385.
`Why the score trails and the next technical decisions <docs/WAAROM_ACHTERSTAND_2026-12-05.md>`_
separates candidate coverage, ranking quality and operational integration.
Historical negative experiments are retained as evidence, without activation.

Private competition preparation for Edwin Hauwert, Kaggle account ``develuse``.
The implementation is a measured retrieval baseline with experimental learned
rerankers. No leaderboard performance or medal is claimed without an official
submission result.

Current schedule: `Twelve-day CASMI plan, 22 November through 3 December <docs/TWAALFDAGENPLAN_CASMI_2026-11-22.rst>`_. The verified public V5 score on 21 November was 0.284. The target is a published score above 0.600.

18 November official result: repaired submission ``58510393`` completed without
an exposed rerun error and scored public MRR@25 ``0.177``. This is the first
verified official score, and it does not establish a medal. Exact API receipt:
``reports/progress_20261118/generalization/safe_submission_control/final_outcome.json``.

18 November official-status correction: both previous submission attempts have
a nonempty ``errorDescription`` from a failed hidden rerun and no exposed score.
``COMPLETE`` alone was insufficient. The source now checks the error field;
execution repair and independent model confirmation are separate remote jobs.

For a new machine or a new agent, start with `docs/HANDOFF.rst <docs/HANDOFF.rst>`_.
It gives remote-only execution commands, dependency order, evidence paths,
validation rules, storage cleanup and the exact remaining work. Review
`docs/PRIOR_COMPETITIONS_AND_MODELS.rst <docs/PRIOR_COMPETITIONS_AND_MODELS.rst>`_
for historical notebook findings and pretrained-model decisions.

All new model/data tests run remotely. Keep datasets and weights on Kaggle;
use Colab for GPU training. The laptop is only a code/control/evidence host.

Artifacts
---------

* `Private Kaggle dataset <https://www.kaggle.com/datasets/develuse/casmi26-ensemble-assets>`_
* `Training and model selection <https://www.kaggle.com/code/develuse/casmi26-colab-training-and-selection>`_
* `Offline inference <https://www.kaggle.com/code/develuse/casmi26-offline-ensemble-inference>`_
* ``VERSIONS.csv`` / ``VERSIONS.json``: model/code/data versions and measured scores.
* ``reports/medal_targets.json``: dated public leaderboard medal targets.
* ``reports/CASMI26_aanpak_en_metingen.html``: methods, budgets and limitations.
* ``reports/run_index.json``: new remote jobs, versions and report paths.
* ``reports/kaggle_integration/integration_report.json``: offline DreaMS and
  17.6-million-row PubChem functional test; no quality gain implied.
* ``reports/research/``: pinned notebook/code hashes, model metadata and host
  permission summaries. These distinguish allowed MSG from prohibited NIST weights.
* `Advanced ML test notebook <https://colab.research.google.com/github/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/main/notebooks/casmi26_advanced_ml_gpu_pyspark_polars.ipynb>`_:
  narrated GPU profiles, Polars/Arrow/PySpark, SynapseML and H2O Sparkling Water.
* `Advanced ML results <docs/ADVANCED_ML_POLARS_SPARK_GPU_2026-11-16.rst>`_:
  actual remote receipts, failed-run repairs and pending external GPU execution.
* `100 hypotheses and validation rules <docs/IMPROVEMENT_100_NO_OVERFIT_2026-11-16.rst>`_:
  prioritised first batch, not 100 searches against one holdout.
* `Colab module index and account handoff <docs/COLAB_MODULAR_ACCOUNTS_2026-11-16.rst>`_:
  ten separate T4 notebooks, verified Drive files, Colab execution pending.
* `Spectrum transformer <docs/TRANSFORMER_EXPERIMENT_2026-11-16.rst>`_:
  raw-peak, frozen-DreaMS and hybrid controls; new confirmation identities.
* `Quantum chemistry <docs/QUANTUM_CHEMISTRY_CASMI_2026-11-16.rst>`_ and
  `public-library robustness <docs/PUBLIC_LIBRARY_ROBUSTNESS_2026-11-16.rst>`_:
  measured scope and limitations of the first probes.
* `Measured progress, 17 November <docs/PROGRESS_LAST24H_2026-11-17.rst>`_:
  matched-panel accuracy, uncertainty, robustness and RMSE scope.
* `1,536 configurations <docs/NESTED_SCREEN_1536_2026-11-17.rst>`_:
  nested downstream evaluation and independent NumPy/CUDA numerical repair.
* `Live Colab demonstration <docs/COLAB_LIVE_DEMO_2026-11-17.rst>`_:
  actual T4 execution; FP32 passes, reduced precision rejected, private phases
  explicitly NOT RUN pending secret access.
* `Private-access repair <docs/PRIVATE_ACCESS_REPAIR_2026-11-17.rst>`_:
  secret handling and SDK status serialization; browser sign-in remains separate.
* `Further improvement research <docs/RESEARCH_PRIORITIES_2026-11-17.rst>`_:
  verified catalogue coverage 135/332 to 201/332; fixed mass-window study and
  ranked MIST/GLACIER/formula-hypothesis work. No new ranking MRR claimed.
* `Measured generalization and execution repair <docs/GENERALIZATION_2026-11-18.rst>`_:
  frozen FIORA confirmation on256 reserved identities,+2.71% relative MRR and
  four additional correct first answers. Separate official rerun repair.
* `Ring-family classifier and extra spectra <docs/RING_FAMILY_SPECIALISTS_2026-11-18.rst>`_:
  scaffold-separated family classification,soft-routing ablation and16734
  traceable measured library spectra. Class accuracy is not identification MRR.
* `Ion-aware quantum preclassification <docs/QUANTUM_PRECLASSIFICATION_2026-11-18.rst>`_:
  actual explicit-ion GFN2 targets, DreaMS/classifier controls, size-confound
  diagnostics and loss-scale-matched ranking experts. No automatic promotion.

Current evidence
----------------

18 November: a frozen FIORA mixture improved MRR0.404785 ->0.415757 on256
project-reserved real identities (+2.71% relative;95% paired delta interval
[0.002662,0.021153]), with top1 80 ->84. Foundation pretraining overlap is
unknown and target structures remain in the catalogue. This method still
requires its complete deployment check. The9-family classifier separately
improves scaffold-validation family accuracy26.46% ->34.75%; its initial
soft-routing ablation has no useful identification gain and is not deployed.

Earlier development: soft specialists on the reused 332-identity panel improve MRR
0.283401 to 0.296368 and top1 72/332 to 79/332. The downstream nested screen
on 156 existing development identities improves MRR 0.579989 to 0.612596, but
its paired interval includes zero. These are different cohorts. Neither is an
official competition score; no comparable before/after RMSE is established.

Colab executed DreaMS FP32 and own-transformer numerical fixtures on a real
Tesla T4. FP16 errored and BF16 failed numerical stability. SynapseML, H2O and
the trained checkpoint are still NOT RUN on Colab. See the dated documents
above and VERSIONS.json for precise scope. The older conditional-catalogue
audit below guarantees target presence and overstates open-world performance.

The fixed Kaggle CPU audit (156 development / 120 audit identities) improves
MRR@25 from **0.40266 to 0.60932**, an absolute **+0.20666** and relative **+51.32%**.
Top-1 increases from 27.5% to 45.8%; top-25 from 80.8% to 95.0%. The paired
95% interval for the MRR delta is [+0.13713, +0.27799]. Features and ensemble
weights were selected using development OOF only. Correct targets remain in the
candidate catalog, and the natural-product subset scores 0.49645 versus 0.72219
for synthetic compounds. This is not an official leaderboard or de novo score.

The new DreaMS and MIST offline functional tests pass on Kaggle CPU. DreaMS was
tested on three positive fixture spectra; MIST on eight public MSG cached inputs.
GLACIER checkpoint format was verified, but its forward pass remains untested.
These checks do not establish their quality contribution to the ensemble.

Further neural and specialist integrations remain experimental; full trained
pipeline Colab parity is pending. The frozen fragment ensemble remains the
baseline model; its two original official attempts failed the hidden rerun.
The historical baseline evidence is retained below for comparison of methods
and platforms, not a direct comparison of different audit cohorts.

* 275,810 raw training structure keys and 479,689 COCONUT structure keys;
  these counts are not a metric-deduplicated union.
* A query-independent sparse reference library with 120,000 spectra.
* Local inference on all 400 example molecules improved from 631.9 s to 138.9 s,
  preserving every prediction (4.55x speedup).
* Kaggle CPU inference completed on Python 3.13 with the offline RDKit wheel.
  All 400 top-1 predictions match the local run. Four lists differ at lower ranks;
  the fixed eight-molecule platform fixture matches exactly.
* The LightGBM candidate's dev MRR@25 is 0.429 and holdout MRR@25 is 0.384.
  The analogue baseline's holdout MRR@25 is 0.388. The candidate has no proven
  holdout improvement and is not promoted to the production selection.
* There is no official public leaderboard score for our version yet.
* Full trained-pipeline Colab validation remains pending. The SynapseML and H2O Sparkling Water
  branches now complete on Kaggle CPU through Polars/Arrow/native Parquet and
  PySpark, with no pandas import. Their reused-audit scores and selection
  outcomes are recorded separately; a functionality pass does not establish
  a quality gain or automatic production promotion.

Workflow
--------

The 18 November generalization work is documented in
``docs/GENERALIZATION_2026-11-18.rst``. A frozen FIORA forward-spectrum gate and
a separate relative-evidence SynapseML ranker improve consumed development
cohorts. The independent 256-identity confirmation is running; no new-data gain
or production promotion is claimed while that result is pending.
``run_generalization_campaign.py`` controls the remote dependencies, records
receipts and publishes the outcome. It does not train locally or automatically
submit a new competition entry.

1. Open ``notebooks/casmi26-colab-training-and-selection.ipynb`` in Colab.
   Add ``KAGGLE_API_TOKEN`` using Colab Secrets and choose a GPU runtime.
2. Complete or resume the one-time canonicalization checkpoints. The notebook
   saves preparation/model checkpoints under your mounted Drive.
3. Train and select models using grouped development OOF predictions. Keep the
   fixed identity holdout separate and retain all source/model hashes.
4. Test the same artifacts and fixture on Colab and Kaggle before promotion.
5. Run the offline inference notebook with internet disabled. The competition
   limit is nine hours; the pipeline reserves time for final output.
6. Record each version and refresh public medal targets::

       python tracking.py record experiment_record.json
       python tracking.py refresh --download

``record`` accepts a JSON object with a unique ``version`` plus evidence fields
shown in VERSIONS.json. Public/private scores remain null until measured. A score
at a rounded medal cutoff can span several ranks; official rank takes precedence.

Dependencies and data
---------------------

RDKit 2026.03.3 is mandatory for matching the official metric. Requirements are
listed in ``requirements.txt``; use the platform-provided PyTorch build matching
its CUDA runtime. The notebooks include shared source and offline setup.

Large datasets, weights and wheels are maintained on Kaggle, with per-file hashes
and original source rights in its manifest. COCONUT November 2026 is CC0; retain
the competition data's underlying source terms. No additional NIST data or
NIST-trained checkpoints are included. Keep credentials in your local Kaggle
credential store or Colab Secrets, never in a notebook or Git commit.

Medal interpretation
--------------------

Medal targets use the `official Kaggle progression rules
<https://www.kaggle.com/progression/competitions>`_ and a timestamped export of the
`public leaderboard
<https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/leaderboard>`_.
They describe current rank/score targets, not probabilities of a final medal.
Local CV scores cannot be directly compared with these leaderboard thresholds.
