Correction: example-output differences do not bound official CASMI scores
=======================================================================

Official refs59219019(V33a) and59315317(V39g) score0.385 and0.381. Their own
Kaggle version1 commit outputs are byte-identical across all400example rows,
SHA256251c145eb2d151407e157cf7409c41751c3bc08e145b6cab453ac43ca5d52496.
Receipt hashes and fresh primary downloads were checked. If the previous
example-based public bound were applicable to the official score, it would be
0.001 including rounding, contradicted by the observed difference0.004.

For fixed outputs A_i,B_i on the same query set, define
mu_i=max_j|RR_A_i(j)-RR_B_i(j)|. The average change over any subset of n of THOSE
queries is bounded by the average of the n largest mu_i. This statement remains
valid. It says nothing about a new hidden rerun on different inputs or dependency
behavior. Hidden outputs are unavailable; no causal component effect is claimed.

Withdraw the use of the400-example bound and0.005threshold as a formal rule for
conserving official submission slots. Example lists remain useful for execution,
canonicalization and regression diagnostics, and cannot tune a model. Historical
calculated numbers remain archived with this qualification. The paper’s OUTPUT_BOUND
official_public interpretation and chapter127 claim need this dated correction.
The competition release contract has been corrected; no hidden-score bound is
accepted as evidence of improvement or redundancy.
