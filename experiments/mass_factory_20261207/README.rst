Stereo-preserving mass factory: executable pilot
================================================

Issue #120. This module prepares a bounded pilot, not a new scored model.
No production-ranker code is changed. Inputs and experiments stay remote.

Implemented
-----------

* ``factory.py select`` freezes up to 100k source rows, approximately balanced
  by 100-Da mass bands and presence of stereo tokens. Source mass is only used
  for pilot sampling. All exact identities and masses are recomputed by RDKit
  2026.03.3. Source row IDs are file-local ordinals paired with the file hash;
  they do not recover original upstream IDs lost from the catalogue.
* ``factory.py worker`` keeps original and canonical isomeric SMILES, full
  structure key, representation SHA, formula,
  mass, charge, isotope and assigned/unknown stereo metadata. It adds packed
  Morgan-4096 fingerprints with and without chirality and basic descriptors.
  The table contains one row per sampled source record, including failed rows.
  There is no metric-level deduplication at this stage.
  Official metric keys are deferred by default: full tautomer canonicalization
  is needlessly expensive for every catalogue row. ``--compute-metric`` enables
  it for small evaluation/export sets. The deferred column is null, never a
  guessed/truncated substitute; full structure fields are identical in both modes.
* Worker IDs partition panel positions modulo the worker count. This supports
  four independent Ada-server workers; it does not pool GPU memory. Per-shard
  hashes, immutable input/code/version bindings and a worker lock support
  restart without accepting corrupt or mismatched outputs. A resumed invocation
  reports only newly computed throughput; cached work is not counted as new.
* ``factory.py match`` implements inverse inference without a query key:
  explicit precursor/adduct -> neutral-mass window -> optional formula filter
  -> full candidate representations. Unknown adducts raise an error instead
  of silently becoming protonated/deprotonated precursors. Ambiguous adducts
  require separate input hypothesis rows. The current table is limited to
  neutral, single-component parents; charged/multicomponent candidates are
  retained in the structure table but excluded from this neutral-parent join.
* ``forward_benchmark.py`` supports scheduled FIORA CLI measurements with
  full sparse peaks per representation/adduct/CE. It binds checkpoint, params,
  executable and source revision and rejects a dirty tracked model checkout.
  Source-review and licence fields are documentary requirements, not automatic
  approval of any pretrained model or its training corpus. The actual source
  registry and owner GPU scheduling still apply.

The descriptor layer does not measure thermodynamic stability, transition-state
energies, bond dissociation or synthesizability. It generates no predicted
spectra. The forward adapter is only a capacity/data interface until an approved
real model is measured; the CPU contract uses an explicitly synthetic CLI.

Remote use
----------

Prepare on node2 under its CPU cap and limited affinity. Example (remote):

::

  export POLARS_MAX_THREADS=2 OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=1
  cap95.sh taskset -c 25,73 python factory.py select \
      --source coconut_catalog.parquet --out panel10000.parquet --n 10000
  cap95.sh taskset -c 25,73 python factory.py worker \
      --panel panel10000.parquet --out structures --shard-size 250

Worker/code and ``../v30_rich_restart_20261207/identities.py`` must be deployed
with the repository directory relationship preserved. Dataset/worker paths
must be new; never run the pilot against a production cache.

For four workers, use the same frozen panel, source/code and shard size with
``--workers 4 --worker-id 0`` through ``3``. Each worker writes a separate
directory. A different worker count requires a different output root.

The inverse-join query Parquet accepts exactly ``query_id``, ``precursor_mz``,
``adduct`` and optional ``formula`` (RDKit formula representation). Select these
fields explicitly from acquisition metadata; raw training labels/keys and test
structure claims are rejected. Formula constraints can lose correct candidates
when the formula hypothesis is wrong: measure recall on grouped labeled DEV
before use in ranking. The visible test is an execution fixture, not a tuning set.

::

  python factory.py match --structures 'structures/worker-*/structures-*.parquet' \
      --queries query_hypotheses.parquet --out query_candidates.parquet --ppm 10

The quoted glob is resolved by Polars. Training must use compound/alias-disjoint
TRAIN and DEV data, not a top-ranked test proposal as a positive label. Candidate
construction and full stereo correctness remain separate from official scoring.

Forward model manifest
----------------------

Supply a JSON with absolute paths and SHA-256 values for ``checkpoint``,
``params`` and ``entrypoint``, a ``repo`` path and exact ``revision``, plus
``source_review_ref`` and ``licence``. For checkpoint ``model.pt`` the CLI's
auto-loaded parameters must be ``model_params.json``. No weights are downloaded
or licensed by this module. Model checkout revision and installed package
resolution must be reviewed as part of environment preparation.

Supply explicit conditions such as
``[{"adduct":"[M+H]+","ce_ev":20.0},{"adduct":"[M+H]+","ce_ev":40.0}]``.
No NCE conversion is assumed. The adapter fixes HCD as a documented benchmark
assumption; domain-mismatched spectra need separate calibration. The default
model's broader adduct support is not assumed.

The upstream FIORA CLI and SimulationFramework import pandas. They have not
been executed by this pilot, and are not cleared here for our pandas-free
advanced pipeline. The parent's ``pandas_imported`` field does not attest a
child process. A native Polars/PyTorch forward entrypoint (or another approved
own model) is still required before that production route is enabled.

::

  CUDA_VISIBLE_DEVICES=0 python forward_benchmark.py \
      --structures structures/worker-00-of-01/structures-*.parquet \
      --model-manifest approved_model.json --conditions conditions.json \
      --out forward --workers 4 --worker-id 0 --chunk-size 100

Run worker IDs 0..3 once on separate scheduled GPUs. Start on one GPU before
testing four-GPU scaling. No automatic launch or queue modification occurs.
The process-time measurement covers cold model load + graph preparation +
prediction; it cannot establish GPU-only inference speed. Reports separate raw
source rows, unique neutral representations, requested spectra and successfully
predicted spectra. Missing/empty spectra are explicit; no guessed spectrum is
substituted. Peaks remain float64 and untruncated in this pilot.

Tests and deliverables
----------------------

``build_kernel.py`` generates the private Kaggle CPU notebook
``develuse/casmi26-mass-factory-cpu-contract``. It installs the pinned RDKit
wheel from existing approved assets into temporary storage, then tests chemistry,
stereo retention, mass/adduct joins, worker partitioning, failure retention,
restart/corruption rejection, strict MGF parsing and synthetic CLI invocation.
The synthetic CLI checks no real FIORA predictions or GPU speed.

Kaggle v1 exposed a Polars column-order mismatch in stratified sampling; the
fix selects an explicit common column order. Preserve the failed log as evidence.
Kaggle v2 passed 34/34 including forward-adapter CPU contracts. The first real
pilot showed expensive premature tautomer enumeration; it was stopped and kept
as diagnostic evidence. V3 passed 37/37, adding deferred metric computation and
potassium adduct support, before publication of the separate pilot output. Actual results
and real-pilot measurements are recorded under ``reports/mass_factory_20261207``.

Next: inspect pilot failure rates and source representation coverage, attach its
private Kaggle dataset, measure the approved forward model on the Ada server,
then process the Class-2/3 DEV candidate union before deciding how much of a
5-10M catalogue should receive expensive predictions. No leaderboard gain is
inferred from successful sharding or descriptor generation.
