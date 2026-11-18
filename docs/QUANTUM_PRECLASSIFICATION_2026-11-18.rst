Quantum-chemistry-guided preclassification
==========================================

Edwin requests stronger classifiers and specialist models, grounded in quantum
chemistry. There is no justified guarantee of a gold medal. Source evidence,+numerical checks, class calibration, development MRR and fresh identification
confirmation remain separate.

Physical starting point
------------------------

The ion and electron count come before a ring family. [M+H]+ contains one more
hydrogen nucleus and has charge+1; for a closed-shell neutral parent it retains
the same electron count. Setting charge+1 on the unchanged atom list instead
creates an electron-removed ion. It must not be presented as protonation.
Known adduct,polarity,charge and precursor are initial routing metadata.

QCxMS describes quantum modelling of CID with explicit ions; QCxMS2 distinguishes
ESI CID and radical-ion EI/DEA:
https://pubmed.ncbi.nlm.nih.gov/34080847/ and
https://xtb-docs.readthedocs.io/en/latest/qcxms2_doc/qcxms2.html .

Protonation sites can change fragmentation. Published CIDMD work finds that
proton mobility and the chosen protomer matter, so a lowest-energy gas-phase
structure is not automatically the observed ESI population:
https://pmc.ncbi.nlm.nih.gov/articles/PMC11492807/ . We therefore keep up to2
valid,element-diverse N/O/S trial sites with equal descriptor weights, without
asserting Boltzmann populations or a complete protomer search.

Actual semiempirical targets
-----------------------------

The new remote worker builds explicit [M+H]+ structures, checks composition,
electron parity,charge conservation and Wiberg bond-order symmetry, and
performs GFN2-xTB single points. Geometries are deterministic ETKDG with
converged MMFF94 or UFF preparation. They are not xTB-optimized free-energy
ensembles. Each attempted calculation and unavailable state is recorded.

Three continuous descriptors are calculated for known training structures:

* Positive-part atomic-charge participation: (sum q+)^2/(N sum(q+^2)). This is a
  density-partition descriptor of the chosen Hamiltonian,not a directly observed
  probability distribution or a uniquely defined physical charge location.
* Heavy-bond-order response: maximum reduction in a mapped heavy bond's Wiberg
  order between neutral and protonated preparations. Geometry response is
  included. This is not a bond-dissociation energy or a reaction barrier.
* Neutral charge-state energy curvature: E(M+)+E(M-)-2E(M),at the same neutral
  geometry,in eV. Raw GFN2 charge differences are not calibrated IP/EA,proton
  affinity,experimental hardness or an optical HOMO-LUMO excitation energy.

Coordinate input is converted Angstrom->bohr; energies Hartree->eV. Rigid-motion
invariance tests apply to energy and atomic charges. A charged molecule's dipole
is origin-dependent,so translated ionic dipoles are not wrongly required to
remain unchanged. Fixtures cover ethanol,pyridine and glycine.

The native Python interface is pinned to xtb22.1:
https://github.com/grimme-lab/xtb-python/tree/v22.1 . The GFN2 parameterization
is described at https://doi.org/10.1021/acs.jctc.8b01176 . dxtb is a PyTorch
alternative with CPU/CUDA integral support,not an assumed speed or accuracy gain:
https://github.com/grimme-lab/dxtb . The present numerical label worker reuses the
already tested native xTB backend instead of adding an unverified backend.

Categorization and stronger AI
------------------------------

Median cutoffs are learned from TRAINING descriptors only. The joint4-class
electronic descriptor regime combines high/low charge participation with
high/low bond-order response. A separate raw-curvature head is an auxiliary
physical test. These are operational semiempirical classes,not experimentally
verified fragmentation mechanisms. The9-family ring task is a matched control.

For unknown spectra,the model predicts these probabilities from measured MS.
It never uses the correct unknown SMILES,quantum values or true class. Compare
histogram controls,DreaMS embeddings and a hybrid using the same fixed
PySpark/SynapseML classifier. Development logloss selects features and temperature;
native/JVM probability parity is mandatory. Validation on the previously used
scaffold panel is labelled reused development evidence,not a new confirmation.

DreaMS runs in FP32 on T4 with a real CPU/CUDA fixture. The frozen checkpoint
hash/source is retained. Positive [M+H]+ and precursor<=1000 define its supported
domain. Each parent gets total training weight1 across real/noisy/eligible
additional acquisitions. Query encodings contain spectra/metadata only. Full
datasets/checkpoints stay on Kaggle; no local model/data execution or pandas.

Learned specialists and meaningful controls
-------------------------------------------

Train4 electronic-regime ranking experts and4 equally budgeted ring-regime
experts,plus a global ranker. Query weights use predicted probabilities with
a small floor; they do not cut training into tiny hard categories. No unknown
query's true quantum regime is supplied to a specialist.

Use relative candidate evidence and coarse5ppm mass bins,avoiding the prior
sub-ppm source shortcut. Fit with identical regularization and feature order.
Three identity OOF folds and leave-source-out tests cover both consumed ranking
cohorts. Compare quantum weighting with global,ring,uniform-expert and permuted-
quantum-probability controls. Normalize mixture ranks before the final residual
fusion so uncertainty is not accidentally applied twice.

Selection requires a positive worst-source/OOF delta without net top1 loss.
Quantum-specific benefit additionally requires beating all matched controls;
a generic ensemble gain must not be attributed to quantum chemistry. Missing
supported embeddings retain the exact legacy candidate list. A selected model
still needs a new frozen real-spectrum identification confirmation and complete
offline execution before deployment. MRR@25 is primary; class AUC or lower
surrogate loss cannot establish a medal.

Executable artifacts
--------------------

Code:experiments/physics_router_20261118/. Plan:physics_router_plan.json.
Control:run_physics_router_campaign.py. Evidence:
reports/progress_20261118/physics_router/. Version scores:VERSIONS.json/CSV.
The two initial jobs are actual-ion quantum labels and a bounded1200s T4
embedding run,retaining12600s of the available GPU budget for final work.

Actual physics and encoding receipts
------------------------------------

{
  "quantum": {
    "status": "completed_actual_ion_quantum_labels",
    "attempted": 768,
    "converged": 553,
    "roles": {
      "train": 362,
      "development": 102,
      "validation": 89
    },
    "seconds": 637.5592565709999
  },
  "encoding": {
    "status": "passed_frozen_dreams_physics_embeddings",
    "training_rows": 5654,
    "measured_extra_rows_selected": 99,
    "seconds": 55.719094574000025,
    "cpu_cuda_min_cosine": 0.9999999403953552
  }
}
