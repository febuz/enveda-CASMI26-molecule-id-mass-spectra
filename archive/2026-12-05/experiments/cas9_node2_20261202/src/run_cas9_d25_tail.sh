#!/bin/bash
# Claude 2-12: after the dose result (D50/D100 negative) the long arms L100/L0 were cancelled. This waits for D25 (still running) -> pool D25 -> dose_report.
S=/mnt/pmem1/casmi26/src; L=/mnt/pmem1/casmi26/logs; RUNS=/home/knight2/casmi26/runs; LOG=$L/cas9_dose_chain.log
until [ -f $L/cas9_abl_D25.done ] || [ -f $L/cas9_abl_D25.failed ]; do sleep 60; done
[ -f $L/cas9_abl_D25.done ] || { echo "[d25-tail] D25 failed $(date -u +%FT%TZ)" >> $LOG; exit 1; }
CUDA_VISIBLE_DEVICES=1 CAS9_SIZE=30M CAS9_TAG=_pooltest_D25 P57T_INIT=$RUNS/pad57_a6000/out CAS9_EVAL_CKPT=$RUNS/cas9_30M_abl_D25/out/cas9.pt CAS9_POOL_OUT=cas9_pool_abl_D25.json python3 -u $S/cas9_pool_test.py >> $L/cas9_pool_abl_D25.log 2>&1
python3 $S/dose_report.py >> $LOG 2>&1; echo "[dose-chain] report rc=$? finished $(date -u +%FT%TZ)" >> $LOG
