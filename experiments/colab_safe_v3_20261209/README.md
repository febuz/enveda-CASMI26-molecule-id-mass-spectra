# Safe v3 in Colab (owner 09-12)

The owner asked to open Safe v3 in Colab, step through it, generate case data as in the case PDFs, link the full datasets
via Drive, and default to a T4 GPU.

## Notebook
* **Link:** https://colab.research.google.com/drive/1IbijBzc3ZhWxWl-Gvt2HjBxuBFa8T6xf, in the Drive folder
  `CASMI26_colab/notebooks`. The folder is owned by ehhauwert, shared with develuse, and develuse has a shortcut in
  My Drive.
* **Built by:** `build_colab_safe_v3.py` from the exact submitted notebook (`develuse/finalist-1-safe-060` v3, sha
  db239bc9…).
* **Safe v3 changes:** none, except one recorded change in cell 25. The pandas assert also accepts a pandas module that the
  Colab runtime itself had loaded before any pipeline code ran.
* **Added cells:**
  * **Colab-A:** T4 check and Drive mount.
  * **Colab-B:** inputs, one zip per input on Drive with a manifest; unzipped into the Kaggle layout `/kaggle/input/...`.
  * **Colab-C:** environment report.
  * **Colab-D:** case data of the run on the visible test.
  * **Colab-E:** the fold-safe dev-case replay and the case PDFs.

## Drive layout (`CASMI26_colab`)
* `inputs/{competitions,datasets,notebooks}/<slug>.zip` + `<slug>.manifest.json`: the 21 inputs of the Kaggle run.
  * Seeded from Kaggle with `seed_inputs.py` and `drive_put.py`, as ehhauwert, because the develuse Drive has 1.8 GB free.
  * A missing input is fetched by Colab-B itself; this needs the Colab secrets `KAGGLE_API_TOKEN`, or `KAGGLE_USERNAME` +
    `KAGGLE_KEY`.
* `replay_bundle/replay_bundle.zip` (104 MB, sha 3d796c4d…), from node2 `finalist_replay_20261209`. It holds:
  * the R3DEV inputs;
  * the fold-safe L2 scores;
  * the exact Safe and RiskOn notebooks;
  * the replay, export and PDF scripts;
  * the cv5 fold configs;
  * `kaggle_run_stats.json`.
* `runs/<UTC>/`: every Colab run (`kaggle_working`, `case_pdfs`, `case_evidence`).

## Known differences from Kaggle
* **Machine:** Colab gives 2 vCPU and 13 GB unless High-RAM is chosen; Kaggle gave 4 vCPU and 29 GB. Colab-C records the
  package versions.
* **Kernel-output inputs:** taken from the latest version of each kernel at seeding time.
  * The Safe v3 cells still assert the hashes of the key assets (library manifests, ranker sha e82e3775, BIO5 M2/M3).
