# timsTOF precursor and fragment measurement audit

The audit uses only the pinned official training export. Enveda-180 records
with explicit `instrument_type=timsTOF` and four explicit adducts are eligible.
Select 6,000 raw keys in a deterministic SHA256 order, then parse neutral
single-component structures, check formula agreement and group on the pinned
metric canonicalization. Exclude the recorded R3/FPNet and timsTOF-panel keys
on the raw and metric keys. Use SHA256 of the canonical key to assign roughly
70% to fit and 30% to diagnostics. Enveda natural-product example records and
competition example/hidden test records are outside the measurement.

Compare the originally recorded precursor with `(n M + ion_delta)/abs(z)`.
For each adduct, retain all finite residuals after eligibility checks. Fit a
median ppm shift, median additive mDa shift and a robust intercept-plus-scale
correction on the per-identity medians of fit spectra. Compare those with zero
shift, the fixed +0.80 ppm hypothesis, and a positive-mode electron-mass
hypothesis. Use the same half-width of 3.8 ppm in each comparison. This window
isolates centring effects. It differs from the wider production retrieval
policy. Report window coverage, median absolute residual, 95th absolute
percentile and paired identity bootstrap intervals. The export can already
contain upstream filtering and calibration. This audit cannot estimate
uncurated instrument performance or identify a drift over time.

In the diagnostic split, find pairs of distinct export records of the same
full input structure, adduct and equal recorded nonempty energy list. Take
one such pair per metric identity. One-to-one match up to 20 intense peaks per
record within max(0.002 Da, 20 ppm). Report match counts and matched m/z
agreement, plus a fixed +0.05 Da reference shift as a specificity control.
Both agreement and control are conditioned on peak matching. Without raw
acquisition and replicate IDs, these are agreement diagnostics. They cannot
establish metrological repeatability, resolving power or peak purity.

Results stay aggregate. The audit never ingests test identities or edits the
competition writer. No candidate catalogue is searched, so window coverage
cannot be interpreted as candidate Recall@K or MRR. Future paired ranking
validation needs separate panels and a fixed candidate budget.

## Reproduction

Run on a remote CPU with RDKit 2026.03.3, NumPy, SciPy and Polars. The audit
reuses `experiments/campaign_20261117/numeric_contract.py`. Set `PYTHONPATH` to
that directory or copy the module alongside the audit in a temporary directory.
Supply the pinned official `train.parquet`, the recorded FPNet exclusions and
`reports/issue11_timstof_20261205/exclusion_keys.json` with `--excluded` twice.
Use `--output` for an aggregate JSON file. The result records both module
hashes, the dataset hash and the exclusion-file hashes. It reads no example or
hidden test rows. The example test schema was inspected separately for field
availability.

The recorded result used Polars 1.33.1 on node2 CPU, with two thread slots.
The result documents window coverage and selected fragment matches. Candidate
retrieval and MRR remain to be tested on a separate labelled panel.
