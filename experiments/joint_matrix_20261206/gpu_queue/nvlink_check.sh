#!/bin/bash
# NVLink check for node2 (Claude, 7 December 2026). Runs (1) the CPU/gloo gradient-parity test of the CAS9 data-parallel rule
# and (2) the two-GPU NCCL smoke test through nvlink_env.sh + torchrun, both under cap95. Pass = both rc 0, smoke pass true,
# and NCCL reports a P2P transport between the two GPUs. Output in $OUT. Usage: bash nvlink_check.sh OUTDIR
set -u
S=/mnt/pmem1/casmi26/src; Q=/media/knight2/claude-data/knight1/gpu_queue_20261206; OUT=$1; mkdir -p "$OUT"
HERE=$(cd "$(dirname "$0")" && pwd)
echo "start $(date -u +%FT%TZ)" > "$OUT/check.log"
$Q/cap95.sh python3 $S/test_ddp_grad_parity.py > "$OUT/grad_parity.log" 2>&1; rc1=$?
echo "grad_parity rc=$rc1 $(tail -1 "$OUT/grad_parity.log")" >> "$OUT/check.log"
( source $S/nvlink_env.sh && export NCCL_DEBUG=INFO NCCL_DEBUG_SUBSYS=INIT,P2P && CAP95_NICE=0 \
  $Q/cap95.sh torchrun --nproc_per_node=2 --master_port 29641 "$HERE/nvlink_smoke.py" "$OUT/smoke.json" ) > "$OUT/smoke.log" 2>&1; rc2=$?
p2p=$(grep -c 'via P2P' "$OUT/smoke.log"); shm=$(grep -Ec 'via (SHM|NET)' "$OUT/smoke.log")
echo "smoke rc=$rc2 p2p_channels=$p2p shm_or_net_channels=$shm" >> "$OUT/check.log"
pass=$(python3 -c "import json,sys;print(json.load(open('$OUT/smoke.json'))['pass'])" 2>/dev/null || echo False)
if [ $rc1 -eq 0 ] && [ $rc2 -eq 0 ] && [ "$pass" = True ] && [ "$p2p" -gt 0 ] && [ "$shm" -eq 0 ]; then v=PASS; else v=FAIL; fi
echo "verdict $v $(date -u +%FT%TZ)" >> "$OUT/check.log"; cat "$OUT/check.log"
[ $v = PASS ]
