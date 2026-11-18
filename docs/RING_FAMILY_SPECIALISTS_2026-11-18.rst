Ring-family specialists for CASMI26
==================================

Status: experimental branch requested by Edwin,18 November2026. The frozen
FIORA confirmation and execution-repair submission are separate. A class
classifier alone is not an identification model or evidence of higher MRR.

What the measurements justify
-----------------------------

The new256-identity panel contains147 previously unseen nonempty Murcko cores
relative to the specified22462 project-pool structures;36 targets are acyclic.
This supports testing a hierarchy of broad families, rather than an exact-core
softmax that cannot name a previously unseen class. External foundation-model
pretraining overlap remains unknown.

Separately, the frozen FIORA mixture passed its one-time confirmation:
MRR0.40478452 ->0.41575663 (+2.7106% relative), top1 80 ->84/256,
paired95% MRR delta interval[0.0026617,0.0211532]. No ring router contributed to
that result. No official leaderboard or medal inference follows from it.

How to route an unknown spectrum
--------------------------------

1. Encode measured fragment peaks, neutral-loss patterns, precursor and adduct.
   A supervised classifier estimates p(family | spectrum), with calibration
   learned on development data. No target SMILES, true class or source name
   enters the query features.
2. Known TRAINING structures and enumerated CANDIDATE structures receive a
   deterministic RDKit label. These structural labels can train the classifier
   or check a candidate's compatibility with its predicted query family.
3. Combine specialist scores softly. Uncertain or unsupported domains keep the
   global model; an erroneous family prediction must not delete the true
   candidate. Exact specialist mixture weights still require development MRR
   tests and a new confirmation before deployment.
4. Evaluate classification, calibration and final identification separately.
   Better family AUC is insufficient if MRR@25 falls after routing.

NPClassifier is a useful reference for classifying known structures into a
biosynthetic hierarchy, but its inputs are structural fingerprints. It is not
an MS-only oracle for unknown query structures:
https://pubs.acs.org/doi/10.1021/acs.jnatprod.1c00399 .

Operational ontology and model hypotheses
-----------------------------------------

The first mutually exclusive ontology uses the following priority: acyclic;
macrocycle (an RDKit atom ring of size>=12); spiro/bridged; fused; remaining
single rings; remaining multiple unfused rings. It is an operational partition,
not a complete natural-product taxonomy or a unique chemical ring decomposition.

=============================== ===========================================
Family                          First hypothesis to test
=============================== ===========================================
Acyclic                         Global baseline and local FIORA evidence
Macrocycle                      GLACIER-MSG subgraphs; extra cyclic standards
Spiro or bridged                 GLACIER-MSG and MIST connectivity evidence
Fused aromatic                  MIST fingerprint and ring-fragment evidence
Fused mixed/saturated           FIORA versus GLACIER-MSG, measured CE variation
Single aromatic                 MIST plus global analogue evidence
Single nonaromatic heterocycle  Charge/adduct-aware local fragmentation
Single nonaromatic carbocycle   Global and predicted-fragment evidence
Multiple unfused rings          Local cleavage and cross-ring connectivity
=============================== ===========================================

These are competing hypotheses, not established per-family winners. Fragment
mass conservation and charge retention apply across families. A connected ring
fragment often requires more than one bond cleavage, motivating a comparison of
local cleavage with subgraph models. Rearrangement and ionization chemistry
mean simple graph cuts are incomplete physical models.

An oxygen-rich5/6-member ring is stored as an additional structural proxy. It is
not called a confirmed sugar or glycoside. Exact neutral-loss hypotheses can
support a candidate, but a mass loss is not a unique structural identification.

Use only permissible model variants. The publisher repository describes
GLACIER and ICEBERG and distinguishes its MassSpecGym and NIST workflows:
https://github.com/coleygroup/ms-pred . Existing host permissions are pinned in
reports/research/host_permissions.json. NIST-derived weights are excluded.

First executable classifier pilot
---------------------------------

Data preparation and fitting are separate private Kaggle notebooks. All
processing is remote: Polars/Arrow/native Parquet -> PySpark/SynapseML -> a
native LightGBM export, with JVM/native probability parity. No pandas is used.

Parents are selected from the previously excluded14032-identity preselection
pool, and the entire8448 augmentation preselection superset is excluded without
opening its older locked128 file. Consumed/public reserved identities are
excluded too. The new strict256 inputs are not mounted. Positive mode only is
the initial scope. Per-class quotas cap train/development/validation at384/96/96.

All identities, acquisitions and synthetic measurement noise stay in the same
role. Nonempty atom-specific Murcko cores define groups. Acyclic compounds use
their full generic graph topology, rather than pretending every empty Murcko
core is the same informative scaffold. Group intersections are asserted empty.

Two fixed models share100 iterations,15 leaves and depth5:

* Metadata/spectrum-shape control:12 query-observable features.
* Spectral model:the same12 plus128 relative-fragment,128 neutral-loss and128
  absolute-fragment intensity bins. No mass-error-to-truth feature is used.

Training receives one marked noise variant per parent. Temperature selection
uses development logloss over[0.7,1,1.5,2,3]. One separate scaffold validation
reports class accuracy, top2, macro-F1, supported-class AUC, logloss, multiclass
Brier and ECE, together with a class-prior control. A scaffold-cluster bootstrap
compares spectral and simpler models. Calibration applies to this class-capped
pilot distribution; the unknown competition class prevalence may differ.

Extra data: traceable measured spectra first
-------------------------------------------

The MSnLib paper provides open annotated MS2/MSn spectra, and explicitly links
the deposited libraries and licenses:
https://www.nature.com/articles/s41592-025-02813-0 . The pinned additional source
is Zenodo21105617, the positive and negative TargetMol natural-product MS2 JSON
files, total43,855,344 bytes, CC BY4.0. Original size/MD5 and metadata SHA are in
reports/research/ring_family_20261118/msnlib_targetmol_source.json.

The curator must retain source IDs, instrument/energy where supplied, SMILES,
metric identity, numeric peaks and family assignment. Existing training-parent
identities can supply extra acquisitions. Development/validation identities
stay outside training. Newly encountered identities remain separately indexed
until all held-out identity/scaffold exclusions are verified. More acquisitions
of one molecule are not more independent molecules.

MassSpecGym is another permitted measured-source option, with source/split
metadata and public documentation:
https://huggingface.co/datasets/roman-bushuiev/MassSpecGym . Reuse the staged
compact artifacts before downloading a full corpus. Respect per-record rights
when adding MassBank; its records do not all share one universal license.

FIORA-generated spectra may later supplement TRAINING-only structures with
explicit simulated provenance and weights. Simulations, perturbed peaks and
rendered spectrum pictures never become measured validation evidence. Source
scaffold coverage, duplicate rate and gain on a reserved real-spectrum test
determine whether each data addition is retained.

Artifacts and promotion gates
------------------------------

Code:experiments/generalization_20261118/ring_ontology.py,
prepare_ring_router.py,train_ring_router.py,ring_router_plan.json.
Control:run_ring_router_campaign.py. Evidence is captured under
reports/progress_20261118/generalization/ring_control/.

Classification must first outperform the simple control on unseen scaffold
groups. Then compare global, soft-family consistency, learned specialists and
a permuted-family placebo on development identification panels. Freeze any
winner before a new real-spectrum confirmation. Classify unknown families
conservatively, measure runtime, and complete offline/hidden-input checks.
No automatic deployment follows from the classifier pilot.
