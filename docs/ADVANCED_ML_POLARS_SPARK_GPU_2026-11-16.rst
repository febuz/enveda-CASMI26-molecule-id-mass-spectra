Advanced ML: Polars, Arrow, Spark and external GPU tests
=======================================================

The executable Colab notebook is
notebooks/casmi26_advanced_ml_gpu_pyspark_polars.ipynb. It has explanatory
Markdown between phases and separate intermediate receipts for source integrity,
CPU references, GPU profiles, SynapseML and Sparkling Water. The GPU checkpoint
receipt downloads before the private-feature phases, so a missing Kaggle secret
does not prevent saving the GPU result.

External execution status
-------------------------

The Colab notebook was opened in the desktop browser. The connected-browser
runtime still returned no available session; no external GPU receipt has yet
been observed. A normal open-browser command is not proof of login, runtime
allocation or execution. Supplied login credentials were not copied into
notebooks, scripts or Git. The user can start the already-open notebook or
connect browser control. The code is concrete and reviewable before that handoff.

The public GPU phase needs no Kaggle token. It streams the official MassBank
2026.11 JSON/MSP, filters per-record CC0/BY/BY-SA licences and selects supported
positive-ion spectra. A SHA-pinned official DreaMS checkpoint is used unchanged.
Structures and correct labels are not passed to the model. Selection deduplicates
raw InChIKey14 groups, not a certified count of official tautomer identities.

The matrix covers eight batch sizes and FP32/FP16/BF16 where supported. Numeric
CPU/GPU agreement, batch-order and repeat stability, neighbour ranking, five
timing trials, peak and retained VRAM, and model-release allocations are reported.
Every profile runs in a fresh process; the notebook controller never imports
Torch or owns a CUDA context. Unsupported precision and actual failures are
reported, not silently converted into CPU success. The 20-minute matrix budget
is an execution cap, not a claim about available free provider quota.

Existing verified CPU preflight
-------------------------------

Kaggle notebook: develuse/casmi26-real-gpu-reference-cpu, version 1.
64 real measured-spectrum groups passed preprocessing, peak permutation,
zero/NaN padding and invalid-domain checks in 17.9735 seconds. Pandas was not
imported. GPU was not used; no identification accuracy or training gain is
claimed. Evidence is in reports/advanced_ml_20261116/real_spectrum_cpu_reference_v1.json.

Pandas-free frame path
----------------------

New advanced model branches use Polars -> Arrow validation -> native Parquet ->
Spark. Spark reads Parquet directly; it never receives a pandas object. Outputs
return through native Parquet/CSV into Polars. H2OContext converts a Spark
dataframe to an H2O frame inside the actual Sparkling Water context. No
standalone h2o.init substitution is used. Score exports include row_id so
predictions remain aligned despite Spark's row reordering.

The Python 3.11 environment omits pandas entirely. Source AST checks reject
explicit pandas imports, to_pandas, toPandas and pandas UDF conversions. Optional
dependency probes remain legal; a missing optional package must return None
rather than throw from find_spec. Neither package installation nor import
alone is called a working ML test.

SynapseML and H2O tests
-----------------------

The real 23-feature candidate table is used. All 156 development identities
remain grouped in three CV folds. The existing 120-identity audit is scored
after development-only fusion selection; it is a reused audit, not a new blind
holdout. Report MRR@25, top-k, candidate-pair AUC/AP, bootstrap delta and runtime.
Candidate-pair AUC is distinct from top1 structure correctness probability.
No model is promoted or competition prediction changed automatically.

SynapseML uses integer query-group IDs, contiguous per-group ordering and the
bulk native data path. Group counts and maximum candidate counts are asserted
before fit. Native query-size limits are not raised to conceal grouping errors.
The native model is exported, but portability parity must be verified separately
before final inference promotion.

Sparkling Water uses native Spark -> H2O conversion, identity fold assignments,
bounded AutoML and retained OOF predictions. Its leader is selected using
grouped-CV AUC; the external ensemble weight is selected by development MRR.
MOJO and leaderboard artifacts stay on the remote provider. The standard native
SynapseML package and the first AutoML compatibility run are CPU tests; no GPU
acceleration of either is inferred from the DreaMS GPU suite.

Framework references:

* https://microsoft.github.io/SynapseML/docs/Get%20Started/Install%20SynapseML/
* https://microsoft.github.io/SynapseML/docs/Explore%20Algorithms/LightGBM/Overview/
* https://docs.h2o.ai/sparkling-water/3.5/latest-stable/doc/pysparkling.html
* https://docs.h2o.ai/h2o/latest-stable/h2o-docs/automl.html
* https://docs.pytorch.org/docs/stable/notes/cuda

Failures retained and repairs
-----------------------------

* Synapse v1 failed before model training: the first no-pandas guard also raised
  during Polars' optional-package availability check. The isolated environment
  now simply has no pandas installation, allowing normal optional checks.
* Runtime installers initially wrote under /kaggle/working. They now live under
  remote /tmp, keeping interpreter/wheel trees out of saved notebook artifacts.
  The CLI's output listing filters filenames after paging, so large runtime
  trees are undesirable and can contribute to rate limits. Use bounded log
  retrieval when diagnosing those old runs.
* Synapse v2 reached native fitting but collapsed all 22,152 rows of a fold into
  one ranking query. The revised branch uses explicit integer groups and bulk
  transfer, verifies real group sizes and reruns the test. A runtime that fits
  after this repair still needs its own score receipt before being marked passed.
* Sparkling v2 failed importing pkg_resources. Pin setuptools 70.3.0 for the
  Sparkling Water version. Java 17 is now selected explicitly, downloading and
  verifying an Adoptium build if the provider only supplies a newer JDK.

Logs and version source snapshots are retained. Temporary data and models are
not downloaded onto the laptop. Spark/H2O are stopped and the worker's own
process group is terminated, including its Java children.

User notebook review
---------------------

Earlier source and execution-status review identified these completed runs:

* https://www.kaggle.com/code/develuse/pyspark-lgbm-try
* https://www.kaggle.com/code/develuse/cb3pyspark-eda-pyspark-ml-tf-fold-data-create

The retrieved latest H2O final notebook ended ERROR and H2O SW AutoML2 ended
CANCEL_ACKNOWLEDGED. That does not erase earlier successful versions. Their
setup patterns informed the new pinned stack, but their titles alone were not
taken as evidence of current compatibility. Only code hashes, statuses and
links were retained in the review; legacy credential literals were not copied.

Results and runtime status
---------------------------

Consult reports/advanced_ml_20261116 and VERSIONS.json for current receipts.
Pending/running tests are not labelled passed. A local syntax or frame-policy
inspection is not a local model test and does not establish a GPU result.
