# 6. Error analysis and evidence strength

## 6.1 What the code supports

Claim C11. The ten earlier root-cause items are code observations and research hypotheses, not a causal decomposition of the leaderboard gap. The historical scorer contains an unscaled popularity term; truncating before additional scoring may discard candidates; early metric deduplication may discard full-structure variants; a BIO5 anchor based on its own leading candidates may reinforce errors. These are concrete mechanisms to test. Their joint existence does not establish how many official points each mechanism costs.

The current finalist proposals also face startup, export and integration problems. An improved CFG source representation addresses the JSON/Python confusion but requires a clean-process test. Late CTX binding does not fix the first cutoff. Existing score hooks do not establish full model inference. Tolerance for missing mandatory features remains inconsistent with the intended fail-fast contract. These are functional defects to fix before attributing performance, rather than questions for future model research.

## 6.2 Comparing public notebooks

The draft contains a table of ten public notebooks with reported scores around 0.465 to 0.531. This review did not completely reauthenticate their exact notebook versions, execution receipts and source files. The table is therefore not republished as a current leaderboard benchmark. Its ideas remain search directions: analogue retrieval, external spectra, adduct conditioning, virtual candidates, forward scoring and neural rank-1 replacement.

Gains of +0.004, +0.009 or +0.08 from different notebooks must not be added. Sources, query distributions, candidate pools and other changes differ. A notebook improving after several changes provides evidence for that complete version, not an isolated ablation. An unchanged score likewise does not establish that every change was useless: gains and losses can cancel.

## 6.3 Three error tables

The first table records, per labelled molecule, which source first inserts the true metric identity and at which selection stage it disappears. The second records ranks before and after each scorer family within the same candidate pool. The third records operational failures: unavailable assets, missing score coverage, invalid identity, timeout and fallback. Keep these failure types separate.

Compare Safe and Risk-On initially with identical ranker, weights, margins and tie-breaks. Change only the source set and measure differences in raw union, selected pool and official metric on the same labelled panel. Then vary ranking separately. This establishes whether a second finalist adds complementary candidates or merely different tuning.

An independent error analysis also reports negative outcomes. The historical MassGuard execution changed no visible top-25 lists; this does not establish a quality gain. Accepted submission 59513718 is an execution fact, while this review did not refresh its public score. New finalists do not inherit the historical V39ac score.
