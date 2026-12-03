#!/bin/bash
# Claude 3-12 (AUDIT f5bb404): crash-safe supervisor for one CAS9 arm. Run by the systemd user unit cas9-<arm>.service (linger=yes -> survives reboots).
# - training resumes from the per-epoch full-state checkpoint (resume_bienc.pt, atomic, .prev fallback) on every relaunch;
# - CUDA/GPU down is NOT an attempt: wait and re-check; GPU1 (A5000, Xid 119 on 3-12) unhealthy -> single-GPU fallback on the A6000 (same recipe);
# - stall watchdog: no log write for STALL_MIN minutes -> kill the run (the next attempt resumes);
# - after training: OOS pool test at the FINAL EMA weights (cas9_ema.pt), idempotent via .done markers.
ARM=${1:?arm}; S=/mnt/pmem1/casmi26/src; L=/mnt/pmem1/casmi26/logs; RUNS=/home/knight2/casmi26/runs
SUP=$L/cas9_supervisor_$ARM.log; LOG=$L/cas9_abl_$ARM.log; DONE=$L/cas9_abl_$ARM.done; FAILED=$L/cas9_abl_$ARM.failed
POOL_DONE=$L/cas9_pool_abl_${ARM}_ema.done; MAX_ERR=${MAX_ERR:-6}; STALL_MIN=${STALL_MIN:-75}
log() { echo "[sup $ARM] $* $(date -u +%FT%TZ)" >> $SUP; }
gpu_ok() { timeout 90 python3 -c "import torch,sys; i=int(sys.argv[1]); torch.cuda.set_device(i); x=torch.ones(1024,1024,device='cuda'); torch.cuda.synchronize(); sys.exit(0 if float((x@x).sum())>0 else 1)" $1 >/dev/null 2>&1; }
[ -f $FAILED ] && { log "failed marker present; remove it to retry"; exit 0; }
err=0; log "start (pid $$)"
while [ ! -f $DONE ]; do
  if ! mountpoint -q /mnt/pmem1 || ! command -v python3 >/dev/null; then log "pmem1 or python not ready; waiting"; sleep 120; continue; fi
  while pgrep -f cas9_pool_test.py >/dev/null || pgrep -f "cas9_pilot_cont.py" >/dev/null; do sleep 60; done   # never share the GPUs with another CAS9 job
  if gpu_ok 0 && gpu_ok 1; then NP=2; elif gpu_ok 0; then NP=1; log "GPU1 unhealthy -> single-GPU fallback on the A6000 (recipe-equivalent)"; else log "CUDA unavailable; waiting (not an attempt)"; sleep 300; continue; fi
  log "launch nproc=$NP (code-error attempts so far $err/$MAX_ERR)"
  setsid bash $S/run_cas9_${ARM,,}.sh $NP & P=$!
  while kill -0 $P 2>/dev/null; do
    sleep 60
    age=$(( ( $(date +%s) - $(stat -c %Y $LOG 2>/dev/null || date +%s) ) / 60 ))
    if [ $age -ge $STALL_MIN ]; then log "stall: no log write for $age min -> kill"; kill -TERM -- -$P 2>/dev/null; sleep 30; kill -KILL -- -$P 2>/dev/null; fi
  done
  wait $P; rc=$?
  grep -q "\[CONT\] done:" $LOG && rc=0   # rank 0 wrote the final checkpoints; teardown noise after that does not matter
  if [ $rc = 0 ]; then echo done > $DONE; log "training done"; break; fi
  if gpu_ok 0; then err=$((err+1)); log "run exited rc=$rc with healthy GPU0 -> code-error attempt $err/$MAX_ERR"; else log "run exited rc=$rc and CUDA is down -> not counted"; fi
  [ $err -ge $MAX_ERR ] && { echo fail > $FAILED; log "giving up after $err code errors"; exit 1; }
  sleep 60
done
if [ ! -f $POOL_DONE ]; then
  CK=$RUNS/cas9_30M_abl_$ARM/out/cas9_ema.pt
  until gpu_ok 0; do log "pool: waiting for GPU0"; sleep 300; done
  cd /mnt/pmem1/casmi26/runs/L350F && CUDA_VISIBLE_DEVICES=0 CAS9_SIZE=30M CAS9_TAG=_pooltest_${ARM}_ema P57T_INIT=$RUNS/pad57_a6000/out CAS9_EVAL_CKPT=$CK CAS9_POOL_OUT=cas9_pool_abl_${ARM}_ema.json python3 -u $S/cas9_pool_test.py >> $L/cas9_pool_abl_${ARM}_ema.log 2>&1
  rc=$?; log "pool at final EMA sha=$(sha256sum $CK | cut -c1-8) rc=$rc"; [ $rc = 0 ] && touch $POOL_DONE
fi
nvidia-smi nvlink -gt d >> $L/cas9_nvlink_counters_$ARM.log 2>&1; echo "--- after training $(date -u +%FT%TZ)" >> $L/cas9_nvlink_counters_$ARM.log
log "all done"
