Quantum chemistry for the CASMI identification pipeline
=======================================================

The first actual GFN2-xTB probe completed on Kaggle CPU. It is a numerical
feasibility result, not evidence that a quantum descriptor improves MRR.
The candidate role is to add ion-state and bond-cleavage information that
ordinary molecular fingerprints may miss. Any such information must be
available for an unknown query's candidates, without knowing its true formula
or structure.

Measured feasibility
---------------------

Notebook: develuse/casmi26-quantum-chemistry-feasibility, version 2.
Four neutral starting structures were tested: ethanol, pyridine, caffeine and
quercetin. Each received a deterministic RDKit ETKDG/UFF geometry, followed
by GFN2-xTB single-point calculations for neutral, +1 and -1 charge states.
These geometries were not optimized with xTB and only one starting conformer
was used per molecule. They are not thermochemical minima or an ESI model.

The probe checks finite electronic properties, total atomic-charge conservation,
Wiberg bond-order symmetry and neutral energy invariance after rigid rotation
and translation. All four cases passed. For quercetin the rigid-motion energy
difference was about 1.1e-10 Hartree. The complete worker took 1.11 seconds,
excluding package installation and notebook startup. No pandas was imported.

The code explicitly converts Angstrom coordinates to bohr. The xTB API exchanges
atomic units, including Hartree energies and atomic-unit dipoles:
https://xtb-python.readthedocs.io/en/latest/general-api.html.

Raw charged-state differences were recorded as GFN2 energy differences. They
are not calibrated experimental ionization potentials or electron affinities,
and are not protonation free energies. The xTB documentation describes a
different, specially reparameterized GFN1-IPEA route for vertical IP/EA:
https://xtb-docs.readthedocs.io/en/latest/sp.html.

The sample mean would suggest about 3,098 serial seconds for three charge
states on 27,035 similarly small candidates. This is an illustrative arithmetic
extrapolation only: four small cases cannot establish cost for the large and
diverse natural products in CASMI. Microstates, conformers, larger basis sizes,
SCF failures and fragment calculations can multiply that cost.

Useful hypotheses, in priority order
------------------------------------

1. Atom charges and bond-order summaries may improve candidate-specific
   explanations of observed neutral losses. Compare them against cheap
   conventional charge descriptors first, so additional cost has a fair control.
2. Enumerate chemically valid protonation/deprotonation microstates for the
   observed adduct and polarity. A radical cation of a neutral structure is
   chemically different from a protonated ESI ion.
3. Measure conformer and microstate sensitivity. A descriptor that changes more
   across conformers than it separates candidate isomers needs uncertainty
   handling, not a precise confidence percentage.
4. Test charge-directed cleavage and approximate bond-energy evidence on a
   small, frozen candidate shortlist. Use measured spectral matching as the
   primary comparator, with abstention for unsupported chemistry.
5. Precompute expensive candidate features on Kaggle and version the results
   with geometry, method, charge, multiplicity, convergence and source hashes.
   Keep live inference to retrieval from that cache and fast model scoring.

QM9 and simulators
-------------------

QM9 contains calculated equilibrium properties for roughly 134,000 CHONF
molecules with at most nine heavy atoms. It is valuable for property prediction,
unit checks and small-molecule transfer experiments. It provides no measured
ESI tandem-spectrum labels and covers a restricted chemical domain. Transfer
to larger natural products must be measured by scaffold and size, rather than
inferred from QM9 validation. The original primary description is:
https://doi.org/10.1038/sdata.2014.22 and
https://www.nature.com/articles/sdata201422.pdf.

Orbital energies are model outputs, not exact measured ionization potentials.
Neutral equilibrium descriptors alone do not specify precursor ion chemistry,
collision energy, solvent effects or rearrangement pathways.

QCxMS2's official repository describes calculation of EI spectra using reaction
network exploration: https://github.com/grimme-lab/QCxMS2. Its EI task must not
be assumed to match the ESI-CID tandem spectra in this competition. A simulated
spectrum can be a clearly labelled auxiliary experiment; it is not independent
experimental validation data.

Acceptance and anti-overfitting rules
-------------------------------------

* Fit any descriptor surrogate, feature normalization and fusion on training
  identities; choose complexity on grouped development OOF only.
* Freeze the quantum method, microstate rules, candidate shortlist and missing
  calculation handling before opening new confirmation results.
* Compare MRR@25, top1/topk, candidate recall and paired identity-bootstrap
  intervals against the exact same model without quantum features.
* Run the same mass/intensity/peak-loss stresses for baseline and candidate.
  Numerical invariance of an electronic calculation is a separate property
  from robustness of molecule identification.
* Report unsupported elements, charge states, convergence failures and geometry
  sensitivity. Do not silently impute successful chemistry calculations.
* No quantum feature is currently in production; no MRR or medal gain has been
  established by this feasibility probe.

Artifacts and reproducibility
------------------------------

Code: experiments/advanced_ml_20261116/quantum_probe.py.
The v1 missing typing_extensions dependency is retained as a failure. Version 2
pins typing_extensions 4.15.0, xtb-python 22.1, NumPy 1.26.4, Polars 1.35.2 and
RDKit 2026.3.3 in a remote Python 3.11 environment without pandas.
Receipts and four-case results are under reports/advanced_ml_20261116/quantum_v2/.
