# Summary

Identifying an unknown small molecule from its tandem mass spectrum is an inverse problem. A spectrum records the fragments an ion leaves behind after collisions, and many structures, especially isomers, leave similar traces. This monograph documents a research programme built around the CASMI 2026 challenge. Its question is which parts of an identification pipeline actually improve the official metric, mean reciprocal rank at 25 on the first InChIKey block, and why.

The work rests on three methodological choices:

- **Pre-registration.** Every change gets a decision rule and a prediction window before any result is seen. Misses are recorded as faithfully as hits.
- **A class-simulated harness.** It separates three situations: the true compound has a library spectrum (class 1), is in a candidate catalogue without a spectrum (class 2), or is novel (class 3). Later this became a harness with a real novel condition, in which the truth is removed from every catalogue.
- **Zero trust.** All submitted components are rebuilt by us from primary public sources. This includes our own PubChem layer of 102.8 million structures, built from the NCBI FTP, and our own documentation prior.

**On the public leaderboard, the score rose from 0.177 to 0.341** in measured steps, all with our own assets:

| Step | Gain | Notes |
|---|---|---|
| Larger reference library plus trust in strong matches | +0.086 | Shapley decomposition shows that this is mostly an interaction effect |
| A documentation prior | +0.021 | Later replaced by our own prior, which gave +0.010 on the ranker |
| A class-mixed learned ranker with neural-fingerprint features | +0.040 over the library step | Removing the last hard library rule cost nothing, because the ranker had learned when to trust a match |
| A biosynthetic expansion of COCONUT, with a parent prior | +0.021 | The first route into class 3 |
| An own PubChem candidate channel | +0.007 | |

The expansion applies six tailoring reactions and produces 2.76 million products. It recovers 24% of held-out natural products in development. The leaderboard implies about 8% on the test, so roughly one third transfers. We later traced part of that gap to an optimistic treatment of the novel class in our own harness.

A dilution model, $R = 1+\mathrm{Bin}(N,q)$ with $\hat q \approx 0.0046$, explains why more candidates can cost as much as they gain. It also explains why more parent structures (LOTUS, NPAtlas) added nothing: COCONUT already contains them.

**Leaderboard statistics.** The public score rests on about 132 molecules, with a standard error of about 0.03–0.04. The best of $N$ attempts is inflated by about $\sigma\sqrt{2\ln N}$. Across the 5,829 teams, the number of submissions explains more of the score than any background. Teams with a Kaggle competition Master are 2.6 times over-represented in the top 100. The ten best teams published no notebooks. Most of the field forks one public lineage at about 0.49, built from public components that we do not adopt under zero trust. **Our distance to that line is a distance in adopted components, not in modelling.**

**The field as a laboratory.** All 2,046 public notebooks were woven into a signed Knitweb knowledge graph, which is public at knitweb.art/chemfield/casmi26 and links methods, notebooks and leaderboard groups. We catalogued sixteen techniques that differ fundamentally from both the public lineage and our pipeline, and derived their theory. The key points:

- generative rather than discriminative training of forward fragmentation models, with the protonation site as a latent variable, to separate positional isomers;
- an explicit term in the optimum of contrastive learning that rewards provenance, which explains why decoys from the wrong distribution teach provenance instead of spectra;
- a break-even condition for query-conditioned generation;
- a selective-classifier view of protecting rank 1.

We tested several of these against pre-registered rules:

- Protecting rank 1 and reordering within a formula block brought nothing, because our expansion candidates are scored by the same ranker.
- Generation seeded from spectral analogs reaches fewer structures on its own than the broad expansion, but is strongly complementary. Together they reach 34–38% of the held-out identities, at a few extra candidates per molecule.

**Negative results are reported with equal weight.** Spectrum filters and an error-correction-inspired purification lost information the models use; the mathematics of repetition codes explains why. A catalogue gate on the expansion lowered the score. Better offline models do not automatically transfer, a pattern we also found across the field.

**The remaining gap lies in class 3**, where the correct structure is in no list, and in separating isomers. The monograph closes with:

- the history of the CASMI series as theory;
- the mathematics of the pipeline in matrix form;
- a research programme for candidate generation, our own forward models and an honest validation that is calibrated against the leaderboard history.
