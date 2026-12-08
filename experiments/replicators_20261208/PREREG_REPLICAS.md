# Pre-registration: replicas of third-party Track B scorer inputs (Claude, 08-12-2026, written before any replica output)

**Owner, 08-12:** "Ook moeten we eigen datasets hebben voor de notebooks die goed scoren en geen replicator notebooks
hebben". Also: "Zorg dat er genoeg werk klaar staat en dat er via cron jobs iedere 4 uur gekeken wordt of er werk
opgepakt kan worden van de gpu backlog".

## Inputs and their route
| Input (feeds TB-531 / finals) | Trainer upstream | Our route |
|---|---|---|
| `bgunshui/casmi26-scorer-v2-model` | sanpier kit; `config_used.json` = kit config + epochs 80, holdout 5 h, refit 6 h | **R2:** our `s1_v80` arm (trackb_20261207, trained 07-12 with the same kit and config: holdout best epoch 53, MRR@25 0.6628; the original reports 52 / 0.6603). These holdout figures were known before this prereg. The new read is parity on the final refit checkpoints. |
| `ishankarnick/casmi-scorer-x1full` | bgunshui's public training notebook (author's VT README); config: full-data refit, 210 epochs, model_seed 1 | **R1:** `rep_train.py`: the kit with refit-only for 210 epochs, train seed 1, on the v80 prepare cache (`jobs/rep_x1full.sh`) |
| `ishankarnick/casmi26-vt0`, `casmi26-vtlp` | `ishankarnick/casmi26-vt-training-code`, 11 steps, README of 01-12 | **R3:** a Kaggle CPU replicator notebook runs the author's steps and compares the result with the published files (separate build) |
| `jnliang/casmi26-scorer-v7…v11` | none (the kits hold model classes and losses only) | No replica needed. The other Claude session decoded every TB-531 cell, including the base85 payloads (bus #2161), and found that no code path loads them. They are detached (S0) and proved by a byte-identical commit run |

## Parity read (R1, R2), one read per replica
* **Script:** `rep_parity.py`. The kit's own `validate()` scores both checkpoints with the same candidate sets: the
  diagnostic holdout of the v80 prepare (seed 20261023, 1000 molecules, 256 candidates).
* **Leakage:** both models are full-data refits, so these are training identities of both. The read is parity, not
  quality.
* **Within reasonable delta** (host ruling 756893) when both hold:
  * |MRR@25(rep) − MRR@25(orig)| ≤ 0.02;
  * |last refit-epoch loss(rep) / last refit-epoch loss(orig) − 1| ≤ 0.05.
* **R2 exception:** `bgunshui/casmi26-scorer-v2-model` ships no `refit_history.json`, so R2 is gated on the MRR
  criterion only.
* **Also reported, not gated:** top-1 agreement and Spearman of the per-molecule ranks.
* **Outside delta:** the result is reported as is. No retuning or re-reading of the same replica. A second replica would
  be a new, separately registered run.
* **Not a deployment:**
  * using a replica in a scored notebook is a new arm with its own slot;
  * Track B allowlist and inventory entries are written by a non-builder.
* **Publication:** each replica becomes a `develuse/casmi26-rep-*` dataset with a public reproduction notebook. The
  weights stay private until the publication step.

## GPU backlog mechanism
* **Files:**
  * `gpu_queue_20261206/backlog_gpu.txt` (`JOB GPU HOURS`);
  * `pickup_backlog.sh`, run by the knight2 crontab every 4 h (tag `casmi26-gpu-backlog-pickup`).
* **When a GPU counts as free**, all of these must hold:
  * no pending queue job for it; a `*ddp*` job counts for both GPUs;
  * no compute process except the owner's llama-server;
  * no Xid in the last 4 h.
* **When a GPU is free:** about 4 h of backlog moves into `queue_gpu<G>e.txt`, worked by `worker2.sh G e`, one job at a
  time.
* **Status:** `backlog_status.json`. `low: true` below 8 h of backlog.

## R3: VT tier rebuild (written 08-12 before the build exists)
* **Code:** the author's own `ishankarnick/casmi26-vt-training-code`, steps 1–11 of its README, run unchanged.
* **Where:** a private Kaggle CPU notebook `develuse/casmi26-rep-vt-tier`, split into two stages if one session's 12 h
  or 30 GB RAM is not enough.
* **Inputs:** only the public inputs named in that README. Downloaded third-party code runs only inside Kaggle.
* **Parity with the published files**, read once:
  * vt0: the set of structures (`vt_smiles`) is identical and the row count is 47,702,392. At least 98.5 % of rows have
    the same parent and transform; the README says about 1.1 % of rows have several routes and their order is not
    fixed.
  * vtlp: Spearman ρ(`vt_lp_g1`, rebuilt vs published) ≥ 0.999 and ρ(`vt_lp_e1`) ≥ 0.99. The MLPs were trained on
    Apple MPS, which is not bit-reproducible.
* **Outside these bounds:** the result is reported as is, not tuned.
* **Use:** the rebuilt files may replace the published ones only as a new, separately measured variant. Allowlist
  entries are written by a non-builder.

### R3 addendum (08-12, 17:40 UTC; stage A running, no parity output exists yet)
* **Operational definition of "same parent and transform".** The published vt0 has no parent column and no first-route
  transform index. So a row counts as the same when `vt_pid` (from `ishankarnick/casmi26-vtpid`, attached for parity
  only) and `vt_tfmask` are both equal. The denominator is the 47,702,392 published rows; unmatched rows count as
  different. The threshold of 98.5 % is unchanged. The definition is written in the notebook before the read.
* **Three Kaggle stages because of the CPU time of step 6** (`lp_feat full`, about 10–14 h on 4 vCPUs):
  * A = steps 1–5 and 11, with the vt0 parity read;
  * B = step 6, time-boxed, with a continuation run if needed;
  * C = steps 7–10, with the vtlp parity read.
  * A later stage is pushed only when the earlier one passes its manifest gates.
* **Shims:**
  * multiprocessing start method spawn, the author's macOS default; the scripts themselves are unchanged and their
    sha256 is asserted;
  * `--procs 4` and `--threads 4`;
  * RDKit 2026.03.3 pinned;
  * MLPs on CPU.
* **Known risk to vtlp parity:** `lprior prep` samples negatives by row index, so the row order of equal-mass rows
  changes the sample. This is reported, not fixed.
* **One read per criterion.** A `parity_vt.json` holding only an error is not a read.
