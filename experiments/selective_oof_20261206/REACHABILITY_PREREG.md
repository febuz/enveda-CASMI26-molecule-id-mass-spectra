# Candidate-window reachability, 6 December 2026

Frozen before running this separate diagnostic. Use the existing own-FP
prepare output from official `train.parquet`, never external prepared arrays.
Only the DEV role is evaluated; HOLDOUT is not accessed for evaluation. This
already-exposed DEV is exploratory, not a clean confirmation set.

Take the first usable spectrum row, in raw prepared row order, per DEV metric
identity. Derive neutral mass from that row's adduct/precursor (never from the
truth's exact mass). The candidate universe is all prepared metric identities,
including the DEV query identity as a retrieval target, exactly once. Compare
fixed windows max(0.003 Da, 10/20/50 ppm). Within each window sort by absolute
mass difference and stable identity key; retain at most 60. The prediction is
made without the label, and only then scored for truth in window/top60.
Report unknown/unparseable mass as misses, not exclusions, pool sizes and
identity-weighted recall at window and top60, including per-adduct counts.

This is a neutral-mass candidate-window diagnostic on an internal reference
universe; it is not the V26e or V39s production pipeline, not the held-out
test, and not a class-specific competition estimate. It does not measure
ranker MRR or prove that widening mass windows improves leaderboard score.
Do not tune any cutoff from these results. No model or submission is released.
