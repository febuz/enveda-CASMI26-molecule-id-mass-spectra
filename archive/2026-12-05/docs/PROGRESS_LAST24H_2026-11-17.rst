Measured CASMI progress -- 17 November 2026
============================================

Window: 2026-11-16T03:41:04.234518+00:00 to 2026-11-17T03:41:04.234518+00:00.
Only small experiment receipts are analysed locally. Data and models remain
remote. These measurements are not official competition scores.

Same 332-identity external panel
--------------------------------

* Analogue reference: MRR 0.16838588, top1 9.9398% (33/332).
* Frozen fragment ensemble: MRR 0.28340079, top1 21.6867% (72/332).
* Development-selected soft specialists: MRR 0.29636803, top1 23.7952% (79/332).

The additional specialist gain is +0.012967 MRR (+4.58% relative), +2.1084
accuracy percentage points and seven extra correct first choices. Paired MRR
95% interval [0.002860, 0.023779] excludes zero on this reused panel. This is
positive evidence, not a fresh blind result. Candidate recall is only 40.6627%:
ranking cannot identify the remaining absent catalogue structures. Markov
transitions did not add proven accuracy; soft routing explains this result.

Relative to the rescored analogue reference, total MRR difference is
0.12798215; top1 improves by
13.8554 percentage points. These are matched-panel
reference comparisons, not proof of a model being newly trained in 24 hours.

RMSE
-----

No comparable previous RMSE is available, so no before/after RMSE reduction is
established. H2O candidate-pair grouped-CV RMSE is 0.074753. The separate
top1-correctness predictor has external probability RMSE
0.430163 (sqrt Brier). Different
targets and cohorts make subtraction invalid. The confidence predictor is
externally overconfident; its AUC does not establish calibrated probabilities.

Robustness and efficiency
--------------------------

Public known-library retrieval: clean MRR 0.919271; 5-ppm jitter and intensity
noise each 0.915365; dropping weak 25% peaks 0.914974. Worst paired decline is
0.004297 MRR, or 0.4297 percentage points. The same compounds intentionally
exist in the library. This is no novel-structure/production robustness gain.
The actual T4 DreaMS parity fixture retained identical nearest-neighbour
top1 choices for 64 measured references; this is numerical, not identification
accuracy. Model weights remained unchanged.

The new 1,536-configuration screen actually completed on a T4: 216 CPU ranker
fits in 75.22 seconds, followed by
49.74 seconds of CUDA fusion/ranking. Four fusion
families and six ranker settings are distinct; 1,536 configurations do not
mean 1,536 novel techniques. Caches and fits are shared; amortized timing is
not 1,536 standalone pipeline runtimes. The CUDA allocation high-water mark
is 497,152 bytes, excluding context/driver memory.

Nested downstream outer MRR: 0.57998861 to
0.61259645; top1 44.8718% to 49.3590%.
Paired MRR interval [-0.007104, +0.072943] includes zero. The exploratory best
row (0.644173 MRR) is selection-biased and must not replace the nested result.
Upstream analogue features remain frozen; a fully independent fresh
confirmation is required. The independent all-family NumPy/CUDA audit initially
failed on nearly constant clipped-z inputs and floating-point ties. After
centering before standardization and fixing a 12-decimal tie rule, version 2
passed 36,864 configuration/case checks across 24 contexts (12 identities).
Top1, top25 sets and true reciprocal ranks agreed. The same frozen grid was
reevaluated without new fits; nested scores and selections stayed unchanged.
This numeric repair is not an additional identification-accuracy gain.

No new production model or official submission has been promoted. Official
submission statuses are COMPLETE, but public/private score fields remain
empty at the API refresh.

Live Colab execution, 17 November 04:08 UTC
--------------------------------------------

The shared notebook actually executed on a Tesla T4 under ehhauwert@gmail.com.
The saved Drive notebook has 14 executed code cells. Its small evidence receipts
are extracted in reports/progress_20261117/colab_public_v1/; the original saved
notebook hash is recorded. DreaMS FP32 passed all eight batch sizes, 1 through
128. Batch 32 measured 173.35 spectra/second with 1.85 GB peak Torch allocation;
batch 128 measured 174.34 spectra/second with 5.96 GB. Repeated throughput
fixtures are not new independent chemical observations. FP16 failed; BF16
failed the numeric/stability checks and is excluded. The aggregate DreaMS
receipt's passed status means a usable FP32 profile exists, not that all
precisions passed.

The own transformer's raw, DreaMS-head and hybrid variants passed numeric,
permutation/padding and finite-gradient tests in 3.75 seconds. No identification
training or accuracy measurement was performed by that fixture. SynapseML,
H2O and the trained checkpoint remain NOT RUN on Colab until the private Kaggle
secret is available. A native Google Touch ID prompt currently blocks UI setup;
user verification was requested. No successful private Colab tests are claimed.
