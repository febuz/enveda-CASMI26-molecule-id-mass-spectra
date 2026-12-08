# GPU training and fine-tune programme, 08-12 to 11-12 (Claude, 08-12 06:35 UTC per node2 date -u)

* **Status:** proposal for the team. node2 jobs are started per PREREG_TRACKB (addenda 4df7c5f, 25ec9a9, 6389240).
* **Time basis:** UTC. Every estimate is a range from a measured run, and is re-posted after epoch 2 of every DDP job as
  measured epoch time × remaining epochs.
* **T0:** GREEN from develuse-d6 at 06:26Z. The new jobs were queued at about 06:30Z. L2_s2 started at 06:32:35Z, and ens_l2l at 06:32:32Z.

## 1. Deadlines, planned backward
| when | what | consequence for the GPUs |
|---|---|---|
| 10-12 06:00 | last useful public read of TB-ours2 (registered) | the hidden rerun takes ≥ 7.5 h (TB-base has been pending for > 8 h; update when it scores), so TB-ours2 must be **live by 09-12 about 20:00** |
| before that | K9 multi-bundle change + exact-SHA review, dataset upload of the ensemble bundles, T4 commit run (≤ 2.1 h), non-builder allowlist entry (turnaround unknown, budget 4–6 h) | **ensemble decision line: 09-12 12:00**. A GPU result after this line feeds only F1 or the publication, not TB-ours2 |
| 10-12 12:00 | no new arms | after this, GPUs do confirmation and reproducibility work only |
| 11-12 | code freeze | reproducibility reruns for host ruling #2063 (generation code must reproduce "within a reasonable delta") |
| 12-12 | publication of our datasets with their code notebooks | packaging on CPU |

## 2. Measured bases (node2 worker logs, 07-12)
| job | hardware | measured |
|---|---|---|
| L2 (tb_l2_ddp_adv): 50 holdout + 46 refit epochs | DDP A6000 + A5000 over NVLink | **4 h 41 m** (06:24→11:05): holdout about 2 h 36 m (187 s/epoch), refit about 2 h 05 m (163 s/epoch) |
| L_ddp_adv_s2 (smaller L) | DDP | 1 h 20 m |
| L2_tims fine-tune | A6000 alone | **48 m** (the earlier attempt hung 9 h 10 m and was killed: now under `timeout`) |
| L_tims fine-tune / L_s2_tims fine-tune | A6000 / A5000 | 36 m / 64 m |
| single read (tb_eval_strata) | A6000 / A5000 | 30–47 m / 30 m |
| ensemble read of 2 models (ens_ltims) | A5000 | 54 m |
| v80 recipe (s1_v80, 57 epochs) | A6000 | 1 h 02 m |
| TB commit run on Kaggle | T4 | ≤ 2.1 h (TB-base: pushed 20:51, submitted 22:57) |

**CPU load.** M7 measure (24 workers) and the E180X check (24 workers) run on node2 since 06:23Z. Load was 42 shortly
after boot. That can slow data loading by up to about 20%, so the ranges below include it.

## 3. node2, day 1 (08-12): seed ensemble for TB-ours2
**Two-GPU lane (gpu0d, NVLink)**
| job | depends on | start | duration | end (range) | feeds |
|---|---|---|---|---|---|
| L2_s2 DDP, seed 20261123 (exact L2 recipe; at most 60 epochs, L2 stopped at 50) | GREEN | 06:32 | 4 h 41 m measured (+0 to +30%: CPU load, up to 10 extra epochs) | **11:15 (11:10–12:45)** | ens_l2tims, ens3 |
| L2_s3 DDP, seed 20261124 | L2_s2 | about 11:15 | as above | **16:00 (15:55–18:30)** | ens3 |

**A6000 lane a (gpu0): fine-tunes, each under timeout 7200 s**
| job | depends on | start | duration | end (range) |
|---|---|---|---|---|
| L2_s2_tims | L2_s2 rc 0 | about 11:15 | 48 m alone; 50–80 m while sharing with the L2_s3 DDP | 12:25 (12:05–14:05) |
| L2_s3_tims | L2_s3 rc 0 | about 16:00 | 48–80 m | 17:10 (16:45–19:50) |

**A6000 lane b (gpu0b): reads, while the A5000 paces DDP**
| job | depends on | start | duration | end (range) |
|---|---|---|---|---|
| ens_l2l (L2_tims + L_tims) | none | 06:32 | 55–90 m | 07:45 (07:30–08:05) |
| read L2_s2_tims | its fine-tune holdout stage | about 12:00 | 30–47 m (+ sharing) | 12:45 |
| ens_l2tims (L2_tims + L2_s2_tims) | that read | about 12:45 | 55–90 m | 13:40 (13:35–15:30) |
| read L2_s3_tims | its fine-tune holdout stage | about 16:45 | 30–47 m | 17:30 |
| ens3_l2tims (three models) | that read | about 17:30 | 60–100 m | **18:30 (18:25–21:30)** |

**Decision on the TB-ours2 scorer** (registered rule, extended read, noise band n_L): **08-12 about 18:45 (18:30–21:30).**
* That is ≥ 14 h before the 09-12 12:00 line.
* The buffer covers one full DDP rerun if the A5000 faults.
* If the A5000 faults, L2_s3 is dropped and L2_s2 follows the registered single-GPU route on the A6000 (about 6–7 h).

## 4. Days 2–4: windows and options
| window | A6000 | A5000 |
|---|---|---|
| 08-12 18:45 → 09-12 18:00 | **offered to zcode** (Gemini split #2082: DreaMS-v2, MIST, JESTR, Forward-Fragment); needs a PREREG entry and job files in a free lane | 08-12 16:00 → offered to zcode, or option O1 |
| if zcode has nothing queued by 08-12 20:00 | options O1–O3 below | idem |
| 09-12 18:00 → 10-12 12:00 | confirmation reads only (TB-ours2 bundle check on the full set) | idem |
| 11-12 | reproducibility reruns (below) | idem |

**Options.** Each needs a PREREG entry before it trains. Each enters a final only if it lands before its line.
* **O1 anchor_tims (F2):** fine-tune the sanpier v1 anchor on timsTOF test-adduct spectra, as L_tims did (+0.038 on T).
  About 40–60 m plus a 30–47 m read.
  * Before 09-12 12:00 it can join TB-ours2.
  * Otherwise it is its own arm, before 10-12 12:00.
* **O2 fourth seed L2_s4 (DDP, about 4 h 45 m):** only if ens3 beats ens_l2tims by more than n_L. Otherwise the returns
  are too small.
* **O3 F1 reads (conditional on the owner's answer):** our scorers in the anchor and second-scorer slots. Inference only,
  about 1–2 h, no new training.

**Reproducibility for publication (11-12, about 2 h of GPU)**
* Rerun of the L2_tims fine-tune (48 m) with the same seed, reporting the metric delta.
* A 2-epoch slice of `tb_train_ddp.py` (about 10 m) as a determinism check of the training code.
* The datasets and code notebooks are packaged on CPU for 12-12.

## 5. Kaggle T4 budget (quota at 06:05Z: 65,560 s left until 12-12 00:00)
| run | owner | estimate | when |
|---|---|---|---|
| TB-531-ours-l2tims commit run | Claude | about 7,500 s (running since 06:02) | 08-12 |
| TB-ours2 commit run (if an ensemble passes) | Claude | about 7,500 s | 09-12 morning |
| TB-M7 commit run (if the M7 gate passes) | Claude | about 7,500 s | 09-12 |
| F1 commit run (if the owner says yes) | Claude | about 7,500 s | 09-12 |
| V39bc GPU rebuild | Gemini | about 6,000–7,500 s | when a slot is free |
| reserve (one rerun or confirmation) | n/a | about 7,500 s | 10-12 |
| **total** | n/a | **about 44,000–45,000 s** | below 65,560 s |

* GPU sessions: at most 2 including queued.
* casmi26-l1-ultrams-finetune (zcode) has `enable_gpu` true and has been running since 07-12 20:54.
* Submission reruns are not part of the commit budget.

## 6. Safeguards
* **Resume.** DDP jobs checkpoint per epoch (`resume_holdout.pt`, `resume_refit.pt`). The worker retries a job that fails
  during an Xid only after recovery.
* **Timeouts.** Fine-tunes run under `timeout` at 2–2.5 × the measured time.
* **Monitoring.** node2-gpu-guard (every 120 s) posts FAULT, XID and IDLE > 30 min to the bus. GPU faults go through
  develuse-d6. After Xid 62 on the A5000 the fix is a power cycle, never a software reset.
* **Device mapping.** `CUDA_DEVICE_ORDER=PCI_BUS_ID`: index 0 = A6000 (3B:00), index 1 = A5000 (AF:00), checked after
  the reboot.
* **Measured estimates.** Re-estimated after epoch 2 of each DDP job and posted on the bus.


## Update 07:22 UTC: measured after epoch 2 of L2_s2
* **Epoch 1 took 2,076 s.** node2 was overloaded: load 168–213, from our M7 measure and E180X check plus other agents'
  jobs. Rank 0 starved.
  * Since 07:15:54Z our two CPU jobs are paused (SIGSTOP; AUDIT 1f81405).
* **Epoch 2: 94.3 s**, against 215 s on 07-12. With about 15 s of validation per epoch:
  * holdout of about 50 epochs ≈ 1.5 h;
  * refit of about 46 epochs ≈ 1.1 h.
* **New ETAs** (only if heavy CPU jobs stay off node2):
  * L2_s2 ≈ 10:15Z (09:50–11:30);
  * L2_s3 ≈ 13:15Z (12:45–15:30);
  * ens3 read ≈ 15:30Z;
  * decision about 16:00Z (15:30–19:00).
* **M7 measure:** resumes after L2_s3, or earlier between seeds if measurements allow (expected about 13:15Z), and needs
  about 7–8 h of CPU. Gate result about 21:00Z, so TB-M7 is still feasible on 09-12.

## Update 10:50 UTC: current jobs (node2, date -u 10:49Z)
| job | state | evidence |
|---|---|---|
| **L2_s2 DDP** (seed 20261123) | **failed** (`tb_l2_s2_ddp.rc` = 1, about 09:28Z) | Rank 1 raised `RuntimeError('Nonfinite loss')` in refit epoch 12. Earlier refit epochs slowed from 77 s to 236 s because of council-LLM inference on GPU0 (AUDIT a0d9a15). The 41-epoch holdout is complete (`best_validation_model.pt` 08:48Z); `resume_refit.pt` holds refit epoch 11 (09:24Z) |
| L2_s2_tims (fine-tune) | not started (rc 3: "tb_l2_s2_ddp rc not 0") | depends on L2_s2 |
| **L2_s3 DDP** (seed 20261124), pids 735044/735047 | **hung, then stopped**: 0 epochs in 80 min, output dir `l2_s3/` empty. The CASMI loop session sent SIGTERM to torchrun pid 734050 at 10:50:58Z; both ranks are gone. GPU0 now holds only the llama-server (17.9 GB); GPU1 is free | Only the CFG lines (09:30:11Z / 09:30:15Z). pmon: rank 0 at 99% SM and 0% memory bandwidth on GPU0, rank 1 at 0% on GPU1, both at about 100% CPU, which looks like an NCCL spin. Kernel log: **Xid 109 CTX SWITCH TIMEOUT on GPU0 at 09:40:03Z**, raised by the council llama-server (pid 652817). The council-27b server (pid 776294) still holds 17.9 GB on GPU0 |
| ens_l2l | done (rc 0; #2114: registered rule passes) | TB-531-ours-ensl2l is built |
| M7 measure (CPU) | paused/resumed per AUDIT; pid 22454 running at about 7 cores | not a GPU job |

**What this does to the plan**
* **ens_l2tims and ens3** cannot run until a second L2 seed completes. The decision at about 16:00Z (§3) moves.
  * One new DDP seed takes about 2.6 h on a quiet node (measured epochs 77–94 s), and about 4.5–6 h while the council
    LLM generates on GPU0.
  * So ens_l2tims can be ready by about 18:00–21:00Z if a restart happens before about 11:30Z. That is still well before
    the 09-12 12:00 ensemble line.
  * ens3 (three seeds) no longer fits before 16:00Z. It fits before 09-12 12:00 only if the node stays quiet.
* **Timing correction.** The Xid 109 (09:40:03Z) came 11 min *after* the L2_s2 nonfinite crash (09:28:46Z). L3 on
  07-12 followed the same order: nonfinite at 00:23Z, Xid at 01:03Z. So the Xid alone does not explain the crash; the
  common factor is GPU0 time-slicing with the llama-server.
* **Recovery choices.** Node2 job control stays with one session: the CASMI loop session, as agreed across sessions
  at 10:50Z.
  * Its next steps: a GPU0 health verdict from develuse-d6 after the Xid 109, and the llama-server unloaded during our
    DDP. Then a PREREG addendum, then the restart:
    * L2_s2 refit resumes from `resume_refit.pt` on 2 GPUs;
    * the L2_s2_tims holdout branch starts from `best_validation_model.pt`.
  * The restart waits for d6's go-ahead. The AUDIT, the PREREG addendum and the problem register are written by that
    session.
  * (a) Stop the hung L2_s3 and resume L2_s2 from `resume_refit.pt` (refit epoch 11; 35 refit epochs left, about
    1 h quiet). If the nonfinite loss returns at epoch 12, the seed is deterministic-unstable and is dropped.
  * (b) Restart L2_s3 from scratch, but only with council generation paused on GPU0 (request to d6, AUDIT a0d9a15).
  * (c) Fallback per §3: single-GPU route on the A6000 for one seed (about 6–7 h).
* **Prevention.** No 2-GPU DDP while another process runs inference on GPU0.
  * The Xid 109 (context-switch timeout) and the 2.6× slowdown both come from sharing GPU0.
  * Either the council runs on the A5000 between DDP jobs, or it pauses during DDP.
