# Claude 08-12: GPU health helpers for jobs that use a GPU other than their own lane's (worker2's wait_ready checks only its own GPU).
gpu_ok() { local g; for g in "$@"; do
  nvidia-smi -i $g --query-gpu=pstate --format=csv,noheader 2>&1 | grep -q -i -E "reset|err|n/a" && return 1
  nvidia-smi -q -i $g 2>/dev/null | grep -i "GPU Recovery Action" | grep -q -v -i "none" && return 1
  CUDA_VISIBLE_DEVICES=$g timeout 120 python3 -c "import torch; x=torch.ones(256,256,device='cuda'); assert float((x@x).sum())==256**3" >/dev/null 2>&1 || return 1
done; }
wait_gpus() { until gpu_ok "$@"; do echo "waiting for healthy GPU(s) $* $(date -u +%FT%TZ)"; sleep 120; done; }
