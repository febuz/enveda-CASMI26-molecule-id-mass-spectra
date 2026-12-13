#!/bin/bash
# WERKLIJST item 02 (+05): post-boot GPU manifest for node2. Light, read-only. Writes JSON + an env file with UUIDs
# so new jobs can pin a card by UUID (CUDA_VISIBLE_DEVICES=GPU-...), independent of enumeration order after the GSP change.
OUT=${1:-/media/knight2/claude-data/knight1/gpu_guard/manifest_$(date -u +%Y%m%dT%H%MZ)}
mkdir -p "$OUT"
timeout 30 nvidia-smi --query-gpu=index,uuid,name,pci.bus_id,driver_version,memory.total,memory.used,persistence_mode,compute_mode --format=csv,noheader > "$OUT/gpus.csv" 2>&1; echo "query rc=$?" >> "$OUT/gpus.csv"
timeout 30 nvidia-smi -q 2>/dev/null | grep -E "GSP Firmware Version|Product Name" > "$OUT/gsp.txt"
timeout 30 nvidia-smi nvlink -s > "$OUT/nvlink.txt" 2>&1
cat /proc/driver/nvidia/params 2>/dev/null | grep -i -E "EnableGpuFirmware" > "$OUT/driver_params.txt"
journalctl -k -b --no-pager 2>/dev/null | grep -i "xid" | tail -20 > "$OUT/xid_since_boot.txt"
: > "$OUT/smoke.txt"
while IFS=, read -r idx uuid name rest; do
  case "$idx" in query*) continue;; esac
  uuid=$(echo $uuid | tr -d ' '); name=$(echo $name | sed 's/^ *//')
  r=$(CUDA_VISIBLE_DEVICES=$uuid timeout 120 python3 -c "import torch; x=torch.ones(1024,1024,device='cuda'); assert float((x@x).sum())==1024**3; print(torch.cuda.get_device_name(0), round(torch.cuda.mem_get_info()[0]/2**30,1),'GiB free')" 2>&1 | tail -1)
  echo "$idx $uuid $name :: $r" >> "$OUT/smoke.txt"
  case "$name" in *A6000*) echo "A6000_UUID=$uuid" ;; *A5000*) echo "A5000_UUID=$uuid" ;; esac
done < "$OUT/gpus.csv" > "$OUT/gpu_uuid.env"
cp "$OUT/gpu_uuid.env" /media/knight2/claude-data/knight1/gpu_guard/gpu_uuid.env
cat "$OUT/gpus.csv" "$OUT/gsp.txt" "$OUT/smoke.txt" "$OUT/driver_params.txt"; echo "nvlink active links: $(grep -c -i 'GB/s' "$OUT/nvlink.txt")"; echo "xid since boot: $(wc -l < "$OUT/xid_since_boot.txt")"; echo "manifest: $OUT"
