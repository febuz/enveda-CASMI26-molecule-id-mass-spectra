#!/bin/bash
# Claude 2-12: pre-registered weight-averaging candidates (see CAS9_DOSE_PREREG_20261202.md, amendment 17:15), pool-tested on GPU0, sequential.
S=/mnt/pmem1/casmi26/src; L=/mnt/pmem1/casmi26/logs; R=/home/knight2/casmi26/runs; SO=/media/knight2/eds1/casmi26_runs/soups
B=$R/cas9_30M_ep80/out/cas9.pt; C=$R/cas9_30M_abl_C0/out/cas9.pt; A1=$R/cas9_30M_abl_A1/out/cas9.pt; A2=$R/cas9_30M_abl_A2/out/cas9.pt
mk() { python3 $S/make_soup.py $SO/$1.pt "${@:2}" >> $L/cas9_soups.log 2>&1; }
pool() { CUDA_VISIBLE_DEVICES=0 CAS9_SIZE=30M CAS9_TAG=_pooltest_$1 P57T_INIT=$R/pad57_a6000/out CAS9_EVAL_CKPT=$SO/$1.pt CAS9_POOL_OUT=cas9_pool_abl_$1.json python3 -u $S/cas9_pool_test.py >> $L/cas9_pool_abl_$1.log 2>&1; echo "[soups] pool $1 rc=$? $(date -u +%FT%TZ)" >> $L/cas9_soups.log; }
mk SOUP_check100 $B:1
mk SOUP_a25 $B:0.75 $C:0.25; mk SOUP_a50 $B:0.5 $C:0.5; mk SOUP_a75 $B:0.25 $C:0.75; mk SOUP_uni $B:1 $C:1 $A1:1 $A2:1
for n in SOUP_check100 SOUP_a50 SOUP_a25 SOUP_a75 SOUP_uni; do pool $n; done
echo "[soups] all done $(date -u +%FT%TZ)" >> $L/cas9_soups.log
