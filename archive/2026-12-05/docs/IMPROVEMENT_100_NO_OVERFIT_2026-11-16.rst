100 improvement hypotheses and anti-overfitting protocol
=======================================================

These are hypotheses, not measured gains. The first batch is deliberately small.
All scores must name the cohort, catalogue coverage, split, exposure and uncertainty.

Accuracy and robustness
-----------------------

Selection uses identity-grouped development OOF. Already observed audits are diagnostic.
A new confirmation split stays sealed until the shortlist is frozen. Perturbed spectra
are paired stress cases, not independent extra molecules. Record MRR@25, top-k, recall,
paired bootstrap intervals, subgroup support, calibration and resource limits.

Candidate coverage
------------------

* H001: Add openly licensed MassBank structures via precursor-mass windows.
* H002: Add approved GNPS library structures with record-level provenance.
* H003: Retrieve PubChem candidates only within measured neutral-mass uncertainty.
* H004: Enumerate several plausible formulae without using the true formula.
* H005: Expand missing natural-product families from permitted COCONUT releases.
* H006: Preserve charged and neutral representations until metric deduplication.
* H007: Handle multicharged and multimer adduct masses explicitly.
* H008: Join spectra across adducts only when the input molecule grouping permits it.
* H009: Measure candidate recall and dilution as catalogue size increases.
* H010: Use an open-set abstention flag when no candidate fits precursor chemistry.

Spectrum preprocessing
----------------------

* H011: Compare square-root, logarithmic and learned intensity transforms.
* H012: Use ppm-aware matching instead of one absolute fragment-bin width.
* H013: Keep separate fragment and neutral-loss channels.
* H014: Merge duplicate m/z peaks with intensity conservation.
* H015: Retain low-abundance diagnostic peaks with a bounded token budget.
* H016: Remove precursor/isotope peaks using charge-aware tolerances.
* H017: Apply relative rather than fixed absolute intensity cutoffs.
* H018: Normalize collision-energy units and retain unknown-unit flags.
* H019: Estimate and correct small calibration offsets from confident peak matches.
* H020: Preserve negative-ion spectra through a separate supported preprocessing path.

Evidence features
-----------------

* H021: Count matched fragments at several ppm tolerances.
* H022: Weight matched peaks by their information content in training spectra.
* H023: Score explained intensity separately from explained peak count.
* H024: Match several diagnostic neutral-loss families.
* H025: Check candidate subformula feasibility for observed fragments.
* H026: Add precursor mass defect and fragment mass-defect patterns.
* H027: Aggregate evidence across recorded collision energies.
* H028: Represent unmatched high-intensity peaks as contradictory evidence.
* H029: Use candidate-specific nitrogen and halogen chemistry constraints.
* H030: Measure agreement between instrument-specific spectral neighbours.

Transformers and pretrained models
----------------------------------

* H031: Use the approved frozen DreaMS spectrum transformer as an embedding channel.
* H032: Train a small fingerprint head on frozen DreaMS embeddings.
* H033: Build a permutation-invariant raw-peak transformer with padding masks.
* H034: Combine frozen DreaMS with a small trainable peak-transformer residual.
* H035: Predict molecular fingerprints using a preregistered identity-disjoint split.
* H036: Distil a larger spectrum encoder into a smaller offline model.
* H037: Use approved MIST fingerprint likelihoods as an independent channel.
* H038: Forward-score candidates with an approved GLACIER checkpoint.
* H039: Test a permitted generative transformer only on out-of-catalogue cases.
* H040: Use collision-energy and ion-mode embeddings with unknown-value masks.

Ranking and training
--------------------

* H041: Use stronger regularization for the low-identity-count ranker.
* H042: Train ranking losses at molecule level rather than unweighted pairs.
* H043: Sample hard negatives from the same formula or mass window.
* H044: Reweight training molecules so candidate-rich groups do not dominate.
* H045: Compare listwise and pairwise loss on grouped development folds.
* H046: Calibrate selection on the actual MRR@25 objective.
* H047: Use feature ablation to remove unstable proxy features.
* H048: Learn missing-value behaviour instead of silently filling every absence with zero.
* H049: Check source-balanced weights to reduce library-source shortcuts.
* H050: Enforce the same feature generation and dtypes at training and inference.

Ensembles
---------

* H051: Fuse genuinely different spectral, fingerprint and forward-model channels.
* H052: Select fusion weights on grouped OOF only.
* H053: Compare rank fusion with calibrated score fusion.
* H054: Use shrinkage toward the existing model when OOF support is weak.
* H055: Route by ion mode with adequate identity support per branch.
* H056: Route by spectrum quality using a soft gate.
* H057: Use a fixed sticky Markov model only for real ordered collision-energy series.
* H058: Use uncertainty-weighted mixtures with development-only calibration.
* H059: Measure error correlation before adding another model.
* H060: Compare leave-one-model-out ensembles before increasing complexity.

Quantum chemistry and chemistry physics
---------------------------------------

* H061: Calculate GFN2-xTB partial charges for plausible fragmentation centres.
* H062: Use Wiberg bond orders as candidate bond-cleavage descriptors.
* H063: Compare protonation-site microstates rather than one neutral geometry.
* H064: Evaluate deprotonation sites for negative-ion spectra.
* H065: Use conformer ensembles and record descriptor variation.
* H066: Estimate ionization and electron-affinity descriptors with method-specific validation.
* H067: Use approximate bond-energy features only after ion-state checks.
* H068: Precompute quantum descriptors outside the nine-hour inference budget.
* H069: Test QM9 transfer only within its element and molecule-size domain.
* H070: Audit EI-simulator versus ESI-CID mismatch before using simulated spectra.

Robustness and statistical validation
-------------------------------------

* H071: Verify fragment-order invariance of every encoder.
* H072: Verify zero-padding and duplicate-padding invariance.
* H073: Stress measured m/z with preregistered ppm perturbations.
* H074: Stress intensities with fixed lognormal noise levels.
* H075: Drop weak peaks at fixed severities and compare paired degradation.
* H076: Report performance by ion mode, mass and spectrum richness.
* H077: Block validation by chemical identity and structural scaffold.
* H078: Use repeated nested grouped CV for hyperparameter selection.
* H079: Keep a fresh confirmation set sealed until the shortlist is frozen.
* H080: Use paired identity bootstrap intervals and account for multiple comparisons.

Data integrity and calibration
------------------------------

* H081: Deduplicate final predictions using the pinned official metric identity.
* H082: Retain original output SMILES while separating feature representations.
* H083: Check tautomer and stereoisomer aliases across all data splits.
* H084: Reject inconsistent precursor, formula, charge and structure records.
* H085: Audit per-record source licences and model-training-data permissions.
* H086: Keep sample accession and structure metadata out of query features.
* H087: Calibrate top1 correctness on OOF predictions rather than pair probabilities.
* H088: Report Brier, log loss and reliability bins alongside AUC.
* H089: Test missing and malformed adduct handling without silent feature loss.
* H090: Track reused-benchmark exposure and the full experiment count.

Efficient and reproducible inference
------------------------------------

* H091: Use Polars and Arrow streaming rather than pandas materialization.
* H092: Partition feature data by molecule and bounded Parquet row groups.
* H093: Benchmark GPU batch sizes with numerical parity gates.
* H094: Use mixed precision only after measured ranking parity.
* H095: Cache structure fingerprints by metric key and source hash.
* H096: Precompute heavy model embeddings on the provider.
* H097: Export rankers and MOJOs and verify original-score parity.
* H098: Release isolated worker processes and verify memory high-water marks.
* H099: Use a fixed runtime budget and a validated graceful fallback.
* H100: Package offline assets with hashes and separate training from fast inference.
