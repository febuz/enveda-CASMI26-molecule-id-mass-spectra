# CASMI26 project rules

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
