# Summary

This monograph studies how tandem mass spectra can be converted into a short ranked list of molecular structures, and which improvements survive transfer beyond development data. Its organizing distinction is between candidate availability, conditional ranking quality and operational feasibility. The 10 December 2026 Kaggle readback records 0.385 for Safe-PopW (59636882), 0.377 for RiskOn-RC9-10 (59576145), and 0.531 for the credited Track B reproduction (59546601). V33a had already reached 0.385 on the project-developed line. Development gains from separate model components cannot be assumed to add up. The private readback of 15 December 2026, taken after the competition closed, reverses part of that public order: Safe-PopW led RiskOn-RC9-10 by 0.008 in public and trails it by 0.004 in private (0.327 against 0.331), while the credited Track B reproduction fell from 0.531 to 0.364, cutting its lead over Safe-PopW from 0.146 to 0.037. The two v5 submissions kept their relative order (0.340 and 0.332). These differences do not establish a cause; without paired per-molecule outcomes their uncertainty cannot be quantified. The front matter carries the dated table for both test parts. The next research stage therefore tests complementary spectral evidence and formula-constrained generation under a common evaluation contract.

## Problem and inference chain

A query comprises the available spectra of one molecule, together with precursor mass, adduct, polarity and collision energy when recorded. The system derives neutral-mass windows, retrieves candidate structures and deduplicates them under the competition identity. Identity checks use RDKit 2026.03.3 with stereochemistry removed before tautomer canonicalization. Library similarity, predicted molecular fingerprints, fragmentation features and biological documentation become inputs to the ranker. The submitted list contains at most 25 unique identities per molecule.

Chapter 45 formalizes this chain. Its evaluation follows the same sequence: whether the correct structure is available, how highly it is ranked, and whether the complete offline program produces valid output within its measured resource budget. The downloadable example test establishes execution compatibility rather than identification quality on the hidden competition population. A confirmation split groups all spectra and relevant aliases of each held-out identity, and excludes exposure through encoders, pretraining and derived caches as well as the final ranker.

## Official results

MRR@25 averages reciprocal ranks across molecules; it is not top-1 accuracy. Rank 1 contributes one, rank 2 one half, and a missing answer or a rank beyond 25 contributes zero. The initial system scored 0.177. V26e reached 0.381 and V33a, adding BIO5 M2/M3 to that baseline, reached 0.385. V34a scored 0.379, V35a 0.381 and V28b 0.378. The completed V36e, V39a, V39b and V39c subsequently scored 0.384, 0.380, 0.377 and 0.379, respectively; none exceeded V33a. The integration readback on 5 December retains the completed V39e and V39f results: 0.354 (submission 59294620) and 0.353 (59294690), both below V33a. The earlier pending observations remain in the dated reports. A timestamped table with official submission references accompanies the front matter.

These are outcomes of complete submission recipes. Differences between successive totals do not automatically isolate the causal contribution of an individual module. Attribution requires paired queries, the same candidate route and reference, and explicit treatment of execution changes. Chapter 49 provides the historical sequence; chapter 97 states the conclusions that the combined evidence supports.

## Coverage and ranking remain separate bottlenecks

A new Kaggle CPU diagnostic examines a frozen V26e top-60 pool for 300 identities in both class 2 and class 3. Among 108 class-3 identities whose exact keys are outside the relevant MassSpecGym training set, the correct structure occurs in 70 pools and is absent from 38. Baseline MRR@25 is 0.23151. An oracle that perfectly reordered these fixed candidates would reach 0.64815; preserving formula-group slots reduces this diagnostic ceiling only to 0.64352.

Both missing candidates and poor ordering of available candidates therefore matter in this panel. The oracle uses labels solely to diagnose available headroom and cannot be deployed. Exact-key non-membership does not establish catalogue absence or scaffold-disjoint generalization. These reused-development results are not a forecast of the hidden leaderboard score.

## Combination requires an interaction test

In one paired development run, tempered multi-spectrum evidence pooling improved W_COMP by 0.002961, alternative fingerprint weighting by 0.005135, and their combination by 0.004932. The interaction reconstructed from rounded point estimates is -0.003164; no separate interval is available for that contrast. This is reused development evidence rather than an official score or independent confirmation.

An earlier fixed-top-60 BIO/forward diagnostic estimated an ICEBERG increment above BIO of 0.003772 on 108 exact-key non-MSG identities, with a 90% interval from -0.004882 to 0.012870. It motivates testing complementary evidence, but does not establish a production benefit. The full candidate path must be replayed and uncertainty must preserve the dependence between all spectra and classes belonging to an identity.

## Research direction

The proposed next architecture connects multi-spectrum encoding, calibrated fingerprint hypotheses, formula-constrained molecular generation and forward fragmentation evidence. CAS9 supplies learned spectrum-structure compatibility; its current molecular tower uses fingerprints and descriptors and does not generate missing structures. Diffusion and posterior-conditioned generation provide methodological inspiration, not transferable CASMI performance guarantees.

The experimental sequence freezes a production reference, tests adding candidates and changing the ranker separately, measures their interaction, and confirms the selected recipe on unused identities. Runtime, memory, valid coverage and identification quality are reported separately. Since 2 December, model numbering also follows official evidence: the V39 family must reach at least 0.390 before V40 is permitted. A larger architecture, a completed notebook or a favorable development forecast does not unlock that major version.

The 3 December provenance audit also separates repeatable inference from reproducible training and rebuilding. A training script not yet tracked in Git, a structural cache derived from a third-party source, and incomplete upstream snapshot pinning remain open limitations. Successful runtime checksum verification does not resolve them.
