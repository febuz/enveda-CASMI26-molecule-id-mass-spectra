Structure-only memoization for the offline notebook
===================================================

The label-blind256-candidate stage profile found47.149seconds in the unchanged
tautomer identity calculation, versus0.911seconds in the other measured stages.
Normalization was98.10% of these sampled stages. The sample spans four fixed
query windows; it is not a population timing estimate. Ignoring cache cost,
Amdahl's upper bound is about52.7x for those sampled stages alone. This is not
a measured full-notebook speedup: catalogue scanning, reference loading,
neural-input assignment and independent final metric checks still cost time.

The new ``casmi26-canonical-structure-cache`` CPU job stores exactly three
columns: raw SMILES, original official metric key, original feature SMILES.
The normalizer and RDKit2026.03.3 are unchanged. There are no query IDs, query
peaks, query-derived features, target labels or per-query predictions in the
cache payload. Observed mass windows identify useful catalogue structures to
precompute. The cache key is the raw structure, not an input molecule ID.
This is preprocessing/memoization, not fitting or output lookup.

Each shard is read back and hashed. The inference loader checks the manifest,
hashes and schema, checks conflicts against original assets and independently
recomputes32 hash-selected raw structures. Cache misses use the original
normalizer. A different hidden rerun input is therefore still processed
generically, with a possible runtime change. The source-query hash is for
provenance; the inference code does not require its input hash to match it.

No whole-pipeline speedup or completed cache result is claimed until its remote
receipt and the actual inference run pass. The objective is to run the long
structure preparation on CPU, then spend bounded T4 quota on the final complete
model notebook. The separate CPU-inference alternative remains prepared.

The detached local controller runs only API control and small evidence handling.
Models and full data remain on Kaggle. It gates development preparation,
T4 scoring, Synapse selection, frozen fresh confirmation, and final inference.
Only a positive predeclared quality gate and a fully valid, nondegraded offline
run permit an official submission request. An accepted request is not a score
or a medal. Repeated requests are prevented by intent/receipt files.

Controller: ``launch_neural_campaign.py`` / ``run_neural_campaign.py``.
Receipts: ``reports/progress_20261118/campaign_control/``.
Completed reports and version rows are pushed to the private GitHub repository
under process locks. Failures are recorded and halt automatic promotion.

Notebook: https://www.kaggle.com/code/develuse/casmi26-canonical-structure-cache
