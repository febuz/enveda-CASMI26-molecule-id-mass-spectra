# Summary

This monograph studies how to identify molecular structures from tandem mass spectra in the CASMI 2026 competition. The method first builds a candidate list, then ranks its members using spectral references, predicted structural features and a documentation prior. A correct structure must both enter the list and receive a useful rank.

The competition metric is mean reciprocal rank at 25. A correct answer at rank one contributes 1, at rank two 0.5 and outside the first 25 zero. A score of 0.341 therefore does not mean that 34.1 percent of first answers are correct. Top one accuracy is reported separately when labels are available.

## Observed competition results

Completed submissions improved the public score from 0.177 to a maximum of 0.381. V9 scored 0.313. V10 added biosynthetic candidates and a parent prior and scored 0.334. V11 restricted expansion with a library gate and scored 0.328. V12 added the independently built PubChem candidate layer and scored 0.341. V13 changed the expansion prior and scored 0.335. V14 and V15 added documentation to the PubChem prefilter and scored 0.344 and 0.343. V16 kept the V14 prefilter and replaced the ranker with an ensemble; it scored 0.349. V17 also added a second prefilter and scored 0.347. V22 replaced the ranker with H2e and added five biological modules (BIO5); it scored 0.353, the record at that stage. Matched ablations locate the gain. Without the biological modules the same system scored 0.349, equal to V16, so the new ranker itself made no visible difference. With only the taxonomic module M1 it scored 0.353. The query-independent enzyme and structure modules (M2, M3) added nothing measurable. V23a and V23b subsequently completed at 0.354 and 0.359. V26a and V26c reached 0.377. V26e scored 0.381 on 28 November, and V26i matched 0.381 on 29 November. This remains the highest completed public score in the official submission history checked on 1 December 2026. These are observed comparisons between concrete submissions, rather than universal causal estimates for individual components.

V14, V15, V16 and V17 each landed inside a window registered before scoring. Each step is smaller than the noise of the public leaderboard, so these windows check the predicted size of an effect, not its sign. The development gain of the V16 ranker (+0.041) appeared on the leaderboard as about +0.005, roughly one eighth. Chapter 84 (section 6) now compares four such points with the development panels. Gains measured on the PubChem development panel (H1) return on the leaderboard at 7 to 20 percent. That panel also overstates the absolute level by about 0.11. Neither the documentation level of the truth nor exposure of the fingerprint network explains this, so the cause is still open. The panel without a PubChem channel (T2u) lies about 0.02 below the leaderboard. Forecast windows are therefore set at T2u level, and H1 gains are read as upper bounds. The highest observed score and passing an earlier acceptance criterion also differ: V12 did not reach the originally required 0.020 gain over V10.

## Candidate coverage and ranking are separate limitations

The chemical expansion recovered 79 of 324 withheld natural products in one development experiment. Recovery alone does not guarantee a high rank, because expansion also adds plausible competitors. An earlier evaluation retained favourable catalogue and documentation features for recovered targets. Correcting this mismatch reduced the measured novel-group MRR from about 0.128 to 0.037.

This correction motivates better ranking of undocumented candidates. It does not establish that a single catalogue indicator caused the entire loss. Likewise, fitting a dilution model to development results and one public score change does not identify the hidden test population or validate a universal development-to-leaderboard conversion.

Since 24 November a fixed panel contract checks this automatically.

- **Exposure:** there is no overlap between the evaluation identities and the training of the ranker or the fingerprint network. There is also none with the frozen confirmation set.
- **Residual leaks:** the contract probed for leaks that remained. One derived base-model score still carried the truth's catalogue flag. Recomputed, it changed the novel-group MRR by less than 0.003, so the conclusions stand.
- **Novel targets by scaffold:** among them, the production ranker reaches 0.10 when the scaffold occurs in training and 0.03 when it does not.
- **PubChem coverage:** an own PubChem layer contains 98% of withheld natural products within ±10 ppm. A prefilter combining fingerprint evidence with documentation keeps 91% of answers within 150 candidates, against 76% for fingerprint evidence alone. That measurement led to V14 and V15.

## New ranking candidates

Gravity's recent experiments introduce within-query normalisation, library consensus features and experts using different feature subsets. Some combinations improve reused development panels, while catalogue-free variants can improve novel candidates at the expense of known natural products. The ensemble behind V16 and V17 combines the production ranker with two new rankers.

- **Development panels** (reused, with the flag removed from derived scores as well):
  - +0.026 on the generated-candidate panel;
  - +0.041 on the PubChem panel;
  - known classes were unchanged or improved.
- **Catalogue-free rankers on their own:** they gain up to 0.16 on novel targets but lose 0.07 to 0.12 on catalogue targets.
- **Generative forward fragmentation model:** it separates isomers slightly better than the fingerprint network, but misses its pre-registered threshold.

Since 23 November a fingerprint network that never saw the 1,200 fresh development and confirmation identities makes the frozen 200-identity, new-scaffold confirmation set usable.

This trade-off motivates V19 and V20, two fixed routing candidates described in chapter 108. Their intended effect remains a hypothesis until the paired measurements and independent confirmation are available.

## Evidence required for a further claim

Development screening, independent confirmation, execution tests and official scores answer different questions. Confirmation identities must be excluded from every upstream training stage as well as from ranker selection. Reported results distinguish candidate coverage, MRR, top one, group-specific outcomes, perturbation tests and total runtime. A run completing only a small subset of full queries before falling back is not evidence of full-pipeline runtime or accuracy.

The remaining programme tests frozen candidates on suitable unused identities and measures complete offline execution within the Kaggle budget. Ensemble theory, distillation and targeted generation guide those experiments; they do not guarantee a higher competition score.

Chapter 109 translates dataset provenance into a controlled instrument-domain strategy. Mass calibration, collision energy, adduct context and chemical coverage are tested separately. The possible positive-mode offset in Enveda processing code remains a hypothesis to replicate, rather than an established hardware defect or identification gain.
