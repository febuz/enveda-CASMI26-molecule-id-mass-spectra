# Per-submission class evidence registry

Read-only Kaggle synchronisation; no submission API, no model inference.

Run once from the repository root:

```
uv run --no-project --with kaggle --with six python experiments/registry/class_metrics/registry.py --root . --live
```

Offline CSV mode: replace `--live` with `--official-csv snapshot.csv`.
The CSV uses Kaggle's `ref,date,description,status,publicScore` header.

Official receipt files are discovered under
`reports/official_submission/*/v*_request_receipt.json`. New official references
get class1/2/3 entries even if receipt or evaluation is unavailable. Measurements
require an exact `kernel/kernel_version/notebook_sha256` match and a labelled
cohort artifact in `reports/submission_class_metrics/evidence/*.json`.
`v26e_fixed60.json` is the format example. Scope and stratum are mandatory;
`sample_execution_only` artifacts and estimates cannot be measured evidence.
The counts must obey `top1 <= top25 <= in_pool <= n` and agree with MRR bounds.

Registry JSON is authoritative; CSV is a flattened view with one row per class
and evaluated stratum, or a not_measured placeholder. Do not copy a previous
model's statistics to a new notebook. Canonical alias/exposure audits belong in
the cohort provenance. The existing top60 cache is a ranked-pool proxy, not a
proof of raw-generator recall. Class1 planning estimates remain separate.

Mac deployment: LaunchAgent `eu.ehmac.casmi26.class-metrics`, interval600 seconds,
runs while awake/online. See `reports/class_metrics_20261202/deployment_plan.json`.
The worker writes only official metadata/evidence views and leaves Git commits
and publication to the existing repository workflow. No automatic release.

Validation: Kaggle CPU contract kernel `/3` passed14 tests, including cursor
pagination, version/hash mismatch, missing classes, sample rejection, conflicting
receipts, impossible counts and idempotent official-score refresh.
