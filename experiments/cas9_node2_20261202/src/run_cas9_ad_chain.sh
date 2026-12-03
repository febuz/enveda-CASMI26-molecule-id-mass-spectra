#!/bin/bash
# Claude 2-12: arm AD on GPU1 after the D25 pool test + dose report are done, then its OOS pool test. Rule: CAS9_DOSE_PREREG_20261202.md (arm AD).
S=/mnt/pmem1/casmi26/src; L=/mnt/pmem1/casmi26/logs; RUNS=/home/knight2/casmi26/runs
until grep -q 'report rc=' $L/cas9_dose_chain.log 2>/dev/null; do sleep 60; done
bash $S/run_cas9_ad.sh 1 6 && CUDA_VISIBLE_DEVICES=1 CAS9_SIZE=30M CAS9_TAG=_pooltest_AD P57T_INIT=$RUNS/pad57_a6000/out CAS9_EVAL_CKPT=$RUNS/cas9_30M_abl_AD/out/cas9.pt CAS9_POOL_OUT=cas9_pool_abl_AD.json python3 -u $S/cas9_pool_test.py >> $L/cas9_pool_abl_AD.log 2>&1
echo "[ad] pool rc=$? $(date -u +%FT%TZ)" >> $L/cas9_ad.log
