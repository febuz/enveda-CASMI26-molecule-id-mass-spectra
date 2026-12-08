TPU pilot execution and recovery
===============================

This is an auxiliary spectrum-to-fingerprint model, not an independently
validated SMILES ranker or competition submission. The current Kaggle MassGuard
candidate is separate. Source and hyperparameters are fixed in PREREG.rst.

Observed hardware evidence
--------------------------

Session casmi26-tpu-train-20261207 returned one TPU v5e device and JAX0.11.2
backend tpu. A compiled matmul and eight finite synthetic optimizer updates
passed. This only proves access and basic differentiation. Zero reported CU
balance did not prevent that allocation; it does not establish a pricing policy.
The recorded active usage rate was3.51 CU/hour including the separate CPU guard.
No credits were purchased and Claude's casmi26-guard session was not changed.

Source/data boundaries
---------------------

features.py produces2060 fixed features:1024 m/z bins,1024 precursor-product
m/z difference bins, and12 metadata/moment/interaction features. Differences
in m/z are not automatically neutral-loss masses for every charge/adduct.
The first four central/raw moment summaries are bounded near zero variance.
Spectral peak-order and positive intensity-scale invariance passed on node2.

prepare.py runs on node2 CPU, never the laptop. Pinned official raw data hash,
four panel hashes, source hashes and split/cohort evidence must all pass.
Atom counts are only a necessary-condition prefilter for alias comparisons;
exact identities still come from the owned RDKit2026.03.3 canonicalizer.
The expensive exclusions are cached against raw/common/panel/composition
hashes. Invalid or interrupted data preparation never becomes a PASS receipt.
The initial uncheckpointed CPU attempt was interrupted and preserved.

Training and storage
--------------------

train.py refuses a backend other than TPU. It verifies the array SHA against
preparation_receipt.json and writes latest.npz plus metadata every250 updates.
The training checkpoint is saved after1000 updates. Its own parameters and
Adam state continue at a lower learning rate for500 finetuning updates.
Each snapshot contains float32 model/optimizer arrays, step, exact input/source
binding and NumPy RNG state. --resume accepts a verified compatible NPZ and its
same-stem JSON. A partial600-second run remains PARTIAL_RESUMABLE.

The active controller is a temporary operator helper, not a historical replay
service. It waits for the real preparation receipt, transfers the owned arrays
through the authenticated Colab Contents API without a local dataset file,
then executes the trainer once. SSH returned403, so no SSH security settings
were changed. A regular Contents upload was verified separately.

Node2 root: /mnt/pmem1/casmi26/tpu_moment_fp_20261207
Colab root: /content/casmi26_tpu_pilot
Operator state: /private/tmp/casmi-colab-tpu-20261207/status.json

After training, model snapshots are archived and copied directly to node2;
the archive SHA must match before the controller releases its own TPU session.
The controller never submits a competition prediction or modifies a GPU queue.
Do not treat a waiting controller as active training. Inspect the training
report's backend, actual step counts, status and exported hashes before any
claim of completion. DEV loss/Tanimoto are diagnostics, not MRR or independent
holdout evidence. No automatic retraining, model promotion or public release.
