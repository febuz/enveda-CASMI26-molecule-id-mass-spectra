# CAS9-100M on node2, pre-registered (Claude, 6 december 2026, 00:06 UTC, before the run starts)

Owner, 06-12: "Verder trainen we hard modellen op a5000-a6000 combinatie om een super krachtige CAS9 te hebben en eigen andere
getrainde modellen die we naar kaggle kunnen laden met de trainingsnotebooks".

## What the earlier CAS9 evidence says (stated before this run)
* **The best CAS9 so far** is `base` = cas9_30M_ep80: 30M, 80 epochs, official train only.
* **More data hurt.** Extra GNPS identities made things worse, and the damage grew with the dose (D50 mean OOS −0.010, D100
  −0.018; 97% GNPS-MULTIPLEX-SYNTHESIS). Weight soups gave at most +0.003.
* **On the LB, CAS9 scored −0.003.**
* **Model size has never been tested.** `cas9_300M/out` from 28-11 is empty.

So this run tests size, not data: it is the one CAS9 axis still open.

## Run
* **Script:** `archive/2026-12-05/experiments/cas9_node2_20261202/src/cas9_pilot_ddp.py`, byte-identical to node2
  `/mnt/pmem1/casmi26/src/cas9_pilot_ddp.py` (sha256 f3a7ed4a…; `ckpt_resume.py` 8f0b0a42…, `nvlink_env.sh` 58c44bad…). The
  launcher refuses to start on a mismatch.
* **Configuration:** `CAS9_SIZE=100M` (d 768, 14 layers, 12 heads, mol_w 2048, 3 mol blocks, global batch 384, lr 2e-4),
  `CAS9_EPOCHS=24`, from scratch.
* **Data:** official train.parquet only (sha256 9423f90e…) and the script's own 3-way identity split. The 3,110 FPNet exclusions
  (manifest 0c1b5b28) are removed. No extra data.
* **Hardware:** DDP over the A6000 and the A5000 (NVLink, shards 0.6/0.4). Runs and checkpoints go to
  `/media/knight2/claude-data/knight1/casmi26_cas9`; the root disk is not used.
* **Every epoch kept.** `epoch_keeper.py` saves each epoch's weights (`epoch_XX.pt`) and the per-epoch history: clip loss,
  train MRR, dev_sel MRR, and the train/val gap in %.

## Selection and decision (fixed now)
* **Candidates:** epochs 6, 12, 18 and 24 only, plus the run's own dev_sel-best for reference.
* **Pool test:** each candidate goes through `cas9_pool_test.py` (FRESHDEV 297, NP-DEV 324, BLIND 2,000), CAS9-solo MRR@25
  against `base`.
* **Selection:** on the mean over FRESHDEV and NP-DEV only. Never on BLIND, which is the train-distribution hash split, and never
  on dev_sel, which ranked A3 highest even though A3 was worst on NP-DEV.
* **Winner rule:**
  * the mean FRESHDEV/NP-DEV Δ vs base is ≥ +0.005;
  * neither set loses more than 0.01;
  * the swapped control does not rise along with it (swapped share ≤ 0.5, as in the pool-test gate).
* **Multiple comparisons:** 4 epoch candidates. A winner counts as a hypothesis until an LB probe confirms it.
* **Training metrics:** the train/val gap is reported per epoch. A growing gap means overfitting.
* **No winner:** the run is still exported (owner wish), labelled "no OOS gain over base".

## Kaggle export (only after the code is in git)
The dataset `develuse/casmi26-cas9-100m-20261206` contains:
* the weights of the selected epoch;
* the script and its sha;
* the configuration;
* the data manifest (train 9423f90e, exclusions 0c1b5b28, split seed);
* train/val metrics per epoch.

Alongside it:
* a Kaggle replication notebook that loads the dataset, reruns the evaluation and does a smoke-scale retrain;
* a registry entry `excluded_by_documented_lineage`.

## LB use
Only as a single-change probe with the main top-1 frozen (V39x rule), a pre-registered window, claim → 10 minutes → guard.

## Cancelled, 6 december 2026, 00:25 UTC (owner decision 06-12: "Stoppen: A6000 DrooMS, A5000 FraGNNet")

The premise above, that model size had never been tested, is **wrong**. On 29-11 size was tested
(`docs/monografie_20261119/hoofdstukken/121_cas9_scaling_and_grouped_validation.md`, AUDIT 2026-11-19 l. 5198–5290):
* at 3 epochs, dev_sel: 30M 0.667 > 100M 0.644 > 300M 0.468;
* CAS9-100M at lr 2e-4 with 6 epochs **diverged** (dev_sel 0.33 → 0.27, TriModal −0.045).

This run used exactly that configuration. It was stopped before epoch 1: no checkpoint, no metric, run directory removed. No result is
reported. CAS9-30M `base` (cas9_30M_ep80) remains our CAS9 model. The GPUs go to DrooMS (A6000) and FraGNNet (A5000).
