# Spark foundation before model comparisons

Owner asked to establish working PySpark sessions on **both Kaggle and Colab first**.
Do not report dual-platform validation from a Kaggle-only result.

- Kaggle: https://www.kaggle.com/code/develuse/casmi26-pyspark-session-foundation
- Colab: https://colab.research.google.com/drive/1i2mW7_WQXBilQVXXy2k5Nu7X_IWggzmz
- Drive connection: develusey@gmail.com; ehhauwert@gmail.com writer grant confirmed.
- Same notebook bytes on both providers, verified by remote Drive readback.

The notebook creates an isolated Python 3.11 environment with PySpark 3.5.3,
Java 17 (jdk4py 17.0.9.2), Polars 1.35.2 and PyArrow 19.0.1. pandas is absent
from the worker environment. It performs generated-data integration checks only:

1. Start a real SparkSession (`local[2]`) and return the actual application ID.
2. Spark SQL aggregation on 10,000 rows / 37 groups, plus Window row numbering.
3. Spark/Parquet/PyArrow/Polars/Parquet/Spark row and Arrow-table checks.
4. Assert no pandas import; record real timings and backend versions.

The SparkSession lives in a persistent isolated Python/JVM process. Notebook
`spark_session` is explicitly a JSON/SQL proxy, **not** a main-kernel Python
SparkSession or DataFrame object. Full Python Spark operations run in the worker.
Colab leaves this worker alive after checks for later tests. Kaggle stops it
after the functional check. The Parquet bridge is not zero-copy Spark IPC.

No training, competition data, GPU use, official submissions or quality gains are
claimed. No Azure service is purchased or provisioned.

## Measured Kaggle result

Both v1 and v2 completed the actual functional checks. V2 uses the identical
worker but places dependencies in `/tmp`, avoiding publication of the entire
Python/JDK/cache tree as notebook output. V2 application ID: `local-1795461638738`.

| Operation | V2 seconds |
| --- | ---: |
| Spark session start and initial count | 6.4374 |
| SQL aggregation and Window test | 1.8054 |
| Additional SQL query | 0.4713 |
| Parquet/Arrow/Polars roundtrip | 1.4692 |
| Entire worker including cleanup | 10.6873 |

Installation and provider queue/startup are additional. These are single-run
functional timings, not a controlled speedup comparison or GPU/ML benchmark.
Saved Colab execution was subsequently read back and verified: the code cells
match Kaggle v2 exactly. Its separate application ID is `local-1795466182780`.
All session/SQL/Window/Parquet/Polars/Arrow checks passed without pandas. Worker
time was 23.9411 s and bootstrap 61.2368 s. Colab reported the session still live
at that observation; this is not a perpetual availability guarantee. Different
hardware and single runs preclude a controlled performance comparison.

## Evidence

`reports/spark_session_20261123/` contains schema/syntax checks, Drive byte
readback, Kaggle status and, once available, the actual worker report.
`colab_result.json` and `colab/observed_notebook.ipynb` preserve its actual saved
execution, not invented output cells. Current tools can publish the notebook,
open its URL and inspect saved execution through Drive, but cannot click Run all.

## Next gates, after foundation passes on each platform

- PySpark ML GBT: matched identity-separated train/calibration/DEV panels,
  no pandas bridge, same feature contract and full evaluation candidate sets.
- SynapseML: check pinned JVM/native compatibility, fit LambdaRank on TRAIN,
  compare Spark scores against exported native LightGBM on identical rows.
- H2O/Sparkling Water: separate JVM/context compatibility test before AutoML;
  select models using TRAIN-derived validation only, never DEV or competition labels.
- Performance: install/startup/conversion/cold/warm costs separately, five warm
  repeats; end-to-end time includes bridges. Compare CPU hardware like-for-like.
- Quality: MRR@25, top-1 accuracy, coverage, candidate-probability RMSE with
  explicitly defined calibration, and paired perturbation differences. Missing
  fingerprint labels mean no fingerprint RMSE. Reused DEV remains diagnostic.

## GPU distinction, verified against primary documentation

Native LightGBM `device_type` configures tree learning, not an automatic
GPU implementation of ordinary `Booster.predict`. GPU inference would need a
separate compatible implementation and ranking-parity tests. SynapseML's
published native libraries are CPU-only; its documented OpenCL training route
requires a compatible custom build. Spark itself does not become GPU-enabled
just because a notebook has a T4. See:

- https://lightgbm.readthedocs.io/en/stable/Installation-Guide.html
- https://github.com/lightgbm-org/LightGBM/blob/main/include/LightGBM/config.h
- https://github.com/microsoft/SynapseML/blob/master/docs/Explore%20Algorithms/LightGBM/Overview.md
- https://docs.h2o.ai/h2o/latest-stable/h2o-docs/automl.html

H2O time-budgeted AutoML is explicitly not guaranteed reproducible: record both
model count and elapsed budget, keep external evaluation untouched.
