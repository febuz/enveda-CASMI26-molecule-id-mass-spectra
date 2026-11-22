# Summary

Identifying an unknown small molecule from its tandem mass spectrum is an inverse problem. A spectrum records the fragments an ion leaves behind after collisions, and many structures, especially isomers, leave similar traces. This monograph documents a research programme built around the CASMI 2026 challenge. Its question is which parts of an identification pipeline actually improve the official metric, mean reciprocal rank at 25, and why.

The work rests on three methodological choices. First, every change is pre-registered with a decision rule and a prediction window before any result is seen. Second, a class-simulated validation harness separates three situations:
- the true compound has a library spectrum (class 1);
- it is in the candidate catalogue without a spectrum (class 2);
- it is novel (class 3).

Third, all submitted components are rebuilt by us from primary public sources (zero trust).

On the public leaderboard, the score rose from 0.177 to 0.303 in measured, pre-registered steps. A larger reference library together with trusting strong library matches gave +0.086; Shapley decomposition shows that most of this is an interaction effect. A documentation prior gave +0.021. A class-mixed learned ranker with neural fingerprint features gave a further +0.040 over the library step, using only our own assets; removing the last hard library rule on top of it cost nothing (0.303 vs 0.298), because the ranker had learned when to trust a library match. A simple linear mapping, in which the novel class contributes nothing, predicted all three pipeline steps within the leaderboard noise.

Negative results are reported with equal weight. Spectrum filters and an error-correction-inspired purification lost information the models use. We explain this with the mathematics of repetition codes: two copies can detect an error but not correct it.

The remaining gap to the top lies in class 3, where the correct structure is not in any list. The monograph closes with the mathematics of the pipeline in matrix form, an explanation of entanglement and quantum search, and a research programme for candidate generation and physically grounded forward models.
