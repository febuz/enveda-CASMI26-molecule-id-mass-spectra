# 10. timsTOF measurement errors and precision

## 10.1 What information the export carries

Claim C18. The inspected CASMI export provides precursor m/z, adduct, polarity, instrument type, fragment m/z, normalized intensities, base peak intensity and the energy list with original energy fields. The training file additionally provides structure, source and reported precursor mass error. The example test file provides molecule and spectrum IDs. Direct MS1 isotope envelopes, retention time, 1/K0, CCS, isolation window, acquisition time and profile peak width are absent from the checked schemas. The timsTOF instrument label provides context for each spectrum.

TIMS separates ions in a gas flow using an electric field. In the described PASEF architecture, ions can accumulate in parallel and then be selected for fragmentation in different mobility windows. The quadrupole isolates precursors and the TOF measures mass per charge. The PASEF study motivates recording energy lists and mobility as measurement context. Establishing the acquisition mode of a CASMI row requires a source record. [R7]

If mobility measurements become available, retain 1/K0, calibrants, drift gas, adduct and charge state. CCS depends on that ion state and the measurement protocol. Compare an observed value with calibrated uncertainty, potentially against a predicted CCS distribution. This can add information for some structural isomers. For queries without a mobility measurement the channel remains unavailable. [R8]

## 10.2 Linking measurement errors to causes

Claim C19. Precursor mass bias is systematic deviation from a reference. Precision describes the dispersion of repeated measurements under specified conditions. Mass resolution requires a peak width or demonstrated separation of nearby ions. Rounded, normalized peak lists support assessment of field quality, residuals and agreement. Raw measurement precision and actual resolution require additional information. [R9]

A ppm scale error grows in absolute mass as m/z increases. A constant Da error has a larger ppm effect at low m/z. Adduct swaps, isotopologue selection and multiple charge states require separate ion hypotheses. Co-isolation can introduce a second series of fragments. Detection thresholds, centroiding, peak selection and base peak normalization affect the stored peak list. For each mechanism, specify which observation could establish it.

A second coherent series of intense fragments can indicate co-isolation. A planned test compares unexplained intensity across energy-matched views of the same molecule and uses simulated mixtures of two labelled reference spectra as a positive control. Raw MS1, retention or mobility information can strengthen the distinction. An inadequate fragmentation model can also produce this pattern. Preserve an uncertainty feature. [R10]

The energy list forms part of the observation. A spectrum combining several settings retains the original list, range, number of energies and an availability indicator. Average energy is a summary feature. Reconstruction at each energy requires separately stored spectra. For instrument transfer, first compare matching structures, adducts and overlapping energies. This reduces confounding from chemical source differences.

## 10.3 Deriving and evaluating mass residuals

Compute monoisotopic mass M for a labelled neutral reference structure. Under an explicitly specified adduct hypothesis, the ion value is x = (n × M + Δion)/|z|. The ion term accounts for electrons once. A cluster has n greater than one. The signed residual is e = 10^6 × (observed m/z − x)/x in ppm. Preserve the difference in mDa as well to distinguish scale from offset.

The pinned Enveda-180 calibration source motivates a hypothesis about a positive sodium formate reference. One electron mass is approximately 0.54858 mDa. For singly charged ions this corresponds to 2.19 ppm at m/z 250 and 0.73 ppm at m/z 750. A constant +0.80 ppm has a different mass dependence. The processing version, anchors and residuals determine whether an offset applies to a source file. [R11] [R12]

For fitting, take the median residual per identity within an adduct. Compare a constant in ppm, a constant in mDa and their robust combination. Keep heavier detection tails visible in the report. State m/z bands, polarity and adduct. When run and time data are available, estimate precision from repeated standards and test drift by holding out complete runs or batches. A constant source correction has no time component.

For two independent technical measurements with equal error variance, Var(x₁ − x₂) = 2σ². Divide the standard deviation of the differences by √2 to estimate σ. For robust central dispersion, one can explore the same calculation with 1.4826 × MAD. Shared calibration error largely cancels in the difference. Compare absolute residuals against a standard as well. If covariance is unknown, report dispersion of the differences without converting it to σ.

For TOF, a simple local calibration is x = a(t − t₀)². At fixed a and t₀, first-order propagation is σx/x ≈ 2σt/(t − t₀). This model requires flight-time or profile data and separate uncertainty for calibration parameters. Resolving power R = x/Δx uses a stated peak width convention, for example FWHM. Spacing between neighbouring exported centroids cannot substitute for that width.

## 10.4 Audit of the labelled training source

Claim C20. The audit measures already processed Enveda-180 training records. It uses only explicitly labelled timsTOF rows and separates canonical identities for fitting and diagnosis. Both parts check source hash, recorded exclusions, adduct and reference neutrality. Natural-product examples and competition test data are outside the calculation. The prespecified comparison fixes half-width at 3.8 ppm to measure centring under an equal window. The node2 audit processed 32,582 rows for 6,000 raw keys. The fit contained 4,156 canonical identities. The diagnostic part contained 1,844 disjoint identities and 10,066 rows. The median in the table is the uncorrected signed residual. The remaining columns show the fraction of spectrum rows in the same mass window.

| Adduct | Rows | Median ppm | Zero | +0.80 ppm | Electron | Fit mDa + ppm |
| --- | --- | --- | --- | --- | --- | --- |
| [M+H]+ | 6,134 | 2.27 | 97.44% | 99.82% | 99.93% | 99.92% |
| [M-H]- | 1,932 | 0.77 | 99.90% | 99.90% | 99.90% | 99.90% |
| [M+Na]+ | 136 | 0.78 | 92.65% | 96.32% | 93.38% | 95.59% |
| [2M+Na]+ | 1,864 | 0.70 | 96.24% | 96.14% | 96.14% | 96.35% |

For [M+H]+, +0.80 ppm improves coverage by 2.46 percentage points with equal weight per identity. The paired 95% bootstrap interval is 1.75 to 3.19 percentage points. For [2M+Na]+, coverage decreases slightly and the interval includes zero. Electron and fitted models are alternatives with separate outcomes. Absolute error was within 20 ppm for all 10,066 rows before correction. Therefore this narrow-window test demonstrates no coverage gain for a wider 30 ppm window on this panel.

The median absolute difference between the recomputed and supplied precursor residual is 1.58 ppm. Models using the training column should establish its definition, sign and reference mass. The diagnostic rows describe one already processed provider export. Most protonated rows lie between m/z 200 and 400. The differences motivate testing by adduct and source, with additional verification at higher masses and on other chemistry.

## 10.5 Turning peak agreement into features

Claim C21. Use one-to-one peak matching. For each candidate, compute explained intensity, supported fragment count, robust residual dispersion and neutral-loss agreement. A shared additive error may cancel in precursor minus fragment when charge and error term agree. That difference therefore needs its own error model. Avoid estimating a shift from the same random fragment matches that subsequently support a candidate.

For the diagnosis, select one pair of distinct exports per identity with the same full source structure, adduct and recorded energy list. Match at most 20 intense peaks per spectrum within max(0.002 Da, 20 ppm). A fixed 0.05 Da shift serves as a comparison control. The strict selection yielded 11 identities with eligible pairs. Matching gave 154 matches, compared with 1 after the shift. Median absolute matched deviation was 2.29 ppm and its 95th percentile was 13.95 ppm. Match tolerance and peak picking bound that distribution. Instrument precision requires separately identified replicates.

Among diagnostic rows, 2,829 had at least one peak above precursor plus 2 Da. In 2,632 rows the energy list contained multiple values. These are triage signals. For elevated peaks, check precursor and adduct semantics, co-isolation and export processing. Preserve original peaks alongside quality masks so any removal rule can be evaluated for truth retention.

Candidate features include original m/z, residual under the reported ion form, residual under prespecified limited alternative ion forms, an uncertainty indicator, number of usable views and dispersion between compatible views. When information is poor, a broader bounded candidate route remains available. A signed residual can improve a soft prior. Evaluation on identical candidates measures whether it adds ranking information beyond library and fragmentation scores.

## 10.6 Testing identification and transfer

Claim C22. Reaching 95% recall requires a frozen labelled timsTOF panel that measures both mass eligibility and actual candidate coverage. First compare existing mass selection with the single measurement correction at the same candidate budget. Count recovered and lost truths before the cutoff. Then evaluate fragmentation and quality modelling with identical candidates. Report top-60, top-25, top-1, MRR and runtime cost by adduct and energy stratum.

The older R3 set had no explicitly labelled timsTOF queries in the checked manifest version. The separate manifest of 156 timsTOF identities could establish instrument provenance. Model validation also requires exclusion from all applicable checkpoints. This audit tests a measurement model on one training source. An independent source or batch test is needed before calibrating the setting for competition data.

TIMS-Bench describes ReFRAME, NIST and plant spike-in studies, including source processing, tolerance comparisons and mobility data. It offers an experimental design for studying lost peaks, co-isolation and calibration with raw or enriched measurement fields. Such laboratory tests ask a different question from structure retrieval in CASMI. Assess data provenance and possible identity overlap in advance. [R13]

## 10.7 Mass residual from a recorded acquisition

The code combines the neutral monoisotopic mass with the adduct contribution, corrects for electrons and divides by absolute charge. Its signed residual is compared against a fixed broad or narrow tolerance. The case collector recalculates 105 precursor residuals against the labelled theoretical ion mass. The worked examples summarize those residuals by query as RMSE. Instrument precision requires replicates under recorded conditions and a model for shared calibration error. Section 10.4 uses its own timsTOF population and coverage experiment.

```python
        theory = (multiplier * rdMolDescriptors.CalcExactMolWt(mol) + delta - charge * ELECTRON) / abs(charge)
        if math.isfinite(theory) and theory > 0:
            errors.append(1e6 * (measured / theory - 1))
```

[Adduct and spectrum schema](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/37d7dc3d8edb55ce71f793e14b61cd3b1d54da8a/experiments/data_model_v1_20261207/PHYSICAL_TABLES.rst#L931-L1068) · [Exact timsTOF audit](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/f32ced29906513d554cc509be0b3c1d1dbc2d7cc/experiments/timstof_metrology_20261208/audit.py#L217-L231) · [timsTOF measurements](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/f32ced29906513d554cc509be0b3c1d1dbc2d7cc/experiments/timstof_metrology_20261208/metrology_result.json) · [Case residuals in the notebook](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/0931bf8fef157d9df4c3a8294ee2936ac0f17a08/docs/paper_review_20261208/CASMI26_code_review.ipynb)

## 10.8 References

R7. Meier and colleagues, Online Parallel Accumulation–Serial Fragmentation with a Novel Trapped Ion Mobility Mass Spectrometer. [Source](https://pmc.ncbi.nlm.nih.gov/articles/PMC6283298/)

R8. Gabelica and colleagues, Recommendations for reporting ion mobility mass spectrometry measurements. [Source](https://doi.org/10.1002/mas.21585)

R9. JCGM, International Vocabulary of Metrology, terms 2.13–2.15 and 2.20–2.21. [Source](https://jcgm.bipm.org/vim/en/)

R10. Pang and colleagues, MetaboAnalystR 4.0, processing chimeric spectra. [Source](https://www.nature.com/articles/s41467-024-48009-6)

R11. Enveda-180, calibration source at commit 2fb7a301470d3ead68769e07bdf736749f67182f. [Source](https://raw.githubusercontent.com/enveda/enveda-180/2fb7a301470d3ead68769e07bdf736749f67182f/data_processing/ms_prepper/calibration.py)

R12. NIST, CODATA 2022, electron mass in atomic mass units. [Source](https://physics.nist.gov/cuu/pdf/JPCRD2022CODATA.pdf)

R13. Rajkumar and colleagues, TIMS-Bench, data release v1.0.0. [Source](https://zenodo.org/records/20816379)
