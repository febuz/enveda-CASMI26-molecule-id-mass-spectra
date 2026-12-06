#!/bin/bash
# GPU work queue (Claude, 6 December 2026; owner: "blijf de hardware volop benutten", "Rtx a5000 should also be utilized").
# Usage: worker.sh GPU JOB [JOB ...]. Waits until the GPU is usable, then claims each job atomically (mkdir locks/JOB)
# and runs jobs/JOB.sh with CUDA_VISIBLE_DEVICES=GPU. A job claimed by the other GPU's worker is skipped.
# GPU 1 (A5000) is usable once nvidia-smi no longer reports "requires reset" and a CUDA smoke test passes.
# GPU 0 (A6000) is usable once the UltraMS v2 training has finished (selected.json written, no ums_ft_train process).
Q=/media/knight2/claude-data/knight1/gpu_queue_20261206; G=$1; shift; mkdir -p $Q/locks $Q/done $Q/logs
ready() {
  if [ "$G" = 1 ]; then
    nvidia-smi -i 1 --query-gpu=pstate --format=csv,noheader 2>&1 | grep -q -i -E "reset|err|n/a" && return 1
    CUDA_VISIBLE_DEVICES=1 timeout 120 python3 -c "import torch; x=torch.ones(256,256,device='cuda'); assert float((x@x).sum())==256**3" >/dev/null 2>&1
  else
    [ -f /media/knight2/claude-data/knight1/casmi26_ultrams/runs/ft_v2/selected.json ] && ! ps -eo args | grep -q "[u]ms_ft_train"
  fi
}
until ready; do sleep 120; done
echo "gpu$G ready $(date -u +%FT%TZ)"
for J in "$@"; do
  mkdir $Q/locks/$J 2>/dev/null || { echo "skip $J (claimed) $(date -u +%FT%TZ)"; continue; }
  echo "gpu$G start $J $(date -u +%FT%TZ)"
  CUDA_VISIBLE_DEVICES=$G GPU=$G bash $Q/jobs/$J.sh > $Q/logs/$J.log 2>&1 < /dev/null
  rc=$?; echo $rc > $Q/done/$J.rc; echo "gpu$G end $J rc=$rc $(date -u +%FT%TZ)"
done
echo "gpu$G queue empty $(date -u +%FT%TZ)"
