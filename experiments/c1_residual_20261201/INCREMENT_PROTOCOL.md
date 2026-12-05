# C1b: separate nuisance adjustment from the new spectral increment

Registered after the C1 TRAIN OOF screen and before any C1b scores. The original
three arms had dMRR +0.000218, +0.000310 and +0.000194; none reached +0.004.
Those outcomes remain rejected and are not overwritten.

Hypothesis: the pairwise model's baseline/gap coefficients are useful nuisance
adjustments during fitting, but including them again inside the bounded applied
increment double-counts the parent score and can saturate tanh near the top.
This is a hypothesis from the first screen, not an independently verified cause.

Reuse the exact same fitted fold models and all-TRAIN models, candidate pools,
labels, folds, class protection, missingness rules and bound 0.10. At application
time only, set the two baseline/gap coefficients to zero. Test bi, JEPA and both
once, with their shuffled-column controls. No parameter fitting or bound search
is performed. Freeze the choice before the three fixed-arm reused-R3DEV reads.
Use the same exploratory magnitude/interval/class gates as C1.

This makes six examined CAS9 arms in total. Both screens, the class deltas and
the reused DEV reads must be disclosed. The second screen is adaptively proposed
on reused data and cannot establish confirmation or justify a submission. Full
production parity, parent training overlap, aliases, GPU/autocast parity,
spectrum-swapped control and unopened confirmation identities still block
promotion. R3HOLD is never evaluated.
