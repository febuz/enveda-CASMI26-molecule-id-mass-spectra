# Selective OOF ranking and candidate reachability, 6 December 2026

Frozen before running this experiment. This is an exploratory replay of the
previously used V26e top-60 DEV panel, not V39s, not an independent holdout,
and not a leaderboard candidate. The dataset has 108 exact-key non-MSG
identities in classes 2 and 3. It has no class-1 data or library-lock field.
Exact-key filtering does not establish canonical-alias or training exclusion.

Inputs: `develuse/casmi26-v35-replay-review-20261201`, with `v35_base.parquet`
SHA-256 `fee11bf77d0d49057bf9df1f252faae8687884220c179061f052d131361e9fba`,
`scores_ice.jsonl` SHA-256 `21dc8591618a2a364b58452324ec833756a1212dcfbdda5dea8141a2e4721da9`,
and `scores_gl.jsonl` SHA-256 `8503a311459e00e8476a0b5e922ce1b68baef0b124304601b245e110bdbc31c7`.

Five folds are assigned by identity, keeping both class views together. A
fixed, L2-regularized pairwise logistic residual combines the existing base
score with ICE/GL score features, fitted only on other-fold identities. It
reorders candidates within their original formula slots, preserving the
candidate set. Controls are baseline, fitted scores with a fixed joint
within-formula score permutation, and fitted scores with the ICE/GL features
zeroed. The zero/score-permutation controls do not replace a real empty or
matched wrong-spectrum inference, which requires spectra and fresh model runs.

Report full ordering, always-protect-base-top1 ordering, and the same protected
ordering with a fixed low-confidence exception when the baseline top-two score
gap is at most 0.1 within-query standard deviations. This gap is a development
proxy, not a measured library lock. All rules are fixed here; no tuning after
viewing results. Count lost/gained top1, presence in top60 and top25, absence,
MRR25 with absence scored zero, conditional MRR25, per-class paired deltas and
90% identity-cluster bootstrap intervals (10,000 draws, seed 20261206).

No retrieval expansion, class1 results, external confirmation, live submission,
or official improvement is claimed. A new source or model needs an independent
fresh identity/scaffold-separated evaluation and spectrum controls before any
release. Do not select or tune on the downloadable example test.
