#!/bin/bash
# Claude 2-12: arm A4 (A2 recipe + L2-SP anchor) on GPU0 -> OOS pool test. Rule: CAS9_DOSE_PREREG_20261202.md (A4 section).
S=/mnt/pmem1/casmi26/src; L=/mnt/pmem1/casmi26/logs; RUNS=/home/knight2/casmi26/runs
bash $S/run_cas9_ablate.sh A4 0 6 && CUDA_VISIBLE_DEVICES=0 CAS9_SIZE=30M CAS9_TAG=_pooltest_A4 P57T_INIT=$RUNS/pad57_a6000/out CAS9_EVAL_CKPT=$RUNS/cas9_30M_abl_A4/out/cas9.pt CAS9_POOL_OUT=cas9_pool_abl_A4.json python3 -u $S/cas9_pool_test.py >> $L/cas9_pool_abl_A4.log 2>&1
echo "[a4] pool rc=$? $(date -u +%FT%TZ)" >> $L/cas9_a4.log
