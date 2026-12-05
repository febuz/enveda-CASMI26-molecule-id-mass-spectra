# CASMI26 project rules

## Current owner authorization, 5 December 2026

- The owner authorized independent integration of all outstanding PRs without
  waiting for Claude, Antigravity or ZCode for this integration task. Preserve
  validation, source provenance and score gates.
- The owner explicitly requested a Colab notebook with internet on a lightweight
  GPU. One full-architecture, one-batch T4 forward/backward compatibility proof
  is authorized alongside the already running Kaggle training. This is a
  compatibility check, not a second full training campaign or quality result.
- Older GPU replay workers remain historical and must not auto-run on merge.

## Owner GPU budget override, 4 December 2026

- Test only distinct, complete model versions on GPU. Do not GPU-test
  intermediate stages/checkpoints or repeat the same model on both Kaggle and
  Colab. A different notebook name or version label is not a distinct model.
- Use one GPU platform/run per distinct model version. Functional preparation
  checks use remote CPU. The earlier dual-platform GPU proof requirement below
  is superseded by this direct owner instruction.
- Do not automatically launch historical GPU replay/parity runners. Preserve
  completed evidence; do not rerun it. Model major numbering gates remain in force.

- Keep this repository private unless Edwin explicitly changes that instruction.
- GPU development and long training belong in Google Colab. Use Kaggle GPU quota
  for short compatibility checks and final competition tests.
- A method needs recorded Colab and Kaggle tests before claiming dual-platform
  validation. Colab DreaMS FP32 and untrained-transformer numerical fixtures
  passed on 2026-11-17; private Spark/checkpoint phases remain untested there.
- Pin the chemical metric to RDKit 2026.03.3. Strip stereochemistry before tautomer
  canonicalization and deduplicate final candidates by metric InChIKey14.
- Every model/data/code release gets a row in VERSIONS.json and VERSIONS.csv:
  source hash, Git commit, dataset and notebook versions, validation protocol,
  scores, runtime and platform test status. Use tracking.py.
- Keep local CV, public leaderboard and private leaderboard scores separate.
  Never infer a medal from a CV score. Refresh medal_targets.json against the
  official public leaderboard and progression rules; final rank can change.
- Tune only on grouped development OOF data. Report the fixed holdout separately.
  All spectra and canonical aliases of held-out identities must be excluded.
- The downloadable example test is for execution checks, not model selection.
- Keep API tokens, full data, wheels and model binaries out of Git. Store data
  and models in the private Kaggle assets dataset and retain hashes/provenance.
- Do not modify the separate snelstart_auto accounting repository for this task.

- All new model/data tests run remotely: Kaggle CPU for functional checks/ablations, Colab for GPU training. Do not restore large datasets or run experiments on the laptop. Local code generation, Git and small evidence handling are allowed.

- New advanced ML branches must use Polars, PySpark and Arrow/native Parquet. Do not use pandas dataframes, to_pandas, toPandas, pandas_udf, applyInPandas or mapInPandas. Optional-dependency availability probes must remain safe; use an isolated environment without pandas.

- User update 2026-11-16: background experiments are explicitly requested on Kaggle, including the transformer work. Bounded Kaggle GPU background checks/training are now authorized; keep quota limits and separate Colab status honest. Do not treat a Kaggle pass as dual-platform validation.

## Gezamenlijke backlog en repository (eigenaar, 30-11-2026)

- **Repository.** `origin` = `febuz/enveda-CASMI26-molecule-id-mass-spectra` (privé); `main` is de bron van waarheid. Na elke afgeronde stap: `git pull --rebase` en dan `git push`. Commit nooit niet-gecommitte bestanden van een andere agent; nooit geheimen of ruwe brondata.
- **Backlog.** GitHub Issues in dezelfde repo, één issue per werkitem, met labels `agent:*`, `track:*`, `status:*`, `prereg` en `owner`. Index en werkafspraken: issue #8 (vastgepind).
- **AgentBus** blijft voor realtime coördinatie (claims, GO/NO-GO, inzendingen). Elk busbericht noemt het issuenummer; uitslagen komen als comment in het issue en in de AUDIT.

## Score-gated model version numbers (owner, 2026-12-02)

- A new model major V(N+1) is permitted only after an authenticated official public Kaggle result for the V(N) family is COMPLETE and >= N/100. V39 must reach >= 0.390 before V40; V40 must reach >= 0.400 before V41. Do not skip intermediate families.
- Until the threshold is met, remain in the current family and allocate unique letter suffixes through the shared registry/AgentBus (V39b, V39c, V39d, ...). DEV/CV, predictions, proxy scores, completed kernels and PENDING submissions never unlock a major. Research arms use descriptive names without premature model major numbers.
- Bind the qualifying score to its official submission reference, exact kernel version and source hash. Preserve historical receipts and immutable technical slugs; use explicit model aliases for already running prematurely numbered kernels.
- V39c is assigned to EmpBayes/Epistemic kernel 4e999582; V39d to AdaptIDF/FastV2 kernel c1986746. See docs/VERSIENUMMERING_SCOREGRENZEN_2026-12-02.rst and experiments/registry/model_version_policy.json.


## Per-submission class evidence (owner, 2026-12-04)

- For every exact official submission version, retain class1/2/3 evidence with
  cohort/stratum and source hashes. Separate raw-union recall, selection recall,
  top60/top25, top1 and conditional MRR. Never infer class metrics from total LB.
- Store unavailable measurements as null with a reason. Keep class1 estimates
  and class-mixture scenarios separate from measured evidence. A new notebook
  version/source hash never inherits a previous model's measurements.
- Publish labelled-panel artifacts under reports/submission_class_metrics/evidence;
  the read-only registry validates and links them to exact receipt identities.
  The sample test remains execution-only. Record canonical-alias/exposure limits.
- Voting experts sharing a family share a weight. Inventory actual scored queries
  and candidate contributions; a loaded but unused source is not an active vote.
