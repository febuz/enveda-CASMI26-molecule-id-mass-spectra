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

Version 2 also completed on Kaggle CPU, in 17.6156 seconds. The repaired
loader updates both scripted Lightning ``_device`` attributes, including the
backbone attribute used by ``_normalize_spec``. Its CPU embedding file is
byte-for-byte identical to version 1, as is the input fixture. Pandas was not
imported. This establishes unchanged CPU behaviour, not a CUDA pass. Evidence:
reports/advanced_ml_20261116/real_spectrum_cpu_reference_v2.json.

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
  Sparkling Water version.
* Synapse v3 and Sparkling v4 failed before training because the Adoptium
  metadata API returned HTTP 403 on Kaggle. Synapse v4 and Sparkling v5 now
  install the pinned jdk4py 17.0.9.2 distribution through PyPI. The expected
  Linux wheel SHA and the actual JVM version are recorded. Runtime and wheel
  files stay under remote /tmp.
* The earlier DreaMS GPU reference job failed with a genuine device mismatch:
  the official scripted model constructs its normalization tensor using a
  saved ``self._device`` value, which remains CPU after ``map_location='cuda'``.
  The new loader explicitly updates device-valued attributes in the root and
  backbone, in addition to the tensor relocation performed by torch.jit.load.
  It does not rewrite the graph or alter learned weights. CPU parity passed;
  an actual external CUDA run is still required to establish the GPU repair.
  The original error log is retained as historical_dreams_gpu_decoded.log.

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

SynapseML version 4 completed on Kaggle CPU: 59,709 candidate rows, Spark
3.5.3, Java 17.0.9, 56.7899 seconds inside the worker. No pandas import;
Arrow reported zero allocated bytes at worker exit. The Python peak RSS was
419,270,656 bytes; that number does not include the JVM's memory.

The reused 120-identity audit gave baseline MRR@25 0.60931647, Synapse-only
0.60897896 and development-selected fusion 0.60943851. The fusion's paired
bootstrap delta interval is [-0.00009191, 0.00048103], including zero. Its
top1 remains 0.4583333. Candidate-pair AUC is 0.9590372 and AP is 0.1822789;
these are candidate-pair classification metrics, not identification accuracy.
The correct structure is present in this audit's catalogue by construction.
This is a functionality pass and a negligible quality difference, not a reason
to replace production. Native-model portability has not yet been tested.

The receipt, development selection, per-molecule audit and cleanup records are
under reports/advanced_ml_20261116/synapse_v4/synapse/.

Sparkling Water version 5 reached H2O-in-Spark startup but failed Java module
access to sun.net.www.protocol.http.Handler. Version 6 adds an explicit export
of that single JDK package to the notebook's own JVM and completed in 89.9069
seconds inside the worker. It trained four models: two XGBoost, one GLM and
one GBM. The selected model is XGBoost_2. No pandas import; Arrow reported
zero allocated bytes at worker exit. Python peak RSS was 516,100,096 bytes,
excluding JVM memory. Java module export behaviour is described in Oracle's
migration guide:
https://docs.oracle.com/en/java/javase/17/migrate/migrating-jdk-8-later-jdk-releases.html.

The H2O-only audit MRR@25 is 0.52530499. Its development-selected 12.5% fusion
with the frozen ensemble reaches 0.61357875, versus baseline 0.60931647.
Top1 rises from 0.4583333 to 0.4666667. The MRR delta interval is
[-0.00056105, 0.01312121], including zero. Candidate-pair audit AUC is
0.9638162 and AP 0.2129677. This does not establish a new external or official
score. These are the same 120 audit identities used above.

The AutoML leader's identity-fold CV AUC is 0.9573286, log loss 0.0228234 and
RMSE 0.0747527. These measure candidate-pair class probabilities under CV;
they are not an RMSE for SMILES and are not directly comparable to MRR. The
GLM has lower probability RMSE but was not selected, because this preregistered
AutoML search selected its leader on AUC. This distinction is retained in
the CSV/JSON version records. The four-model leaderboard and receipts are
under reports/advanced_ml_20261116/sparkling_v6/sparkling/.

A separate frozen-export test now checks native LightGBM and H2O MOJO parity
against original predictions, then evaluates their already-selected fusions
on the previously observed 332-identity measured external panel. It performs
no training, no new weight selection and no catalogue target insertion. The
separate notebook is notebooks/casmi26_external_spark_ensemble_validation.ipynb.
Its external numbers must not be described as fresh blind confirmation.

Frozen external result
-----------------------

The separate external notebook completed on Kaggle CPU in 41.7872 seconds
inside the worker. Native LightGBM exactly reproduced all 59,709 original
SynapseML scores; the H2O MOJO exactly reproduced all 59,709 original H2O
scores. Maximum absolute error was 0 for each export. The models can therefore
be loaded without retraining; these portability checks used the same pinned
runtime and do not establish compatibility with arbitrary library versions.

On the 332 previously observed external identities:

========================== =========== ===========
Fixed model/fusion          MRR@25      Top1
========================== =========== ===========
Frozen production baseline 0.28340079  0.21686747
SynapseML 12.5% fusion      0.28339380  0.21686747
H2O 12.5% fusion            0.28366433  0.21686747
========================== =========== ===========

SynapseML delta: -0.00000699; paired 95% interval
[-0.00009323, +0.00006510]. H2O delta: +0.00026354; paired 95% interval
[-0.00019246, +0.00089524]. Both intervals include zero; neither adds a proven
external improvement. H2O's 0.61358 conditional-catalogue audit number should
therefore not be taken as a generalization or leaderboard forecast.

Candidate recall remained 0.40662651 for every branch. Correct structures
were not injected. The existing frozen baseline was reproduced exactly.
Labels were opened only after predictions; the original development identity
overlap is zero. This external panel has already been observed, so it is a
reused evaluation, not new blind evidence. There was no training or further
weight selection. No candidate was promoted and no official submission made.

Pandas was not imported; Arrow allocated bytes at exit were zero. All feature
tables and model binaries remain on Kaggle. The small report, model hashes,
frozen plan, per-molecule metrics and cleanup receipt are under
reports/advanced_ml_20261116/external_spark_v1/external_spark/.

Rebuilding the notebooks
-------------------------

Local commands generate or statically inspect code only::

    python experiments/advanced_ml_20261116/make_full_notebook.py
    python experiments/advanced_ml_20261116/make_external_notebook.py
    python experiments/advanced_ml_20261116/verify_packaging.py

The verifier rejects pandas imports/conversions and checks the embedded worker
hashes against the standalone sources. It does not import ML code or run a
model. Full receipts are expandable in the Colab display; verbose Spark output
stays in remote log files so notebook outputs remain small.

Actual T4 DreaMS repair check
------------------------------

Kaggle casmi26-dreams-device-repair-gpu-smoke version 1 passed on a Tesla T4.
The scripted checkpoint had saved CPU device attributes in its root/backbone;
the loader now updates those attributes alongside moving the model. The model
weights and source hash remain unchanged.

Against 64 measured-spectrum CPU references, FP32 batch sizes 8 and 32 both
passed numerical parity and repeated/permuted batch checks. Maximum absolute
embedding differences were 2.38e-7 and 3.01e-7. Top-1 nearest-neighbour agreement
and top-25-set overlap were 1.0 within this fixture. Timed repeats of 256 spectra
achieved about 165.5 and 175.6 spectra/second, with peak allocated CUDA memory
0.822 and 1.849 GB respectively (decimal bytes). Retained allocation growth
between trials was zero; worker exit releases the remaining CUDA context.

Neither run imported pandas. These are inference/parity and bounded performance
measurements, not training, chemical identification accuracy or MRR gains.
Colab execution is still pending. The raw reports are under
reports/campaign_20261116/dreams_gpu_smoke_v1/. Version 2 was still queued at
the 16 November 09:57 UTC status check and is kept as a separate record.

Consult reports/advanced_ml_20261116 and VERSIONS.json for current receipts.
Pending/running tests are not labelled passed. A local syntax or frame-policy
inspection is not a local model test and does not establish a GPU result.
