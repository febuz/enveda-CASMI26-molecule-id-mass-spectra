# V39w-V39s-Engine2Fusion, pre-registered (Claude, 5 December 2026, 17:45 UTC)

Owner, 05-12: "Dien de volgende serie submissies in om boven 0,4 te scoren". Written before any engine-2 LB number exists.

* **Base.** V39s-V33a-LibHybrid, byte-identical driver (`develuse/casmi26-v39s-v33a-library-hybrid`, nb 0b50013f, LB 0.385).
* **One change.** After the driver finishes, `engine2_single_rerank.py` reorders each molecule's 25 candidates with the own
  engine-2 single FPNet. That model is `single.pt`, step 18,000, from random initialization on own official-train data;
  dataset `develuse/casmi26-own-fp-single-20261205`.
  * **Score definition** (zcode's proof kernel `develuse/casmi26-engine2-proof-dev-20261205`): Sv, the mean logits over at
    most 4 views of the first view group, scored with the contract's prior-corrected LLR.
  * **Evidence on dev** (2,534 groups, unseen identities, same-mass pools):
    * top-1 0.530 and MRR 0.685;
    * spectrum shuffle 0.253, metadata only 0.167, chance 0.158;
    * Δ top-1 vs shuffle +0.276, 90% CI [0.257, 0.296].
  * **Fusion.** Fixed rule 7804457 (`fusion_cell.fuse_bundle`): 1/(3+r_main) + 0.6/(3+r_eng2). The candidate set stays
    the same; only the order changes. No parameters are tuned.
* **What is deliberately not done.** There is no merged model and no ranker (those come from the training run that is
  still queued), and no library-lock abstention. Library-locked molecules are 389 of 400 in V39s, and engine 2 is an
  isomer discriminator, which is exactly where a strong library hit can be wrong.
* **LB window:** [0.380, 0.430].
* **Decision rule:**
  * ΔLB vs 0.385 ≥ +0.004: keep and stack;
  * ΔLB ≤ −0.004: drop;
  * otherwise a tie, and the simpler version (V39s) wins.
* **Execution check, in two stages** (fixed before any kernel ran):
  * (a) the V39w `submission.main.csv` (the driver output before fusion) has the same sha256 as the V39s v1 submission;
  * (b) the fused `submission.csv` has the same sha256 as the fused output of the dry-run kernel
    (`casmi26-v39w-engine2-dryrun`), which runs the same engine-2 step on the V39s v1 output.
  If (a) fails, (b) proves nothing about engine 2. In that case the dry-run kernel is rerun on the V39w kernel's own
  `.main` files, and only a byte-identical result counts as passing the execution check.
* **Expected value.** Engine 2 is strongly informative on dev, but it is a fingerprint model like the main FPNet-v7, so
  the gain on top of the main pipeline is uncertain. Earlier dev gains did not transfer (ICE+GL, CAS9, Pad57). This probe
  measures exactly that question.
