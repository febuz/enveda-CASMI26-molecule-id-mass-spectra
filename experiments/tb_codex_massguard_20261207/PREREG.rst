TB Codex MassGuard one submission
================================

Frozen parent: TB-base-kozykappa-repro notebook3167f916, public code retained
verbatim. Builder codex; independent exact-source reviewer must differ. Owner
allocation: bus2012, exactly one live submission. No new data, weights, fitting
or altered public scorer. The incoming candidate multiset and all source SMILES
are preserved exactly. This is a conservative post-ranking correction.

Ten explicit adduct deltas; tolerance max(0.01 Da,50 ppm). All query metadata
views must be known, finite and mutually consistent; otherwise no reordering.
Charged/multicomponent/unparseable candidates are UNKNOWN and keep their
relative order with compatible candidates. Potential +/-1 or2 isotope offsets
within0.03 Da are also UNKNOWN. Only conflicts under every usable view move
to the tail, in their original relative order. No top-k removal or raw SMILES
canonicalization. The original CSV is saved; final audit runs after the guard.

Before a Kaggle commit run: remote CPU functional contracts, a bounded labelled
train-mass retention check and a replay on cached base-v1 example output. The
example replay measures execution/list changes only, never hidden quality.
This changes neither learned thresholds nor the registered mass tolerances.

TRAIN-only amendment before any DEV/placeholder outcome: the first 20k labelled
training rows exposed80 mass/adduct conflicts among true structures. A match
to any of the same ten common ion states, including2M/3M clusters, is therefore
UNKNOWN rather than a demotion. No extra positive evidence is assigned, and
the numeric tolerances remain unchanged. The amendment is tested again before
the notebook is frozen. No hidden or DEV labels inform this correction.

Read once officially against unchanged TB base when its score is available:
delta >=0.005 supports follow-up, |delta|<0.005 is inconclusive, delta<=-0.005
rejects the modification. No guaranteed score gain. No retraining or tuning
on hidden labels. Canonical profile trackb, exact notebook allowlist/reviewer,
COMPLETE, audit, claim age, dedup and quota checks all remain mandatory.
