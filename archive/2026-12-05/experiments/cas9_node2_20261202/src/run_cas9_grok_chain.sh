#!/bin/bash
# Claude 2-12: grokking arm on GPU0 after the A4 pool test; then pool tests of epochs 5,10,15 (EMA weights) and the final model (epoch 20). Rule: CAS9_DOSE_PREREG_20261202.md (arm GROK).
S=/mnt/pmem1/casmi26/src; L=/mnt/pmem1/casmi26/logs; RUNS=/home/knight2/casmi26/runs; W=$RUNS/cas9_30M_abl_GROK/out
until grep -q 'pool rc=' $L/cas9_a4.log 2>/dev/null; do sleep 60; done
bash $S/run_cas9_grok.sh 0 0 20 || { echo "[grok] training failed $(date -u +%FT%TZ)" >> $L/cas9_grok.log; exit 1; }
pool() { CUDA_VISIBLE_DEVICES=0 CAS9_SIZE=30M CAS9_TAG=_pooltest_$2 P57T_INIT=$RUNS/pad57_a6000/out CAS9_EVAL_CKPT=$1 CAS9_POOL_OUT=cas9_pool_abl_$2.json python3 -u $S/cas9_pool_test.py >> $L/cas9_pool_abl_$2.log 2>&1; echo "[grok] pool $2 rc=$? $(date -u +%FT%TZ)" >> $L/cas9_grok.log; }
for e in 5 10 15; do pool $W/cas9_ep${e}_ema.pt GROK_ep$e; done
pool $W/cas9.pt GROK_ep20
echo "[grok] all done $(date -u +%FT%TZ)" >> $L/cas9_grok.log
