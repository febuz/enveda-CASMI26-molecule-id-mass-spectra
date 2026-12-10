# 5. Models, features and controlled self-improvement

## 5.1 Demonstrating active channels

Claim C10. Listing UltraMS, DreaMS, MIST, JESTR, ICEBERG and GLACIER does not establish a working ensemble. Each scorer must supply an exact checkpoint, preprocessing contract and score table on shared candidate identities. The earlier L2_tims report gives T = 0.850 and ALL = 0.767 in AgentBus 2072. Without matching dataset definitions, candidate universes and metrics, these figures are neither official MRR nor evidence that 0.80 is already close.

Historical panel reports mention 59 of 84 retained features, R3DEV 0.6608 and FRESHDEV 0.4578. R3DEV baselines differ between records: 0.4405 and 0.4419. Unrounded gains and significance therefore remain unconfirmed until paired query outcomes are available. A bootstrap proportion of positive differences equal to 1.0 is not automatically a frequentist p-value of 1.0. FRESHDEV repeatedly influencing model selection is development data, not untouched confirmation data.

## 5.2 Features that may add information

Spectral features include mass error, matched intensity, neutral-loss coverage and energy-dependent fragment consistency. Structural features include fingerprints and formula compatibility. Additional channels provide forward-spectrum scores, analogue support, instrument context and biological priors. Record source family and availability. Correlation between channels also reveals redundancy.

Construct targeted interactions: forward score times fingerprint agreement, adduct times neutral-loss support, model disagreement times library margin, and popularity times spectral support. Do not blindly add every product. Fit transformations on TRAIN and select families using grouped OOF. Higher peak-distribution moments may describe spread, skewness and kurtosis; normalization, m/z range and peak selection must be fixed. Measurement-protocol differences may otherwise dominate these moments rather than chemistry.

Use negative controls: shuffle spectra within a formula group, use priors alone, permute a channel within a query and remove an entire shared source family. If a biological or neural channel retains its gain without the correct spectrum, the gain may primarily reflect a prior or leakage. This differs from improved fragmentation recognition.

## 5.3 Self-improvement with a frozen decision boundary

The learning loop stores OOF predictions, mines hard negatives and classifies failures as generation, selection or ranking loss. Mine isomeric or isobaric negatives from the TRAIN pool. Do not use evaluation labels to retrospectively favour training negatives or generation grammars. Pseudolabels remain predictions with separate provenance and weights.

A confidence model uses OOF data to estimate correct top-1 probability under the specified candidate policy. Measure calibration and risk versus coverage by instrument and condition. A large margin is not a universal probability. Routing may resolve inexpensive high-confidence cases and reserve costly scorers for uncertain cases, but requires measured error costs, measured runtime savings and a general fallback route.

Every promotion requires the same frozen comparison: additional correct candidates, retained and lost correct first places, delta-MRR, interval and runtime. A model does not earn promotion because ten variants were tried and only the best DEV outcome was shown. Use a new independent confirmation set once, after freezing the selection procedure.

## 5.4 From model outputs to one E5 score

For every component, the E5 builder reads the fixed feature order, checks the available source and normalizes its scores within the candidate group. This excerpt combines group scores with a documentation prior. E0 then adds the historical M1 BIO signal. The replay uses E1U to obtain a new order on the same candidates. A group score is dimensionless and gains a probabilistic interpretation only after independent calibration. Compare an additional channel with a paired arm that drops it while retaining the same ranking method.

```python
        frame = frame.with_columns((sum(weights[k]*pl.col('_z'+k) for k in weights)+.15*pl.col('pop_e1')).alias('_e5'))
        frame = frame.with_columns(pl.Series('baseline', add_m1(frame, '_e5', km, .28)))
```

[E5 source code](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/f32ced29906513d554cc509be0b3c1d1dbc2d7cc/experiments/joint_matrix_20261206/prepare_e5_full.py#L174-L191) · [Model and feature registries](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/37d7dc3d8edb55ce71f793e14b61cd3b1d54da8a/experiments/data_model_v1_20261207/PHYSICAL_TABLES.rst#L519-L609) · [Prediction records](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/37d7dc3d8edb55ce71f793e14b61cd3b1d54da8a/experiments/data_model_v1_20261207/PHYSICAL_TABLES.rst#L2611-L2646) · [E1U audit](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/f32ced29906513d554cc509be0b3c1d1dbc2d7cc/experiments/joint_matrix_20261206/results/e_arms_report_E1U.json)
