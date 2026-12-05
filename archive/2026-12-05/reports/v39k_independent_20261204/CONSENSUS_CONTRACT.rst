Consensus and leader protection are separate contracts
======================================================

For candidate i, a conventional two-ranker reciprocal-rank score with a common
auxiliary weight w>=0 is s_i=1/(k+r_base(i))+w/(k+r_aux(i)), with k>0. If both
rankers agree on the ordering, this reduces to (1+w)/(k+r), which decreases
strictly with rank. Complete agreement therefore preserves the full ordering.

A candidate-dependent weight does not have this property. In source8494764b,
the agreed leader scores1.25/30=0.0416667 while its agreed runner-up scores
1.65/31=0.0532258. The exact remotely executed code demotes the leader to rank10
in25/80candidate fixtures, despite complete agreement between both inputs.
Min-max mapping back to the base score scale is monotone and cannot repair it.

Uniform weighting is sufficient for the consensus property; it does not ensure
the base leader survives when the auxiliary ranking disagrees. A strict
leader-safe claim requires explicit leader protection or another demonstrated
constraint. Existing library-lock bypasses must be tested separately from the
nonlocked fusion branch. An intended soft reranker should be named accordingly.

A repaired source must have a fresh immutable hash/version and pass at least:
complete-agreement ordering; all-tie stable behavior; invalid/missing auxiliary
fallback; and the actual declared leader/lock protection. It must also complete
the full hidden-safe pipeline and receive fresh independent review. This test
specification supplies no patch, no model weights and no quality-gain claim.
