# Fixed-panel biology and forward-spectrum interaction diagnostic

Issue #15. Freeze before this new outcome: BIO M2+M3 at 0.28, ICE 0.5,
GL 0.5, the existing V26e top60 panels and existing Colab score files.
No fitting, sweep or new forward-model inference. Run only on Kaggle CPU.

Primary contrast: BIO+ICE minus BIO. Secondary: BIO+ICE+GL minus BIO,
and the interaction contrast joint - BIO - forward + base. A positive joint
effect does not establish additivity. Test one fixed within-formula permutation
of forward scores as a spectral-association control, with equal candidate and
score budgets. This is a fixed negative-control diagnostic, not a permutation
p-value. Bootstrap the 300 identities jointly across their paired classes;
report the exact-key non-MSG stratum (108 identities) separately.

This is deliberately a restricted proxy: the top60 candidate sets remain frozen
from V26e, BIO bonuses apply to those 60, and the original pre-BIO top150 gate
cannot be reconstructed from this cache. Thus this does not replay the complete
V33 or V36 path, new candidate recall, alias-disjoint generalization, class1,
end-to-end runtime or official MRR. No release promotion follows from it.
It can prioritize a full, properly grouped end-to-end interaction check.
