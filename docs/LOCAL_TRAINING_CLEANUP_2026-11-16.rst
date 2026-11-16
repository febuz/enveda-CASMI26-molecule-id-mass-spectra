Local training cleanup and verified recovery
===========================================

The unselected initial BiLSTM pilot was copied to the private Kaggle dataset:
https://www.kaggle.com/datasets/develuse/casmi26-local-training-archive

Dataset version 1 is ready. The four archived files were downloaded again and
their byte lengths and SHA-256 values matched the original inventory before
any unique local checkpoint was removed. The archive contains bilstm.pt,
bilstm_checkpoint.pt, neural_train_manifest.parquet and neural_report.json.
It is a recovery archive; these old pilot weights are not the selected model.

The active ensemble assets remain ready at:
https://www.kaggle.com/datasets/develuse/casmi26-ensemble-assets

Removed in this cleanup:

* Original, temporary and readback checkpoint/training-manifest copies, with
  hashes checked against the remote archive. Tiny historical reports remain.
* A closed, incomplete 30 MiB competition ZIP, which was not a valid archive.
* Six inactive cached chemistry/training Python environments. Their exact
  package versions are retained in the cleanup receipt. These packages are
  reproducible from public installers; macOS environment binaries are not
  useful Kaggle recovery artifacts.
* Targeted reinstallable package caches: RDKit, LightGBM, Polars, PyArrow and
  Torch. uv reported 2,733 files / 502.4 MiB removed. The unrelated running
  mail server used none of these declared dependencies and was preserved.

The six environments had 2,215,313,246 logical bytes; removed file entries had
57,106,096 bytes. Some files had hard-linked copies, so these totals are not
presented as exact physical reclamation. Free disk space after the scoped
deletion was 4,351,332,352 bytes; macOS free-space accounting fluctuates.

Source, Git history, reports, submission receipts, credentials, Kaggle CLI,
financial documents and unrelated repositories were retained. The local CASMI
project was reduced to approximately 12 MiB; uv cache to approximately 556 MiB.

Machine-readable evidence:

* reports/local_training_cleanup_2026-11-16.json
* reports/local_training_archive_manifest_2026-11-16.json

The scoped cleanup script is retained as cleanup_verified_training_20261116.py.
It verifies remote readback hashes before deleting checkpoint files and checks
that the named cached environments are inactive and contain the expected
chemistry packages. Its original receipt is the authoritative deletion record.
