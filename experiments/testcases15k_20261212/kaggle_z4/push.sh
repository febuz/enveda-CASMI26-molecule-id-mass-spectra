#!/bin/bash
# push.sh WHAT ARM...   one private Kaggle CPU kernel per arm
set -u
B=/media/knight2/claude-data/knight1/testcases15k_20261212/kaggle_z4
WHAT=$1; shift
for arm in "$@"; do
  a=$(echo "$arm" | tr 'A-Z' 'a-z'); s="casmi26-z4-cpu-$a-$WHAT"; d="$B/$s"; mkdir -p "$d"
  sed -e "s/@ARMS@/$arm/" -e "s/@WHAT@/$WHAT/" "$B/kernel_cpu.py" > "$d/kernel.py"
  cat > "$d/kernel-metadata.json" <<J
{"id": "develuse/$s", "title": "$s", "code_file": "kernel.py", "language": "python", "kernel_type": "script", "is_private": true, "enable_gpu": false, "enable_internet": true,
 "dataset_sources": ["develuse/casmi26-z4-train-rows-20261212"], "competition_sources": [], "kernel_sources": []}
J
  kaggle kernels push -p "$d" 2>&1 | tail -1
done
