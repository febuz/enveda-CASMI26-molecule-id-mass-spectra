Official submission and external benchmark
==========================================

This release responds to Edwin's explicit instruction to make the first
official CASMI26 submission. A validated candidate is submitted; awards are
reported only from official rank evidence and final contest outcomes.

Frozen submission model
-----------------------

* Kaggle notebook: ``develuse/casmi26-fragment-ensemble-submission``, version 1.
* CPU, internet disabled, timeout 32,400 seconds, internal work budget 28,800.
* 25% analogue retrieval / 75% fragment-feature LambdaRank, reciprocal-rank fusion.
* Ranker SHA-256:
  ``e82e37753b61d1fc5a9ac1da665a25eac44fb7a97449e93ec30d9f0659a3c5ff``.
* Selection SHA-256:
  ``d1014a5465040bcc66b7d5a485599e9c5eee5032300446b68d06234213c48d9b``.
* Uses the pinned v4 private assets and frozen audit-kernel outputs. No training,
  tuning, generated truth, or manually entered test predictions in inference.
* Test IDs are discovered at runtime. Each ID appears once; 1–25 valid candidate
  SMILES are deduplicated using the pinned official metric.
* The source audit MRR@25 is 0.609316 on 120 identities, with correct targets
  retained in the candidate catalog. This is not an official leaderboard score.
* First official submission is expressly authorized now. Colab parity remains
  pending and is not retrospectively claimed by a successful Kaggle run.

Remote-only execution
----------------------

Generate the code locally, execute data/model work only on Kaggle::

    python make_submission_notebook.py
    kaggle kernels push -p kaggle/casmi26-fragment-ensemble-submission --timeout 32400
    python submit_official.py

``submit_official.py`` waits for a complete notebook, reads back its small
validation report and submits the versioned remote ``submission.csv`` using the
Kaggle code-competition interface. It retains the request and scored result
under ``reports/official_submission/``. An existing request receipt prevents an
automatic duplicate submission. Inspect the receipt and official submissions
before retrying any failed controller.

The controller needs an authenticated Kaggle CLI. Do not embed credentials in
source or notebooks. It downloads small evidence files only; competition data,
models and predictions stay on Kaggle. Official results, rank snapshots and
source hashes must also be recorded in ``VERSIONS.json`` / ``VERSIONS.csv``.

Independent spectra data
-------------------------

Primary source: the official MassBank-data 2026.11 release. It is described in
`MassBank: an open and FAIR mass spectral data resource
<https://doi.org/10.1093/nar/gkaf1193>`_. Original record citations and individual
licences are retained; generated plots preserve attribution and data terms.

``MassBank.json`` is structured JSON-LD metadata. The associated MSP file
contains the measured peak lists. Its NIST-format name denotes a file syntax:
these are the public MassBank measurements, not the proprietary NIST library.
Both official release files are checked against publisher SHA-256 values.

Notebooks, both private:

* ``develuse/casmi26-independent-spectra-source`` version 2 downloads and checks
  the primary files on Kaggle, retaining their schemas and source evidence.
* ``develuse/casmi26-independent-spectra-benchmark`` version 2 curates measured
  LC-ESI MS/MS and separately generates composition-constrained MS1 simulations
  and spectrum/structure pictures. Version 1 was superseded before benchmark
  use to remove answer-bearing source IDs and metadata from query inputs.

Curated records require an explicitly supported open licence, consistent
published SMILES/formula/InChIKey, a supported adduct, finite peaks and a
precursor mass within max(0.003 Da, 10 ppm) of the structure-derived mass.
The absolute floor can exceed 10 ppm for low-mass compounds. NCE is retained as
NCE and is not silently relabelled as collision energy in eV.

Competition-training overlaps are excluded first by raw connectivity key and
then by the official normalized identity. The safe prefilter derives heavy-atom
composition from actual training SMILES, rather than trusting stored formulae.
The measured set targets up to 1000 identities and three spectra per identity;
the report gives the actual count after all exclusions, including rejected data.

Benchmark files remain in the versioned Kaggle output:

* ``external_measured_queries.parquet`` — anonymous IDs and measured spectral
  inputs only. No structure, formula, source accession, label-derived mass error
  or source URL in the model inputs.
* ``external_labels.parquet`` — separately stored published structures/formulae.
* ``source_and_composition_manifest.csv`` and ``ATTRIBUTION.csv`` — traceability,
  composition checks and per-record publication/licence evidence.
* ``simulated_ms1_envelopes.parquet`` — separately labelled theoretical isotope
  envelopes. Nominal bins contain probability-weighted exact-mass centroids;
  fine isotope structure is unresolved. These are not experimental MS/MS.
  Simulations consistently use ``[M+H]+``; the measured MS/MS retains its
  published positive/negative adduct. Compare absolute masses with that adduct
  distinction in mind. Formula and neutral mass refer to the same molecule.
* ``gallery.html`` and ``images/`` — measured spectrum, separate simulated MS1
  plot and 2D structure, linked to the original record.
* ``benchmark_report.json`` / ``frozen_benchmark_plan.json`` — counts, checks,
  exclusion evidence, limitations, selection seed and content hashes.
* ``benchmark_bundle.zip`` — complete generated benchmark package on Kaggle.

The primary panel passed with **948 measured MS/MS spectra / 332 independent
compound identities**, plus 332 separately simulated MS1 envelopes and 332
spectrum/structure picture pairs. Its maximum observed precursor error is
3.70 ppm. The source includes 4687 spectra passing initial quality checks;
raw training overlaps and a further canonical alias were excluded before the
final primary panel was frozen.

``develuse/casmi26-independent-full-spectra-library`` retains all eligible
acquisitions instead of capping each compound at three. Its report gives the
full measurement count: **4686 measured spectra across the same 332 compounds**.
These extra collision energies and instruments increase
spectral diversity, not the count of independent molecular identities.

``develuse/casmi26-external-frozen-evaluation`` tests the exact submitted model
once on the anonymous primary measured panel, reading labels only after
inference. It reports candidate coverage, MRR@25, top-k and a paired interval
against the analogue baseline. No correct target is inserted into the candidate
database; theoretical MS1 images are not counted as MS/MS validation samples.

The benchmark is frozen before model evaluation and must not become training
data. Independence is established against the competition training identities
used by our current submitted model. Exposure through external pretraining of
DreaMS, MIST or other public-library models is unknown and must be assessed
separately. Original author assignments are computationally cross-checked;
this project does not claim new laboratory confirmation of every structure.

No award claim follows from simulations or pictures. Real measured MS/MS,
theoretical MS1 and official competition scores remain separate evidence types.
