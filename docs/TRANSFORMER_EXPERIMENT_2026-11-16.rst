Spectrum transformer: design, budget and proof requirements
===========================================================

The code and background notebook are built. Execution status and measured
results belong in reports/campaign_20261116; building the model is not an
accuracy claim. Source snapshot: experiments/campaign_20261116/transformer_v1_sources.

Architecture
--------------

The new encoder treats up to 100 fragment peaks plus a precursor token as a
set. Its features are scaled m/z, neutral loss, intensity, log intensity, mass
defect and 16 sine/cosine Fourier frequencies. A learned CLS token pools two
transformer layers of width 128, four attention heads and feed-forward width
256. Padding is masked. There are no position embeddings for peak order.

Three fixed variants are compared:

* Raw: peak transformer -> fingerprint head.
* DreaMS control: approved frozen DreaMS embedding -> fingerprint head.
* Hybrid: concatenate both representations -> fingerprint head.

The head predicts 2,048 Morgan fingerprint bits. Training uses weighted binary
cross entropy. Molecules are ranked by probability-Tanimoto against candidates
within measured precursor mass windows. Fingerprint loss is not the competition
metric; epoch and variant selection use development MRR@25.

The DreaMS API documents using its pretrained representations in a custom
PyTorch model: https://dreams-docs.readthedocs.io/en/latest/tutorials/pre_trained_module.html.
The offline checkpoint and licence/source hashes were already staged in the
private approved-model preparation. The custom peak transformer is our code.

Theoretical size before measurement
-----------------------------------

Counting the declared linear, attention and layer-normalization parameters
gives approximately 1,387,136 trainable parameters for raw, 1,577,472 for the
DreaMS head and 1,913,472 for hybrid. These are analytical counts from this
architecture; the frozen DreaMS backbone is additional and is not trained.
The hybrid's float32 parameters occupy about 7.65 MB. Parameters, gradients
and two Adam state tensors together suggest about 30.6 MB, excluding activations,
temporary kernels, CUDA context and the input tensors.

At batch 128 and sequence length 102, two layers of four-head attention have
about 42.6 MB of float32 attention-score storage if represented densely once
per layer. Backward work and implementation details add memory; optimized
attention kernels may change materialization. This is a budget estimate, not
a measured GPU-memory result. Use the worker's CUDA high-water mark for the
actual assigned device.

For 8,448 one-spectrum identities, packed 101x2 float32 spectra occupy about
6.83 MB, 1,024-dimensional DreaMS embeddings about 34.60 MB and float32 bit
targets about 69.21 MB. Catalogue candidate fingerprints and metadata are
additional CPU memory. Polars/Arrow and bounded Parquet scans avoid loading
all training peak arrays; no pandas path is used.

Validation and overfitting control
-----------------------------------

Canonical metric identities determine training, development and confirmation
roles. All earlier ranker development/audit identities are excluded, including
canonical aliases. At most 8,192 identities train the head; up to 128 development
and 128 confirmation identities are separate. The official metric is pinned to
RDKit 2026.03.3.

All three architectures and the eight-epoch/patience-two limit are declared
before training. The best epoch and architecture are selected on development
MRR alone. The selection file is saved before confirmation metrics are computed.
No selection occurs on the confirmation metrics or leaderboard.

This confirms retrieval from an existing structure catalogue; it does not prove
de novo identification. DreaMS pretraining may have included related public
structures. Identity-disjoint fitting does not establish scaffold independence
or absence from that pretrained corpus. The confirmation set becomes observed
after this run and must not be reused for subsequent adaptive model selection.

Accuracy and robustness are separate outcomes
----------------------------------------------

Clean confirmation reports MRR@25, top1/top5/top25, catalogue recall and paired
identity-bootstrap intervals versus the DreaMS-head control. Report a null or
negative result as such; a trained transformer is not inherently an improvement.

Metamorphic checks test fragment permutation and extra masked padding. Their
numeric invariance is a correctness property, not extra accuracy evidence.
Fixed spectrum stresses use 5 ppm fragment jitter, lognormal intensity noise
with sigma 0.2, and dropping the weakest 25% of peaks. DreaMS and the selected
model receive the same perturbed spectra; report paired degradation from clean.
The first run's stress outputs are descriptive: do not infer statistically
proven robustness superiority from a mean difference without its interval.

The reused 332-identity benchmark is excluded from architecture selection.
No current external, public-leaderboard or medal gain is claimed for this model.
All checkpoints and full data stay on Kaggle. Only small evidence returns to
the laptop. The parent notebook creates no CUDA context; the worker releases
models between stages and its process exits after the run. No automatic
production promotion or official submission occurs.
