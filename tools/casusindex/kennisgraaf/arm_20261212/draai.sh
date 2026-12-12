#!/bin/bash
# node2, CPU only, on the cores and memory agreed on the bus (node 1 cores; pmem first)
set -euo pipefail
cd /media/knight2/claude-data/knight1/kennisgraaf_arm_20261212
export NUMPY_MADVISE_HUGEPAGE=0 POLARS_MAX_THREADS=16 OMP_NUM_THREADS=8 OPENBLAS_NUM_THREADS=8 CUDA_VISIBLE_DEVICES="" PYTHONUNBUFFERED=1
for s in "$@"; do echo "$(date -u +%FT%TZ) START $s"; nice -n 12 numactl --physcpubind=30-47,78-95 --membind=1,2 python3 kg_arm.py $s; echo "$(date -u +%FT%TZ) KLAAR $s"; done
