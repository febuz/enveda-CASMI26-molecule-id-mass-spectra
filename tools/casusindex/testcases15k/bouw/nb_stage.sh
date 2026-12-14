#!/bin/bash
# Stage 11a of V39dc and V39db, exactly as packaged, on the open U cases; four parts on cores 0-23 and 48-71. Claude 0440f7
O=/dev/shm/testcases15k/nbpagina; P=/dev/shm/testcases15k/nieuwpkg; export POLARS_MAX_THREADS=4 OMP_NUM_THREADS=8 OPENBLAS_NUM_THREADS=8 NUMPY_MADVISE_HUGEPAGE=0 CUDA_VISIBLE_DEVICES=
CP=(0-5,48-53 6-11,54-59 12-17,60-65 18-23,66-71)
for v in V39dc V39db; do
  [ $v = V39dc ] && C=casmi26-helft-code-20261213 || C=casmi26-m7s-code-20261212
  for p in 0 1 2 3; do (nice -n 8 numactl --physcpubind=${CP[$p]} python3 $P/$C/nieuw_stage.py $O/${v}_$p/config.json > $O/${v}_$p/log.txt 2>&1; echo "$(date -u +%H:%M:%SZ) $v $p code $?" >> $O/stand.log) & done; wait
done; echo "$(date -u +%H:%M:%SZ) ALLES" >> $O/stand.log
