#!/bin/bash
# Claude 1-12: after the main run (done) or the owner's cut-off: mandatory all-features smoke -> wave 1 (C0 on GPU0 || A2 on GPU1) -> wave 2 (A1 || A3)
# -> OOS pool tests (base, C0, A1, A2, A3) -> ablate_report.py -> if there are winners: arm F = union of winners (10 epochs) -> pool test + gate_round vs base.
# Independent single-GPU arms use both GPUs at ~2x throughput; data-parallel only gave ~1.2x in the smoke. Nothing is exported or uploaded.
S=/mnt/pmem1/casmi26/src; L=/mnt/pmem1/casmi26/logs; RUNS=/home/knight2/casmi26/runs; LOG=$L/cas9_ablation_chain.log; EP=${EP:-6}
until [ -f $L/cas9_30M_ep80.done ] || [ -f $L/cas9_30M_ep80.cutoff ]; do [ -f $L/cas9_30M_ep80.failed ] && { echo "main run failed; abort" >> $LOG; exit 2; }; sleep 120; done
echo "[chain] start $(date -u +%FT%TZ)" >> $LOG
export CAS9_SIZE=30M CAS9_EPOCHS=1 CAS9_MAX_STEPS=30 CAS9_TAG=_ablsmoke P57T_INIT=$RUNS/pad57_a6000/out CAS9_CONT_FROM=$RUNS/cas9_30M_ep80 CAS9_CONT_SRC=last CAS9_CONT_LR=0.3
export CAS9_MINE=1 CAS9_LW_W=0.3 CAS9_ID_POW=0.5 CAS9_FPDROP=0.1 CAS9_PEAKDROP=0.1 CAS9_LS=0.05 CAS9_WD=0.1 CAS9_MINE_EVERY=2 CAS9_LW_K=31
CUDA_VISIBLE_DEVICES=0 nice -n 5 python3 -u $S/cas9_pilot_cont.py > $L/cas9_ablsmoke.log 2>&1; rc=$?
if [ $rc -ne 0 ] || ! grep -q '\[CONT\] done' $L/cas9_ablsmoke.log || ! grep -q '\[MINE\]' $L/cas9_ablsmoke.log; then echo "[chain] SMOKE FAILED rc=$rc (see cas9_ablsmoke.log); no arm started" >> $LOG; exit 3; fi
echo "[chain] smoke OK $(date -u +%FT%TZ)" >> $LOG
for v in CAS9_MAX_STEPS CAS9_MINE CAS9_LW_W CAS9_ID_POW CAS9_FPDROP CAS9_PEAKDROP CAS9_LS CAS9_WD CAS9_TAG CAS9_EPOCHS; do unset $v; done
bash $S/run_cas9_ablate.sh C0 0 $EP & bash $S/run_cas9_ablate.sh A2 1 $EP & wait; echo "[chain] wave 1 done $(date -u +%FT%TZ)" >> $LOG
bash $S/run_cas9_ablate.sh A1 0 $EP & bash $S/run_cas9_ablate.sh A3 1 $EP & wait; echo "[chain] wave 2 done $(date -u +%FT%TZ)" >> $LOG
pool() { CUDA_VISIBLE_DEVICES=0 CAS9_SIZE=30M CAS9_TAG=_pooltest P57T_INIT=$RUNS/pad57_a6000/out CAS9_EVAL_CKPT=$1 CAS9_POOL_OUT=cas9_pool_abl_$2.json python3 -u $S/cas9_pool_test.py >> $L/cas9_pool_abl_$2.log 2>&1; }
pool $RUNS/cas9_30M_ep80/out/cas9.pt base
for a in C0 A1 A2 A3; do [ -f $L/cas9_abl_$a.done ] && pool $RUNS/cas9_30M_abl_$a/out/cas9.pt $a; done
python3 $S/ablate_report.py >> $LOG 2>&1; wr=$?
if [ $wr -ne 0 ]; then echo "[chain] no winning arm over C0 (rc=$wr): stop here; see cas9_ablation_report.json" >> $LOG; exit 0; fi
bash $S/run_cas9_ablate.sh F 0 10 && pool $RUNS/cas9_30M_abl_F/out/cas9.pt F
python3 $S/gate_round.py /mnt/pmem1/casmi26/runs/L350F/cas9_pool_abl_base.json /mnt/pmem1/casmi26/runs/L350F/cas9_pool_abl_F.json > $L/cas9_gate_ablF.json 2>&1; echo "gate rc=$?" >> $L/cas9_gate_ablF.json
echo "[chain] finished $(date -u +%FT%TZ)" >> $LOG
