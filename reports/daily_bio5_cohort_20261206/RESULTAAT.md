# BIO5-J4: real-candidate lookup diagnostic, 6 December 2026

The preregistered node2 CPU run completed in 508.109 s within its 600 s cap;
its aggregate report SHA256 is
`67221a7fef4492eb3ac0b8be331d5827b73085dfa22975b2b2e8e566c4800804`.
Remote and local hashes match. RDKit 2026.03.3, Polars 1.33.1; pandas absent
and unimported. No labels or fitting were read by this diagnostic. The fixed
FRESHDEV PubChem pool is reused and its RAW ordering is a proxy, not established
V33a production parity. The source registry declares BIO5 NIST exclusion; the
full provenance of the precomputed RAW panel is not independently certified.

| Scope | Candidate rows | Query denominator | Queries with rows | Changed M2 scalar rows / affected queries | Changed M3 scalar rows / affected queries |
|---|---:|---:|---:|---:|---:|
| Full fixed panel | 43,179 | 297 | 294 | 87 / 31 | 64 / 23 |
| First 150 by RAW proxy | 28,834 | 297 | 294 | 67 / 28 | 47 / 19 |

All 43,179 read structures parsed successfully; three of 297 query groups had
no panel rows and remain in the denominator. The full panel contains 41,690
distinct raw keys and 40,885 metric keys. M2 lookup hits changed 299 to 395
(7 lost, 103 gained); M3 197 to 254 (3 lost, 60 gained). A hit may have a zero
scalar, so the count of changed scalars need not equal gained plus lost hits.
Weighted signed mean changes per valid candidate row at the fixed 0.28 weight
are +0.00020273 (M2) and +0.00020665 (M3), not MRR or expected leaderboard
changes. At top-150 the corresponding means are +0.00022123 and +0.00022301.

There are 678 metric groups with multiple observed raw keys; 54 for M2 and 33
for M3 have differing observed raw-key lookup states or values. These counts
include missing-versus-present annotations and do not by themselves prove
biologically incompatible annotations. No source keys or annotations were
merged. Controls passed as implemented: hashes and environment, unique table
keys, sentinel absence, all candidate IDs in the query list and 40,929
unchanged-key row comparisons. Builder-side local verification checks hashes,
denominator arithmetic and lookup-hit accounting, not an independent row-level
replay. Existing independent reviewer requested on AgentBus.

No rank, candidate recall, official score gain, new model, NIST audit of every
upstream dependency, full production cache, Kaggle or Colab execution is
established. The 508.109 s is diagnostic runtime on loaded node2, not production
inference throughput. The appropriate next scientific step is a separate
preregistered grouped-identity OOF comparison, frozen model/candidate pool,
raw/metric aliases excluded across all fitting inputs, deterministic conflict
policy, matched M1/M2/M3 controls, spectrum permutation and untouched
confirmation. It requires verified source rights and actual baseline parity;
neither this result nor a rekeyed table alone is release-ready.

Fresh authenticated Kaggle readback after the run: V39x ref 59418480 is now
COMPLETE/public 0.385; V39y 59419486 and V39z 59423157 remain PENDING. Best
public 0.385 and the separate relative 2% target 0.3927 are unchanged. Three
submissions observed today, no `DAILY-CODEX-20261206` receipt. The worker has
no new independently reviewed own release candidate; no submission made.
