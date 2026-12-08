# Physical and information-theoretic foundations of structure identification from MS/MS
Draft theory chapter for paper v2 (Claude, 8 December 2026). Written for a top-journal standard. Every claim is
either textbook physics with a reference, or marked as a hypothesis with the test that would decide it.

## 1. Identification is a translation problem with a computable ceiling
**The setting.** A spectrum S is an observation of a molecule M through an instrument channel. Identification means
decoding M from S over a finite candidate set C(S): the candidate pool for the precursor mass and adduct.

**The ceiling.** For mean reciprocal rank at cut-off 25, the expectation factorises exactly:

    MRR@25 = P(M ∈ C) · E[ 1/rank(M) · 1{rank ≤ 25} | M ∈ C ]
           = recall(C) · conditional MRR

* The first factor is a property of candidate generation: pools, libraries and virtual tiers.
* The second is a property of the scorer and the priors.

The two factors are independent levers, and their product is a hard ceiling.

**Where we are.**
* Our best own scorer, L2_tims, reaches a conditional MRR of 0.77 on validation identities. That read uses the extended
  set: every validation identity, with the kit's candidate set of the truth plus a hard pool.
* **Caveat on the 0.77.** It comes from the kit's set: the truth plus a hard pool, not the full Track B pool. It probably
  overstates conditional MRR within the full pool.
* **Assumption, not a measurement:** a candidate recall near 0.70. That value is back-solved from the public frontier
  (0.531 for the best public notebook, 0.575 for the leader) with the 0.77 above, so the agreement is not independent
  evidence.

**Hypothesis H1.** The public ceiling around 0.53–0.58 is mainly a recall ceiling, not a scoring ceiling.
* **Test:** measure recall(C) of the Track B candidate lists, then compute the product.
  * Train identities are in the pool by construction, which would inflate recall. The test therefore uses identities
    removed from every pool source, or the absent-identity counts from the M7 work (11 absent identities in its panel).
* **Consequence:** an MRR of 0.80 needs recall ≥ 0.95 and conditional MRR ≥ 0.84 at the same time. Every percentage
  point of recall is worth about 0.77 points of MRR. A point of conditional MRR is worth only about 0.7 point.

**Irreducible ambiguity (Bayes floor).**
* The metric key removes stereochemistry and tautomers. Constitutional isomers with the same formula, for example
  positional isomers of glycosides or flavonoids, can give spectra that are nearly identical within instrument noise.
* For such sets no spectrum-only decoder can beat chance. Only priors can break the tie: occurrence, natural-product
  likeness, biosynthetic family, literature counts.
* This is the formal reason why priors (DocPrior, NPX, NPF, E180X) move the leaderboard. They are the Bayes-optimal
  tie-breaker, not tuning tricks.

## 2. Energy deposition: what a collision energy actually means
**Centre-of-mass energy.** In collision-induced dissociation (CID), a precursor of mass m_ion with laboratory kinetic
energy E_lab hits a neutral gas molecule of mass m_gas (N₂, 28 Da). The energy available for internal excitation per
collision is at most the centre-of-mass energy:

    E_com = E_lab · m_gas / (m_gas + m_ion)

Consequences:
* At the same nominal collision energy, a 600 Da precursor receives about half the per-collision energy of a 300 Da
  precursor.
* Adducts shift m_ion, for example [M+Na]+ against [M+H]+.
* Instruments ramp the collision energy with m/z partly to compensate for this.
* The collision cell is multi-collision ("slow heating"), so the internal energy builds up stepwise and is better
  described by a distribution P(E_int) than by a single value.

**Statistical rate theory (RRKM/QET).**
* After activation the energy randomises over the ion's vibrational modes, as quasi-equilibrium theory assumes
  (Rosenstock et al. 1952).
* Each fragmentation channel i then proceeds at the RRKM rate

      k_i(E) = σ_i · N_i‡(E − E0,i) / (h · ρ(E))

  where N‡ is the sum of states of the transition state and ρ the density of states of the reactant.
* Channels compete. The observed branching depends on P(E_int) and on the instrument's observation window, which is
  microseconds in a Q-TOF. That dependence is the kinetic shift.

**The spectrum as an energy-averaged response.** With breakdown curves B(m/z | E), the observed spectrum is

    S(m/z) = ∫ P(E_int ; CE, m_ion, adduct, instrument) · B(m/z | E_int ; M) dE_int

This is the precise sense in which spectra are an "energy dispersion": a convolution of a molecule-specific response
with an instrument-specific energy distribution.

## 3. timsTOF PASEF: a deliberately dispersed energy axis
In PASEF (Meier et al. 2018, Mol. Cell. Proteomics; PMC6283298), precursors are accumulated, separated in the trapped
ion mobility device, and fragmented while the collision energy is ramped with the inverse mobility 1/K0. As a result:
* the effective collision energy of a precursor depends on its mobility, roughly on its size and shape, so molecules of
  the same nominal class see different P(E);
* stepped or ramped energies widen P(E). A timsTOF spectrum is therefore closer to an energy-integrated breakdown
  profile than a single-energy Orbitrap HCD spectrum is.

**Hypothesis H2 (instrument transfer as an energy-distribution shift).**
* Most of the difference between instrument families for the same molecule and adduct is explained by different
  P(E_int), not by different chemistry.
* **Testable prediction:** a scorer trained with energy-aware augmentation transfers better from Orbitrap and Q-TOF
  train spectra to timsTOF test spectra than one trained on raw spectra. The augmentation would mix spectra of the
  same molecule across collision energies, weighted by a PASEF-like P(E).
* **Evidence so far:** our timsTOF fine-tune (L_tims against L) gained +0.038 on the timsTOF stratum T, against +0.017
  on ALL.

## 4. Adduct chemistry: why the 10 test adducts behave differently
* **Even-electron rule** (Karni and Mandelbaum 1980). Protonated and deprotonated ions are even-electron ions. They
  preferentially lose closed-shell neutrals (H₂O, CO, CO₂, NH₃, sugars), so the fragment ladders are neutral-loss
  ladders.
* **Charge-directed versus charge-remote fragmentation.**
  * [M+H]+ tends to fragment at sites near the proton. The mobile-proton picture (Wysocki et al. 2000) describes how
    the proton migrates to the cleavage site.
  * [M+Na]+ and [M+K]+ bind the metal tightly and fragment charge-remotely, giving fewer, less diagnostic fragments.
  * This predicts lower conditional MRR for the metal adducts, which can be tested per adduct on held-out data.
* **In-source and solvent adducts.**
  * [M-H2O+H]+ and [M-2H2O+H]+ are ions that already lost water before isolation. Their precursor mass is shifted, but
    their fragment ladder is that of the dehydrated ion.
  * [M+Cl]- and [M+CH2O2-H]- (formate) often lose HCl or HCOOH on activation and yield [M-H]- fragments.
  * A library match must therefore apply the adduct's own mass delta. This is exactly the defect TB-531-fix corrects in
    ExtLib (K17).

## 5. Quantum chemistry: first-principles spectra as training data, not as runtime
* **QCxMS** (Grimme 2013; Koopman and Grimme 2021 for CID) simulates fragmentation by Born–Oppenheimer molecular
  dynamics on semi-empirical potentials (GFN-xTB). It yields spectra from first principles, without a library.
* **Cost.** Hours of CPU per molecule. That is impossible inside a 9-hour run for 400 × 25 candidates.
* **Feasible use: offline augmentation.** Compute QCxMS or rule-based fragment trees for permissible, non-NIST
  structures that are underrepresented in training: natural-product scaffolds, metal adducts. Then train the forward
  model or scorer on them and publish the generation code.
* **Hypothesis H3.** First-principles augmentation for under-covered adduct/class cells raises conditional MRR in
  exactly those cells. Test: per-cell conditional MRR on held-out identities, against a model without augmentation.

## 6. What this predicts for the competition, and what we measure
| claim | measurement | status |
|---|---|---|
| H1: the ceiling is recall | recall(C) of Track B lists on held-out timsTOF identities × conditional MRR | to run (node2) |
| H2: instrument transfer is a P(E) shift | stratum T against ALL gain of timsTOF fine-tuning; energy-aware augmentation arm | partial: +0.038 on T against +0.017 on ALL |
| metal adducts give lower conditional MRR | per-adduct conditional MRR of L2_tims | to tabulate from the strata reads |
| adduct deltas matter for library matching | TB-531-fix against TB-531 on the public board | slot pending |
| priors are the Bayes tie-breaker | MRR change from removing priors in isomer-degenerate sets | from public ablations (E180X +0.005, APRIOR, NPX) |
| H3: first-principles augmentation helps sparse cells | per-cell conditional MRR with or without QCxMS augmentation | proposal |

## 7. Honest scope statement
* String theory has no established bearing on molecular fragmentation and is not used here.
* The physics that does apply is unimolecular rate theory, collision energetics and quantum-chemical dynamics. It is
  well established and makes testable predictions for this data set.
* A leaderboard score of 0.70–0.80 would need recall above 0.9 on a hidden set whose structures are partly absent from
  every public library. We treat that as a target, not a forecast.

## References (to be completed with DOIs)
* Rosenstock, Wallenstein, Wahrhaftig, Eyring (1952) PNAS 38, 667: quasi-equilibrium theory of mass spectra.
* Marcus (1952) J. Chem. Phys. 20, 359; RRKM theory.
* Karni, Mandelbaum (1980) Org. Mass Spectrom. 15, 53: even-electron rule.
* Wysocki, Tsaprailis, Smith, Breci (2000) J. Mass Spectrom. 35, 1399: mobile proton model.
* Grimme (2013) Angew. Chem. Int. Ed. 52, 6306: QCEIMS; Koopman, Grimme (2021) J. Am. Soc. Mass Spectrom.: QCxMS for
  CID.
* Meier et al. (2018) Mol. Cell. Proteomics 17, 2534: PASEF on timsTOF Pro.
* Allen, Greiner, Wishart (2015) Metabolomics: CFM-ID.
* Goldman et al. (2024): ICEBERG; Bushuiev et al. (2024) NeurIPS Datasets and Benchmarks: MassSpecGym.
