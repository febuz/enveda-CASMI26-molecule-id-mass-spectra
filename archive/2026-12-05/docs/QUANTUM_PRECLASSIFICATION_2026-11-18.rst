Quantum-chemistry-guided preclassification
==========================================

This is an implemented remote experiment for Edwin Hauwert. Class prediction,
development ranking and an official competition score are different evidence.
No gold-medal guarantee or new-data identification gain is inferred from a
surrogate class score. All data and weights remain on private Kaggle jobs.

Physical ordering of the problem
--------------------------------

1. Use the measured polarity, adduct and charge first. A protonated ESI ion
   [M+H]+ has an extra hydrogen nucleus and charge+1; a closed-shell neutral
   therefore retains its electron count. Raising charge on unchanged atoms
   instead removes an electron. The current numerical pilot supports neutral,
   connected N/O/S parents, up to60 heavy/128 total atoms and positive [M+H]+.
   Negative ions, metal adducts and radical ions require separate supervision.
2. Describe the electronic response to protonation. Protonation sites and
   migration can alter fragmentation; the gas-phase lowest-energy protomer
   alone need not produce the experimental spectrum. Up to2 element-diverse
   valid sites are used as a small pilot, with equal descriptor averaging.
   These are neither a complete protomer ensemble nor Boltzmann populations.
3. Keep ring topology as an independent structural task/control. It is not
   interchangeable with an electronic fragmentation mechanism.
4. Ultimately test energy-dependent fragmentation barriers and pathways.
   Thermodynamic stability and a single bond-order difference cannot by
   themselves establish which CID channel is kinetically accessible.

Evidence for protonation/mobility:
https://pmc.ncbi.nlm.nih.gov/articles/PMC11492807/ and
https://pubmed.ncbi.nlm.nih.gov/38445745/ .
QCxMS/CID and current QCxMS2 documentation:
https://pubmed.ncbi.nlm.nih.gov/34080847/ and
https://xtb-docs.readthedocs.io/en/latest/qcxms2_doc/qcxms2.html .
These are theoretical motivation, not validation of our particular classes.

What is actually calculated
----------------------------

GFN2-xTB single points use deterministic ETKDG conformers with converged
MMFF94/UFF classical preparation. They are not quantum-optimized free energies,
proton affinities or dissociation barriers. Atom/electron counts, charge sums,
bond-order symmetry and rigid-motion energy/charge invariance are checked.
Angstrom coordinates are converted to bohr, Hartree energies to eV.
The native interface is pinned to xtb22.1:
https://github.com/grimme-lab/xtb-python/tree/v22.1 . GFN2 primary paper:
https://doi.org/10.1021/acs.jctc.8b01176 .

The first descriptor is positive-part atomic-charge participation,
(sum q+)^2 / (N sum(q+^2)). It describes a chosen charge partition and includes
the parent's polarization; it is not the isolated extra proton's charge or a
unique observable measure of charge location. The second descriptor is the
largest mapped heavy-bond Wiberg-order decrease after protonation, including
classical geometry response. It is not a BDE or reaction barrier.

TRAIN-only median thresholds define four operational joint classes:

* low charge participation / low bond response;
* low charge participation / high bond response;
* high charge participation / low bond response;
* high charge participation / high bond response.

These labels are approximate calculated descriptors, not experimentally proven
fragmentation mechanisms. A separate binary head predicts raw charge-state
energy curvature E(M+)+E(M-)-2E(M) at the neutral geometry. It is not an optical
gap or calibrated chemical hardness. A precursor-only control tests whether
its apparent predictability is predominantly a molecular-size effect.

Learning and inference
------------------------

Frozen FP32 DreaMS embeddings are compared with spectral histograms and their
hybrid using fixed PySpark/SynapseML LightGBM classifiers. Feature choice and
temperature use development logloss, never identification confirmation labels.
Native/JVM probabilities are checked through VectorUDT Parquet and Polars,
without pandas. Each known parent has total training weight1 across real,
noisy and eligible extra measured acquisitions.

Unknown query probabilities come from measured spectra and metadata only.
No correct query SMILES or true quantum class is supplied. Probabilities are
averaged over acquisitions after nonlinear classification. The previously
used scaffold panel is now reused development evidence, not untouched proof.
DreaMS pretraining overlap is unknown. H+/mass-range eligibility at inference
does not establish that every unknown molecule lies inside the quantum pilot's
chemical domain. Extrapolation and confidence remain limitations.

Measured classification results
--------------------------------

553 of 768 attempted quantum parents converged. Role counts: {'train': 362, 'development': 102, 'validation': 89}.
Failures retain their reasons and provide no fabricated labels.

DreaMS T4 encoding: 5654 training acquisitions, including 99 extra eligible measured acquisitions; 55.72s worker time.
Actual CPU/CUDA minimum cosine: 0.999999940.

.. list-table:: Reused scaffold validation; model selected by development only
   :header-rows: 1

   * - Task
     - Identities
     - Histogram accuracy
     - Selected accuracy
     - Selected macro AUC
   * - ring_family (hybrid)
     - 446
     - 0.3363
     - 0.3946
     - 0.7530
   * - ion_regime (hybrid)
     - 89
     - 0.2921
     - 0.3820
     - 0.6059
   * - raw_curvature (histogram)
     - 89
     - 0.7416
     - 0.7416
     - 0.8465

The ion task has only89 validation identities; some ring families have1-4.
Do not interpret these scores as reliable performance for every subcategory.

Size-confound and uncertainty control
-------------------------------------

ion_regime: precursor-only accuracy 0.2921, AUC 0.5201; selected-minus-mass accuracy +0.0899, scaffold-bootstrap95% interval [-0.03297619047619047, 0.2235294117647059].

raw_curvature: precursor-only accuracy 0.6404, AUC 0.8021; selected-minus-mass accuracy +0.1011, scaffold-bootstrap95% interval [-0.010326271666477847, 0.2053778534609721].

Models were not reselected after this diagnostic. Mass correlations are retained
in the JSON receipt. A learnable raw descriptor need not be a useful CID regime.

Actual ranking experts and controls
-------------------------------------

One global, four electronic-regime and four ring-regime rankers share features
and hyperparameters. Specialist weights use predicted probabilities with a
0.02 floor. Inputs are relative candidate evidence and coarse5ppm bins, avoiding
the earlier sub-ppm shortcut. Three identity OOF folds and both source-transfer
directions use460 consumed development identities. Uniform/permuted gates and
ring specialists are controls. Unsupported queries retain the exact legacy
list. Mixture scores are rank-normalized before residual fusion.

The first expert run does not normalize total gated query weight. Its apparent
specialist/global differences are confounded by the weight scale relative to
fixed L2 regularization. The separately frozen normalized follow-up preserves
sum(base query weights) inside each training fold/source. Queries are counted
once, not by their candidate count. Uniform probabilities must exactly recover
global loss weights. This correction was frozen before reading v1 results;
it does not constitute another independent validation set.

Unnormalized v1: selected_domain_guarded_experts, 46 actual fits, 233.27s worker time.
Development selection: global_w0.5_protect1; smallest MRR delta across the four scenarios +0.005286.
Physics variants beating all matched controls in every scenario: 0.

Loss-scale-normalized follow-up: selected_domain_guarded_experts, 46 actual fits, 220.04s worker time.
Development selection: global_w0.5_protect1; smallest MRR delta across the four scenarios +0.005286.
Physics variants beating all matched controls in every scenario: 0.

The development gate requires positive worst-source/OOF MRR delta without
net top1 loss. A quantum-specific claim additionally requires beating all matched
controls. A global/ensemble gain cannot be credited to quantum categorization.
Protecting rank1 by construction cannot establish improved first-answer accuracy.
No result here has been promoted into production. A new frozen real-spectrum
identification confirmation and complete offline execution remain required.

Scientific next step
---------------------

The kinetic target would be energy-dependent accessibility of competing
fragmentation pathways across several protomers. RRKM provides a microcanonical
framework k(E)=N_dagger(E-E0)/(h*rho(E)), subject to its statistical and transition-
state assumptions; actual barriers/frequencies are needed. QCxMS2 also discusses
practical rate-model limitations. This pilot does not run RRKM or claim that
static charge curvature substitutes for those quantities. Sources:
https://pubs.rsc.org/en/content/articlehtml/2022/cp/d2cp03809a and
https://doi.org/10.1039/D5CP00316D .

Reproduce and inspect
----------------------

Source: experiments/physics_router_20261118/. Controllers:
run_physics_router_campaign.py and run_normalized_physics_experts.py.
Reports/source hashes: reports/progress_20261118/physics_router/.
Version registry: VERSIONS.json/CSV. Do not rerun already-receipted pushes or
reuse a consumed validation panel as a fresh confirmation.

Private Kaggle jobs:

* https://www.kaggle.com/code/develuse/casmi26-ion-quantum-labels
* https://www.kaggle.com/code/develuse/casmi26-physics-regime-dreams-t4
* https://www.kaggle.com/code/develuse/casmi26-quantum-regime-classifiers
* https://www.kaggle.com/code/develuse/casmi26-quantum-soft-ranking-experts
* https://www.kaggle.com/code/develuse/casmi26-quantum-normalized-experts
* https://www.kaggle.com/code/develuse/casmi26-quantum-size-diagnostic
