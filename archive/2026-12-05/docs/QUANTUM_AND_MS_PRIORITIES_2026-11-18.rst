Useful MS inference: quantum chemistry, forward spectra and entropy
=================================================================

Edwin Hauwert CASMI26 research record, 18 November 2026 (UTC).
This report distinguishes published results, existing project measurements,
new remote experiments, and proposed work. It does not claim an official score,
a winning submission, an independent improvement, or a quantum advantage.

Decision
--------

Prioritize complementary spectral evidence over generic vision reranking:

1. Complete the already running, frozen MIST plus SynapseML evaluation chain.
2. Validate GLACIER MSG forward spectrum prediction in its compatible environment.
3. Measure spectral entropy against the existing library cosine on the same data.
4. Develop a bounded, ion-aware quantum-chemistry feature branch for difficult
   candidate comparisons. Distil expensive physical calculations if useful.
5. Consider nontrivial quantum-circuit kernels only after matched classical
   baselines. Squaring our current nonnegative peak overlap is not a new ranking.

These are priorities inferred from the evidence below, not measured CASMI gains.
A negative result for our two generic VLMs does not exclude a competitor finding
another useful vision or multimodal architecture.

Current evidence and scope
--------------------------

Our Qwen3-VL experiments reranked the top five candidates for the same 32 reused
external development identities. Baseline MRR@25 was 0.2260416667. The 2B model's
image-plus-text result was 0.1395833333; the 4B result was 0.1447916667. Neither was
promoted. This is a small, conditional reranking experiment, not a general
impossibility result for vision. See VISION_MODELS_2026-11-18.rst for the complete
text controls, confidence intervals and input-information confound.

MIST raw-fingerprint T4 inference has a numerical pass, not a new identification
accuracy result. Expanded catalogue ranking and the structure normalization
cache remain separate remote CPU jobs. Fresh 128-identity confirmation labels
and metrics remain sealed until model/ensemble selection is frozen.

GLACIER: direct forward evidence
--------------------------------

GLACIER predicts fragments and intensities from a candidate molecular graph.
Its complementary role is to ask whether a proposed structure could produce the
observed spectrum, whereas MIST predicts a structural fingerprint from spectra.
The paper reports MassSpecGym top-1 retrieval of 70.0% with contrastive tuning,
69.7% without, versus the previous 64.0%, and approximately eight-fold faster
inference than its preceding two-stage model. These are the authors' benchmarks,
not our competition results or a promise of the same improvement here.

Primary paper: https://arxiv.org/abs/2606.29161v2 .

Only the permitted MSG checkpoint is in scope. NIST-derived variants remain out
of scope under the host permissions recorded in reports/research/host_permissions.json.
The MSG checkpoint is already staged remotely; its forward pass is not yet
validated in this project. The public compatibility adapter must be used:

* MIST commit 48e339be6535546c87ba4f6b81a0f787c2e4ac40.
* ms-pred commit 708148c2a8eb0c32120644436fefd2fe90cd2214.
* ``mist.glacier.predict.load_glacier`` uses strict checkpoint loading.
* The ordinary upstream JointModel has incompatible layers and token widths
  (855 versus 551); silently ignoring keys would invalidate the test.
* The documented environment uses Python 3.10, PyTorch 2.7.0, DGL 1.1.3,
  torch-scatter 2.1.2 and Lightning 1.9.5. It is not interchangeable with Kaggle's
  default Python 3.13 environment. Our metric must still use RDKit 2026.03.3.
* Released prediction supports [M+H]+ and [M+Na]+, Orbitrap and QTOF. Energy is eV,
  not normalized collision energy. Unsupported metadata needs an explicit
  fallback, never an arbitrary unit conversion.

Primary adapter documentation:
https://github.com/coleygroup/MIST/blob/48e339be6535546c87ba4f6b81a0f787c2e4ac40/docs/glacier.md .

Required experiment: strict small-molecule functional pass; then fixed
candidate panels on development identities, forward-score/cosine/entropy
ablations and an availability feature. Any fusion is selected with grouped OOF
on development data only. No fresh labels may be opened for debugging this path.

Quantum chemistry: useful physical information
----------------------------------------------

Quantum chemistry here means approximating electronic structure on ordinary
CPU/GPU hardware. A qubit computer is not required. The useful quantities are
ion/protomer energetics, atomic charge distributions, bond orders and reaction
energies/activation barriers. These can inform a spectrum likelihood.

For electrospray [M+H]+, add a hydrogen nucleus and the corresponding molecular
charge, and determine the correct electron count/spin. Merely removing one
electron from the neutral structure makes a different species, usually a radical
cation. [M-H]- needs an actual deprotonated structure. Sodium/ammonium adducts
require separate handling. A single neutral geometry is insufficient for these
ion ensembles.

A practical branch would:

1. Start from a fixed top-K shortlist; enumerate chemically valid protonation or
   deprotonation sites and a small, deterministic conformer ensemble.
2. Compute gas-phase relative energies and charges of the relevant ions, with
   explicit charge/spin and coordinate units. Reject unconverged calculations.
3. Add fragment mass/formula compatibility, charge retention and bond-order
   features. Bond order is not a bond-dissociation energy. A bond cut is not a
   physical CID simulation; rearrangements can matter.
4. If full reaction simulations add signal, use their outputs as offline
   synthetic training data for a compact surrogate, retaining simulation
   settings, uncertainties, licence and provenance. Do not evaluate only on
   synthetic spectra produced by that same simulator.
5. Compare the additional features against the same frozen candidates and
   existing fragments on measured spectra. Require an identification gain,
   not merely successful energy calculations.

A concrete inference model can marginalize the unknown ion/protomer z:

::

    P(structure | spectrum) proportional to
        P(structure) * sum_z P(z | structure, adduct)
                            * P(spectrum | structure, z, collision settings)

Quantum-derived relative energies can inform the ion weights, and a learned
fragmentation model can supply spectral evidence. This is Bayesian inference
using quantum-chemical inputs, with no claim of quantum computation. ESI ions
can be kinetically trapped; a Boltzmann weight with an arbitrary temperature
must not silently be treated as their measured population. Compare learned or
fixed, preregistered ion weights with a neutral-only and a uniform-ion control.

Relative single-point energies on force-field geometries are not calibrated
proton affinities. Proton affinity is an enthalpy quantity; gas-phase basicity is
a free-energy quantity. Appropriate optimized states and thermal/zero-point
terms matter. ESI solvent history can also change the accessible ion ensemble.
Do not label raw GFN2 energy differences as experimental pKa, PA, GB or BDE.

Existing xTB evidence
~~~~~~~~~~~~~~~~~~~~

The November 16 remote GFN2-xTB feasibility probe passed four neutral compounds
(ethanol, pyridine, caffeine and quercetin), including charge conservation,
Wiberg bond-order symmetry and rigid-transformation energy invariance. The
whole worker took 1.1127 s, with three charge-state single points per compound
between 0.0304 and 0.2487 s. This is encouraging implementation evidence only:
no proton addition/removal, solvent, fragmentation or MRR gain was tested.
Four small molecules do not establish timing for a natural-product catalogue.

Receipt:
reports/campaign_20261116/casmi26-quantum-chemistry-feasibility/quantum_probe/quantum_probe_report.json .

QCxMS2 now supports CID
~~~~~~~~~~~~~~~~~~~~~~

The current documented QCxMS2 release is v1.2.0; it includes CID via ``-cid``.
The software was originally for EI, but treating the current version as
EI-only would be wrong. ESI CID starts from closed-shell (de)protonated ions,
while EI normally starts from an open-shell radical ion. The latest release
also documents xTB/CREST compatibility requirements for multiplicity/convergence.

Primary documentation:
https://xtb-docs.readthedocs.io/en/latest/qcxms2_doc/qcxms2.html .
Primary release:
https://github.com/grimme-lab/QCxMS2/releases/tag/v1.2.0 .

A published QCxMS CID pilot, using the earlier molecular-dynamics workflow,
reports 3,939 simulations for 121 compounds: median 1.98 CPU h per production
run, mean 3.44 h and 13,557.42 total CPU h. This demonstrates that first-principles
CID can be expensive. It is not a timing measurement of QCxMS2 or of CASMI.

Primary study:
https://pmc.ncbi.nlm.nih.gov/articles/PMC12444972/ .

For scale only, extrapolating that older median to one run for each of 400 x 5
candidates gives 3,960 CPU h. Four protomers and three energies would multiply
this to 47,520 CPU h, before conformer preparation. These arithmetic scenarios
are not runtime forecasts; they explain why whole-catalogue physical simulation
is unsuitable as the next nine-hour inference experiment. Measure a small
representative pilot before choosing any real simulation budget.

GPU and learned quantum surrogates
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

``dxtb`` provides PyTorch extended tight binding and permits CUDA tensors with
an appropriate integral driver. This is classical GPU execution of quantum
chemistry, not quantum computing. API coordinates and energies use atomic
units. No dxtb T4 timing or CASMI gain has been measured here.

The inspected dxtb 0.4.0 dependency chain includes tad-dftd4 0.8.0 requiring
NumPy <2. A clean compatible Python/NumPy environment is needed rather than
blind installation into Python 3.13/NumPy 2. Installation must also preserve
our no-pandas requirement and exact metric version.

Primary API: https://dxtb.readthedocs.io/en/latest/01_quickstart/getting_started.html .

AIMNet2 is another candidate: a learned interatomic potential that predicts
energies, forces and charges and includes charged-system models. It could
reduce repeated quantum calculations, but is not itself an MS/MS identifier.
The current README requires Python 3.11--3.14 and PyTorch >=2.10; this is another
explicit environment compatibility check. Model family matters: the reactive
CHNO variant is net-neutral-only and must not be substituted for a charged-ion
model. No AIMNet2 weights or large data were downloaded locally, and no model
accuracy or host-specific authorization is claimed by this research note.

Primary implementation: https://github.com/isayevlab/aimnetcentral .
Primary model paper: https://doi.org/10.1039/D4SC08572H .

Quantum-circuit inference: evidence and a redundant special case
--------------------------------------------------------------

Jin and Merz studied proton-affinity prediction with a hybrid quantum/classical
model. Their full classical 186-descriptor model reports R2=0.96 and MAE=2.47
kcal/mol. The quantum hybrid was comparable to classical models using the same
reduced features, both on a simulator and real hardware. This is a useful
research direction; it does not establish superiority over the full classical
model, a CASMI identification benefit or a quantum speedup.

Primary paper: https://arxiv.org/abs/2411.17856 .

Our current spectral cosine already uses square-root normalized intensities.
For intensities I, its vector has components ``a_i=sqrt(I_i/sum(I))``. With the
same fixed peak alignment and nonnegative intensities:

::

    overlap = sum_i sqrt(p_i * q_i) >= 0
    fidelity = abs(overlap)**2 = overlap**2

Squaring preserves the order and ties of nonnegative scores. Max pooling over
reference spectra per structure also commutes with this monotone transform.
Consequently this particular amplitude-fidelity score, with the same peak
alignment and tie breaking, gives exactly the same single-channel rank list.
Renaming it quantum inference adds no ranking information. This statement does
not apply to all entangled feature maps, phase encodings, projected kernels or
to inserting a transformed score into a separately trained multifeature model.
Our greedy peak alignment also means this is an algebraic amplitude analogy,
not a demonstrated globally consistent quantum state preparation circuit.

A nontrivial circuit must be compared with RBF, polynomial, random Fourier and
Nyström classical baselines using identical features, grouped splits and
budgets. Report state preparation, shots, shot noise, simulation cost, kernel
matrix construction and inference, not just circuit execution. An online QPU
API cannot be called by the offline competition notebook. No such circuit has
yet demonstrated an incremental identification gain in this project.

A small 8-qubit state vector has only 256 complex amplitudes and can be simulated
classically. That alone neither proves nor refutes a useful inductive bias.
The experiment must establish its benefit over inexpensive classical features.

Entropy: a cheap, directly relevant experiment
-----------------------------------------------

Li et al. developed spectral entropy similarity and Flash Entropy Search.
These operate on measured spectra and need no proprietary NIST training or
weights when used with our permitted MassBank records. We compare their score
equations using the same existing peak cleaning/alignment as our cosine.
This is a controlled score ablation, not a reproduction of the entire published
cleaning/search pipeline.

Primary implementation and references: https://github.com/YuanyueLi/MSEntropy .
Paper: https://doi.org/10.1038/s41592-021-01331-z .

Remote notebook:
https://www.kaggle.com/code/develuse/casmi26-entropy-fidelity-comparison .

Protocol is fixed before results: 128 previously observed MassBank identities,
same 20261116 selection seed, exact query accession and identical peak array
excluded, same-identity other reference spectra intentionally retained. This
is known-library retrieval, not an unseen-structure or independent benchmark.
Compare original cosine, squared amplitude overlap, entropy, weighted entropy,
and the same three noise perturbations. Require exact reproduction of the old
cosine MRR 0.9192708333 before interpreting a difference. Publish identity-level
paired confidence intervals; no automatic production promotion.

Version 1 failed before data evaluation because ijson was missing from its
offline runtime. Version 2 caught a scalar JSON chunk-boundary bug in the new
stdlib reader fixtures, also before data evaluation. Version 3 fixes that
boundary and retains the unchanged selection/scoring/parity checks. Failures
are preserved, not counted as successful techniques. See small receipts in
reports/progress_20261118/entropy_fidelity_v*/ . Results are appended only after
remote completion and report readback.

A further route for missing structures
--------------------------------------

MS-GPT is a domain-trained molecule-language approach with public code and
checkpoints. It samples structures from spectrum-induced fingerprint posterior
queries rather than assuming the correct molecule already exists in our
catalogue. This addresses a different limitation from candidate reranking.
The paper reports 10.2%/13.2% top-1/top-10 on MassSpecGym, not our CASMI score.

Primary paper: https://arxiv.org/abs/2607.23607v2 .

The released README specifies a known-formula protocol and a 150.1M-parameter
decoder. Its reported accuracy therefore cannot be transferred to our
unknown-formula workflow: formula hypotheses must be inferred from permitted
precursor/fragment information, and their recall and computational cost count.
The true hidden formula must never enter preprocessing or candidate generation.
Primary implementation: https://github.com/VIKI623/MS-GPT .

This is a research lead, not an approved integration. Its exact checkpoint,
pretraining/spectral datasets, NIST ancestry, licence, formula requirements,
GPU/VRAM cost and no-pandas compatibility must be checked before any use.
This is a specialised spectrum-to-molecule model, not the generic vision
approach rejected by our small reranking experiment.

Evidence and promotion standard
--------------------------------

Every new branch needs: catalogue recall separately from ranking, MRR@25 and
top-1/top-5/top-25, identity-level paired uncertainty, instrument/adduct/source
subgroups, fixed noise tests, availability/failures, full offline runtime and
peak RAM/VRAM. RMSE can quantify physical energy/charge prediction if suitable
labels exist. AUC can assess a predeclared classifier. Neither replaces CASMI's
MRR@25, and arbitrary LambdaRank score RMSE is not an accuracy metric.

Use grouped development OOF for selection, freeze code/models/weights, then
apply a genuinely untouched confirmation. Do not repurpose the currently sealed
128-identity confirmation as a tuning set for this new research branch. If that
set is opened by the existing promotion chain, subsequent branch confirmation
needs newly reserved identities. Foundation-model pretraining overlap remains
unknown unless documented; structure aliases and all reference spectra of
held-out identities must be handled explicitly.

All experiments run remotely. No models or datasets were restored to the Mac.
No Google account/profile loops or account quota pooling were started. This
research CPU probe does not spend the T4 reserve needed for the active neural
pipeline. Reproducible source, failed attempts and measured receipts belong in
the private GitHub repository, with a version record for each actual run.

Remote entropy result (v3)
--------------------------

Completed remote CPU experiment; local work here is receipt readback only.
The original cosine baseline and all identical-fidelity ranks passed.
Known-library retrieval on 128 reused identities; not independent CASMI accuracy.

* cosine: MRR@25 0.9192708333; top-1 0.8515625000; delta versus cosine +0.0000000000; paired 95% CI [0.0, 0.0].
* amplitude_fidelity: MRR@25 0.9192708333; top-1 0.8515625000; delta versus cosine +0.0000000000; paired 95% CI [0.0, 0.0].
* entropy: MRR@25 0.9192708333; top-1 0.8515625000; delta versus cosine +0.0000000000; paired 95% CI [0.0, 0.0].
* weighted_entropy: MRR@25 0.9208333333; top-1 0.8515625000; delta versus cosine +0.0015625000; paired 95% CI [-0.015625, 0.01953125].

Worker runtime 468.678 s; 73501 eligible measured reference spectra.
All three fixed noise conditions are retained in the JSON and per-identity CSV.
No branch is automatically promoted; no quantum advantage or official gain is claimed.

Interpretation: weighted entropy's observed +0.0015625 MRR is +0.15625
percentage point, with paired 95% interval -1.5625 to +1.953125 percentage points.
Top-1 is unchanged at 109/128. This is not an established improvement and does
not justify replacing the production matcher. Unweighted entropy ties the clean
MRR, though some noise-condition outcomes differ. Amplitude fidelity preserves
every full top-25 cosine list for all 128 x 4 = 512 clean/noisy queries, directly
confirming the monotonic-transform argument. The reported worker duration is
shared across all four methods; it must not be counted four times.
