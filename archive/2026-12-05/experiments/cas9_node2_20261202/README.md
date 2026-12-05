# CAS9 on node2, 2-3 December (snapshot from node2, Claude 03-12)

This is a copy of the code and pre-registrations that the node2 Claude session wrote on 02-12 and 03-12, plus the pool-test results. The live files are in `/mnt/pmem1/casmi26/src` and `runs/L350F` on node2.

- `docs/CAS9_DOSE_PREREG_20261202.md` and `docs/CAS9_MITIGATIONS_345_PREREG_20261202.md`: the pre-registrations of the arms (dose, soups, A4, AD, GROK, TRAJ, TW, MT).
- `src/cas9_pilot_ddp.py` is the source. `src/cas9_pilot_cont.py` is generated from it by `make_cas9_cont.py`.
  - Data-parallel over the A6000+A5000 NVLink pair: uneven shards 0.6/0.4, global batch 512, CLIP negatives gathered with grad (`test_ddp_grad_parity.py`).
  - Per-epoch full-state resume via `ckpt_resume.py`: atomic write, `.prev` as fallback.
- `src/cas9_supervisor.sh`, `src/run_cas9_mt_r2.sh` and `systemd/cas9-mt-r2.service` (03-12): a reboot- and crash-safe relaunch of arm MT over both GPUs.
- `src/run_cas9_ema_remeasure.sh` (03-12): A2, A4 and C0 at their final EMA weights. The earlier A2 and A4 pool results measured the start weights (AUDIT f5bb404).
- `pool_results/`: the CAS9-solo pool tests (FRESHDEV 297, NP-DEV 324, BLIND 2,000).
