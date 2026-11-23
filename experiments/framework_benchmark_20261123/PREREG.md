# Backend diagnostics, fixed before reading outputs, 23 November

Prerequisite: actual Spark session foundations passed on Kaggle and saved Colab
execution, same code cells. This experiment tests PySpark GBT, SynapseML LambdaRank
and H2O Sparkling Water AutoML on existing candidate features, all CPU.

Fixed train/calibration/evaluation caps: hash-selected 200 TRAIN, 40 separate
TRAIN calibration, 60 reused NP DEV identities; all aliases/conditions stay with
the canonical identity. Assert disjoint keys. Cap training negatives by cand_key,
retain positive training examples, do not cap or filter evaluation candidate sets.

Frozen reference: three Rplusfp models on the same explicit finite-repaired
features. New branches: Spark GBT 50 iterations/depth4; SynapseML ranker 80
iterations/15 leaves; AutoML up to3 models /180s, GLM+GBM+DRF, TRAIN calibration
only. Fixed .8/.2 standardized reference/new-model blend, then common scoring.
No weight selection or production promotion. Existing upstream encoder/metadata
exposure and known DEV bias remain; this is not fresh confirmation.

Measurements: per-class/condition MRR@25, top1, candidate recall,
candidate-binary RMSE from explicit per-query score softmax, identity-clustered
paired bootstrap1000, native and bridge warm timings5 repeats, train/start/end-to-end
time. FPGA/TPU/GPU not requested. No fingerprint RMSE without structural bit labels.
Record failures too. Any success is only engine functionality and reused-DEV
diagnostics; an actual improvement needs independent validation before deployment.

Total worker cap40min per branch; remote CPU only. Installation/startup are
additional measured overhead. No competition labels, HOLDOUT evaluation, official
submissions, local model tests, paid Azure resources or pandas dataframes.

## Functional repair before any candidate-quality result

Spark v1 trained the GBT in32.34s but failed before prediction because importing
`pyspark.ml.functions.vector_to_array` imports pandas at module scope in Spark3.5.3.
Spark v2 calls the identical Scala vector-to-array function through the JVM column
API, with no Python UDF. No training data, model parameters, split, score function
or selection rule changes. V1 remains a failed run with its report retained;
this is not a negative quality measurement. Synapse and Sparkling v1 do not enter
that Spark-only Python import branch and retain their original notebook bytes.
