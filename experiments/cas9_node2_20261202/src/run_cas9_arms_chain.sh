#!/bin/bash
# Claude 2-12: arms TW then MT on GPU1 after the AD pool test, each followed by its OOS pool test. Rule: docs/CAS9_MITIGATIONS_345_PREREG_20261202.md (arms TW, MT).
S=/mnt/pmem1/casmi26/src; L=/mnt/pmem1/casmi26/logs; R=/home/knight2/casmi26/runs; LOG=$L/cas9_arms.log
echo "[arms] waiting for AD pool $(date -u +%FT%TZ)" >> $LOG
until grep -q '\[ad\] pool rc=' $L/cas9_ad.log 2>/dev/null; do sleep 60; done
for A in TW MT; do
  a=$(echo $A | tr A-Z a-z)
  bash $S/run_cas9_$a.sh 1 6 || { echo "[arms] $A training failed $(date -u +%FT%TZ)" >> $LOG; continue; }
  CUDA_VISIBLE_DEVICES=1 CAS9_SIZE=30M CAS9_TAG=_pooltest_$A P57T_INIT=$R/pad57_a6000/out CAS9_EVAL_CKPT=$R/cas9_30M_abl_$A/out/cas9.pt CAS9_POOL_OUT=cas9_pool_abl_$A.json python3 -u $S/cas9_pool_test.py >> $L/cas9_pool_abl_$A.log 2>&1
  echo "[arms] pool $A rc=$? $(date -u +%FT%TZ)" >> $LOG
done
echo "[arms] all done $(date -u +%FT%TZ)" >> $LOG
