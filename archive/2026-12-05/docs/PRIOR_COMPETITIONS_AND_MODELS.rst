Prior competition notebooks and pretrained model review
======================================================

Review date: 15 November 2026. Source commits, file SHA-256 hashes and original
notebook metadata are retained in ``reports/research/``. Third-party notebooks
were inspected as source, not executed wholesale. Our remote tests are separate.

Earlier competition notebooks
-----------------------------

The CHAMPS 2019 top-10 team links two runnable notebooks from its own repository:

* `Custom GCN <https://www.kaggle.com/code/joshxsarah/custom-gcn-10th-place-solution>`_
  (696 code lines reviewed). It forms folds from unique molecule names rather
  than individual rows. Transfer: group every spectrum of one metric identity
  together. Its target is scalar coupling regression and its metric is log-MAE;
  those results do not predict CASMI MRR or medal odds.
* `Lightweight SchNet <https://www.kaggle.com/code/petersk20/schnet-10th-place-solution>`_
  (1591 code lines reviewed). It models molecular geometry and atom interactions.
  Transfer: preserve complementary structural representations. Raw CASMI spectra
  do not supply its required 3D geometry, so its weights cannot be dropped into
  our MS/MS encoder.
* `Bosch CHAMPS source <https://github.com/boschresearch/BCAI_kaggle_CHAMPS>`_
  explicitly separates training, checkpoint inference and fast precomputed
  ensemble prediction. Transfer: maintain a one-time preparation path and a
  small offline prediction path, bind checkpoints to architecture/configuration,
  and measure ensemble contribution rather than averaging every available model.

For historic CASMI, the primary automated-method comparison discusses
complementarity of learned and chemically interpreted rankings. This motivates
our independent fragment-mass feature family; it is not a recreation of
MS-FINDER or CSI:FingerID and is not a physical fragmentation simulator.
Historical challenge accuracy and candidate restrictions differ from CASMI26.
Source: `CASMI 2016 automated methods
<https://link.springer.com/article/10.1186/s13321-017-0207-1>`_.

MassSpecGym is a scientific benchmark, not an earlier Kaggle competition.
Its demo, evaluation, leakage analysis and v1.5 validation notebooks were
reviewed at the commit recorded in ``primary_source_manifest.json``.
Transfer: test structure canonicalization, candidate identity consistency and
spectra/structure splits before comparing retrieval methods. Its published
metrics and retrieval candidate restrictions are not interchangeable with ours.
Source: `official repository <https://github.com/pluskal-lab/MassSpecGym>`_.

Current candidate-database notebook
-----------------------------------

The `public large-database starter
<https://www.kaggle.com/code/rishavae/casmi-2026-20m-candidate-retrieval-baseline>`_
demonstrates mass filtering, not an MS/MS structure-identification winner.
Source inspection found its per-candidate mass-error calculation refers to a
search position in the sorted mass array instead of that candidate's own mass;
the search position can also be out of range. We use our own adduct inversion,
mass-error computation, stable ranking and metric normalization.

The publisher's raw IK14 deduplication is not the competition's tautomer metric
and does not establish unique scaffolds. Our functional test scanned all eight
PubChem shards, counting 17,595,828 raw rows, and retrieved 32,282 mass-window
rows for eight fixture molecules. This verifies functionality and shows the
candidate-dilution cost: extra coverage needs selective ranking, not arbitrary
truncation to 25 entries.

Pretrained-model decisions
--------------------------

``DreaMS`` — highest-priority spectral embedding branch.
Official HF publisher: `roman-bushuiev/DreaMS
<https://huggingface.co/roman-bushuiev/DreaMS>`_. TorchScript checkpoint is about
468 MB. Our Kaggle offline forward test passes and produces 1024-dimensional
features. Positive protonated spectra within the documented domain only; other
modes use a fallback. Full reference embeddings, independent ranking quality,
Colab parity and GPU throughput remain to be measured.
Host approval: `topic 745604
<https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/745604>`_.

``MIST MSG`` — complementary spectrum-to-fingerprint branch.
The official `MIST repository <https://github.com/coleygroup/MIST>`_ publishes
native PyTorch inference with 4096-bit outputs and spectrum-only cache reading.
The current MSG noaug checkpoint is about 289 MB under the MIT-labelled release
`Zenodo 23303289 <https://zenodo.org/records/23303289>`_. Test status is recorded
separately in ``mist_functional_report.json``. Raw CASMI formula/subformula
assignment and candidate fingerprint matching remain a separate integration.
Use the MSG variant and retain its source code and data provenance.

``GLACIER MSG`` — forward spectrum reranking branch.
The same release provides a roughly 54 MB checkpoint. It can score candidate
fragmentation conditioned on adduct, instrument and collision energy. The
optional ms-pred environment and full forward adapter require their own tests;
a successful checkpoint-format check is not a forward-pass result.
Host approval: `topic 744338
<https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/744338>`_.

``FRIGID`` — de novo coverage branch.
Official checkpoints are explicitly approved by the host, with access to
original training code/data required for reproducibility. The release archive
is about 2.80 GB and stays remote. The decoder requires a fingerprint and a
formula; formula hypotheses must be inferred from permitted inputs. The
upstream repository reports replacing earlier encoders whose synthetic-data
selection used test-formula information. Use revised, pinned artifacts and do
not inherit that evaluation protocol.
Sources: `official source <https://github.com/coleygroup/FRIGID>`_,
`host ruling 746430
<https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/746430>`_.

``MS-BART`` — further generative candidate.
Its `official repository <https://github.com/OpenDFM/MS-BART>`_ describes MSG
and CANOPUS variants and separate fingerprint conditioning. Original release
weights, training-data lineage and the exact fingerprint encoder must be bound
before integration. No quality gain or Kaggle forward result is claimed here.

The host allows open noncommercial sources, while prohibiting proprietary NIST
data and NIST-derived weights. Approval is checkpoint-specific; do not swap an
allowed MSG artifact for a same-named NIST checkpoint.
Source: `host clarification 750330
<https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/750330>`_.

Experiment and evidence policy
------------------------------

The fragment ablation compares the analogue baseline, the existing feature
ranker and the additional untrained chemical feature family. Selection uses
development OOF only; the new audit is evaluated after selection is frozen.
The experiment records MRR@25, hit rates, candidate recall and paired intervals.
It is not evidence of an 80% probability of gold. That goal requires stronger
held-out results, official leaderboard measurements and private-rank uncertainty.

Measured new audit
------------------

The development-selected model uses the fragment ranker at 75% and analogue
ranking at 25%, combined by reciprocal-rank fusion. On the new 120 identities:

=================== =============== ===============
Metric              Analogue        Selected model
=================== =============== ===============
MRR@25              0.40266         0.60932
Top-1               27.50%          45.83%
Top-5               56.67%          80.00%
Top-10              68.33%          86.67%
Top-25              80.83%          95.00%
Candidate recall    100%            100%
=================== =============== ===============

MRR increases by 0.20666 (+51.32% relative); paired stratified bootstrap 95%
interval for the delta is [0.13713, 0.27799]. Seventy identities improve, 21
worsen and 29 are unchanged. The selected MRR interval is [0.54326, 0.67618].
Preparing 59,709 candidate pairs took 1781.51 seconds; selection/evaluation took
10.54 seconds, entirely on Kaggle CPU. Fragment features account for 92.40
seconds of preparation. Neural pretrained models were not included in this
quality measurement.

Natural-product MRR is 0.49645; synthetic MRR is 0.72219. The test mixture is
unknown, so the equal-cohort mean cannot be assumed to predict the competition.
Candidate recall is deliberately 100% in this retrieval audit; new structures
outside the database remain an open task. The positive interval supports this
ranker's gain on this audit; it does not calibrate final medal probability.
