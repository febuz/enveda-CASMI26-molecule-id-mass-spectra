# UltraMS v2: partial fine-tune, pre-registered (Claude, 6 December 2026, 08:06 UTC)

Written before any v2 number exists. Pre-tokenisation (`src/ums_tok_all.py`) has started; no v2 model has been trained, smoke-run
or scored.

## Owner decisions (06-12)
* /goal: "Zorg dat veel van de test van de 10 modellen naar de a5000 en a6000 gaan, zorg dat die continue actief blijven en dat
  we snel de files benodigd op kaggle beschikbaar hebben en geupload en daar met gpu runs kunnen draaien en in de submissies
  kunnen verwerken."
* "Met UltraMS zijn het er nu 11."
* v1 (`experiments/ultrams_v39z_20261206`) froze UltraMS. This is the one follow-up: the same model with its top layers
  trained. It runs on node2's A6000.

## What changes vs v1 (everything else is identical)
* **Trainable:** the top K = 4 of the 16 BERT layers of UltraMS-Unsupervised (`model.pt` sha 33fee6cd, rev ecf8d528), plus the
  U-head.
  * The head is warm-started from v1's selected epoch (`uhead_ep04.pt`, sha 68971f65).
  * Peak encoder, embeddings and the bottom 12 layers stay frozen, in eval mode.
* **Inputs:** UltraMS's own `_prepare_spectrum` output per train row, pre-tokenised row-aligned (`src/ums_tok_all.py`, the same
  validity rule as v1).
* **Schedule:**
  * 4 epochs × 1,000,000 sampled train rows (a fresh permutation per epoch);
  * batch 2,048: 1,024 random plus 1,024 hard-isomer (256 formulas × 4);
  * AdamW, learning rates 2e-5 for the backbone layers and 2e-4 for the head, weight decay 0.01;
  * 300 warmup steps, then cosine; clip 2.0; bf16 autocast for the backbone; seed 20261207.
* **Unchanged from v1:**
  * loss: symmetric InfoNCE, timsTOF weight 3, + 0.3 FP-r2 BCE;
  * the CAS9 fold-safe rows, the 0c1b5b28 exclusions and the identity split;
  * the molecule tower inside the head.
* **Kept per epoch:** the trainable backbone tensors plus the head (`ft_epXX.pt`), with train and dev_sel formula-MRR and the
  gap in %. Epoch 0 (v1 head on the unmodified model, bf16) is logged as the reference.
* **Epoch selection:** dev_sel formula-MRR only.
* If the smoke run runs out of GPU memory at batch 2,048, the batch drops to 1,024 (512 + 512). That change is recorded
  before any epoch result.

## Proof (the v1 harness, unchanged)
* All train rows are re-embedded with the selected fine-tuned model, row-aligned, as in v1.
* `ums_pool_test.py` runs with that table and the v2 head (environment override `UMS_EMB_DIR`), on FRESHDEV 297, NP-DEV 324
  and BLIND 2,000 with the same arms.
* **Primary gate** (as for v1): all three conditions must hold:
  * LR(RAW + U2) − LR(RAW) ≥ +0.005 with lo90 > 0 on at least two of the three sets;
  * no set below −0.005;
  * swapped share ≤ 0.5 wherever the gain is positive.
* **v2 vs v1** (decides which head goes to Kaggle): the v2 LR_AU minus v1 LR_AU (`results/ums_pool_test.json`) per set.
  * v2 replaces v1 only if it is higher on at least two of the three sets and lower by more than 0.005 on none.
  * Otherwise v1 stays, and v2 is reported as "no gain over v1".
* **Deployed-form gate** (new, applies before any LB slot for v2): the descriptive deploy simulation (`ums_deploy_sim.py` form:
  top-1 frozen, reorder of ranks 2–25, fixed RRF 7804457) must give ΔMRR ≥ +0.004 on at least two of the three panels. Reason:
  V39x reordered 391 of 400 molecules and scored exactly 0.385, so the slot rule (≥ 40 of 400 reordered) alone does not predict
  LB movement.
* **Multiple comparisons:** one configuration, one selected epoch. No second v2 configuration is trained if this one does not
  pass.

## Kaggle path
* Dataset `develuse/casmi26-ultrams-ft-20261206`, contents:
  * the trainable backbone tensors and the head (no copy of the unchanged `model.pt`; the existing fetch kernel provides it);
  * config, script shas, data manifest and per-epoch metrics.
* The channel is V39z's `ums_channel.py`. It loads `model.pt` byte-identical, overlays the K = 4 layers with an exact key and
  shape check, and runs CPU fp32 or GPU T4, recorded in the audit.
* An LB probe needs:
  * the primary gate;
  * the v2-vs-v1 rule;
  * the deployed-form gate;
  * a free V39 letter from the bus;
  * then the usual dry-run, slot rule, execution check (a)+(b), claim, 10 minutes, independent review and canonical guard.

## If it does not pass
* No slot.
* The weights are still exported as a dataset, labelled "no OOS gain" (owner wish: our own trained models on Kaggle).

## Addendum, 6 December 2026, 08:32 UTC (smoke only; no epoch result exists)
* Tokenisation finished: 2,539,608 rows; 2,440,569 valid, exactly v1's ok count.
* Smoke run (30 steps planned) on the A6000:
  * epoch 0 (the v1 head on the unmodified model, bf16) gives dev_sel formula-MRR 0.7695, against v1's 0.7694 in fp32/TF32, so the
    pipeline matches v1;
  * the first training step at batch 2,048 ran out of GPU memory (41 GB in use).
* As pre-registered, the batch is now 1,024 (512 random + 512 hard-isomer = 128 formulas × 4).
* With 1,000,000 samples per epoch, that is 1,953 steps per epoch.
* `PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True`.
* Nothing else changes.

## Addendum, 6 December 2026, 08:36 UTC: NVLink DDP (owner: "Plan de UltraMS runs beter zodat we de nvlink brug benutten")
Written before any epoch result. The single-GPU run (batch 1,024) was stopped during data setup; it had logged no step.
* **Hardware.** Training now uses both node2 GPUs: A6000 rank 0 and A5000 rank 1, NV4 NVLink.
  * Settings: `nvlink_env.sh`, NCCL peer-to-peer only over NVLink, each rank pinned to its GPU's CPU socket.
  * Script: `src/ums_ft_train_ddp.py`, run with `torchrun --nproc_per_node=2`.
* **Batch.** This restores the pre-registered global batch of 2,048 (1,024 random + 1,024 hard-isomer).
  * Split 0.6/0.4: rank 0 takes 614 + 616, rank 1 takes 410 + 408 (whole quadruples).
* **Negatives stay global.**
  * Spectrum embeddings and FP logits are all-gathered over NVLink (differentiable).
  * Every rank computes the identical global loss.
  * Trainable gradients are all-reduced and divided by the world size, which equals the single-device gradient of the
    2,048-batch loss.
* **Unchanged:** the model, data, loss, learning rates, schedule (1,000,000 samples per epoch, now 976 steps per epoch, 4 epochs),
  seed, epoch selection, gates and the Kaggle path.
* **If the A5000 runs out of memory**, the split becomes 0.65/0.35. If that also fails, the run reverts to the single-GPU batch-1,024
  form. Either change is recorded before any epoch result.
* **FraGNNet** training waits until this run ends, then starts on the A5000. A watcher on node2 checks that the preparation
  stage has finished and that no v2 training process remains.

## Addendum, 6 December 2026, 09:51 UTC (no epoch result exists)
* The NVLink DDP run at split 0.6/0.4 logged epoch 0 (0.7695, unchanged), then ran out of GPU memory on rank 1 (A5000, 22.5 of 23.5 GB)
  at the first training step.
* As pre-registered, the split is now 0.65/0.35 (`UMS_SPLIT`):
  * rank 0 takes 666 random + 664 hard;
  * rank 1 takes 358 random + 360 hard.
* The global batch stays 2,048.

## Addendum, 6 December 2026, 10:10 UTC: A5000 hardware fault; pre-registered single-GPU fallback (no epoch result exists)
* The DDP relaunch at split 0.65/0.35 never reached a training step.
* At 10:05:50 UTC the kernel logged, for the A5000 (PCI af:00):
  * NVRM **Xid 154**, "GPU Reset Required";
  * then **Xid 119**, GSP RPC timeouts, at 10:06:35 and 10:07:20.
* Both ranks then failed in NCCL with "Cuda failure 'initialization error'". `nvidia-smi` shows GPU1 as `ERR!`. GPU0 (A6000)
  passes a CUDA smoke test.
* This is a device fault, not a result. The log is kept at `runs/ft_v2_ddp065_xid154/`.
* GPU1 needs a reset (root) or a reboot. That is the owner's call; Claude does not reset hardware.
* **As pre-registered (09:51 fallback):**
  * v2 runs single-GPU on the A6000 at BS 1024 with `src_v2/ums_ft_train.py`, NUMA node 0;
  * started 10:08 UTC, into `runs/ft_v2/`;
  * schedule, seed, gates and selection rule are unchanged.
* The negatives are now per batch of 1024 (the 08:32 addendum). The v2-vs-v1 rule still decides.
* FraGNNet training (planned for the A5000) is held until GPU1 is back. Its watcher has been stopped so it cannot start
  on a faulted device.

## Addendum, 6 December 2026, 10:57 UTC: stop for device recovery, restart with checkpoint/resume (no epoch result exists)
* **Why v2 stopped.** The A5000 needed a reset (Xid 154). `nvidia-smi -r -i 1` answered "Not Supported" for the
  NVLink-paired board.
* **Owner decisions:**
  * "Now: stop v2", in favour of using the A5000 sooner;
  * then a reboot of node2 at about 10:52 UTC.
* **What was lost.** The single-GPU v2 run had trained about 35 minutes; its log is kept. A device recovery is not a result.
* **New owner rule:** "never lose more than an hour of work on the gpus". Two changes follow:
  * `ums_ft_train.py` now writes `state_last.pt` atomically after every epoch (~30 min). It contains the trainable
    tensors, head, AdamW, scheduler, the numpy/torch/CUDA RNG states and the history. A restart continues at the next
    epoch with the same batch stream.
  * `ums_ft_embed_all.py` resumes from `PROG_*.json`, flushed every 200 batches.
* **Unchanged:** schedule, seed, BS 1024 single GPU, gates and the selection rule.
* **The restart is from scratch.** The stopped run had no optimizer state, and continuing from `ft_ep01` with a fresh
  AdamW would change the pre-registered procedure.
* **Status at 10:57 UTC.** After the reboot, the NVMe that holds `/media/knight2/claude-data` (Intel SSDPECKE064T8,
  PCI 89:00.0) did not enumerate. The restart waits for that disk.
