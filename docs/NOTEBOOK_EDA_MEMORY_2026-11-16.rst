Notebook presentation and bounded EDA memory
===========================================

The competition notebook now has an introductory banner, readable stages,
training/test metadata cards, precursor-mass distributions, ionisation/adduct
charts and a final validation receipt. It remains private and offline.

EDA runs in a separate CPU process with CUDA_VISIBLE_DEVICES empty. It reads
only precursor_mz, ionization_mode and adduct in 4,096-row Arrow batches. It
does not read structures, labels or full peak arrays, and it creates no pandas
dataframe. Batches are deleted, garbage collection runs and Arrow releases
unused memory after every batch. Each figure is closed after saving. At worker
exit the operating system reclaims its entire heap before inference begins.

Model inference also runs in its own process, so its frames, fingerprint/identity
LRU caches and any device context are released when it finishes. The notebook
kernel retains only paths, small output files and summary displays. CSV final
checks stream rows rather than creating another dataframe. The EDA never imports
Torch or CuPy and never creates a CUDA context merely to clear an unused GPU.

This uses temporary RAM; a zero-RAM EDA is not claimed. The measured temporary
worker peak was 148,094,976 bytes, approximately 141.2 MiB. No EDA GPU memory
was used. The worker exits before the separate inference process starts.

Verified preview
----------------

https://www.kaggle.com/code/develuse/casmi26-memory-bounded-eda

Version 1 completed successfully. It scanned metadata for 2,539,608 training
spectra and 1,213 test spectra in 23.74 seconds. After cleanup, live Arrow
allocation was zero bytes and zero figures remained open. Both plot PNGs were
visually reviewed. Combined plot files occupied 74,684 bytes. Aggregated report
and images are retained as small evidence, not raw training data.

Model preservation
------------------

The three model sources embedded in the new notebook were parsed from the
actual ipynb and compared byte for byte with the existing frozen sources:
pipeline.py, fragment_features.py and fragment_inference.py. All matched.
Weights remain .25 analogue and .75 fragment LambdaRank. Model/selection SHA
checks inside inference remain active. No category-expert model is promoted
as part of this presentation change. No official submission is automated.

Main notebook
-------------

https://www.kaggle.com/code/develuse/casmi26-fragment-ensemble-submission

The full inference is executed again by Kaggle after publishing a new notebook
version. Its run status must be reported separately from the passed EDA preview;
the formatting change itself is not a new leaderboard score. The previous
validated inference and official submission receipts are preserved.

Files
-----

* eda_metadata.py: isolated streaming EDA worker.
* make_submission_notebook.py: reproducible notebook generator.
* reports/notebook_eda/v1/eda_report.json: measured resource usage.
* reports/notebook_eda/model_source_preservation.json: actual embedded-source hashes.
* reports/notebook_eda/v1/01_precursor_distribution.png and
  02_ionisation_and_adducts.png: visually checked report images.

GPU development is still assigned to the separate Colab/Deepnote ipynb. Its
Kaggle CPU parity anchor passed, but an external notebook connection is still
required before an external GPU pass can be recorded.
