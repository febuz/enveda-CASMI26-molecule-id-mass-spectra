#!/bin/bash
# Claude 2-12 overnight: build extra-data files -> D100 (GPU0) || D50 then D25 (GPU1) -> OOS pool tests -> dose_report.py
S=/mnt/pmem1/casmi26/src; L=/mnt/pmem1/casmi26/logs; RUNS=/home/knight2/casmi26/runs; LOG=$L/cas9_dose_chain.log
echo "[dose-chain] start $(date -u +%FT%TZ)" >> $LOG
X=/media/knight2/eds1/casmi26_data/gnps_extra; E=/mnt/pmem1/casmi26/research_ext/cas9_extra
until grep -q ALLDONE $X/MANIFEST.txt 2>/dev/null; do sleep 30; done
[ -s $E/gnps_extra.parquet ] || nice -n 5 python3 -u $S/parse_gnps_all.py $X/*.json $E/gnps_extra.parquet > $L/parse_gnps_extra.log 2>&1 || { echo "[dose-chain] parse failed" >> $LOG; exit 2; }
[ -f $E/manifest.json ] || { cd /mnt/pmem1/casmi26 && nice -n 5 python3 -u $S/build_cas9_extra.py >> $L/build_cas9_extra.log 2>&1 || { echo "[dose-chain] build failed" >> $LOG; exit 2; }; }
echo "[dose-chain] data built $(date -u +%FT%TZ)" >> $LOG
pool() { CUDA_VISIBLE_DEVICES=$3 CAS9_SIZE=30M CAS9_TAG=_pooltest_$2 P57T_INIT=$RUNS/pad57_a6000/out CAS9_EVAL_CKPT=$1 CAS9_POOL_OUT=cas9_pool_abl_$2.json python3 -u $S/cas9_pool_test.py >> $L/cas9_pool_abl_$2.log 2>&1; }
( bash $S/run_cas9_dose.sh 100 0 && pool $RUNS/cas9_30M_abl_D100/out/cas9.pt D100 0 ) &
( bash $S/run_cas9_dose.sh 50 1 && pool $RUNS/cas9_30M_abl_D50/out/cas9.pt D50 1; bash $S/run_cas9_dose.sh 25 1 && pool $RUNS/cas9_30M_abl_D25/out/cas9.pt D25 1 ) &
wait
python3 $S/dose_report.py >> $LOG 2>&1; echo "[dose-chain] report rc=$? finished $(date -u +%FT%TZ)" >> $LOG
