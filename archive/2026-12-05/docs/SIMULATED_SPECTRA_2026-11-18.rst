Simulated spectra and image sources,18 November2026
=================================================

Current evidence
----------------
A2026 primary study reports gains from simulator-generated training spectra in its own protocol; this supports a controlled experiment, not a promised CASMI improvement: https://arxiv.org/abs/2610.37979 . An independent benchmark audit shows that a simulator can transmit test-identity leakage: https://arxiv.org/abs/2606.19624 .
Split molecule identities/scaffolds before augmenting or simulating. Keep every energy/adduct/tautomer alias of a held-out structure out of project training and the reference library used for its evaluation. Generalization must be evaluated on real measured spectra, not a synthetic-only benchmark.

Prepared and tested here
------------------------
Kaggle data preparation completed:512 train identities with 4096 examples (512 measured +3584 controlled noise variants),128 real development identities and128 new locked real test identities. Exact metric-identity and Murcko scaffold-group overlap are zero.460 previously observed evaluation identities are excluded. Acyclic structures are confined to training; this is not a balanced structural-domain test or an MCES>=10 guarantee.
Noise modes:2/5ppm jitter, lognormal intensity sigma0.1/0.2, removal of weakest10/25% peaks, and their combination. They retain the parent compound label but create zero new independent molecules and do not model collision fragmentation. Missing collision energies are not invented.
Sixteen scientific SVG spectra were generated directly from training peak arrays, with measured/augmented labels. They are illustrations of the numeric training rows, not independent experimental evidence.
Completed 6 from-scratch transformer fits: real-only fingerprint RMSE 0.134146; real+noise 0.134140; paired delta -0.000006, 95% identity CI [-3.027651982847601e-05, 2.10084006539546e-05]. This is auxiliary fingerprint prediction on development spectra, not structure identification MRR. The new locked test was not opened. A spectrum-blind bit-frequency prior scores 0.133705, better than both trained arms: no useful predictive gain has been established and neither pilot model is promoted.
The pilot uses Polars/Arrow/native arrays and PyTorch, without pandas. Six paired runs use3 seeds, identical architecture, initialization/parent sampling and256 gradient updates. Auxiliary fingerprint RMSE/BCE can establish a representation effect; it cannot alone establish a CASMI MRR gain.

Actual fragmentation and manual images
--------------------------------------
Next generator branch: existing host-approved GLACIER MSG. The staged checkpoint is not yet a forward-generation pass. Use the publisher MIST compatibility architecture and pinned ms-pred708148c2a8eb0c32120644436fefd2fe90cd2214 with strict loading. Its documented release uses H+/Na+, Orbitrap/QTOF, energy in eV. NCE percentages cannot be substituted as eV.
FIORA is another useful open generator with MSnLib weights (source e19ef82c9a6cb9dbac92bce23e914008f1aeb44e). Its CLI/SimulationFramework use pandas; a native graph/Polars integration plus output parity is still needed. Source code review is not a functional test. See https://github.com/BAMeScience/fiora and https://doi.org/10.1038/s41467-025-57422-4 .
Vendor manuals need specimen-level review. Thermo Orbitrap-Elite Fig3-3 is a calibration mixture, so it is excluded as single-compound MS2. The Fusion reserpine example includes MS3 and NCE percentages. The Agilent caffeine example includes some accurate labelled fragments, but full centroid intensities and data-reuse rights are not established. The source registry records these decisions.
Raster geometry matters: a500Da axis rendered over1000pixels gives0.5Da/pixel and a half-pixel uncertainty0.25Da (833ppm at300Da). This illustrative bound can be avoided with exact printed peak labels or raw source tables. Do not infer unprinted accurate masses or intensities from a figure.
An image generator cannot establish physically correct labelled MS/MS. Use a forward fragmentation simulator for numeric spectra, then render them with ordinary plotting code. Distinguish real, predicted and noise-augmented spectra throughout.
Source registry: reports/research/top3_solutions_2023_2026/simulation_source_registry.json. All numeric pilot data and models remain on Kaggle; no datasets or checkpoints were restored to the laptop.
