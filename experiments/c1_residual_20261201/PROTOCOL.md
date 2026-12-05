# C1: bounded CAS9 correction of a frozen E5 baseline

Registered before inspecting C1 outcomes, 2026-12-01; issue #12. This is a new
exploratory implementation of the V28/C1 design, independent of Claude's V32.

Use the immutable CAS9-30M-ep8 sidecars, attached by original panel hash and row
index, never by the nonunique `(mid, cand_key)` pair. Recompute all relative
features after PCP300 selection. The E5 checkpoints, weights
0.40/0.20/0.15/0.10/0.15, popularity 0.15, and M1 0.28 stay fixed. Preserve the
baseline top candidate when its own direct-library score is >=0.7. Missing or
nonfinite CAS9 values give zero correction for that candidate. An entirely
unscorable query retains its complete baseline order.

Fit pairwise logistic linear corrections on R3TRAIN only, using five SHA-256
identity folds. Every occurrence/class of an identity stays in one fold. The
three fixed arms are bi, JEPA, and both. Correction = 0.10*tanh(linear score),
in units of the baseline query-score standard deviation. Include zero correction
and within-query shuffled-CAS9 controls. Parameters are fixed: L2 C=0.1,
intercept disabled, at most 25 highest-baseline negatives per positive group.
Symmetric pair differences prevent a free score offset. No class labels or
truth-derived inputs enter model features. No hyperparameter search.

Report identity-clustered MRR@25, top-1, Recall@25, candidate recall, class
strata, missingness and elapsed time. The primary result is plain query MRR;
0.25/0.20/0.55 is a separately labelled class-weighted DEV proxy. Keep queries
without an in-pool truth in all metric denominators. Read R3DEV only after
freezing the OOF choice; do not open R3HOLD. R3DEV is reused exploration, not
an independent confirmation set. The shuffled-column test is a negative control
for candidate association; it does not replace a spectrum-swapped control.

Promotion requires dMRR >=0.004, clustered lo90>0, no class below -0.005, plus
production-panel parity, canonical alias exclusions, numerical parity to the
training route (both channels), an unopened identity-disjoint confirmation set,
and a spectrum-swapped control. The current R3 raw parity report is false:
this frozen-recipe reconstruction must never be called exact V26e production
parity. The 12-query G0 check is execution parity only. No official submission
or forecasted leaderboard improvement is authorized by this protocol.

Before interpreting C1 scores: the five-fold split cross-fits only the new
residual learner. The frozen parent experts have their original training sets;
their overlap with R3TRAIN is not certified. Therefore this is not full-stack
OOF evidence, even if the residual learner passes its exploratory gate. Audit
those identity lists, or refit the parent experts inside each outer fold, before
claiming a fully independent model comparison. R3DEV remains reused exploration.

Amendment, before any C1 fit/score: because original-expert overlap is unresolved,
also report all three already fixed TRAIN-fitted arms on the reused R3DEV cohort
after serializing the OOF choice and all coefficients. This is a diagnostic of
transfer, not an additional selection step. It cannot change the frozen choice,
hyperparameters, bounds, promotion rules or the decision to keep R3HOLD closed.
