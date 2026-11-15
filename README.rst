Enveda CASMI 2026 - Molecule ID From Mass Spectra
================================================

Private competition preparation for Edwin Hauwert, Kaggle account ``develuse``.
The implementation is a measured retrieval baseline with experimental learned
rerankers. No leaderboard performance or medal is claimed without an official
submission result.

Artifacts
---------

* `Private Kaggle dataset <https://www.kaggle.com/datasets/develuse/casmi26-ensemble-assets>`_
* `Training and model selection <https://www.kaggle.com/code/develuse/casmi26-colab-training-and-selection>`_
* `Offline inference <https://www.kaggle.com/code/develuse/casmi26-offline-ensemble-inference>`_
* ``VERSIONS.csv`` / ``VERSIONS.json``: model/code/data versions and measured scores.
* ``reports/medal_targets.json``: dated public leaderboard medal targets.
* ``reports/CASMI26_aanpak_en_metingen.html``: methods, budgets and limitations.

Current evidence
----------------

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
* Colab GPU and Kaggle GPU checks remain pending. H2O and Synapse branches are
  optional and have not been benchmarked or selected.

Workflow
--------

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
